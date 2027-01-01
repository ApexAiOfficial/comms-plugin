"""The README's tables, commands and links against the contract, the skills and the manifests."""

from __future__ import annotations

import re
import tomllib

import pytest
from conftest import AGENTS, CONTRACT, JOB_SKILLS, PLUGIN, ROOT, SKILLS, TOOLS, VERSION, flat, skill_file, tables
from tool_access import ADMINISTRATOR_DECIDES, ERROR_CODES, RUNS, SCOPES, WITHOUT_A_GRANT, in_words, scopes_to_name

README = (ROOT / "README.md").read_text(encoding="utf-8")
PROSE = re.sub(r"```.*?```", "", README, flags=re.S)
TOOL_ROWS = [row for table in tables(README) if table.header == ["Tool", "What it does", "Scope", "Runs"]
             for row in table.rows]


def anchors(text: str) -> set[str]:
    """The anchors GitHub gives a document's headings."""
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
            for heading in re.findall(r"^#+ (.+)$", re.sub(r"```.*?```", "", text, flags=re.S), re.M)}


def test_the_tool_reference_has_each_tool_once() -> None:
    assert sorted(row[0].strip("`") for row in TOOL_ROWS) == sorted(TOOLS)


@pytest.mark.parametrize("row", TOOL_ROWS, ids=lambda row: row[0].strip("`"))
def test_a_row_says_the_scope_and_how_the_tool_runs(row: list[str]) -> None:
    tool = row[0].strip("`")
    assert set(re.findall(r"`([a-z]+:[a-z]+)`", row[2])) == scopes_to_name(tool)
    if tool in WITHOUT_A_GRANT:
        assert row[2].endswith("; inside a `reply` grant, `conversations:reply` is enough"), row[2]
    assert SCOPES[tool] or row[2] == "any agent key"
    assert row[3] == in_words(RUNS[tool])


def test_the_scope_table_is_the_setup_skills() -> None:
    [readme], [setup] = ([t for t in tables(text) if t.header[0] == "Scope"]
                         for text in (README, skill_file("setup").read_text(encoding="utf-8")))
    assert readme == setup
    assert {row[0].strip("`") for row in setup.rows} == set().union(*filter(None, SCOPES.values()))


def test_every_skill_is_listed_as_a_command() -> None:
    jobs, areas = ([row[0] for row in t.rows] for t in tables(README) if t.header[0] == "Command")
    assert set(jobs) == {f"`/comms:{skill}`" for skill in JOB_SKILLS}
    assert sorted(jobs + areas) == sorted(f"`/comms:{skill}`" for skill in SKILLS)
    for agent in AGENTS:
        assert f"**{agent.stem}** agent" in README


def test_the_numbers_are_right() -> None:
    assert f"It holds {len(SKILLS)} skills" in README
    assert f"These are the {len(TOOLS)} tools of MCP contract {CONTRACT['version']}." in README
    assert f"({len(SKILLS)} skills)" in (PLUGIN / "README.md").read_text(encoding="utf-8")


def test_the_versions_are_this_release_and_the_tested_hosts() -> None:
    workflow = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
    oldest, newest = re.search(r'^        version: \["([\d.]+)", "([\d.]+)"\]$', workflow, re.M).groups()
    codex = re.search(r'CODEX_VERSION: "([\d.]+)"', workflow).group(1)
    tested = f"tested with Claude Code {oldest} and {newest}, and with Codex {codex}."
    assert f"Version {VERSION} of the plugin was {tested}" in flat(README)
    assert f"in Claude Code {oldest} or later:" in (PLUGIN / "README.md").read_text(encoding="utf-8")
    assert f"ApexAiOfficial/comms-plugin#v{VERSION}`" in README


def test_the_contents_list_every_section() -> None:
    listed = re.search(r"## Contents\n\n(.*?)\n\n", README, re.S).group(1)
    sections = [heading for heading in re.findall(r"^## (.+)$", PROSE, re.M) if heading != "Contents"]
    assert re.findall(r"- \[(.+?)\]", listed) == sections


@pytest.mark.parametrize("path", [ROOT / "README.md", ROOT / "SECURITY.md", ROOT / "CONTRIBUTING.md",
                                  ROOT / "docs" / "testing.md"], ids=lambda path: path.name)
def test_links_inside_the_repository_lead_somewhere(path) -> None:
    for target in re.findall(r"\]\((?!https?:|mailto:)([^)]+)\)", path.read_text(encoding="utf-8")):
        file, _, anchor = target.partition("#")
        document = path.parent / file if file else path
        assert document.exists(), target
        assert not anchor or anchor in anchors(document.read_text(encoding="utf-8")), target


def test_who_decides_is_what_the_server_allows() -> None:
    """The note stands over exactly the groups of tools whose changes an operator may not approve."""
    assert ("administrators decide everything. Operators decide replies, conversations, contacts and templates; tags, "
            "saved replies, settings and senders need an administrator. Observers decide nothing.") in flat(README)
    noted = set()
    for group in re.split(r"\n### ", README.split("\n## Tool reference\n")[1].split("\n## ")[0])[1:]:
        if "Only an administrator can approve these changes." in group:
            noted |= {row[0].strip("`") for table in tables(group) for row in table.rows}
    assert {tool for tool in noted if RUNS[tool] != "read"} == ADMINISTRATOR_DECIDES


def test_every_grant_is_listed_with_what_it_does_here() -> None:
    [table] = [t for t in tables(README) if t.header[0] == "Grant"]
    used = {kind.split(":")[1] for kind in RUNS.values() if ":" in kind}
    listed = {row[0].strip("`"): row[2] for row in table.rows}
    assert listed.keys() == used | {"outreach"} and listed["outreach"].startswith("Nothing with this plugin")


def test_the_limits_are_the_same_as_in_the_skills() -> None:
    """Each number: how the README says it, and the skill that says it too."""
    for words, skill, theirs in (
        ("up to 4,096 characters, and it must go out within 24 hours of the customer's last message", "reply",
         "up to 4,096 characters, within 24 hours of the customer's last message"),
        ("a prepared action waits an hour. After the approval, the agent has about five minutes to run it", "approvals",
         "An action waits for an hour. Once a person approves it, it can run for about five minutes"),
    ):
        assert words in flat(README) and theirs in flat(skill_file(skill).read_text(encoding="utf-8"))
    assert set(re.findall(r"\b\d[\d,]*(?= characters)", README)) == {"4,096"}
    assert set(re.findall(r"\b\d+(?= hours)", README)) == {"24"}


def test_every_error_code_exists() -> None:
    [table] = [t for t in tables(README) if t.header[0] == "What you see"]
    codes = {code for row in table.rows for code in re.findall(r"`([a-z]+(?:_[a-z]+)+)`", row[0])} - {"usable_here"}
    assert codes <= ERROR_CODES, codes - ERROR_CODES
    assert {"trust_safety_denied", "conversation_window_closed", "action_requires_person"} <= codes


def test_the_key_is_typed_alone_and_never_on_a_command_line() -> None:
    """A line pasted together with ``read`` would become part of the key."""
    for path in (ROOT / "README.md", ROOT / "docs" / "testing.md"):
        for block in re.findall(r"```console\n(.*?)```", path.read_text(encoding="utf-8"), re.S):
            assert "read -rs" not in block or re.fullmatch(r"read -rs [A-Z_]+\n", block), block
            assert "--config" not in block and "agent-key-file" not in block, block


def test_codex_gets_its_settings_before_the_key() -> None:
    """Without them, Codex gives the key to its commands and can leave it in a file."""
    steps = README.split("\n## Install in Codex\n")[1].split("\n## ")[0]
    settings, rest = steps.split("```toml\n")[1].split("```\n", 1)
    shown = tomllib.loads(settings)
    assert shown["mcp_servers"]["comms"]["bearer_token_env_var"] == "COMMS_AGENT_KEY"
    assert shown["shell_environment_policy"]["exclude"] == ["COMMS_AGENT_KEY"]
    assert shown["features"]["shell_snapshot"] is False
    assert "read -rs COMMS_AGENT_KEY" in rest


def test_channels_that_are_not_open_are_never_shown_as_working() -> None:
    assert "| SMS, WhatsApp, email, voice | Not available yet." in README
    for row in TOOL_ROWS:
        if re.search(r"SMS|WhatsApp", row[1]):
            assert "not available in the beta yet" in row[1]
