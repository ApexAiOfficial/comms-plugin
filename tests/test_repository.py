"""What may stand in a public repository: nothing private, no key, no unpinned action, no odd link."""

from __future__ import annotations

import hashlib
import re
import sys

import pytest
from conftest import PLUGIN, ROOT, tracked_files

FILES = tracked_files()
TEXTS = [path for path in FILES if path.name != "LICENSE"]
#: The contract is the server's own text, kept byte for byte.
OURS = [path for path in TEXTS if path.parent.name != "contracts"]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
LINK_HOSTS = {"github.com", "json.schemastore.org", "keepachangelog.com", "semver.org", "www.apache.org",
              "code.claude.com", "modelcontextprotocol.io", "apexaiofficial.com", "www.w3.org"}
#: Names nobody owns, and this machine itself. The empty one is the bare word "https://" in a sentence.
RESERVED = re.compile(r"(?:[a-z0-9-]+\.)*example|127\.0\.0\.1|")
#: Addresses that are no public host. A file here has no use for one. It says nothing about what a user may enter.
NO_PUBLIC_HOST = {
    "a tunnel or a private mesh": (
        r"(?i)\bts\.net\b|tail" + r"scale|tail" + r"net\b|trycloud" + r"flare|cloud" + r"flared|ng" + r"rok|loca\."
        + r"lt\b|local" + r"tunnel|serv" + r"eo|page" + r"kite|dev" + r"tunnels|zero" + r"tier|port[- ]forward|dyn"
        + r"dns|duck" + r"dns"),
    "a name on a local network": r"(?i)\b[a-z0-9-]+\.(?:local|lan|internal|localdomain|home\.arpa)\b(?!\()",
    "an address other than loopback": r"(?<![\w.])(?!127\.0\.0\.1(?![\d]))(?:\d{1,3}\.){3}\d{1,3}(?![\w.])",
}
#: Each pattern is written so that it does not match itself.
FORBIDDEN = {
    "a home directory": r"/home/[a-z]|/Users/[A-Za-z]|[A-Z]:\\Users\\",
    "a runner of our own": r"(?i)self-" + r"hosted",
    "a module or a source path of the service": r"\bcomms_[a-z]|\bsrc/[a-z]",
    "a ticket or a pull request": r"\b(?!UTF-|SHA-)[A-Z]{1,5}-[0-9]+\b|(?<![\w&/])#[0-9]{2,5}\b",
    "a key": r"\b[a-z]{2,6}[-_](?=[A-Za-z]*[0-9])[A-Za-z0-9]{16,}\b|Bearer [A-Za-z0-9_\-]{12,}",
}
#: Names that no public file may hold, as sha256 digests of each in lower case with "-" between its words. Digests, so
#: that this file does not tell them.
PRIVATE_NAMES = {
    "ae18f919d5c0e423d4af5c0c83c807fd78c2d0bc7d778f0549a543f1b2247a44",
}
REQUIRED = ["README.md", "LICENSE", "NOTICE", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md", "docs/testing.md",
            ".github/ISSUE_TEMPLATE/bug.yml", ".github/ISSUE_TEMPLATE/idea.yml", ".github/ISSUE_TEMPLATE/config.yml",
            ".github/workflows/validate.yml"]


def name(path) -> str:
    return str(path.relative_to(ROOT))


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def private_lines(text: str) -> list[int]:
    """The lines that hold a private name: whole words joined by ``-`` or ``_``, alone or inside a longer name, in any
    case. Only the numbers, so that a failure does not print the name."""
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        for token in re.findall(r"[a-z0-9]+(?:[-_]+[a-z0-9]+)+", line.lower()):
            words = re.split(r"[-_]+", token)
            names = {"-".join(words[start:end]) for end in range(2, len(words) + 1) for start in range(end - 1)}
            if any(digest(joined) in PRIVATE_NAMES for joined in names):
                found.append(number)
    return found


@pytest.mark.parametrize("path", TEXTS, ids=name)
def test_nothing_private(path) -> None:
    text = path.read_text(encoding="utf-8")
    found = {what: match.group(0) for what, pattern in FORBIDDEN.items() if (match := re.search(pattern, text))}
    assert found == {}


@pytest.mark.parametrize("path", OURS, ids=name)
def test_the_only_address_is_support(path) -> None:
    for address in re.findall(r"[\w.+-]+@[\w-]+\.[a-z][\w.]*\w", path.read_text(encoding="utf-8")):
        assert address == "support@apexaiofficial.com" or address.endswith(".example"), address


@pytest.mark.parametrize("path", OURS, ids=name)
def test_links_go_only_to_known_or_reserved_hosts(path) -> None:
    text = path.read_text(encoding="utf-8")
    for host in re.findall(r"https?://([^/\s:)>\]`'\"#]*)", text):
        assert host in LINK_HOSTS or RESERVED.fullmatch(host), host
    for owner, repository in re.findall(r"github\.com/([\w-]+)/([\w-]+)", text):
        assert (owner, repository) == ("ApexAiOfficial", "comms-plugin"), (owner, repository)


@pytest.mark.parametrize("path", TEXTS, ids=name)
def test_no_address_but_public_and_loopback_ones(path) -> None:
    """This is about the files here. Which server users connect to is their own choice."""
    text = path.read_text(encoding="utf-8")
    found = {what: match.group(0) for what, pattern in NO_PUBLIC_HOST.items() if (match := re.search(pattern, text))}
    assert found == {}


@pytest.mark.parametrize("path", TEXTS, ids=name)
def test_every_mcp_address_is_an_example(path) -> None:
    """The user supplies the address. No file holds a real one, not even as a default."""
    for host in re.findall(r"https?://([^/\s:]+)(?::[^/\s]+)?/mcp\b", path.read_text(encoding="utf-8")):
        assert host == "127.0.0.1" or host.endswith("comms.example"), host


@pytest.mark.parametrize("path", FILES, ids=name)
def test_no_file_or_file_name_holds_a_private_name(path) -> None:
    in_its_name = bool(private_lines(name(path)))
    assert not in_its_name
    assert private_lines(path.read_text(encoding="utf-8")) == []


def test_the_private_name_check_notices_each_spelling(monkeypatch) -> None:
    """A public name stands in for the private ones."""
    assert PRIVATE_NAMES and all(re.fullmatch(r"[0-9a-f]{64}", one) for one in PRIVATE_NAMES)
    assert private_lines("Comms Bot, comms-plugin, plugin_comms and comms@comms-plugin") == []
    monkeypatch.setattr(sys.modules[__name__], "PRIVATE_NAMES", {digest("reply-queue")})
    for wrong in ("reply-queue", "reply_queue", "REPLY_QUEUE_DIR", "Reply-Queue", "my-reply_queue-v2", "reply__queue",
                  "ApexAiOfficial/reply-queue.git", "lib/reply_queue/main.py"):
        assert private_lines(f"fine\n{wrong}\n") == [2], wrong
    for fine in ("Reply queue", "reply-queues", "autoreply-queue", "reply-the-queue"):
        assert private_lines(fine) == [], fine


@pytest.mark.parametrize("path", [path for path in OURS if path.suffix == ".md"], ids=name)
def test_lines_keep_to_120_columns(path) -> None:
    """Tables, links that fill a line and a skill's front matter aside."""
    text = re.sub(r"\A---\n.*?\n---\n", "", path.read_text(encoding="utf-8"), flags=re.S)
    assert [line for line in text.splitlines() if len(line) > 120 and not line.startswith(("|", "[!["))] == []


@pytest.mark.parametrize("path", OURS, ids=name)
def test_plain_punctuation(path) -> None:
    assert not re.search("[\u2013\u2014]", path.read_text(encoding="utf-8"))


def test_the_basics_are_there() -> None:
    tracked = {name(path) for path in FILES}
    assert [wanted for wanted in REQUIRED if wanted not in tracked] == []
    for shared in ("LICENSE", "NOTICE"):
        assert (ROOT / shared).read_bytes() == (PLUGIN / shared).read_bytes()


def test_every_job_runs_on_githubs_machines() -> None:
    """Anybody can open a pull request here."""
    for workflow in WORKFLOWS:
        text = workflow.read_text(encoding="utf-8")
        jobs = re.findall(r"^  [a-z-]+:$", text.split("\njobs:\n")[1], re.M)
        assert re.findall(r"runs-on: (.+)", text) == ["ubuntu-latest"] * len(jobs)
        assert len(re.findall(r"timeout-minutes:", text)) == len(jobs)


def test_a_workflow_may_only_read_and_its_actions_are_pinned() -> None:
    assert WORKFLOWS
    for workflow in WORKFLOWS:
        text = workflow.read_text(encoding="utf-8")
        assert re.findall(r"^ *permissions:\n((?:  .+\n)+)", text, re.M) == ["  contents: read\n"]
        assert "secrets." not in text and "pull_request_target" not in text
        uses = re.findall(r"uses: (.+)", text)
        assert uses and all(re.fullmatch(r"[\w./-]+@[0-9a-f]{40}  # v\d+\.\d+\.\d+", use) for use in uses), uses
