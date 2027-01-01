"""The stand-in server is as strict as the real one, and work against it ends as the skills say.

Each test connects with the address and the header of the plugin's own ``.mcp.json``.
"""

from __future__ import annotations

import io
import json
import re
import urllib.error
import urllib.request

import live_check
import pytest
from conftest import PLUGIN, TOOLS, flat, frontmatter, load_json, skill_file
from mcp_probe import Standin, check, problems
from probe_workspace import OPERATIONS, Refusal, Workspace, ident
from tool_access import ADMINISTRATOR_DECIDES, RUNS, SCOPES


class Refused(Exception):
    pass


class Client:
    """A host: it fills the plugin's own connection settings in, as Claude Code does, and calls tools."""

    def __init__(self, url: str, key: str) -> None:
        server = load_json(PLUGIN / ".mcp.json")["mcpServers"]["comms"]
        filled = json.loads(json.dumps(server).replace("${user_config.mcp_url}", url)
                            .replace("${user_config.agent_key}", key))
        self.url, self.headers = filled["url"], filled["headers"]

    def rpc(self, method: str, **params) -> dict:
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        request = urllib.request.Request(self.url, body, {**self.headers, "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)["result"]

    def __call__(self, tool: str, **arguments) -> dict:
        result = self.rpc("tools/call", name=tool, arguments=arguments)
        if result["isError"]:
            raise Refused(result["content"][0]["text"])
        return result["structuredContent"]


@pytest.fixture
def call(standin: Standin) -> Client:
    return Client(standin.url, standin.key)


def granted(standin: Standin, *grants: str) -> None:
    standin.workspace.grants = set(grants)


# --- the contract --------------------------------------------------------------------------------

def _example(schema: dict, root: dict, name: str = "") -> object:
    """A value that fits a schema, taken from the invented workspace where it must exist there."""
    if "$ref" in schema:
        return _example(root["$defs"][schema["$ref"].rsplit("/", 1)[-1]], root)
    if "anyOf" in schema:
        return _example(schema["anyOf"][0], root, name)
    if "enum" in schema:
        return schema["enum"][0]
    known = {"conversation_id": ident("delivery"), "contact_id": ident("amira"), "tag_id": ident("tag-billing"),
             "template_id": ident("template"), "macro_id": ident("macro"), "sender_id": ident("sender"),
             "endpoint_id": ident("endpoint"), "media_id": ident("picture"), "user_id": ident("member-sam"),
             "communication_id": ident("delivery-0"), "expected_version": 3, "user_ids": ident("member-sam")}
    if name in known:
        return known[name]
    if schema.get("type") == "object":
        return {key: _example(rule, root, key) for key, rule in schema.get("properties", {}).items()
                if key in schema.get("required", [])}
    if schema.get("type") == "array":
        return [_example(schema["items"], root)]
    if schema.get("format") == "uuid":
        return ident(name)
    return {"integer": 1, "number": 1, "boolean": True}.get(schema.get("type", ""), "Text")


def example(tool: str, workspace: Workspace) -> dict:
    schema = TOOLS[tool]["inputSchema"]
    arguments = _example({**schema, "type": "object"}, schema)
    waiting, text = {"confirmation_id": workspace.waiting}, {"body": "Yes."}
    extra = {"complete": waiting, "approval_status": waiting, "reply": text, "prepare_reply": text,
             "get_media": {"conversation_id": ident("unknown")},
             "prepare_message": {"channel": "sms"}, "update_contact": {"display_name": "Amira B."},
             "set_contact_controls": {"telegram_business_blocked": True},
             "update_support_settings": {"notify_waiting": True},
             "update_workspace_settings": {"timezone": "Europe/Rome"}}
    return {**arguments, **extra.get(tool, {})}


def markers(value: object, at: str = "$") -> set[str]:
    """Where an answer carries other people's text, written as the contract writes it."""
    if isinstance(value, dict):
        return set().union(*({f"{at}.{key}"} if key.endswith("_untrusted") else markers(inner, f"{at}.{key}")
                             for key, inner in value.items())) if value else set()
    if isinstance(value, list):
        return set().union(*(markers(inner, f"{at}[*]") for inner in value)) if value else set()
    return set()


@pytest.mark.parametrize("tool", sorted(TOOLS))
def test_each_tool_answers_as_its_contract_says(tool: str, standin: Standin, call: Client) -> None:
    """All 72 tools, with every grant: the arguments fit, and other people's text is marked where declared."""
    granted(standin, "reply", "resolve", "organize", "configure", "restrict")
    answer = call(tool, **example(tool, standin.workspace))
    declared = set(TOOLS[tool]["untrustedText"].get("outputs", []))
    if tool == "draft_reply":
        declared.add("$.sources[*].member_text_untrusted")   # a cited article's title, marked but not declared
    if declared:
        assert markers(answer) <= declared
    if OPERATIONS.get(tool) and RUNS[tool] in {"approval"}:
        assert answer["approval"]["status"] == "pending" and answer["preview"]


@pytest.mark.parametrize("tool", sorted(set(OPERATIONS)))
def test_without_a_grant_each_change_waits_or_keeps_to_an_allowance(tool: str, standin: Standin, call: Client) -> None:
    arguments = {**example(tool, standin.workspace), **({"owner": "automation"} if tool == "handoff" else {})}
    answer = call(tool, **arguments)
    assert ("approval" in answer) == (RUNS[tool] != "allowance")


@pytest.mark.parametrize("tool", [name for name, kind in sorted(RUNS.items()) if kind == "grant-only:configure"])
def test_a_webhook_change_without_a_grant_is_refused(tool: str, standin: Standin, call: Client) -> None:
    with pytest.raises(Refused, match="action_requires_person"):
        call(tool, **example(tool, standin.workspace))


def test_a_key_sees_only_the_tools_of_its_scopes() -> None:
    with Standin("k", workspace=Workspace(scopes={"contacts:read"})) as server:
        client = Client(server.url, "k")
        offered = {tool["name"] for tool in client.rpc("tools/list")["tools"]}
        assert offered == {tool for tool, needed in SCOPES.items() if needed in (None, {"contacts:read"})}
        with pytest.raises(Refused, match="insufficient_scope"):
            client("list_reply_queue")


@pytest.mark.parametrize(("scopes", "grants", "tool", "ends"), [
    ({"conversations:reply"}, set(), "reply", "insufficient_scope"),
    ({"conversations:reply"}, {"reply"}, "reply", "sent"),
    ({"conversations:reply", "conversations:read"}, set(), "reply", "waits"),
    ({"conversations:reply"}, set(), "prepare_reply", "waits"),
])
def test_a_reply_that_waits_needs_the_scope_to_read_too(scopes: set, grants: set, tool: str, ends: str) -> None:
    """As seen on the real server. The tool is listed to all of these keys."""
    with Standin("k", workspace=Workspace(scopes=scopes, grants=grants)) as server:
        client = Client(server.url, "k")
        assert tool in {offered["name"] for offered in client.rpc("tools/list")["tools"]}
        reply = {"conversation_id": ident("delivery"), "expected_version": 3, "body": "Yes."}
        if ends == "insufficient_scope":
            with pytest.raises(Refused, match=ends):
                client(tool, **reply)
        else:
            assert ("approval" in client(tool, **reply)) == (ends == "waits")


@pytest.mark.parametrize("grants", [(), ("organize",)])
def test_no_key_changes_a_contacts_time_zone(standin: Standin, call: Client, grants: tuple) -> None:
    granted(standin, *grants)
    with pytest.raises(Refused, match="action_requires_person"):
        call("update_contact", contact_id=ident("amira"), timezone="Europe/Rome")
    assert call("get_contact", contact_id=ident("amira"))["timezone"] is None


@pytest.mark.parametrize(("arguments", "fault"), [
    ({}, "conversation_id is missing"), ({"conversation_id": "7"}, "is no uuid"),
    ({"conversation_id": ident("delivery"), "channel": "sms"}, "channel is unknown"),
    ({"conversation_id": 7}, "is not string"),
])
def test_arguments_the_schema_does_not_allow_are_refused(call: Client, arguments: dict, fault: str) -> None:
    with pytest.raises(Refused, match=f"validation_error.*{fault}"):
        call("get_conversation", **arguments)


def test_a_schema_word_the_check_does_not_know_is_an_error() -> None:
    with pytest.raises(NotImplementedError):
        problems("a", {"type": "string", "pattern": "b"})


def test_another_key_is_refused_and_the_log_holds_no_key(standin: Standin, call: Client) -> None:
    call("whoami")
    stranger = Client(standin.url, "another-key")
    assert [tool["name"] for tool in stranger.rpc("tools/list")["tools"]] == ["whoami"]
    for tool in ("whoami", "list_members"):
        with pytest.raises(Refused, match="authentication_failed"):
            stranger(tool)
    log = standin.log.read_text(encoding="utf-8")
    assert standin.key not in log and "another-key" not in log
    assert check(standin.log) == 1


# --- the work --------------------------------------------------------------------------------------

def test_the_queue_says_which_conversations_an_agent_may_answer(call: Client) -> None:
    queue = {item["conversation_id"]: item for item in call("list_reply_queue")["items"]}
    assert queue[ident("delivery")]["may_reply"]
    assert queue[ident("stopped")] | {"may_reply": False, "reason": "contact_blocked"} == queue[ident("stopped")]
    assert ident("marked-mail") not in queue                       # a person has it


def test_a_reply_waits_runs_once_and_is_only_accepted(standin: Standin, call: Client) -> None:
    reply = {"conversation_id": ident("delivery"), "expected_version": 3, "body": "Yes, on Friday."}
    waiting = call("reply", **reply)["approval"]
    assert waiting["status"] == "pending"
    assert call("complete", confirmation_id=waiting["confirmation_id"])["status"] == "pending"
    assert call("reply", **reply)["existing"] is True              # the same action, not a second one
    standin.workspace.decide(waiting["confirmation_id"], "approved")
    first = call("complete", confirmation_id=waiting["confirmation_id"])
    again = call("complete", confirmation_id=waiting["confirmation_id"])
    assert first["reply"]["delivery"]["state"] == "sending"        # accepted, not delivered
    assert again["idempotent_replay"] and again["reply"] == first["reply"]
    sent = [m for m in call("get_conversation", conversation_id=ident("delivery"))["messages"]
            if m.get("text") == "Yes, on Friday."]
    assert len(sent) == 1


def test_a_declined_action_stays_declined(standin: Standin, call: Client) -> None:
    standin.workspace.decide(standin.workspace.waiting, "declined")
    with pytest.raises(Refused, match="approval_declined"):
        call("complete", confirmation_id=standin.workspace.waiting)


def test_a_stop_holds_whoever_approves(standin: Standin, call: Client) -> None:
    reply = {"conversation_id": ident("stopped"), "expected_version": 4, "body": "Here is your invoice."}
    waiting = call("reply", **reply)["approval"]["confirmation_id"]
    standin.workspace.decide(waiting, "approved")
    with pytest.raises(Refused, match="trust_safety_denied.*opted out"):
        call("complete", confirmation_id=waiting)
    granted(standin, "reply")
    with pytest.raises(Refused, match="action_requires_person.*contact_blocked"):
        call("reply", **reply)


def test_after_24_hours_a_reply_has_one_code_in_a_grant_and_another_after_an_approval(standin, call) -> None:
    standin.workspace.conversations[ident("delivery")]["last_inbound_at"] = standin.workspace.ago(hours=25)
    reply = {"conversation_id": ident("delivery"), "expected_version": 3, "body": "Yes."}
    waiting = call("reply", **reply)["approval"]["confirmation_id"]
    standin.workspace.decide(waiting, "approved")
    with pytest.raises(Refused, match="trust_safety_denied.*24 hours"):
        call("complete", confirmation_id=waiting)
    granted(standin, "reply")
    with pytest.raises(Refused, match="conversation_window_closed.*template"):
        call("reply", **reply)


def test_a_resolve_grant_closes_one_chat_at_once(standin: Standin, call: Client) -> None:
    granted(standin, "resolve")
    closed = call("resolve", conversation_id=ident("delivery"), expected_version=3)
    assert closed["conversation"]["status"] == "resolved"


@pytest.mark.parametrize("tool", sorted(OPERATIONS))
def test_an_operator_decides_all_but_the_administrators_changes(tool: str, standin: Standin, call: Client) -> None:
    arguments = {**example(tool, standin.workspace), **({"owner": "automation"} if tool == "handoff" else {})}
    answer = call(tool, **arguments)
    if "approval" not in answer:
        return
    decide, waiting = standin.workspace.decide, answer["approval"]["confirmation_id"]
    with pytest.raises(PermissionError):
        decide(waiting, "approved", role="observer")
    if tool in ADMINISTRATOR_DECIDES:
        with pytest.raises(PermissionError):
            decide(waiting, "approved", role="operator")
        decide(waiting, "approved")
    else:
        decide(waiting, "approved", role="operator")
    assert call("approval_status", confirmation_id=waiting)["status"] == "approved"


def steps(skill: str, heading: str) -> list[str]:
    """The numbered steps under a heading of a skill, each as one line."""
    section = frontmatter(skill_file(skill))[1].split(f"\n## {heading}\n")[1].split("\n## ")[0]
    return [" ".join(step.split()) for step in re.split(r"\n(?=\d\. |\n[^ ])", section) if re.match(r"\s*\d\. ", step)]


def test_the_server_does_not_stop_a_second_answer_after_an_unknown_delivery(standin: Standin, call: Client) -> None:
    """So the skills must. The queue and the context look ordinary, and the reply would run at once."""
    granted(standin, "reply")
    chat = ident("asked-again")
    [item] = [item for item in call("list_reply_queue")["items"] if item["conversation_id"] == chat]
    assert item["may_reply"] and "delivery" not in json.dumps([item, call("get_reply_context", conversation_id=chat)])
    last = [event for event in call("get_conversation", conversation_id=chat)["events"] if event["kind"] == "reply"][0]
    assert (last["delivery"]["state"], last["reply_outcome"]) == ("unknown", "pending")
    assert call("reply", conversation_id=chat, expected_version=6, body="Yes.")["delivery"]["state"] == "sending"


@pytest.mark.parametrize(("skill", "heading"), [("reply-queue", "One round"), ("shift", "The shift")])
def test_a_queue_skill_checks_the_last_delivery_before_it_answers(skill: str, heading: str) -> None:
    plan = steps(skill, heading)
    [check_at] = [n for n, step in enumerate(plan) if "`get_conversation`" in step and "`delivery" in step
                  or "`get_conversation`" in step and "delivery is" in step]
    assert "`unknown`" in plan[check_at] and "`sending`" in plan[check_at]
    if skill == "reply-queue":
        [answer_at] = [n for n, step in enumerate(plan) if re.search(r"Call `reply`", step)]
        assert check_at < answer_at and "do not answer, even though the customer wrote again" in plan[check_at]
        assert "with the `version` from step 4" in plan[answer_at] and plan[check_at].startswith("4. ")
    else:
        assert "Before every `reply`" in plan[check_at]


def still_waits(chat: dict) -> bool:
    """What the reply skill says: the newest message from the customer is newer than the newest answer."""
    newest = {way: max((m["created_at"] for m in chat["messages"] if m["direction"] == way), default="")
              for way in ("inbound", "outbound")}
    return newest["inbound"] > newest["outbound"]


@pytest.mark.parametrize("colleague_answers", [True, False])
def test_after_a_conflict_the_chat_shows_whether_the_customer_still_waits(
        standin: Standin, call: Client, colleague_answers: bool) -> None:
    """The server takes a second answer that names the new version, so the skills have to look at who wrote last."""
    granted(standin, "reply")
    chat = ident("delivery")
    written_for = call("get_reply_context", conversation_id=chat)["version"]
    if colleague_answers:
        standin.workspace.person_answers(chat, "Yes, on Friday.")
    else:
        standin.workspace.customer_writes(chat, "And what does it cost?")
    with pytest.raises(Refused, match="conversation_version_conflict"):
        call("reply", conversation_id=chat, expected_version=written_for, body="Yes.")
    now = call("get_conversation", conversation_id=chat)
    assert still_waits(now) is not colleague_answers
    newest = max(now["messages"], key=lambda message: message["created_at"])
    assert newest["provenance"] == ("human" if colleague_answers else None)
    assert call("reply", conversation_id=chat, expected_version=now["conversation"]["version"], body="Yes.")["reply_id"]


def test_no_step_of_the_queue_leads_from_a_changed_chat_straight_to_a_new_answer() -> None:
    text = flat(frontmatter(skill_file("reply-queue"))[1])
    for step in steps("reply-queue", "One round"):
        assert not re.search(r"(?:go back to|start again at) step", step), step
    [back] = re.findall(r"[^.]*go back to step 3[^.]*\.", text, re.I)
    assert "only if" in back and "the customer still waits" in back
    assert "`conversation_version_conflict`" in text.split(back)[0][-300:]


def test_a_reply_to_an_older_version_is_refused(standin: Standin, call: Client) -> None:
    granted(standin, "reply")
    with pytest.raises(Refused, match="conversation_version_conflict"):
        call("reply", conversation_id=ident("delivery"), expected_version=2, body="Yes.")


def test_the_brake_makes_every_grant_wait(standin: Standin, call: Client) -> None:
    granted(standin, "reply")
    assert call("pause_autonomy", reason="a loop")["paused"]
    assert "approval" in call("reply", conversation_id=ident("delivery"), expected_version=3, body="Yes.")


# --- the live check, against the stand-in -----------------------------------------------------------

def _live(monkeypatch: pytest.MonkeyPatch, url: str, key: str) -> int:
    monkeypatch.setattr("sys.stdin", io.StringIO(key))
    return live_check.main(["--url", url])


def test_the_live_check_passes_and_prints_no_key(standin: Standin, monkeypatch, capsys) -> None:
    assert _live(monkeypatch, standin.url, standin.key) == 0
    out = capsys.readouterr().out
    assert "72 of the contract's 72 tools" in out and standin.key not in out
    assert standin.calls() == [("whoami", "ok")]


def test_the_live_check_finds_a_changed_tool(standin: Standin, monkeypatch, capsys) -> None:
    changed = {**TOOLS["reply"], "description": "Something else."}
    monkeypatch.setitem(__import__("mcp_probe").TOOLS, "reply", changed)
    assert _live(monkeypatch, standin.url, standin.key) == 1
    assert "drift: reply (description)" in capsys.readouterr().out


@pytest.mark.parametrize(("url", "fault"), [
    ("http://comms.example/mcp", "must be https"), ("ftp://127.0.0.1/mcp", "must be https")])
def test_the_live_check_never_sends_a_key_in_the_clear(monkeypatch, capsys, url: str, fault: str) -> None:
    assert _live(monkeypatch, url, "k") == 1
    assert re.search(fault, capsys.readouterr().out)


def test_the_live_check_reports_a_refused_key(standin: Standin, monkeypatch, capsys) -> None:
    assert _live(monkeypatch, standin.url, "another-key") == 1
    assert "the key was refused (authentication_failed)" in capsys.readouterr().out


def test_the_live_check_reports_a_key_refused_before_mcp(monkeypatch, capsys) -> None:
    """Something in front of the server may answer 401 itself."""
    def refuse(self, method: str, params: dict | None = None, *, notify: bool = False) -> dict:
        raise urllib.error.HTTPError(self.url, 401, "Unauthorized", {}, None)

    monkeypatch.setattr(live_check.Session, "call", refuse)
    assert _live(monkeypatch, "https://comms.example/mcp", "another-key") == 1
    assert "HTTP 401 (the key was refused)" in capsys.readouterr().out


def test_every_refusal_has_a_code() -> None:
    assert str(Refusal("a_code", "Words.", "why")) == "[a_code] Words. Reason: why."
