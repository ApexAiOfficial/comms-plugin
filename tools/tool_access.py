"""Who may call each MCP tool, and whether it runs at once or waits for a person: one table.

The tests hold the skills and the README to it, and the stand-in server (``mcp_probe.py``) enforces
it. The server lists a tool only to a key that holds its scopes; ``None`` is any agent key. One tool
needs a second scope when no grant covers it (``WITHOUT_A_GRANT``). How a tool runs is what its
description in ``contracts/mcp-tools.json`` says.

When the contract changes, change this table with it: ``tests/test_access.py`` fails until every
tool is here, its grant agrees with its description, and a skill teaches it.
"""

from __future__ import annotations

from typing import Final

#: The scopes each tool needs.
SCOPES: Final[dict[str, frozenset[str] | None]] = {
    "whoami": None,
    "approval_status": None,
    "list_pending_approvals": None,
    "complete": None,
    "list_conversations": frozenset({"conversations:read"}),
    "get_conversation": frozenset({"conversations:read"}),
    "get_media": frozenset({"conversations:read"}),
    "list_reply_queue": frozenset({"conversations:read"}),
    "get_reply_context": frozenset({"conversations:read"}),
    "search_conversations": frozenset({"conversations:read"}),
    "support_overview": frozenset({"conversations:read"}),
    "list_tags": frozenset({"conversations:read"}),
    "list_macros": frozenset({"conversations:read"}),
    "draft_reply": frozenset({"conversations:reply", "conversations:read"}),
    "reply": frozenset({"conversations:reply"}),
    "prepare_reply": frozenset({"conversations:reply"}),
    "escalate": frozenset({"conversations:manage"}),
    "handoff": frozenset({"conversations:manage"}),
    "resolve": frozenset({"conversations:manage"}),
    "bulk_resolve": frozenset({"conversations:manage"}),
    "assign": frozenset({"conversations:manage"}),
    "unassign": frozenset({"conversations:manage"}),
    "reopen": frozenset({"conversations:manage"}),
    "add_note": frozenset({"conversations:manage"}),
    "edit_note": frozenset({"conversations:manage"}),
    "delete_note": frozenset({"conversations:manage"}),
    "tag_conversation": frozenset({"conversations:manage"}),
    "untag_conversation": frozenset({"conversations:manage"}),
    "dismiss_stuck_reply": frozenset({"conversations:manage"}),
    "list_communications": frozenset({"communications:read"}),
    "get_communication": frozenset({"communications:read"}),
    "list_templates": frozenset({"communications:read"}),
    "prepare_message": frozenset({"communications:send"}),
    "list_members": frozenset({"workspace:read"}),
    "business_connections": frozenset({"workspace:read"}),
    "get_support_settings": frozenset({"workspace:read"}),
    "get_workspace_settings": frozenset({"workspace:read"}),
    "get_inbound_email": frozenset({"workspace:read"}),
    "get_voice_settings": frozenset({"workspace:read"}),
    "list_senders": frozenset({"workspace:read"}),
    "plan": frozenset({"workspace:read"}),
    "create_tag": frozenset({"workspace:write"}),
    "rename_tag": frozenset({"workspace:write"}),
    "archive_tag": frozenset({"workspace:write"}),
    "save_macro": frozenset({"workspace:write"}),
    "archive_macro": frozenset({"workspace:write"}),
    "update_support_settings": frozenset({"workspace:write"}),
    "update_workspace_settings": frozenset({"workspace:write"}),
    "create_template": frozenset({"workspace:write"}),
    "update_template": frozenset({"workspace:write"}),
    "submit_template": frozenset({"workspace:write"}),
    "register_sender": frozenset({"workspace:write"}),
    "register_email_sender": frozenset({"workspace:write"}),
    "set_default_sender": frozenset({"workspace:write"}),
    "revoke_sender": frozenset({"workspace:write"}),
    "configure_sender_webhook": frozenset({"workspace:write"}),
    "recheck_provider": frozenset({"workspace:write"}),
    "recheck_email_provider": frozenset({"workspace:write"}),
    "list_contacts": frozenset({"contacts:read"}),
    "get_contact": frozenset({"contacts:read"}),
    "update_contact": frozenset({"contacts:write"}),
    "create_contact": frozenset({"contacts:write"}),
    "add_suppression": frozenset({"contacts:write"}),
    "set_contact_controls": frozenset({"contacts:write"}),
    "list_audit_events": frozenset({"audit:read"}),
    "pause_autonomy": frozenset({"autonomy:pause"}),
    "list_webhook_endpoints": frozenset({"webhooks:read"}),
    "read_webhook_deliveries": frozenset({"webhooks:read"}),
    "create_webhook_endpoint": frozenset({"webhooks:write"}),
    "rotate_webhook_secret": frozenset({"webhooks:write"}),
    "remove_webhook_endpoint": frozenset({"webhooks:write"}),
    "send_test_webhook": frozenset({"webhooks:write"}),
}

#: What a tool needs besides ``SCOPES`` when no grant covers the call. The server lists ``reply`` to a key
#: that holds ``conversations:reply`` alone, and a reply grant needs no more. Without one it reads the
#: conversation before it asks for the approval, and a key that may not read is refused (``insufficient_scope``).
WITHOUT_A_GRANT: Final[dict[str, frozenset[str]]] = {"reply": frozenset({"conversations:read"})}


def scopes_to_name(tool: str) -> frozenset[str]:
    """Every scope a text must name for a tool, so that a key made from it can do all the tool does."""

    return (SCOPES[tool] or frozenset()) | WITHOUT_A_GRANT.get(tool, frozenset())


#: How each tool runs, by kind.
#:
#: - ``read``: at once; it changes nothing.
#: - ``draft``: at once; it sends nothing (``draft_reply`` spends the workspace's AI, so it is not
#:   read-only).
#: - ``complete``: runs an action a person approved, once; ``pending`` while it still waits.
#: - ``allowance``: at once within the key's daily allowance; past it, waits for a person.
#: - ``brake``: at once within the daily allowance; past it, a person pulls the brake.
#: - ``handoff``: to a person as ``allowance``; to automation, waits for a person.
#: - ``approval``: always waits for a person (no grant runs it).
#: - ``grant:<class>``: at once inside a grant of that class; otherwise waits for a person.
#: - ``grant-only:<class>``: only inside a grant of that class; without one it is refused, and there
#:   is no approval to wait for.
RUNS: Final[dict[str, str]] = {
    **{tool: "read" for tool in (
        "whoami", "approval_status", "list_pending_approvals", "list_conversations",
        "get_conversation", "get_media", "list_reply_queue", "get_reply_context",
        "search_conversations", "support_overview", "list_tags", "list_macros",
        "list_communications", "get_communication", "list_templates", "list_members",
        "business_connections", "get_support_settings", "get_workspace_settings",
        "get_inbound_email", "get_voice_settings", "list_senders", "plan", "list_contacts",
        "get_contact", "list_audit_events", "list_webhook_endpoints", "read_webhook_deliveries",
    )},
    "draft_reply": "draft",
    "complete": "complete",
    "escalate": "allowance",
    "pause_autonomy": "brake",
    "handoff": "handoff",
    "resolve": "grant:resolve",
    "prepare_reply": "approval",
    "prepare_message": "approval",
    "reply": "grant:reply",
    "bulk_resolve": "grant:resolve",
    **{tool: "grant:organize" for tool in (
        "assign", "unassign", "reopen", "add_note", "edit_note", "delete_note", "tag_conversation",
        "untag_conversation", "dismiss_stuck_reply", "update_contact", "create_contact",
        "recheck_provider", "recheck_email_provider",
    )},
    **{tool: "grant:configure" for tool in (
        "create_tag", "rename_tag", "archive_tag", "save_macro", "archive_macro",
        "update_support_settings", "update_workspace_settings", "create_template",
        "update_template", "submit_template", "register_sender", "register_email_sender",
        "set_default_sender", "revoke_sender", "configure_sender_webhook",
    )},
    "add_suppression": "grant:restrict",
    "set_contact_controls": "grant:restrict",
    **{tool: "grant-only:configure" for tool in (
        "create_webhook_endpoint", "rotate_webhook_secret", "remove_webhook_endpoint",
        "send_test_webhook",
    )},
}

#: What a skill's Runs cell must say for each kind (lower case), and what it must not.
_WAITS = "waits for approval"
PHRASES: Final[dict[str, tuple[tuple[str, ...], tuple[str, ...]]]] = {
    "read": (("at once",), ("waits", "grant")),
    "draft": (("at once", "sends nothing"), ("waits",)),
    "complete": (("once", "`pending`"), ()),
    "allowance": (("at once", "daily allowance", _WAITS), ("grant",)),
    "brake": (("at once", "daily allowance", "ask a person"), ("grant",)),
    "handoff": (("`owner: human`", "daily allowance", "`owner: automation`", _WAITS), ("grant",)),
    "approval": ((_WAITS,), ("grant", "at once")),
    "grant-only:configure": (("only", "configure grant", "no approval"), ("waits",)),
}


def phrases(kind: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(the phrases a Runs cell must hold for this kind, the phrases it must not)."""

    if kind in PHRASES:
        return PHRASES[kind]
    grant = kind.removeprefix("grant:")
    article = "an" if grant[0] in "aeiou" else "a"
    if grant == "reply":
        return (("at once", "reply grant", _WAITS), ())
    return (("waits", f"unless {article} {grant} grant"), ())


#: The words of the README's tool reference for each kind. A test holds every row to them.
def in_words(kind: str) -> str:
    """How a tool runs, in the README's words."""

    fixed = {
        "read": "At once",
        "draft": "At once; sends nothing",
        "complete": "Once, after a person approved the action",
        "allowance": "At once, within a daily allowance; past it, waits for approval",
        "brake": "At once, within a daily allowance; past it, a person pulls it",
        "handoff": "To a person: at once, within a daily allowance; past it, waits for approval. "
                   "To automation: waits for approval",
        "approval": "Waits for approval",
        "grant-only:configure": "Only inside a `configure` grant; no approval to ask for",
    }
    if kind in fixed:
        return fixed[kind]
    grant = kind.removeprefix("grant:")
    return f"Waits for approval, or at once inside {'an' if grant[0] in 'aeiou' else 'a'} `{grant}` grant"


def grant_of(kind: str) -> str | None:
    """The grant class a kind of run names, if any."""

    for prefix in ("grant:", "grant-only:"):
        if kind.startswith(prefix):
            return kind.removeprefix(prefix)
    return None


#: Changes that only an administrator may approve. Operators approve every other one.
ADMINISTRATOR_DECIDES: Final = frozenset({
    "create_tag", "rename_tag", "archive_tag", "save_macro", "archive_macro", "update_support_settings",
    "update_workspace_settings", "register_sender", "register_email_sender", "set_default_sender", "revoke_sender",
    "configure_sender_webhook", "recheck_provider", "recheck_email_provider",
})

#: The codes the service's public API answers, and the two that only its MCP server gives.
ERROR_CODES: Final = frozenset({
    "account_restricted", "action_requires_person", "agent_provenance_must_be_ai", "approval_declined",
    "approval_pending", "approval_queue_full", "approval_stale", "authentication_failed", "confirmation_invalid",
    "confirmation_required", "conversation_owned_by_human", "conversation_version_conflict",
    "conversation_window_closed", "idempotency_conflict", "idempotency_in_progress", "insufficient_credits",
    "insufficient_scope", "internal_error", "machine_writes_paused", "note_version_conflict", "plan_limit_reached",
    "provider_credentials_invalid", "provider_failure", "rate_limited", "resource_not_found", "sender_not_registered",
    "temporarily_unavailable", "trust_safety_denied", "validation_error",
    "agent_credential_required", "outcome_unknown",
})
