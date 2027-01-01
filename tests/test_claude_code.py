"""The README's steps for Claude Code, run with the real program against the stand-in server."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator

import pytest
from conftest import AGENTS, SKILLS, VERSION, commands
from hosts import KEY, Host
from mcp_probe import Standin


def configures(claude: Host) -> bool:
    """Whether this version has ``claude plugin configure``, besides the command in a session."""
    return bool(re.search(r"^  configure\b", claude("plugin", "--help"), re.M))


@pytest.fixture(scope="module")
def connected(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[Host, Standin, str]]:
    """Installed from this checkout, configured and connected once."""
    home = tmp_path_factory.mktemp("claude")
    with Standin(KEY) as server:
        claude = Host("claude", home, CLAUDE_CONFIG_DIR=str(home / "config"))
        settings = {"mcp_url": server.url, "agent_key": KEY}
        # Older versions ask for the settings only in a session. There the test gives them with the installation.
        given = [] if configures(claude) else [
            word for name, value in settings.items() for word in ("--config", f"{name}={value}")]
        for command in commands("Install in Claude Code"):
            claude(*command, *(given if "install" in command else []))
        if not given:
            claude("plugin", "configure", "comms@comms-plugin", "--values-stdin", stdin=json.dumps(settings))
        yield claude, server, claude("mcp", "get", "plugin:comms:comms")


def test_it_installs_every_skill_and_the_agent(connected) -> None:
    details = connected[0]("plugin", "details", "comms@comms-plugin")
    assert f"Comms (comms) {VERSION}" in details
    assert re.search(r"Skills \((\d+)\)\s+(.+)", details).groups() == (str(len(SKILLS)), ", ".join(SKILLS))
    assert re.search(r"Agents \(\d+\)\s+(.+)", details).group(1) == ", ".join(path.stem for path in AGENTS)
    assert "Hooks (0)" in details


def test_it_connects_with_the_key_on_every_request(connected) -> None:
    _, server, answer = connected
    assert "Connected" in answer
    assert {"initialize", "tools/list"} <= {entry["rpc"] for entry in server.entries}
    assert {entry["auth"] for entry in server.entries} == {"expected"}


def test_the_key_stands_only_in_the_credentials_file(connected) -> None:
    claude, server, _ = connected
    assert claude.files_with(KEY) == ["config/.credentials.json"]
    assert (claude.home / "config" / ".credentials.json").stat().st_mode & 0o077 == 0
    assert claude.files_with(server.url)                       # the address is an ordinary setting
    if configures(claude):
        assert "sensitive, set" in claude("plugin", "configure", "comms@comms-plugin")
    assert KEY not in claude.said


def test_the_update_steps_run(connected) -> None:
    for command in commands("Update"):
        connected[0](*command)


def test_removing_the_plugin_removes_the_key(connected) -> None:
    """Last in this file: it ends the installation the others use."""
    claude, _, _ = connected
    for command in commands("Remove"):
        claude(*command)
    assert claude.files_with(KEY) == []
