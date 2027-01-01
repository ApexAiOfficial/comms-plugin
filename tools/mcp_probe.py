"""A strict stand-in for the Comms MCP server, on loopback, with an invented workspace.

    python tools/mcp_probe.py --port 18766 --key "$PROBE_KEY" --log probe.jsonl &
    ... point Claude Code or Codex at http://127.0.0.1:18766/mcp and work with it ...
    python tools/mcp_probe.py --check probe.jsonl          # exit 1 unless every request carried the key

It answers Streamable HTTP as the real server does (POST only, stateless, JSON). Without the
expected key it offers only ``whoami``, which fails. With the key it lists the tools of
``contracts/mcp-tools.json`` that the key's scopes allow, checks every call's arguments against the
tool's schema, and answers from ``probe_workspace.py``. ``--scopes`` and ``--grants`` make a
narrower key or one with grants.

The log has one line per request: the method, whether the key matched (never the header itself), and
for a tool call its name, its arguments and how it ended. Nothing leaves this machine.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import threading
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from probe_workspace import Refusal, Workspace  # noqa: E402

CONTRACT = json.loads((Path(__file__).resolve().parents[1] / "contracts" / "mcp-tools.json").read_text("utf-8"))
TOOLS = {tool["name"]: tool for tool in CONTRACT["tools"]}
#: One transparent pixel: the picture ``get_media`` answers.
PIXEL = ("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5Erk"
         "Jggg==")
TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list,
         "object": dict, "null": type(None)}
#: Words of a schema that describe and never constrain.
SILENT = {"title", "description", "default", "$defs"}


def problems(value: Any, schema: dict, root: dict | None = None, at: str = "arguments") -> list[str]:
    """What keeps ``value`` from fitting ``schema``: every JSON Schema word the contract uses, and an
    error for one it does not use yet, so that a new rule is never silently skipped."""
    root = root or schema
    found: list[str] = []
    for word, rule in schema.items():
        if word in SILENT:
            continue
        if word == "$ref":
            found += problems(value, root["$defs"][rule.rsplit("/", 1)[-1]], root, at)
        elif word == "anyOf":
            tried = [problems(value, option, root, at) for option in rule]
            found += [] if [] in tried else min(tried, key=len)
        elif word == "type":
            if not isinstance(value, TYPES[rule]) or (isinstance(value, bool) and rule in {"integer", "number"}):
                found.append(f"{at} is not {rule}")
        elif word == "enum":
            found += [] if value in rule else [f"{at} is none of {rule}"]
        elif word == "format":
            found += _format(value, rule, at)
        elif word == "required" and isinstance(value, dict):
            found += [f"{at}.{name} is missing" for name in rule if name not in value]
        elif word == "properties" and isinstance(value, dict):
            for name in value.keys() & rule.keys():
                found += problems(value[name], rule[name], root, f"{at}.{name}")
        elif word == "additionalProperties" and isinstance(value, dict):
            for name in sorted(value.keys() - schema.get("properties", {}).keys()):
                if rule is False:
                    found.append(f"{at}.{name} is unknown")
                elif isinstance(rule, dict):
                    found += problems(value[name], rule, root, f"{at}.{name}")
        elif word == "items" and isinstance(value, list):
            for number, item in enumerate(value):
                found += problems(item, rule, root, f"{at}[{number}]")
        elif word not in {"required", "properties", "additionalProperties", "items"}:
            raise NotImplementedError(f"the contract uses a schema word this check does not know: {word}")
    return found


def _format(value: Any, rule: str, at: str) -> list[str]:
    readers = {"uuid": uuid.UUID, "date-time": lambda text: datetime.fromisoformat(text.replace("Z", "+00:00"))}
    if not isinstance(value, str):
        return []
    try:
        readers[rule](value)
    except ValueError:
        return [f"{at} is no {rule}"]
    return []


class Standin:
    """The server: one workspace, one key, one log."""

    def __init__(self, key: str, *, port: int = 0, log: Path | None = None, workspace: Workspace | None = None) -> None:
        self.key, self.log, self.workspace = key, log, workspace or Workspace()
        self.entries: list[dict] = []
        self._lock = threading.Lock()
        self.http = ThreadingHTTPServer(("127.0.0.1", port), self._handler())
        self.url = f"http://127.0.0.1:{self.http.server_port}/mcp"

    def __enter__(self) -> Standin:
        threading.Thread(target=self.http.serve_forever, args=(0.01,), daemon=True).start()
        return self

    def __exit__(self, *_: object) -> None:
        self.http.shutdown()
        self.http.server_close()

    def calls(self) -> list[tuple[str, str]]:
        """Each tool call so far: its name and how it ended."""
        return [(entry["tool"], entry["ended"]) for entry in self.entries if "tool" in entry]

    def record(self, entry: dict) -> None:
        with self._lock:
            self.entries.append(entry)
            if self.log:
                with self.log.open("a", encoding="utf-8") as out:
                    out.write(json.dumps(entry) + "\n")

    def answer(self, method: str, params: dict, entry: dict) -> dict | None:
        """The result of one JSON-RPC request, or None for a method the server does not have."""
        if method == "initialize":
            return {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "comms-stand-in", "version": CONTRACT["version"]}}
        if method == "ping":
            return {}
        if method == "tools/list":
            offered = self.workspace.offered() if entry["auth"] == "expected" else {"whoami"}
            return {"tools": [{field: value for field, value in tool.items() if field != "untrustedText"}
                              for name, tool in TOOLS.items() if name in offered]}
        if method == "tools/call":
            name, arguments = params.get("name", ""), params.get("arguments") or {}
            entry |= {"tool": name, "arguments": arguments}
            return self._call(name, arguments, entry)
        return None

    def _call(self, name: str, arguments: dict, entry: dict) -> dict:
        try:
            if entry["auth"] != "expected":
                raise Refusal("authentication_failed", "The key is not valid: unknown, revoked or expired.")
            if name not in TOOLS:
                raise Refusal("unknown_tool", f"There is no tool named {name}.")
            schema = {"additionalProperties": False, **TOOLS[name]["inputSchema"]}   # an argument nobody knows
            wrong = problems(arguments, schema)
            if wrong:
                raise Refusal("validation_error", "; ".join(wrong) + ".")
            with self._lock:
                answer = self.workspace.call(name, arguments)
        except Refusal as refusal:
            entry["ended"] = refusal.code
            return {"isError": True, "content": [{"type": "text", "text": str(refusal)}]}
        entry["ended"] = "ok"
        content = [{"type": "text", "text": json.dumps(answer, ensure_ascii=False)}]
        if name == "get_media":
            content.append({"type": "image", "data": PIXEL, "mimeType": "image/png"})
        return {"isError": False, "content": content, "structuredContent": answer}

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        standin = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args: object) -> None:      # keep stderr quiet
                return

            def _send(self, status: int, body: dict | None = None, **headers: str) -> None:
                data = b"" if body is None else json.dumps(body).encode()
                self.send_response(status)
                for name, value in headers.items():
                    self.send_header(name.replace("_", "-"), value)
                if data:
                    self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _entry(self, rpc: str | None) -> dict:
                sent = self.headers.get("Authorization")
                match = "expected" if sent == f"Bearer {standin.key}" else ("missing" if sent is None else "other")
                return {"http": self.command, "rpc": rpc, "auth": match}

            def do_GET(self) -> None:                             # noqa: N802 (http.server naming)
                standin.record(self._entry(None))
                self._send(405, Allow="POST")

            do_DELETE = do_GET

            def do_POST(self) -> None:                            # noqa: N802
                raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                try:
                    body = json.loads(raw)
                    method, params = str(body["method"]), body.get("params") or {}
                except (ValueError, KeyError, TypeError):
                    self._send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "No request"}})
                    return
                entry = self._entry(method)
                if "id" not in body:                              # a notification
                    standin.record(entry)
                    self._send(202)
                    return
                result = standin.answer(method, params, entry)
                standin.record(entry)
                answer = {"jsonrpc": "2.0", "id": body["id"]}
                self._send(200, answer | ({"result": result} if result is not None else {
                    "error": {"code": -32601, "message": "Method not found"}}))

        return Handler


def check(log: Path) -> int:
    """0 when the log shows an authenticated initialize and tools/list and no unauthenticated request."""
    entries = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    methods = {entry["rpc"] for entry in entries if entry["auth"] == "expected"}
    refused = [entry for entry in entries if entry["auth"] != "expected"]
    print(f"{len(entries)} requests; authenticated methods: {sorted(m for m in methods if m)}; refused: {len(refused)}")
    return 0 if {"initialize", "tools/list"} <= methods and not refused else 1


def main(argv: list[str] | None = None) -> int:
    """Serve the stand-in, or check a log it wrote."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=18766)
    parser.add_argument("--key", help="the bearer token the host must send; make one up")
    parser.add_argument("--log", type=Path, help="where to append one line per request")
    parser.add_argument("--scopes", help="the key's scopes, separated by commas (default: every scope)")
    parser.add_argument("--grants", default="", help="the key's grants, separated by commas (default: none)")
    parser.add_argument("--check", type=Path, metavar="LOG", help="verify a log instead of serving")
    args = parser.parse_args(argv)
    if args.check:
        return check(args.check)
    if not (args.key and args.log):
        parser.error("--key and --log are required to serve")
    scopes, grants = (None if given is None else set(re.findall(r"[a-z:]+", given))
                      for given in (args.scopes, args.grants))
    standin = Standin(args.key, port=args.port, log=args.log, workspace=Workspace(scopes=scopes, grants=grants))
    try:
        standin.http.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
