"""The manifests of both hosts agree, and the key reaches a host only as its own setting."""

from __future__ import annotations

import re

import pytest
from conftest import PLUGIN, ROOT, VERSION, load_json

CLAUDE = load_json(PLUGIN / ".claude-plugin" / "plugin.json")
CODEX = load_json(PLUGIN / ".codex-plugin" / "plugin.json")
MARKET = load_json(ROOT / ".claude-plugin" / "marketplace.json")
CODEX_MARKET = load_json(ROOT / ".agents" / "plugins" / "marketplace.json")
HOME = "https://github.com/ApexAiOfficial/comms-plugin"


def test_both_hosts_get_the_same_plugin() -> None:
    for field in ("name", "version", "description", "author", "homepage", "repository", "license", "keywords"):
        assert CLAUDE[field] == CODEX[field], field
    assert (CLAUDE["name"], CLAUDE["license"], CLAUDE["homepage"]) == ("comms", "Apache-2.0", HOME)
    assert CLAUDE["author"] == {"name": "ApexAiOfficial", "email": "support@apexaiofficial.com",
                                "url": "https://github.com/ApexAiOfficial"}


def test_the_marketplaces_offer_it_under_the_same_names() -> None:
    assert MARKET["name"] == CODEX_MARKET["name"] == "comms-plugin"
    [entry], [codex] = MARKET["plugins"], CODEX_MARKET["plugins"]
    assert entry["name"] == codex["name"] == "comms"
    assert entry["source"] == codex["source"]["path"] == "./plugins/comms" and (ROOT / entry["source"]).is_dir()
    assert entry["description"] == CLAUDE["description"]


def test_the_changelog_starts_with_this_version_and_its_date() -> None:
    """Both hosts keep a plugin by its version: changed content never ships under an old one."""
    newest = re.search(r"^## (.+)$", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert re.fullmatch(re.escape(VERSION) + r" \(\d{4}-\d{2}-\d{2}\)", newest.group(1))


def test_the_description_promises_only_what_the_beta_has() -> None:
    for text in (CLAUDE["description"], str(CODEX["interface"])):
        assert not re.search(r"SMS|WhatsApp|email|voice", text)
    assert "invitation-only beta on Telegram Business" in CLAUDE["description"]


def test_the_key_is_a_required_secret_and_the_address_has_no_default() -> None:
    config = CLAUDE["userConfig"]
    assert config.keys() == {"mcp_url", "agent_key"}
    assert config["agent_key"]["sensitive"] is True
    for option in config.values():
        assert option["type"] == "string" and option["required"] is True and "default" not in option


def test_claude_code_fills_the_connection_from_those_settings_only() -> None:
    assert load_json(PLUGIN / ".mcp.json") == {"mcpServers": {"comms": {
        "type": "http", "url": "${user_config.mcp_url}",
        "headers": {"Authorization": "Bearer ${user_config.agent_key}"}}}}


def test_codex_gets_no_connection_it_cannot_fill() -> None:
    """Without its own file Codex would read Claude Code's and try the unfilled address."""
    assert CODEX["mcpServers"] == "./.codex-mcp.json"
    assert load_json(PLUGIN / ".codex-mcp.json") == {"mcpServers": {}}


def test_every_file_a_manifest_names_is_there() -> None:
    face = CODEX["interface"]
    for path in (CODEX["skills"], CODEX["mcpServers"], face["composerIcon"], face["logo"]):
        assert (PLUGIN / path).exists(), path


@pytest.mark.parametrize("path", sorted(p for p in PLUGIN.rglob("*") if p.is_file()),
                         ids=lambda path: str(path.relative_to(PLUGIN)))
def test_the_plugin_holds_nothing_that_runs(path) -> None:
    """Texts, settings and an icon. Nothing approves a tool in advance or reaches Comms another way."""
    assert path.suffix in {".md", ".json", ".svg"} or path.name in {"LICENSE", "NOTICE"}
    assert not path.stat().st_mode & 0o111 and path.stat().st_size < 64 * 1024
    text = path.read_text(encoding="utf-8")
    for word in ("allowed-tools", "/api/v1", "<script", "\nhooks:", '"hooks"', "permissionMode"):
        assert word not in text, word
