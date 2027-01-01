---
name: contact-cleanup
description: Use when the user wants to tidy many Comms Bot contacts or check who must not be written to - "clean up our contacts", "find duplicate contacts", "make the contact tags consistent", "check the opt-outs in Comms". Proposes the changes as a list first. Not for correcting a single contact.
argument-hint: "[names, tags, duplicates or opt-outs]"
---

# Clean up contacts and opt-outs

Load the **comms** and **contacts** skills first: their rules hold here.

| Needs | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| Read the contacts | `list_contacts`, `get_contact` | `contacts:read` | at once |
| Correct names, notes and tags | `update_contact` | `contacts:write` | waits, unless an organize grant covers it |
| Add a stop for an address | `add_suppression` | `contacts:write` | waits, unless a restrict grant covers that channel |
| Add a stop for a Telegram customer | `set_contact_controls` | `contacts:write` | waits, unless a restrict grant covers Telegram Business |

## Look

Read the list page by page, and say how many contacts you have read. Look for:

- **Names** that are empty, a number, or have stray spaces. A Telegram customer chose their own name: an unusual
  one is not a mistake.
- **Tags** that mean the same, such as `VIP`, `vip` and `v.i.p.`.
- **Duplicates:** the same phone number or email address on two contacts. The same name alone proves nothing.
- **Stops:** read a contact with `get_contact` when its notes or tags say that somebody does not want messages, and
  see whether a stop is really set.

## Propose, then change

1. Show one table: the contact, the field, the old value, the new value, and why. Group what has the same reason.
2. Change only the lines that the user agrees to, one contact at a time. Without a grant each one waits for
   approval, so work in groups that the approver can get through in one go.
3. Read a changed contact again when its change has run.

## Stop for a person

- **Never undo or soften a stop,** and do not remove a tag or note that records one. Adding a stop is fine once the
  user has agreed.
- Duplicates are merged, and contacts erased, by a person in the console. List them with their ids.
- Do not fill a gap with a guess.
- A wrong or missing time zone is for a member, in the console. List the contact; no key may change it.
- Consent is a person's record. Say when it is missing, no more.

## Report

How many contacts you read, changed and left alone; what waits for approval and where; the duplicates for a person;
and the contacts that must not get messages, with the kind of stop each one has.
