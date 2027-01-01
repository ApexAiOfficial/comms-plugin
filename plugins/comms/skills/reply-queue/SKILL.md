---
name: reply-queue
description: Use when the user wants the agent to go through the Comms Bot reply queue and answer several waiting customers in a row - "work the reply queue", "answer everybody who is waiting", "clear the Comms queue". Not for only looking at who is waiting, and not for one named conversation.
---

# Work the reply queue

Load the **comms** and **reply** skills first: their rules hold here. If no comms tool is listed, load
**setup**.

The queue holds the open conversations whose customer waits and that no person has, the longest wait first.
It is made for answers under a reply grant; without one, each answer waits for a person.

| The user wants to | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| See who waits for an automatic answer | `list_reply_queue` (`limit`, up to 50) | `conversations:read` | at once |
| Read what to answer from | `get_reply_context` (`conversation_id`) | `conversations:read` | at once |

## One round

1. Call `list_reply_queue`. Each item has a `version`, `may_reply` and, when no reply may go now, the `reason`.
2. Leave every item with `may_reply` false to people. The `reason` names the rule, for example `contact_ai_off`,
   `has_attachment` or `automatic_sender` (also an email that may be automatic). Only `other_replied` passes by
   itself: somebody else answered less than an hour ago.
3. For each other item, call `get_reply_context` and write the answer from its `turns`. If they do not hold
   the answer, do not guess: `escalate` it.
4. Then read the chat with `get_conversation`, because the queue and the context do not show this: if the newest
   reply in its `events` has the `delivery.state` `unknown` or `sending`, or the `reply_outcome` `pending`, do not
   answer, even though the customer wrote again. `escalate` it or leave it to people, and name it in the report.
   Compare its `version` with the one `get_reply_context` gave. If they differ, the chat changed while you wrote: do
   not send this answer.
5. Call `reply` with the `version` from step 4 as `expected_version`, only when both reads gave the same one.
6. An answer with an `approval` means that no grant covers this reply. Nothing was sent. Go on, and report it at
   the end.

**When the chat changed** (the versions differ, or the answer is `conversation_version_conflict`), read it again with
`get_conversation`. Go back to step 3 and write the answer anew only if it is still `open`, no person has it and the
customer still waits; the **reply** skill says how to see that. Otherwise skip it, and name in the report who or what
answered.

Write no disclosure such as "I am an AI": when the workspace wants one, Comms adds it. A link, phone number or
email address passes only if the workspace has published it on the console's **Knowledge** page, in its business
profile or an article. No tool reads that page.

## What a reason means

The queue and a refused reply name the same rules:

| `reason` | What it means | What to do |
| --- | --- | --- |
| `contact_blocked` | The customer opted out or is blocked | A stop. Write nothing; `get_contact` shows an opt-out or a block |
| `contact_suppressed` | Messages to this customer are stopped on this channel | A stop. Write nothing; `get_contact` shows who set it |
| `person_owns` | A person has the conversation | Leave it to them |
| `sender_unknown` | The email comes from an address the workspace never wrote to | Leave it to a person |

## When a reply is refused

- `validation_error` with the `reason` `output_blank`, `output_too_long`, `output_unlisted_link` or
  `version_required`: your text or call. Correct it and try once more.
- Any other refusal is about the customer. Leave the conversation to people and go on to the next one.

End with a report: accepted for delivery, waiting for approval and where, unknown deliveries that a person must
look at, answered meanwhile and by whom, and left to people and why.
