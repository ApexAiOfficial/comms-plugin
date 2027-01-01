---
name: messages
description: Use when the user wants to start a new message from Comms Bot, check what was sent, or work on a message template - "send Anna an SMS from Comms", "write to this number on WhatsApp", "was my message delivered", "list the messages we sent today", "create a template", "submit the template for review". Not for answering a customer who wrote, and not for saved replies.
---

# New messages, delivery and templates

Load the **comms** skill first: its rules hold here. If no comms tool is listed, load **setup**.

A new message is an SMS, a WhatsApp message or an email, and none of these channels is open in the beta yet.
If `list_senders` shows no sender for the channel, say so and prepare nothing. Nobody can start a Telegram
conversation from Comms: the customer writes first, and then the **reply** skill answers.

| The user wants to | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| Prepare a new message | `prepare_message` (`channel`: `sms`, `whatsapp` or `email`; `to` or `contact_id`; `body`; `subject` and `body_html` for email; `template_id` for WhatsApp; `intent`: `transactional`, `marketing` or `conversational_reply`; `sender`) | `communications:send` | waits for approval |
| See what was sent and received, and its `status` | `list_communications` (`channel`, `status`, `contact_id`, `cursor`), `get_communication` | `communications:read` | at once |
| Find a template | `list_templates` (`channel`, `page`); only an `APPROVED` one can be sent | `communications:read` | at once |
| Write or change a template | `create_template` (`name`, `channel`, `body_template`, `subject_template`), `update_template` | `workspace:write` | waits, unless a configure grant covers it |
| Hand in a draft for review | `submit_template` | `workspace:write` | waits, unless a configure grant covers it |

- Write only to an address the user named or to a contact they chose. Check the contact's stops first with
  `get_contact`.
- `intent` `marketing` is for advertising. Never call advertising `transactional` to get past quiet hours.
- In `status`, only `DELIVERED` and `READ` say that the message reached the customer. `SENT` means that the
  provider took it, and `PENDING` that nobody knows yet.
- A change to an approved template turns it back into a draft, which cannot be sent until the next review.
  Say so before you change one. A person does the review.
