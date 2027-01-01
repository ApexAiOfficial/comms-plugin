---
name: shift
description: Use when the user wants the agent to look after the Comms Bot reply queue for a while, not just once - "take the support shift", "work the Comms queue for the next hour", "answer customers until the queue is empty", "cover support this afternoon". Plans the shift with the user, works round after round, hands over to people and ends with a handover report. Not for going through the queue once.
argument-hint: "[how long, or how many customers]"
---

# Work a shift in the reply queue

Load the **comms**, **reply** and **reply-queue** skills first: their rules hold here.

| Needs | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| What this key may do today | `whoami`, `list_pending_approvals` | any agent key | at once |
| The queue and the chats | `support_overview`, `list_reply_queue`, `get_reply_context`, `get_conversation` | `conversations:read` | at once |
| Answer | `reply` | `conversations:reply` and `conversations:read` | at once inside a reply grant; otherwise waits for approval |
| Call a person | `escalate` | `conversations:manage` | at once, within a daily allowance; past it, waits for approval |

## Before the first reply

1. Call `whoami`. Name a missing scope. Look for a grant with `action_class` `reply`: its `channels`, its
   `hours`, and how much of its daily limit is left. If `brake` is set, or there is no such grant, say that every
   reply will wait for a person.
2. Read the queue and count: how many customers wait, and how many of them may get a reply now.
3. Tell the user the plan in a few lines: how many, how replies go out, and where you will stop. Without a
   length from the user, that is one round through the queue. Ask in one go for facts you will need and the
   chats do not hold, such as prices, opening dates or the rule for returns.
4. Start when the user agrees.

## The shift

1. Work a round as the **reply-queue** skill says. Before every `reply`, make its two checks with `get_conversation`:
   for an earlier reply whose delivery is `unknown` or `sending`, and for a `version` that changed since you read the
   context. A chat that somebody answered meanwhile is done: count it, and do not answer it too.
2. After each round, read the conversations you answered again and note the state of each reply.
3. Read the queue again. Answer a customer a second time only when they wrote something new and your first
   answer was `sent`.
4. Report in one line between rounds, for example "Round 2: 6 accepted, 1 waits for approval, 2 for people".

## Stop for a person

- **This customer:** `escalate` when they ask for a person, complain, want money back, mention a lawyer, an
  accident or their health, or when your second answer did not help. The same goes when you lack a fact.
- **The whole shift:** stop and tell the user when the brake comes on, when the grant is used up (replies start to
  come back with an `approval`), when two replies in a row fail, or when the agreed end is reached.
- **An unknown delivery:** do not answer, even when the customer writes again. `escalate` it or leave it, and name
  it in the report.

## Report

One table with a line for each customer: the conversation, what they wanted, what you did, and the state
(accepted, delivered as far as the tools say, waits for approval, answered by somebody else, left to a person). Under
it: what waits for approval and where, what is left in the queue, and the questions you could not answer, so that the
team can add them to the articles on the console's **Knowledge** page or to the saved replies.
