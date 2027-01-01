"""The README's steps for Codex, run with the real program against the stand-in server.

Codex connects only when a model is asked, so a scripted answer on loopback plays the model: it asks
Codex to run one command that looks for the key in its environment, and then ends.
"""

from __future__ import annotations

import json
import re
import threading
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from conftest import ROOT, SKILLS, commands
from hosts import KEY, Host
from mcp_probe import Standin

LOOK = "echo \"key in the environment: $(env | grep -c '^COMMS_AGENT_KEY=')\""
MODEL = """model = "scripted"
model_provider = "scripted"

[model_providers.scripted]
name = "scripted"
base_url = "http://127.0.0.1:{port}/v1"
wire_api = "responses"

"""


def scripted_model(requests: list[dict], look: Callable[[], None]) -> ThreadingHTTPServer:
    """The model's part. ``look`` is called at each of its requests, so while Codex is at work."""
    class Model(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            return

        def do_GET(self) -> None:                              # noqa: N802
            self.send_error(404)

        def do_POST(self) -> None:                             # noqa: N802
            requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            look()
            item = {"type": "function_call", "id": "f", "call_id": "c", "name": "exec_command",
                    "arguments": json.dumps({"cmd": LOOK})} if len(requests) == 1 else {
                "type": "message", "id": "m", "role": "assistant",
                "content": [{"type": "output_text", "text": "Done."}]}
            usage = {"input_tokens": 1, "input_tokens_details": None, "output_tokens": 1,
                     "output_tokens_details": None, "total_tokens": 2}
            events = [{"type": "response.created", "response": {"id": "r"}},
                      {"type": "response.output_item.done", "output_index": 0, "item": item},
                      {"type": "response.completed", "response": {"id": "r", "usage": usage}}]
            data = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    return server


@pytest.fixture(scope="module")
def codex(tmp_path_factory: pytest.TempPathFactory) -> Host:
    """Codex with the plugin installed from this checkout, and nothing else. It does not have the key yet."""
    home = tmp_path_factory.mktemp("codex")
    (home / "codex").mkdir()
    host = Host("codex", home, CODEX_HOME=str(home / "codex"))
    for command in commands("Install in Codex", "codex"):
        if command:                                   # a bare ``codex`` opens a session
            host(*command)
    return host


@pytest.fixture(scope="module")
def connected(codex: Host) -> Iterator[tuple[Host, Standin, list[dict], list[str]]]:
    """One turn of Codex with the settings the README shows, the address changed to the stand-in's.

    Codex gets the key after the settings, as in the README. If it starts with the key and without them, it
    can leave a copy of its environment, the key too, in ``shell_snapshots``.
    """
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    [shown] = re.findall(r"```toml\n(.*?)```", readme, re.S)
    requests: list[dict] = []
    held: list[str] = []                              # files with the key, seen while Codex was at work
    model = scripted_model(requests, lambda: held.extend(codex.files_with(KEY)))
    with Standin(KEY) as server:
        config = codex.home / "codex" / "config.toml"
        config.write_text(MODEL.format(port=model.server_port) + config.read_text(encoding="utf-8") + "\n"
                          + shown.replace("https://comms.example/mcp", server.url), encoding="utf-8")
        codex.environment["COMMS_AGENT_KEY"] = KEY
        # No sandbox around the one scripted command: the strictest case for the key.
        codex("exec", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox", "Look.")
        yield codex, server, requests, held
    model.shutdown()
    model.server_close()


def test_it_offers_every_skill_and_no_broken_connection(codex: Host) -> None:
    offered = set(re.findall(r"comms:([a-z-]+)", codex("debug", "prompt-input", "hello")))
    assert sorted(offered) == SKILLS
    assert json.loads(codex("mcp", "list", "--json")) == []


def test_it_connects_with_the_key_on_every_request(connected) -> None:
    _, server, requests, _ = connected
    assert {"initialize", "tools/list"} <= {entry["rpc"] for entry in server.entries}
    assert {entry["auth"] for entry in server.entries} == {"expected"}
    assert any("mcp__comms" in json.dumps(tool) for tool in requests[0]["tools"])


def test_a_command_that_codex_runs_does_not_have_the_key(connected) -> None:
    codex, _, requests, held = connected
    [output] = [item["output"] for item in requests[-1]["input"] if item["type"] == "function_call_output"]
    assert "key in the environment: 0" in str(output)
    assert KEY not in json.dumps(requests) and KEY not in codex.said
    assert held == [] and codex.files_with(KEY) == []


def test_it_can_be_removed(codex: Host) -> None:
    """Last in this file: it ends the installation the others use."""
    for command in commands("Remove", "codex"):
        codex(*command)
    assert "comms:" not in codex("debug", "prompt-input", "hello")
