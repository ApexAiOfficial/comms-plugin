---
name: setup
description: Use when the user wants to connect Claude Code or Codex to Comms Bot or repair that connection - "set up the Comms plugin", "where do I put the agent key", "which scopes does the key need", "why are there no Comms tools", "check the Comms connection" - or when a comms tool fails with authentication_failed or agent_credential_required. Not for connecting Telegram Business or other channels to a workspace.
---

# Connect to Comms

The plugin needs two settings: the workspace's **Comms MCP address**, which ends in `/mcp`, and a **Comms
agent key**. ApexAi gives each workspace both, in the Comms console. In Claude Code the user enters or changes
both with `/plugin configure comms@comms-plugin` and then restarts it.

Never ask for the key in this chat and never repeat it. If the user pastes one, tell them to revoke it on
the console's **API credentials** page and to create a new one. Do not guess the address.

In Codex there is no such dialog. The user adds the server to Codex's `config.toml` and gives the key in the
environment variable `COMMS_AGENT_KEY`, as the plugin's README shows. Never print that variable.

Do not suggest `--config` or a shell start file for the key: it would stay in the shell's history or in a file.

## Get a key

1. Comms is an invitation-only beta. Whoever has no workspace asks support@apexaiofficial.com for an
   invitation.
2. A workspace administrator opens **API credentials** in the console, chooses **An AI agent (MCP)** under
   **Who will use it**, ticks the scopes and creates the credential.
3. The next page shows the key once, and the MCP address. The **Developers** page shows the address too.

A key's scopes never change. For another scope, the administrator creates a new key and revokes the old
one. Suggest the fewest that cover the work: `conversations:read` and `conversations:reply` are enough to
answer customers.

| Scope | Lets your agent |
| --- | --- |
| `conversations:read` | List, search and read conversations and their pictures; see the counts, the reply queue, the shared tags and the saved replies |
| `conversations:reply` | Reply, or prepare a reply. To reply without a `reply` grant, or to ask the workspace's own AI for a draft (not available in the beta yet), the key also needs `conversations:read` |
| `conversations:manage` | Escalate, hand off, resolve, assign, reopen, note and tag conversations |
| `communications:read` | Read sent and received messages, their delivery and the message templates |
| `communications:send` | Prepare a new SMS, WhatsApp or email message (not available in the beta yet) |
| `contacts:read` | Look contacts up |
| `contacts:write` | Create contacts; correct their name, notes and tags; suppress an address; block a Telegram customer or keep the AI away from them |
| `workspace:read` | Read the team's ids and roles, the settings, the plan, the senders and the channel connections |
| `workspace:write` | Change tags, saved replies, settings, templates and senders |
| `audit:read` | Read the audit log |
| `autonomy:pause` | Pull the workspace's AI brake |
| `webhooks:read` | List webhook endpoints and their deliveries |
| `webhooks:write` | Create, test, re-key and remove webhook endpoints, only inside a configure grant |

## Check the connection

| The user wants to | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| Check the connection and what the key may do | `whoami` | any agent key | at once |

`whoami` shows the key's `scopes`, `usable_here`, its `grants` (what it may do without an approval, and how
much of that is used today), its daily `safeguards` allowance, and `brake` while the AI brake is on.

| What you see | Why | What the user does |
| --- | --- | --- |
| No comms tool at all | A setting is missing, the address is wrong, or the server cannot be reached | Checks both settings and restarts the agent |
| Only `whoami`, which fails with `authentication_failed` | The key is wrong, revoked or expired | Creates a new key and updates the setting |
| Only `whoami`, with `usable_here` false | `kind` is not `agent`, or `mcp_entitled` is false: the plan has no MCP access | Creates an agent key, or looks at the plan in the console |
| Some tools are missing | The key lacks their scope | Creates a key with the scope |
