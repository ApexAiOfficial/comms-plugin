"""What may stand in a public repository: nothing private, no key, no unpinned action, no odd link."""

from __future__ import annotations

import functools
import hashlib
import re
import sys
from collections.abc import Callable

import pytest
from conftest import PLUGIN, ROOT, published, text_of

FILES = published()
#: A test gets a file's place in ``git ls-files``, from 1, and reports that and the lines. Anybody can read the log of a
#: run here, so a failure must not print what it found, nor the name of the file.
NUMBERS = range(1, len(FILES) + 1)
#: The contract is the server's own text, and the license is the Apache Software Foundation's: both byte for byte.
OURS = [n for n in NUMBERS if FILES[n - 1].name != "LICENSE" and FILES[n - 1].parent.name != "contracts"]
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
    "a source path": r"\bsrc/[a-z]",
    "a ticket or a pull request": r"\b(?!UTF-|SHA-)[A-Z]{1,5}-[0-9]+\b|(?<![\w&/])#[0-9]{2,5}\b",
    "a key": "|".join((
        # A short word, perhaps more of them, and a long body with a digit: aa_..., aa_test_..., aa-bbb-cc01-...
        r"\b[A-Za-z]{2,10}(?:[-_][A-Za-z0-9]{1,12}){0,4}[-_](?=[A-Za-z]*[0-9])[A-Za-z0-9]{16,}(?![A-Za-z0-9])",
        # A body that holds "-" or "_" itself, after a beginning that only keys have.
        r"\b(?:sk|pk|rk|whsec|xox[a-z]|gh[a-z]|github_pat|glpat)[-_](?=[\w-]*[0-9])[\w-]{20,}",
        r"\bAKIA[0-9A-Z]{16}\b", r"\b[0-9]{8,10}:[\w-]{35}(?![\w-])", r"\beyJ[\w-]{10,}\.[\w-]{10,}",
        r"-----BEGIN [A-Z ]*PRIVATE" + r" KEY", r"Bearer [A-Za-z0-9_\-]{12,}")),
}
#: What no public file may hold, as sha256 digests, so that this file does not tell it: names in lower case without
#: their separators, and the first part of an identifier with its "_".
PRIVATE_NAMES = {
    "7393f7126fce34d9420d1cbc39251443f30d05aadf4486244443ac3a46d0a060",
}
PRIVATE_PREFIXES = {
    "6c6ee38c2c3c4f3dad862fb340cc55b89e1f7fcaac8da4b4ba927084a28e6423",
}
REQUIRED = ["README.md", "LICENSE", "NOTICE", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md", "docs/testing.md",
            ".github/ISSUE_TEMPLATE/bug.yml", ".github/ISSUE_TEMPLATE/idea.yml", ".github/ISSUE_TEMPLATE/config.yml",
            ".github/workflows/validate.yml"]


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def numbered(text: str, wrong: Callable[[str], object]) -> list[int]:
    """The lines of a text in which something is wrong, by number."""
    return [number for number, line in enumerate(text.splitlines(), 1) if wrong(line)]


@functools.cache
def holds_a_private_name(word: str) -> bool:
    """Whether the digest of any part of a word, in lower case and without ``-`` and ``_``, is one of a private name."""
    plain = re.sub("[-_]", "", word.lower())
    return any(digest(plain[start:end]) in PRIVATE_NAMES
               for start in range(len(plain)) for end in range(start + 4, min(start + 40, len(plain)) + 1))


def is_private(line: str) -> bool:
    return (any(holds_a_private_name(word) for word in re.findall(r"[A-Za-z0-9_-]{4,}", line))
            or any(digest(first) in PRIVATE_PREFIXES for first in re.findall(r"\b([A-Za-z0-9]+_)[a-z]", line)))


def is_another_address(line: str) -> bool:
    return any(address != "support@apexaiofficial.com" and not address.endswith(".example")
               for address in re.findall(r"[\w.+-]+@[\w-]+\.[a-z][\w.]*\w", line))


def links_elsewhere(line: str) -> bool:
    hosts = re.findall(r"https?://([^/\s:)>\]`'\"#]*)", line)
    return (any(host not in LINK_HOSTS and not RESERVED.fullmatch(host) for host in hosts)
            or any(found != ("ApexAiOfficial", "comms-plugin")
                   for found in re.findall(r"github\.com/([\w-]+)/([\w-]+)", line)))


def names_a_real_server(line: str) -> bool:
    """The user supplies the address. No file holds a real one, not even as a default."""
    return any(host != "127.0.0.1" and not host.endswith("comms.example")
               for host in re.findall(r"https?://([^/\s:]+)(?::[^/\s]+)?/mcp\b", line))


#: What is looked for in every file the repository publishes, the license and the contract too.
PRIVATE = {
    **{what: re.compile(pattern).search for what, pattern in {**FORBIDDEN, **NO_PUBLIC_HOST}.items()},
    "a private name": is_private,
    "an e-mail address that is not support's": is_another_address,
    "a link to an unknown host or repository": links_elsewhere,
    "the address of a real server": names_a_real_server,
}


def findings(name: str, text: str) -> dict[str, list[int]]:
    """Each kind of wrong thing and the lines that hold it. Line 0 is the file's own name."""
    found = {what: [0] * bool(wrong(name)) + numbered(text, wrong) for what, wrong in PRIVATE.items()}
    return {what: lines for what, lines in found.items() if lines}


@pytest.mark.parametrize("number", NUMBERS)
def test_nothing_private(number: int) -> None:
    path = FILES[number - 1]
    found = findings(str(path.relative_to(ROOT)), text_of(path))
    assert found == {}, f"file {number} of git ls-files"


def test_every_kind_is_noticed(monkeypatch) -> None:
    """Examples are in parts, so that this file does not hold them. A public name stands in for the private ones."""
    body = "4eC39HqLyjWDarjtT1zdp7dc"
    for what, examples in {
        "a key": ["_".join(("sk", "test", body)), "_".join(("sk", "live", body)), "_".join(("cb", body)),
                  "_".join(("github", "pat", "11ABCDEFG0", body)), "-".join(("sk", "ant", "api03", "aB3_dE-fG", body)),
                  "AK" + "IA" + "IOSFODNN7EXAMPLE", ":".join(("123456789", "AAbb0" * 7)),
                  "-----BEGIN RSA PRIVATE" + " KEY-----", "Bearer " + body],
        "a source path": ["see " + "src" + "/thing.py"],
        "a home directory": ["/home" + "/somebody"],
        "an e-mail address that is not support's": ["somebody" + "@" + "mail.test"],
        "a link to an unknown host or repository": ["https:" + "//somewhere.test/", "github" + ".com/Somebody/else"],
        "the address of a real server": ["https:" + "//comms.somewhere.test/mcp"],
        "an address other than loopback": ["10.0" + ".0.7"],
    }.items():
        for example in examples:
            lines = findings("a.md", f"fine\n\n{example}\n").get(what)
            assert lines == [3], (what, examples.index(example))
    assert findings("a.md", "Comms Bot, comms-plugin, plugin_comms, mcp__comms__reply, v0.2.1, UTF-8") == {}
    monkeypatch.setattr(sys.modules[__name__], "PRIVATE_NAMES", {digest("replyqueue")})
    monkeypatch.setattr(sys.modules[__name__], "PRIVATE_PREFIXES", {digest("queue_")})
    holds_a_private_name.cache_clear()
    try:
        for wrong in ("reply-queue", "reply_queue", "REPLY_QUEUE_DIR", "Reply-Queue", "my-reply_queue-v2",
                      "reply__queue", "ApexAiOfficial/reply-queue.git", "lib/reply_queue/main.py", "reply-queues",
                      "autoreply-queue", "ReplyQueue", "myreplyqueues2", "queue_reads", "from queue_reads import x"):
            assert findings("a.md", f"fine\n{wrong}\n") == {"a private name": [2]}, wrong
            assert findings(wrong, "fine") == {"a private name": [0]}, wrong
        for fine in ("Reply queue", "reply-the-queue", "queue", "a_queue"):
            assert findings("a.md", fine) == {}, fine
    finally:
        holds_a_private_name.cache_clear()


def test_a_link_to_nowhere_is_read_too(tmp_path) -> None:
    """Git publishes where a symbolic link leads, also when nothing is there."""
    (tmp_path / "link").symlink_to("../to/" + "nowhere")
    assert text_of(tmp_path / "link") == "../to/nowhere"


@pytest.mark.parametrize("number", [n for n in OURS if FILES[n - 1].suffix == ".md"])
def test_lines_keep_to_120_columns(number: int) -> None:
    """Tables, links that fill a line and a skill's front matter aside."""
    text = re.sub(r"\A---\n.*?\n---\n", lambda front: "\n" * front.group(0).count("\n"), text_of(FILES[number - 1]),
                  flags=re.S)
    long = numbered(text, lambda line: len(line) > 120 and not line.startswith(("|", "[![")))
    assert long == [], f"file {number} of git ls-files"


@pytest.mark.parametrize("number", OURS)
def test_plain_punctuation(number: int) -> None:
    dashes = numbered(text_of(FILES[number - 1]), re.compile("[\u2013\u2014]").search)
    assert dashes == [], f"file {number} of git ls-files"


def test_the_basics_are_there() -> None:
    tracked = {str(path.relative_to(ROOT)) for path in FILES}
    assert [wanted for wanted in REQUIRED if wanted not in tracked] == []
    for shared in ("LICENSE", "NOTICE"):
        same = (ROOT / shared).read_bytes() == (PLUGIN / shared).read_bytes()
        assert same, shared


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
