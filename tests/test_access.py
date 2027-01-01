"""Each tool's scopes and how it runs, as the skills teach them, against the server's contract.

Every skill table with an ``MCP tool`` column also has ``Scope`` and ``Runs`` columns. A row names
only the tools it is about; its Scope cell names exactly their scopes, and its Runs cell says how
each runs. The area skills have one such row for every tool, so that no fact stands in two places.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

import pytest
from conftest import AGENTS, AREA_SKILLS, JOB_SKILLS, SKILLS, TOOLS, frontmatter, named_tools, skill_file, tables
from tool_access import RUNS, SCOPES, WITHOUT_A_GRANT, grant_of, phrases, scopes_to_name

SCOPE_WORD = re.compile(r"`([a-z]+:[a-z]+)`")
GRANT_WORD = re.compile(r"\b(organize|configure|restrict|resolve|reply) grant\b")
#: Words a tool cell may carry that are neither a tool nor an argument: fields and values of a
#: tool's answer, which the contract's open output schemas do not list.
ANSWER_WORDS = frozenset({
    "version",                                              # get_conversation, list_reply_queue
    "resolved", "unchanged", "conflict", "not_found",       # bulk_resolve's per-item results
    "APPROVED",                                             # list_templates' review state
    "usable_here",                                          # whoami
    "pending", "approved", "declined", "expired", "executed",  # approval_status, complete
    "true",                                                 # a boolean argument's value
})


@dataclass(frozen=True)
class Row:
    skill: str
    tools: frozenset[str]
    tool_cell: str
    scope_cell: str
    runs_cell: str

    def __str__(self) -> str:
        return f"{self.skill}:{'+'.join(sorted(self.tools))}"


def _rows() -> list[Row]:
    found = []
    for skill in SKILLS:
        for table in tables(skill_file(skill).read_text(encoding="utf-8")):
            if "MCP tool" not in table.header:
                continue
            tool, scope, runs = (table.header.index(name) for name in ("MCP tool", "Scope", "Runs"))
            for cells in table.rows:
                assert all(cells), (skill, cells)
                # Arguments stand in brackets; one of them (``handoff``) is also the name of a tool.
                names = frozenset(named_tools(re.sub(r"\(.*?\)", "", cells[tool])))
                assert names, (skill, cells[tool])
                found.append(Row(skill, names, cells[tool], cells[scope], cells[runs]))
    return found


ROWS = _rows()
each_row = pytest.mark.parametrize("row", ROWS, ids=str)


def test_the_access_table_lists_exactly_the_contract_tools() -> None:
    assert SCOPES.keys() == RUNS.keys() == TOOLS.keys()


@pytest.mark.parametrize("tool", sorted(TOOLS))
def test_how_a_tool_runs_agrees_with_its_contract_description(tool: str) -> None:
    kind = RUNS[tool]
    assert bool(TOOLS[tool]["annotations"].get("readOnlyHint")) == (kind == "read"), (tool, kind)
    named = set(GRANT_WORD.findall(TOOLS[tool]["description"]))
    expected = {grant_of(kind)} - {None}
    assert named == expected, (tool, named, expected)


@each_row
def test_a_row_names_its_tools_scopes_exactly(row: Row) -> None:
    needed = set().union(*(scopes_to_name(tool) for tool in row.tools))
    assert set(SCOPE_WORD.findall(row.scope_cell)) == needed, row.scope_cell
    if not needed:
        assert "any" in row.scope_cell.lower(), row.scope_cell


def test_only_a_tool_that_a_grant_can_run_has_a_second_scope_for_the_approval() -> None:
    assert WITHOUT_A_GRANT == {"reply": {"conversations:read"}}
    assert all(RUNS[tool].startswith("grant:") and not more <= SCOPES[tool] for tool, more in WITHOUT_A_GRANT.items())


def test_the_reply_skill_says_when_one_scope_is_enough() -> None:
    [row] = [row for row in ROWS if row.skill == "reply" and "reply" in row.tools]
    assert row.scope_cell == ("`conversations:reply` and `conversations:read`; inside a reply grant, "
                              "`conversations:reply` is enough")


@each_row
def test_a_row_says_how_each_of_its_tools_runs(row: Row) -> None:
    runs = row.runs_cell.lower()
    for tool in row.tools:
        required, forbidden = phrases(RUNS[tool])
        assert [phrase for phrase in required if phrase not in runs] == [], (tool, row.runs_cell)
        assert [phrase for phrase in forbidden if phrase in runs] == [], (tool, row.runs_cell)


@each_row
def test_a_row_names_only_real_arguments_and_values(row: Row) -> None:
    """A word in a tool cell is a tool of the row, one of its arguments or their values, or a word
    of its answer: never an argument the server does not take."""

    known = set(row.tools) | ANSWER_WORDS
    for tool in row.tools:
        schema = TOOLS[tool]["inputSchema"]
        # The arguments, and the fields of the objects they carry (bulk_resolve's items).
        objects = [schema, *schema.get("$defs", {}).values()]
        for name, argument in (pair for obj in objects for pair in obj.get("properties", {}).items()):
            known.add(name)
            for option in [argument, *argument.get("anyOf", [])]:
                known.update(str(value) for value in option.get("enum", []))
    for word in re.findall(r"`([^`]+)`", row.tool_cell):
        assert word.split(":")[0].strip() in known, word


def test_every_tool_is_taught_once_by_an_area_skill() -> None:
    taught = Counter(tool for row in ROWS if row.skill in AREA_SKILLS for tool in row.tools)
    assert sorted(TOOLS.keys() - taught.keys()) == []
    assert {tool: times for tool, times in taught.items() if times > 1} == {}


@pytest.mark.parametrize("skill", JOB_SKILLS)
def test_a_job_lists_every_tool_it_uses(skill: str) -> None:
    """Who starts a job sees first which tools, scopes and approvals it needs."""
    listed = set().union(*(row.tools for row in ROWS if row.skill == skill))
    assert listed and named_tools(frontmatter(skill_file(skill))[1]) == listed


@pytest.mark.parametrize("path", AGENTS, ids=lambda path: path.stem)
def test_an_agent_holds_only_tools_that_read(path) -> None:
    fields, body = frontmatter(path)
    held = {name.strip().removeprefix("mcp__plugin_comms_comms__") for name in fields["tools"].split(",")}
    assert {tool: RUNS.get(tool) for tool in held} == dict.fromkeys(held, "read")
    arguments = {name for tool in held for name in TOOLS[tool]["inputSchema"].get("properties", {})}
    assert named_tools(body) - arguments <= held
