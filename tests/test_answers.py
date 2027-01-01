"""What the server's answers carry since this plugin last followed them, and the skill that explains it.

The MCP contract lists arguments, not the fields of an answer, so this table is kept by hand from the
public API contract. It also holds the stand-in server to the same fields.
"""

from __future__ import annotations

import json
import re

import pytest
from conftest import PLUGIN, ROOT, TOOLS, flat, skill_file
from mcp_probe import Standin
from probe_workspace import ident

#: field: (the area skill that teaches it, the words, a read that answers it)
ANSWERS = {
    "opted_out": ("contacts", "`telegram_business.opted_out`", ("get_contact", {"contact_id": ident("carla")})),
    "may_be_automatic": ("reply", "`may_be_automatic`",
                         ("get_conversation", {"conversation_id": ident("marked-mail")})),
    "notify_wrote_again": ("workspace", "`notify_wrote_again`", ("get_support_settings", {})),
    "notify_waiting": ("workspace", "`notify_waiting`", ("get_support_settings", {})),
    "fetched_late": ("inbox", "`fetched_late`", ("get_conversation", {"conversation_id": ident("unknown")})),
    "reply_outcome": ("reply", "`reply_outcome`", ("get_conversation", {"conversation_id": ident("unknown")})),
}

#: code or reason: (the one skill that explains it, what it means, what to do)
REFUSALS = {
    "idempotency_in_progress": (
        "comms", "The same call is still running, or it broke off and nobody knows whether it took effect.",
        "Do not repeat it and do not wait for the error to go away: after about a day the same call counts as a "
        "new one and could send a second message. Read the conversation or the sent messages first."),
    "idempotency_conflict": (
        "comms", "The same call broke off earlier, or the key that marks it was used for a different request.",
        "Do as for `idempotency_in_progress`"),
    "resource_not_found": (
        "comms", "This workspace has nothing with that id.", "Do not guess another one: list or search again"),
    "internal_error": (
        "comms", "Comms itself failed.", "look first, and repeat it only if it was not; a reply or a message only "
        "after a person looked."),
    "action_requires_person": (
        "comms", "A webhook change is different, whatever the message says: this key has no `configure` grant yet",
        "an administrator can give it one"),
    "contact_blocked": ("reply-queue", "The customer opted out or is blocked", "A stop. Write nothing"),
    "contact_suppressed": (
        "reply-queue", "Messages to this customer are stopped on this channel", "A stop. Write nothing"),
    "person_owns": ("reply-queue", "A person has the conversation", "Leave it to them"),
    "sender_unknown": (
        "reply-queue", "The email comes from an address the workspace never wrote to", "Leave it to a person"),
    "not_configured": (
        "reply", "the workspace has no AI of its own.", "Do not ask for a draft again; write the reply yourself."),
}


@pytest.mark.parametrize("word", REFUSALS)
def test_a_skill_explains_the_refusal_and_what_to_do(word: str) -> None:
    """All on one line: a table row, or the line of a paragraph."""
    skill, meaning, step = REFUSALS[word]
    lines = skill_file(skill).read_text(encoding="utf-8").splitlines()
    assert [line for line in lines if f"`{word}`" in line and meaning in line and step in line]


@pytest.mark.parametrize("skill", ["contacts", "contact-cleanup"])
def test_a_contacts_time_zone_is_left_to_a_member(skill: str) -> None:
    text = skill_file(skill).read_text(encoding="utf-8")
    assert not [line for line in text.splitlines() if "`update_contact`" in line and line.startswith("|")
                and re.search("time ?zone", line)]
    assert re.search(r"time zone[^.]*(?:a )?member[^.]*in the console|member changes a contact's time zone", flat(text))


def test_the_rules_say_that_a_misspelt_filter_returns_everything() -> None:
    """The server ignores an argument it does not know. The agent for triage starts without the rules."""
    for path in (skill_file("comms"), PLUGIN / "agents" / "triage.md"):
        text = flat(path.read_text(encoding="utf-8"))
        assert re.search(r"server ignores [^.]*misspelt filter (?:and )?returns everything", text), path.name


@pytest.mark.parametrize("field", ANSWERS)
def test_a_skill_teaches_the_field(field: str) -> None:
    skill, words, _ = ANSWERS[field]
    assert words in skill_file(skill).read_text(encoding="utf-8")


@pytest.mark.parametrize("field", ANSWERS)
def test_the_stand_in_answers_the_field(field: str, standin: Standin) -> None:
    tool, arguments = ANSWERS[field][2]
    assert f'"{field}":' in json.dumps(standin.workspace.call(tool, arguments))


def test_the_support_settings_tool_takes_every_notice() -> None:
    arguments = TOOLS["update_support_settings"]["inputSchema"]["properties"]
    notices = {name for name in arguments if name.startswith("notify_")}
    assert notices == {"notify_new_conversations", "notify_escalations", "notify_wrote_again", "notify_waiting"}


def test_no_text_calls_an_unknown_outcome_of_an_approval_failed() -> None:
    """An approval that was used and whose ``outcome`` is ``unknown`` or still empty may have run."""
    [row] = [line for line in skill_file("approvals").read_text(encoding="utf-8").splitlines()
             if line.startswith("| `outcome` `unknown`")]
    assert "or still empty after `executed`" in row and "Nobody knows whether it ran" in row
    assert not re.search(r"\bit failed\b", row, re.I)
    report = flat(skill_file("approval-round").read_text(encoding="utf-8")).split("## Report")[1]
    assert re.search(r"\bunknown, with what a person has to look at\b", report)


def test_every_text_about_a_draft_by_the_workspaces_ai_says_that_it_is_not_available() -> None:
    """Three files name it. A reader of one of them must not learn something else than in the others."""
    said = {path: [line for line in path.read_text(encoding="utf-8").splitlines()
                   if line.startswith("|") and re.search(r"draft_reply|own AI for a draft", line)]
            for path in (ROOT / "README.md", skill_file("reply"), skill_file("setup"))}
    assert [len(lines) for lines in said.values()] == [2, 1, 1]
    for path, lines in said.items():
        assert all("(not available in the beta yet)" in line for line in lines), path.name


def test_the_reply_skill_reads_an_unknown_delivery_as_perhaps_delivered() -> None:
    """``pending`` also stands for a reply nobody knows the end of."""
    text = flat(skill_file("reply").read_text(encoding="utf-8"))
    assert "| `unknown` | `pending` | It may have reached the customer. A person looks" in text
