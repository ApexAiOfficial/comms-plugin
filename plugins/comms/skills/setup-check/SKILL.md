---
name: setup-check
description: Use when the user wants to know whether their whole Comms Bot workspace is set up well - "check our Comms setup", "what is missing before we go live with Comms", "audit our support settings". Reads everything, changes nothing, and lists what to improve. Not for repairing the plugin's own connection to Comms.
---

# Check how the workspace is set up

Load the **comms** skill first: its rules hold here. This job changes nothing.

| Needs | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| The key, its grants and the brake | `whoami`, `list_pending_approvals` | any agent key | at once |
| The workspace | `business_connections`, `get_support_settings`, `get_workspace_settings`, `list_members`, `plan` | `workspace:read` | at once |
| The tools of the team, and the state of the inbox | `list_tags`, `list_macros`, `support_overview` | `conversations:read` | at once |
| The webhooks | `list_webhook_endpoints`, `read_webhook_deliveries` | `webhooks:read` | at once |

Check what the scopes allow, and list the rest as "not checked".

| Look at | Good | If not |
| --- | --- | --- |
| Telegram | A connection with `in_effect` and `can_reply` true | Customers get no answer. An administrator repairs it in Telegram and the console. Say this first |
| The AI brake | `brake` is absent | Grants do nothing. An administrator releases it on the **Autonomy** page |
| The team | At least two members who can answer (`operator` or `workspace_admin`) | When one person is away, nobody answers or approves |
| Hours | `configured`, with hours that fit, in the right `timezone` | Without hours, support counts as always open |
| After hours | A reply that says when somebody answers | Customers hear nothing at night |
| Notices | All four `notify_` switches on, or off on purpose | A customer can wait and nobody hears of it |
| The wait limit | `stale_threshold_minutes` that the team can keep | The alert comes too late, or all the time |
| Tags and saved replies | A short set that is used | See the **saved-replies** skill |
| The key | Only the scopes its work needs, and grants with a limit that fits | A smaller key does less harm |
| The plan | Usage well under the limits | Name the line that is nearly full |
| Webhooks | Every endpoint `active`, no run of failures | Name the endpoint and the error code of its last delivery |

## Stop for a person

Everything here is a proposal. To change a setting, go on with the **workspace** skill once the user has chosen.
Connecting Telegram, roles, keys, grants, the brake and the plan are a person's, in the console.

## Report

Start with one line: ready, or what blocks it. Then three short lists: **must be repaired**, **worth improving** (at
most five, the most useful first) and **fine**. Name for each point what you read, and whether a person does it in
the console or you can prepare it.
