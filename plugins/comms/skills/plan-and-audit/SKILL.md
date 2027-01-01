---
name: plan-and-audit
description: Use when the user asks about the Comms Bot plan, its limits and usage, or about who did what in the workspace - "what Comms plan are we on", "how many messages are left this month", "who changed the business hours yesterday", "show the Comms audit log". Not for the plan or the logs of another product.
---

# The plan and the audit log

Load the **comms** skill first: its rules hold here. If no comms tool is listed, load **setup**.

| The user wants to | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| Know the plan, its limits and what is used | `plan` | `workspace:read` | at once |
| Know who did what | `list_audit_events` (`event_type`; `start` and `end` as YYYY-MM-DD; `page`), newest first | `audit:read` | at once |

- Repeat the plan's `heading`, `items` and `notice` as they are. Do not work out prices or dates from them.
- `start` and `end` are whole days in UTC. Say so when the user's day is another one.
- The log names people by id and role. A program shows as an API credential, not as a person.
- To find an `event_type`, list a short period without one and use a name that is there.
