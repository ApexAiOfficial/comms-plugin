---
name: summary
description: Use when the user wants a report about support in Comms Bot over a day or longer - "how was support this week", "write the daily support summary", "monthly support numbers from Comms", "what did customers ask about most". Reads only. Not for summarizing a single conversation.
argument-hint: "[today, 7, 30 or 90 days]"
---

# A support summary

Load the **comms** skill first: its rules hold here. This job changes nothing.

| Needs | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| The numbers and the chats | `support_overview`, `list_conversations`, `get_conversation` | `conversations:read` | at once |
| The team's own limit for a wait, and the plan's usage | `get_support_settings`, `plan` | `workspace:read` | at once |
| What waits for approval | `list_pending_approvals` | any agent key | at once |
| Who changed settings (only if asked) | `list_audit_events` | `audit:read` | at once |

Leave a part out when its scope is missing, and say so in the report.

## The steps

1. **A week or longer:** `support_overview` with `period_days` 7, 30 or 90. These are the only periods it has.
   `open`, `waiting_on_customer`, `escalated` and `stuck_replies` are the numbers now, not of the period. The
   medians are in seconds; `null` means that there is nothing to measure.
2. **A day:** there is no overview of one day. Read `list_conversations`, newest activity first, until
   `last_message_at` is before the day, and count yourself. Only those with a `created_at` in the day were opened
   in it; the others were only active. Say that you counted the list, and leave the medians and the messages after
   hours out: the list does not hold them.
3. **What customers asked:** take `inbound_by_tag`, and read a sample of up to ten conversations. Say how many you
   read. If there are more to read, the **triage** agent can do it, where agents are available.
4. **Who still waits:** the `open` and `escalated` conversations with the oldest `last_inbound_at`. Compare the wait
   with `stale_threshold_minutes`, which counts open hours only.

## Report

Keep it to one page, in this order, and leave out what is empty:

1. In one sentence: how support is doing, and the one thing to look at.
2. Numbers in a table: opened, open now, needing a person, stuck replies, median first answer, median time to
   resolve, messages after hours. Say the period and that days are in UTC.
3. What customers asked about, the most frequent first, in your own words, without names or addresses.
4. What waits for somebody: the longest waits, stuck replies, approvals.
5. At most three suggestions, each with the numbers behind it.

Do not guess a reason for a number, and do not compare with an earlier period unless you read both.
