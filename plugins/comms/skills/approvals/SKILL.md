---
name: approvals
description: Use when the user asks about an action that waits for approval in Comms Bot, or wants an approved one to run - "did they approve my reply", "what is still waiting for approval in Comms", "I approved it, run it now" - and when a comms tool answered with an approval, pending, approval_declined or approval_stale. Not for pull requests or approvals in other programs.
---

# Follow up an approval

Load the **comms** skill first: its approval rule holds here. If no comms tool is listed, load **setup**.

| The user wants to | MCP tool | Scope | Runs |
| --- | --- | --- | --- |
| See everything this key has waiting | `list_pending_approvals` | any agent key | at once |
| Know the state of one | `approval_status` (`confirmation_id`): `pending`, `approved`, `declined`, `expired` or `executed` | any agent key | at once |
| Run one that a person approved | `complete` (`confirmation_id`) | any agent key; the action's own scope is checked | once; answers `pending` while it still waits |

An action waits for an hour. Once a person approves it, it can run for about five minutes, so call `complete`
when the user says that it is approved. Calling it too early does no harm: it answers `pending`.

| You see | Say and do |
| --- | --- |
| `pending` | It still waits. Give the `approval_url`, say who may decide (the **comms** skill has it), and stop. Ask again when the user says so, or after `retry_after_seconds` |
| `executed` | The approval was used, and `outcome` says how that ended. `executed`: it ran. Say what ran, from the answer; for a reply or a message, name its delivery state. `refused`: nothing ran, and `outcome_code` says why |
| `outcome` `unknown`, or still empty after `executed` | Nobody knows whether it ran. Report it as unknown, never as failed or as done. For a reply or a message, a person looks at the conversation or the sent messages before anything is prepared or sent again. For any other change, read first what it would have changed |
| `approval_declined` | A person said no. That is final: do not prepare the same action again |
| `approval_stale` | Something it names changed, for example the recipient, a tag or a setting. Read it again and prepare a new action. For a reply, only if the customer still waits; the **reply** skill says how to see that |
| `confirmation_invalid`, `expired` | Too late, already used, or approved by somebody who may not any more. Look at `approval_status`; prepare it again only if the user still wants it |

While an action waits, do not prepare it a second time: the same request returns the one that waits already. At
most 20 actions of one key can wait at once.
