"""Connect to a Comms MCP server as the plugin does, and check what it offers.

    printf '%s' "$AGENT_KEY" | python tools/live_check.py --url https://comms.example/mcp

The agent key is read from standard input, never from an argument, and never printed. It is sent only
over https, or over http to this machine. The check sends ``initialize``, ``tools/list`` and one
``whoami`` call with the key as the bearer, exactly as Claude Code does with the plugin's settings,
and reports:

- whether the server answered and accepted the key (a refused key is offered only ``whoami``, which fails);
- the tools it offers this key against ``contracts/mcp-tools.json``. The key's scopes decide which
  tools are listed, so a missing one is no fault; a tool the contract does not know, or one whose
  arguments, description or hints differ, is drift;
- whoami's ``usable_here``.

It changes nothing in the workspace. Exit 0 when the key was accepted, whoami is among the tools, none
of them drifted and the key is usable here; 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CONTRACT = Path(__file__).resolve().parents[1] / "contracts" / "mcp-tools.json"
PROTOCOL = "2025-06-18"


def may_carry_a_key(url: str) -> bool:
    """https anywhere, or plain http to this machine only."""
    parts = urllib.parse.urlsplit(url)
    return parts.scheme == "https" or (parts.scheme == "http" and parts.hostname in {"127.0.0.1", "::1", "localhost"})


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would carry the key to another address: it is an error here."""

    def redirect_request(self, *args: object) -> None:
        return None


def drift(listed: list[dict]) -> list[str]:
    """The offered tools that are not the contract's, each with what differs."""
    contract = {tool["name"]: tool for tool in json.loads(CONTRACT.read_text(encoding="utf-8"))["tools"]}
    found = []
    for tool in listed:
        known = contract.get(tool["name"])
        if known is None:
            found.append(f"{tool['name']} (unknown)")
            continue
        differ = [field for field in ("description", "inputSchema", "annotations") if tool.get(field) != known[field]]
        if differ:
            found.append(f"{tool['name']} ({', '.join(differ)})")
    return sorted(found)


class Session:
    """One MCP conversation: the bearer on every request, and the session id the server gives."""

    def __init__(self, url: str, key: str) -> None:
        self.url, self.key, self.session = url, key, None
        self.next_id = 0

    def call(self, method: str, params: dict | None = None, *, notify: bool = False) -> dict:
        body: dict = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if not notify:
            self.next_id += 1
            body["id"] = self.next_id
        headers = {
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": PROTOCOL,
            "User-Agent": "comms-plugin-live-check",
        }
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        request = urllib.request.Request(self.url, json.dumps(body).encode(), headers, method="POST")
        with urllib.request.build_opener(_NoRedirect).open(request, timeout=30) as response:
            self.session = response.headers.get("Mcp-Session-Id") or self.session
            raw = response.read().decode("utf-8")
            kind = response.headers.get("Content-Type", "")
        if notify or not raw.strip():
            return {}
        if kind.startswith("text/event-stream"):
            data = [line[5:].strip() for line in raw.splitlines() if line.startswith("data:")]
            raw = data[-1] if data else "{}"
        answer = json.loads(raw)
        if "error" in answer:
            raise RuntimeError(f"{method}: {answer['error'].get('message', 'error')}")
        return answer.get("result", {})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", required=True, help="the MCP address, ending in /mcp")
    args = parser.parse_args(argv)
    if not may_carry_a_key(args.url):
        print("FAIL the address must be https (http only on this machine): the key was not sent")
        return 1
    key = sys.stdin.read().strip()
    if not key:
        print("FAIL no agent key on standard input")
        return 1
    session = Session(args.url, key)
    try:
        info = session.call("initialize", {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "comms-plugin-live-check", "version": "0"},
        })
        session.call("notifications/initialized", notify=True)
        listed = session.call("tools/list")
        whoami = session.call("tools/call", {"name": "whoami", "arguments": {}})
    except urllib.error.HTTPError as error:
        print(f"FAIL the server answered HTTP {error.code}" + (" (the key was refused)" if error.code == 401 else ""))
        return 1
    except (urllib.error.URLError, RuntimeError, OSError, ValueError) as error:
        print(f"FAIL {type(error).__name__}: {error}")
        return 1
    server = info.get("serverInfo", {})
    print(f"PASS initialize: {server.get('name', '?')} {server.get('version', '')}".rstrip())
    offered = listed.get("tools", [])
    total = len(json.loads(CONTRACT.read_text(encoding="utf-8"))["tools"])
    drifted = drift(offered)
    ok = any(tool["name"] == "whoami" for tool in offered) and not drifted
    print(f"{'PASS' if ok else 'FAIL'} tools/list: {len(offered)} of the contract's {total} tools offered to "
          f"this key; drift: {', '.join(drifted) or 'none'}")
    text = "".join(part.get("text", "") for part in whoami.get("content", []) if isinstance(part, dict))
    structured = whoami.get("structuredContent") or {}
    if not structured and text:
        try:
            structured = json.loads(text)
        except ValueError:
            structured = {}
    if whoami.get("isError") and "[authentication_failed]" in text:
        print("FAIL whoami: the key was refused (authentication_failed)")
        return 1
    usable = structured.get("usable_here")
    print(f"{'PASS' if usable is True else 'FAIL'} whoami: usable_here={usable!r}")
    return 0 if ok and usable is True and not whoami.get("isError") else 1


if __name__ == "__main__":
    sys.exit(main())
