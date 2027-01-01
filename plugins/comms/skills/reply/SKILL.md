---
name: reply
description: Use when the user wants to answer one customer in an existing Comms Bot conversation, or asks what became of that answer - "answer this customer in Comms", "draft a reply to Anna's chat", "tell them the order shipped", "did my reply arrive". Not for answering the whole queue, and not for a new message to somebody who did not write.
---

# Answer a customer

Load the **comms** skill first: its rules hold here. If no comms tool is listed, load **setup**.

| The user wants to | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| Answer | `reply` (`conversation_id`, `expected_version`, and `body` or, on WhatsApp, a `template_id`) | `conversations:reply` and `conversations:read`; inside a reply grant, `conversations:reply` is enough | at once inside a reply grant; otherwise waits for approval |
| Have a person check the answer first, grant or not | `prepare_reply` (the same arguments) | `conversations:reply` | waits for approval |
| Start from the workspace's own AI (not available in the beta yet) | `draft_reply` (`conversation_id`) | `conversations:reply` and `conversations:read` | at once; sends nothing |

## The steps

1. Read the conversation with `get_conversation` and keep its `version`. If the newest reply in `events` is still
   `sending` or `unknown`, write no other: a person looks first.
2. Write the answer from what the user said and the conversation shows. Promise nothing that neither says.
3. If the user asked for a draft, show it and stop: `reply` may send at once. When they want it sent, call
   `reply` with that `version` as `expected_version`. Telegram takes text only, up to 4,096 characters,
   within 24 hours of the customer's last message.
4. Say whether the reply waits for approval or was accepted for delivery. Your replies are always recorded
   as written by AI.

**`draft_reply` is not available in the beta yet.** It gives no draft, and `reason` is `not_configured`. When the user
asks for a draft from the workspace's own AI, say so, and write the draft yourself from the conversation. Once a
workspace has that AI, `model_text_untrusted` holds its draft: check it and correct it. `sources` names what it was
written from, and `within_rules` says whether a reply under a grant may say it. With no draft, `reason` says why.
`not_configured`: the workspace has no AI of its own. Do not ask for a draft again; write the reply yourself.
`suggest_handoff`: the AI wants a person to answer. Hand over, or write the reply yourself.

## When the chat changed meanwhile

After a `conversation_version_conflict`, a `status` `conversation_changed` or an `approval_stale`, read the conversation
again and look for your reply first: it may have gone out already. Write a new reply only if **the customer still
waits:** their newest message (`direction` `inbound`) is newer than the newest answer, whoever or whatever wrote it. An
answer that is queued or on its way counts; one that failed or was refused does not. If somebody has answered, send
nothing, and tell the user who or what it was: `provenance` says whether a person, an AI or an automation wrote it.

## An email that a person must answer

A received email carries its marks under `email`. Do not answer it yourself when `may_be_automatic` is true,
even if `mail_class` is `PERSON`: two programs could answer each other forever. Do the same when `mail_class`
is not `PERSON`, or when an email from the customer has no `email` facts, because then nobody knows. Tell the
user, or `escalate` it. If the user wants to answer, use `prepare_reply` with their words.

## Did it arrive

Read the conversation again. The reply stands in `events`, with `reply_outcome` and, on Telegram, a
`delivery`:

| `delivery.state` | `reply_outcome` | What it means |
| --- | --- | --- |
| `sending` | `pending` | On its way, or tried again |
| `sent` | `sent` | The provider took it. Nobody knows whether the customer read it |
| `not_delivered` | `failed` | It did not reach the customer; `reason` says why. Correct that, then write a new reply |
| `unknown` | `pending` | It may have reached the customer. A person looks, and marks it in the console |

`refused` as `reply_outcome` means that a rule stopped it before it was sent.

## When it is refused

- `conversation_version_conflict`, or an answer with `status` `conversation_changed`: the customer wrote again,
  somebody acted, or this reply went out already. This call sent nothing. Go on as
  "When the chat changed meanwhile" says.
- `conversation_owned_by_human`: a person has the conversation. Leave it to them.
- `trust_safety_denied`, or `action_requires_person` inside a grant: the message says why, for example a stop, or
  the AI turned off for this customer; the **reply-queue** skill explains the reasons. If it says that the recipient
  may not want more messages, a person on the team decides that in the console.
- `conversation_window_closed`: Telegram's 24 hours are over. Without a grant the same comes back as
  `trust_safety_denied`. No template helps on Telegram: tell the user that the customer has to write again.
- The same call gives the same refusal again. Change what was wrong before you write a new reply.
