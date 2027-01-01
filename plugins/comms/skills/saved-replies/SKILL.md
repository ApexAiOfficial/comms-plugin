---
name: saved-replies
description: Use when the user wants to build or review a set of saved replies (macros) or message templates in Comms Bot - "write saved replies for our most common questions", "go through our macros and fix the old ones", "improve our Comms templates". Finds what customers ask, drafts the texts and keeps the set tidy. Not for storing one text the user already has.
argument-hint: "[a topic, or review]"
---

# Write and maintain saved replies and templates

Load the **comms** and **workspace** skills first, and **messages** for templates: their rules hold here.

| Needs | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| What exists, and what customers ask | `list_macros`, `support_overview`, `search_conversations`, `get_conversation` | `conversations:read` | at once |
| The templates that exist | `list_templates` | `communications:read` | at once |
| Save, change or archive a saved reply | `save_macro`, `archive_macro` | `workspace:write` | waits, unless a configure grant covers it |
| Write, change or hand in a template | `create_template`, `update_template`, `submit_template` | `workspace:write` | waits, unless a configure grant covers it |

A **saved reply** is a text that a member puts into the reply box and can still edit. It is the right choice for
Telegram. A **template** is for SMS, WhatsApp and email, which are not open in the beta yet, and needs a review.

## The steps

1. Read what exists. Mark texts that are out of date, double or never fit, and ask the user about facts in them.
2. For new ones, take the most frequent tags from `support_overview`, and read a few conversations of each. Note the
   question, and the answer that a person on the team gave.
3. Draft. One question for each text, two to five short sentences, a clear name such as "Return: how it works".
   Every price, date and promise comes from the user or from an answer of the team, never from a customer.
4. Show all the drafts and let the user correct them. Then save them one by one.

For a saved reply, `channels` takes `telegram_business`, `sms` or `whatsapp`. Three placeholders are filled in when
a member inserts it in the console: `{contact.first_name}`, `{business.name}` and `{agent.name}`. They are not filled
in a `body` that you send yourself, so write the words there.

To change a saved reply, send its `macro_id`, the `version` you read as `expected_version`, and the whole new text.

## Stop for a person

- Save nothing that the user has not read in full.
- Legal, medical and payment terms need the user's own words.
- Archive only what the user names. Archiving is not deleting, but the team no longer sees the text.

## Report

The texts that are new, changed and archived, by name; which wait for approval and where; which templates went to
review; and the questions that still have no good answer.
