---
name: contacts
description: Use when the user wants to find, read, add or correct a person in Comms Bot, or to stop contact with one - "look up this customer in Comms", "fix Anna's name", "tag the contact as VIP", "did this customer opt out", "block this Telegram customer", "keep the AI away from this customer", "never write to this address again". Not for the address book of another program, and not for tags on a conversation.
---

# Contacts

Load the **comms** skill first: its rules hold here. If no comms tool is listed, load **setup**.

| The user wants to | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| Find contacts | `list_contacts` (`q`: a name, tag or address; or `tag`; `page`) | `contacts:read` | at once |
| Read one, with its opt-outs and stops | `get_contact` (`contact_id`) | `contacts:read` | at once |
| Correct one | `update_contact` (`display_name`, `notes`, `tags`; only what changes) | `contacts:write` | waits, unless an organize grant covers it |
| Add one | `create_contact` (`display_name`, `phone_numbers`, `email_addresses`, `notes`, `tags`) | `contacts:write` | waits, unless an organize grant covers it |
| Stop all messages to an address on one channel | `add_suppression` (`address`, `channel`) | `contacts:write` | waits, unless a restrict grant covers that channel |
| Stop contact with a Telegram customer | `set_contact_controls` (`telegram_business_blocked`, `telegram_business_ai_disabled`; only `true`) | `contacts:write` | waits, unless a restrict grant covers Telegram Business |

`tags` replaces the whole list: read the contact first, and send the old tags with the new one.

Only a member changes a contact's time zone, in the console. `update_contact` lists `timezone` too, but the server
refuses it for every key, with or without a grant (`action_requires_person`). Leave it out, and tell the user.

## Who stopped contact

`get_contact` shows each stop apart. Do not mix them up:

| Field | Who set it | What it stops | Who takes it back |
| --- | --- | --- | --- |
| `telegram_business.opted_out` | The customer wrote STOP, or a member chose **Stop sending** | Every reply on Telegram, by people too | Only the customer, with START or UNSTOP |
| `channels[].opted_out` | The customer, on that channel | Messages on that channel | Only the customer, on that channel |
| `telegram_business.blocked` | The team | Every reply on Telegram, and new messages stay out of the inbox | A person, in the console |
| `telegram_business.ai_disabled` | The team | Replies by AI and by programs, yours too. A person can still answer | A person, in the console |
| `channels[].suppressions` | See its `source`: the customer's own STOP, the team or the provider | Messages to that address on that channel | The customer for their own STOP, otherwise a person in the console |

`telegram_business` is absent for a contact that never wrote on Telegram. An opt-out that comes in afterwards
changes the contact, so read it again before you rely on it.

No tool changes consent, an existing contact's addresses or time zone, or merges or erases contacts. A person does
that in the console.
