---
name: unstick
description: Use when the user wants to find and clear what is stuck or forgotten in Comms Bot - "which chats are stuck", "who has waited too long", "clear the replies that failed", "did we forget anybody in Comms". Goes through stuck replies, escalated chats nobody took and long waits, and proposes one step for each. Not for dismissing one reply the user already named.
argument-hint: "[stuck replies, escalated or waiting]"
---

# Find and clear what is stuck

Load the **comms**, **reply** and **conversations** skills first: their rules hold here.

| Needs | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| Find them | `support_overview`, `list_conversations`, `get_conversation` | `conversations:read` | at once |
| The limit for a wait, the team and the Telegram connection | `get_support_settings`, `list_members`, `business_connections` | `workspace:read` | at once |
| Call a person | `escalate` | `conversations:manage` | at once, within a daily allowance; past it, waits for approval |
| Give it to somebody, or dismiss a stuck reply | `assign`, `dismiss_stuck_reply` | `conversations:manage` | waits, unless an organize grant covers it |
| Answer | `reply` | `conversations:reply` and `conversations:read` | at once inside a reply grant; otherwise waits for approval |

## Find them

1. `support_overview` says how many replies are stuck. If `business_connections` shows that Telegram is not in
   effect or may not reply, say that first: it explains most of them, and only a person can repair it.
2. List the `open` and the `escalated` conversations. Escalated ones without an `assigned_user_id` have no owner.
   For the rest, sort by `last_inbound_at` and compare with `stale_threshold_minutes` in open hours.
3. Read each candidate and look at the newest `reply` in its `events`.

## One step for each

| What you find | Propose |
| --- | --- |
| `reply_outcome` `failed` or `refused` | Say why. Repair the cause, then write a new `reply` if the customer still needs one; otherwise `dismiss_stuck_reply` |
| Delivery `unknown` or `sending`, also when the customer wrote again | A person looks in Telegram and marks it in the console. Write nothing and leave it as it is |
| Escalated, nobody has it | `assign` it to the member the user names |
| Waits too long, and you know the answer | `reply` |
| Waits too long, and you do not know | `escalate` |
| Telegram's 24 hours are over | No reply can go out from Comms. Tell the user; the customer has to write again |

## Stop for a person

Show the whole list with one proposed step for each before you change anything. Do only what the user agrees to.
Never dismiss a reply to make the number smaller: dismissing tells nobody and sends nothing.

## Report

How many you found of each kind, what was done, what waits for approval and where, and what is left with whose
name on it. End with the oldest wait that is still open.
