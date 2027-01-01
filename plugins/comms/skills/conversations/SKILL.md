---
name: conversations
description: Use when the user wants to change the state of Comms Bot conversations rather than answer them - "escalate this chat", "hand it to a person", "give it back to automation", "resolve these conversations", "assign it to Sam", "reopen it", "add an internal note", "tag this conversation as billing", "dismiss the stuck reply". Not for tagging contacts, and not for creating the tags themselves.
---

# Move, close and organize conversations

Load the **comms** skill first: its rules hold here. If no comms tool is listed, load **setup**.

Read the conversation first with `get_conversation`, and pass its `version` as `expected_version`. A new note and
a tag take no version; a change to a note takes the note's own.

| The user wants to | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| Get a person to look | `escalate` | `conversations:manage` | at once, within a daily allowance; past it, waits for approval |
| Give it to a person, or back to automation | `handoff` (`owner`: `human` or `automation`) | `conversations:manage` | `owner: human`: at once, within a daily allowance; past it, waits for approval. `owner: automation`: waits for approval |
| Close it | `resolve` | `conversations:manage` | waits, unless a resolve grant covers it |
| Close up to 50 | `bulk_resolve` (`items`, each a `conversation_id` with its `expected_version`) | `conversations:manage` | waits, unless a resolve grant has enough left today for all of them |
| Say who works on it, or reopen it | `assign` (`user_id`), `unassign`, `reopen` | `conversations:manage` | waits, unless an organize grant covers it |
| Write an internal note | `add_note` (`body`) | `conversations:manage` | waits, unless an organize grant covers it |
| Change or delete a note this key wrote | `edit_note`, `delete_note` (`note_id`, and the note's own version as `expected_version`) | `conversations:manage` | waits, unless an organize grant covers it |
| Put a tag on, or take it off | `tag_conversation`, `untag_conversation` (`tag_id`) | `conversations:manage` | waits, unless an organize grant covers it |
| Clear a reply that is stuck | `dismiss_stuck_reply` (`communication_id`): records it as dismissed and never sends it again | `conversations:manage` | waits, unless an organize grant covers it |

- A stuck reply's `communication_id` stands with its message in `get_conversation`.
- Resolve a conversation or hand it back to automation only when the user asks. When a customer needs a person
  and you are not sure, `escalate`: it is the safe choice.
- `list_members` has the ids and roles for `assign`, which takes an operator or an administrator, and
  `list_tags` has the ids of the tags (the **workspace** skill).
- The customer never sees a note. `@` and a member's id in the note's `body` tells that member.
- `bulk_resolve` reports each conversation: `resolved`, `unchanged`, `conflict` (it changed since you read it)
  or `not_found`. Report the numbers, and name the ones that stayed open.
