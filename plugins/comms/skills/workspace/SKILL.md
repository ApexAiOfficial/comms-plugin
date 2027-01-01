---
name: workspace
description: Use when the user wants to read or change how a Comms Bot workspace is set up - "rename the billing tag", "save this as a macro", "change our business hours in Comms", "turn off the notice when a customer writes again", "who is on the team", "is our Telegram connected", "which sender is the default", "send Comms events to our webhook". Not for connecting Claude Code to Comms.
---

# Settings, tags, saved replies, senders and webhooks

Load the **comms** skill first: its rules hold here. If no comms tool is listed, load **setup**.

Read the current value first, and name only what changes.

| The user wants to | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| See the shared tags and saved replies | `list_tags`, `list_macros` (`include_archived`) | `conversations:read` | at once |
| Change the set of tags | `create_tag`, `rename_tag`, `archive_tag` | `workspace:write` | waits, unless a configure grant covers it |
| Write, change or archive a saved reply (macro) | `save_macro` (`name`, `body`, `channels`; to change one also `macro_id` and `expected_version`), `archive_macro` | `workspace:write` | waits, unless a configure grant covers it |
| See the hours, notices and workspace details | `get_support_settings`, `get_workspace_settings` | `workspace:read` | at once |
| Change the hours, the after-hours reply or the team's notices | `update_support_settings` | `workspace:write` | waits, unless a configure grant covers it |
| Change the workspace's name, time zone or business contact | `update_workspace_settings` | `workspace:write` | waits, unless a configure grant covers it |
| See the team | `list_members` (ids and roles, no names) | `workspace:read` | at once |
| Check the Telegram Business connection | `business_connections`: whether it is in effect and may reply | `workspace:read` | at once |
| See the senders | `list_senders` (`channel`) | `workspace:read` | at once |
| Add a sender that the provider account owns | `register_sender` (SMS, WhatsApp), `register_email_sender` | `workspace:write` | waits, unless a configure grant covers it |
| Make a sender the default, stop using one, or point its incoming texts at Comms | `set_default_sender`, `revoke_sender`, `configure_sender_webhook` | `workspace:write` | waits, unless a configure grant covers it |
| Check a provider connection again | `recheck_provider`, `recheck_email_provider` | `workspace:write` | waits, unless an organize grant covers it |
| See how incoming email and calls are set up | `get_inbound_email`, `get_voice_settings` | `workspace:read` | at once |
| See the webhook endpoints and their log | `list_webhook_endpoints`, `read_webhook_deliveries` | `webhooks:read` | at once |
| Add, test, re-key or remove a webhook endpoint | `create_webhook_endpoint` (`url`, `events`, `read_scopes`), `send_test_webhook`, `rotate_webhook_secret` (`expire_previous`), `remove_webhook_endpoint` | `webhooks:write`; a new endpoint also needs the read scope of each event | only inside a configure grant; without one it is refused, and there is no approval to ask for |

## Support settings

- `business_hours` replaces the whole week. To change Friday, send the other days again too. Each window has
  `day_of_week` (0 is Monday), `opens` and `closes`, in `timezone`.
- The team's notices are four switches: `notify_new_conversations`, `notify_escalations` (a chat needs a
  person), `notify_wrote_again` (a customer wrote again and nobody answered) and `notify_waiting` (a customer
  waited `stale_threshold_minutes`; after twice that, the administrators hear it too). Only open hours count
  for the wait, or every hour when no hours are set.
- An empty `after_hours_reply` turns that reply off. How long messages are kept is a person's choice.

## Webhooks

- An endpoint sends customers' data out of Comms. Create one only for a `url` that the user named.
- The signing secret is shown once. Give it to the user once, and do not repeat or store it. After
  `rotate_webhook_secret` the old one works for 24 hours more, unless `expire_previous` ends it at once.
- Nobody can turn a disabled endpoint on again from here. Remove it and create a new one.
- `contact.opted_out.v1` carries no address for a Telegram customer, only the `contact_id`, and nothing is sent
  when a customer opts in again. Read the contact for the state now.
