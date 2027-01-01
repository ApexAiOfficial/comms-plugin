"""The skills and the agent: their front matter, the tools they name, and that each loads alone."""

from __future__ import annotations

import re

import pytest
from conftest import AGENTS, AREA_SKILLS, PLUGIN, SKILLS, SKILLS_DIR, TOOLS, flat, frontmatter, skill_file, tables
from tool_access import ERROR_CODES

#: How a tool's name begins. A backticked word that begins so and is no tool would send the agent looking.
VERBS = ("list_", "get_", "prepare_", "update_", "set_", "create_", "rename_", "archive_", "save_", "dismiss_",
         "bulk_", "pause_", "search_", "add_", "edit_", "delete_", "tag_", "untag_", "register_", "revoke_",
         "recheck_", "submit_", "remove_", "rotate_", "send_", "read_", "draft_")
#: How the service's error codes end.
ENDINGS = "denied|failed|failure|closed|person|human|conflict|declined|stale|limited|required|paused|reached|scope"
ARGUMENTS = {name for tool in TOOLS.values() for schema in
             [tool["inputSchema"], *tool["inputSchema"].get("$defs", {}).values()]
             for name in schema.get("properties", {})}


def test_the_skill_set() -> None:
    assert sorted(path.parent.name for path in SKILLS_DIR.glob("*/SKILL.md")) == SKILLS


@pytest.mark.parametrize("skill", SKILLS)
def test_front_matter(skill: str) -> None:
    fields, body = frontmatter(skill_file(skill))
    assert fields.keys() <= {"name", "description", "argument-hint"}
    assert fields["name"] == skill
    description = fields["description"]
    assert description.startswith("Use ") and "Comms Bot" in description
    assert 120 <= len(description) <= 600, len(description)
    assert body.lstrip().startswith("# ")


@pytest.mark.parametrize("skill", SKILLS)
def test_a_description_says_what_it_is_not_for(skill: str) -> None:
    """Two skills that could both answer a request are told apart in the description, where the choice is made."""
    assert re.search(r"\bNot for\b|\bNot\b|says which skill", frontmatter(skill_file(skill))[0]["description"])


@pytest.mark.parametrize("path", sorted(PLUGIN.rglob("*.md")), ids=lambda path: str(path.relative_to(PLUGIN)))
def test_a_word_that_looks_like_a_tool_is_one(path) -> None:
    for word in re.findall(r"`([a-z]+(?:_[a-z]+)+)`", path.read_text(encoding="utf-8")):
        if word.startswith(VERBS) and word not in ARGUMENTS | {"edit_history"}:      # a field of an answer
            assert word in TOOLS, word


@pytest.mark.parametrize("path", sorted(PLUGIN.rglob("*.md")), ids=lambda path: str(path.relative_to(PLUGIN)))
def test_a_skill_named_in_bold_exists(path) -> None:
    for name in re.findall(r"\*\*([a-z]+(?:-[a-z]+)*)\*\* (?:skill\b|finds|holds|follows)|load \*\*([a-z-]+)\*\*",
                           flat(path.read_text(encoding="utf-8"))):
        assert (name[0] or name[1]) in SKILLS, name


def test_the_routing_table_names_every_area_skill_but_itself() -> None:
    [table] = [t for t in tables(skill_file("comms").read_text(encoding="utf-8")) if t.header[-1] == "Skill"]
    assert sorted(row[-1] for row in table.rows) == sorted(set(AREA_SKILLS) - {"comms"})


@pytest.mark.parametrize("path", AGENTS, ids=lambda path: path.stem)
def test_an_agents_front_matter(path) -> None:
    fields, _ = frontmatter(path)
    assert fields["name"] == path.stem and 80 <= len(fields["description"]) <= 600


def test_every_error_code_a_skill_explains_exists() -> None:
    """A code the server never gives would hide the one it does."""
    [table] = [t for t in tables(skill_file("comms").read_text(encoding="utf-8")) if t.header[0] == "Code"]
    explained = {code for row in table.rows for code in re.findall(r"`([a-z_]+)`", row[0])}
    assert explained <= ERROR_CODES and "conversation_window_closed" in explained
    for skill in ("reply", "reply-queue", "approvals", "setup"):
        text = skill_file(skill).read_text(encoding="utf-8")
        for code in re.findall(rf"`([a-z]+(?:_[a-z]+)*_(?:{ENDINGS}))`", text):
            assert code in ERROR_CODES | {"version_required"}, (skill, code)      # a reason, not a code


def test_no_line_is_said_twice() -> None:
    """A rule or a fact in two skills drifts apart: only the pointer to the rules may repeat."""
    seen: dict[str, str] = {}
    for skill in SKILLS:
        for paragraph in re.split(r"\n\s*\n|\n(?=[|\-\d])", frontmatter(skill_file(skill))[1]):
            text = flat(paragraph)
            if len(text) < 90 or text.startswith(("Load the **comms** skill first", "| ")):
                continue
            assert text not in seen, (skill, seen.get(text), text[:80])
            seen[text] = skill
