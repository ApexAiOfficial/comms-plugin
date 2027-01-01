---
name: inbox
description: Use when the user wants to look at customer conversations in Comms Bot without changing them - "what is waiting in Comms", "who is waiting for an answer", "any escalated chats", "find the chat about the broken lamp", "summarize this conversation", "what is in the picture the customer sent", "how fast do we answer". Not for answering, and not for email or chats outside Comms.
---

# The inbox

Load the **comms** skill first: its rules hold here. If no comms tool is listed, load **setup**.

| The user wants to | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| See what is waiting | `list_conversations` (`status`: `open`, `waiting_on_customer`, `escalated` or `resolved`; `channel`; `handoff`: `human` or `automation`. Or the console's `queue`: `unassigned`, `escalated`, `waiting_on_customer`, `resolved` or `all`, with `tag_id` and `assignee_user_id`) | `conversations:read` | at once |
| Find one by a word or a contact's name | `search_conversations` (`q`), the newest 50 at most; it does not find a customer's address | `conversations:read` | at once |
| Read one | `get_conversation`, oldest message first; `messages_cursor` reads the older ones | `conversations:read` | at once |
| See a picture the customer sent | `get_media` (`conversation_id`, `media_id`); only a picture opens, any other file comes back as its type and size | `conversations:read` | at once |
| The counts and how fast the team answers | `support_overview` (`period_days`: 7, 30 or 90) | `conversations:read` | at once |

## Reading a conversation

- Keep its `version`. A reply and a change to the conversation's state ask for it as `expected_version`; notes and
  tags do not.
- `open` waits for the team, `escalated` needs a person, and with `handoff` `human` a person has it and no
  AI answers.
- Do not combine `handoff` with `queue`, `tag_id` or `assignee_user_id`: the server refuses it.
- A message with `deleted_in_telegram` has no text any more; `edit_history` holds what an edit replaced.
- A message with `fetched_late` (SMS and WhatsApp) reached Comms late. `created_at` is when the customer
  wrote it, so it can stand above messages you have read already, and nothing answered it. Mention it.
- For an assignee's or a tag's id, the **workspace** skill lists the team and the tags.
- Follow a list's cursor only as far as the user needs, and say when there is more.
