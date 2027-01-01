"""Shared paths, parsers and the stand-in server for the plugin's tests."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from mcp_probe import Standin  # noqa: E402

PLUGIN = ROOT / "plugins" / "comms"
SKILLS_DIR = PLUGIN / "skills"
AGENTS = sorted((PLUGIN / "agents").glob("*.md"))
#: One skill for each area of the product: together they teach every tool, each tool once.
AREA_SKILLS = [
    "approvals", "comms", "contacts", "conversations", "inbox", "messages", "plan-and-audit", "reply",
    "reply-queue", "setup", "workspace",
]
#: Whole jobs of a support team, built from the same tools.
JOB_SKILLS = [
    "approval-round", "contact-cleanup", "saved-replies", "setup-check", "shift", "summary", "unstick",
]
SKILLS = sorted(AREA_SKILLS + JOB_SKILLS)
CONTRACT = json.loads((ROOT / "contracts" / "mcp-tools.json").read_text(encoding="utf-8"))
TOOLS = {tool["name"]: tool for tool in CONTRACT["tools"]}
VERSION = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def published() -> list[Path]:
    """What the repository publishes: every file Git tracks, or is about to after ``git add``, in Git's order."""
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [ROOT / name for name in listed.split("\0") if name]


def text_of(path: Path) -> str:
    """What Git publishes of a file: its text, or where a symbolic link leads. A file just deleted has none."""
    if path.is_symlink():
        return str(path.readlink())
    return path.read_bytes().decode("utf-8", "replace") if path.is_file() else ""


def commands(section: str, program: str = "claude") -> list[list[str]]:
    """The commands of a README section for one host, as its reader types them, from this checkout instead of GitHub."""
    text = (ROOT / "README.md").read_text(encoding="utf-8").split(f"\n## {section}\n")[1].split("\n## ")[0]
    lines = [line for block in re.findall(r"```console\n(.*?)```", text, re.S) for line in block.splitlines()]
    found = [line.split()[1:] for line in lines if line.split()[0] == program]
    assert found, (section, program)
    return [[str(ROOT) if word == "ApexAiOfficial/comms-plugin" else word for word in words] for words in found]


def load_json(path: Path) -> dict:
    """A JSON file as a dict."""
    return json.loads(path.read_text(encoding="utf-8"))


def skill_file(name: str) -> Path:
    return SKILLS_DIR / name / "SKILL.md"


def frontmatter(path: Path) -> tuple[dict[str, str], str]:
    """(the ``key: value`` front matter of a Markdown file, its body)."""
    match = re.match(r"---\n(.*?)\n---\n(.*)\Z", path.read_text(encoding="utf-8"), re.S)
    assert match, f"{path} has no front matter"
    fields = {}
    for line in match.group(1).splitlines():
        key, separator, value = line.partition(": ")
        assert separator and re.fullmatch(r"[a-z-]+", key), (path.name, line)
        # Plain YAML text: a quote or a bracket at the start, or ": " and " #" inside, would change it.
        quoted = value.startswith('"') and value.endswith('"')
        assert quoted or not re.search(r'^["\'\[{&*!|>%@`]|: | #', value), (path.name, key)
        fields[key] = json.loads(value) if quoted else value.strip()
    return fields, match.group(2)


def flat(text: str) -> str:
    """The text with every run of white space as one space, so that a line break hides nothing."""
    return " ".join(text.split())


@dataclass(frozen=True)
class Table:
    header: list[str]
    rows: list[list[str]]


def tables(text: str) -> list[Table]:
    """Every Markdown table of a text."""
    found, lines = [], text.splitlines()
    for index, line in enumerate(lines[:-1]):
        if line.startswith("|") and re.fullmatch(r"\|(\s*:?-{3,}:?\s*\|)+", lines[index + 1].strip()):
            rows = []
            for body in lines[index + 2:]:
                if not body.startswith("|"):
                    break
                rows.append(_cells(body))
            header = _cells(line)
            assert all(len(row) == len(header) for row in rows), header
            found.append(Table(header, rows))
    return found


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def named_tools(text: str) -> set[str]:
    """Every backticked word of a text that is a contract tool."""
    return set(re.findall(r"`([a-z][a-z_]+)`", text)) & TOOLS.keys()


@pytest.fixture
def standin(tmp_path: Path) -> Iterator[Standin]:
    """The strict stand-in server, with a key that holds every scope and no grant."""
    with Standin("throwaway-key", log=tmp_path / "probe.jsonl") as server:
        yield server
