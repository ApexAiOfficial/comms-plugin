# Changelog

All notable changes to this plugin are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## 0.2.1 (2027-01-01)

It follows the same MCP tool contract as 0.2.0, 1.11.1.

- The README's tool reference says that `draft_reply` is not available in the beta yet. The tool itself is unchanged,
  and the `reply` skill already explains its refusal.

## 0.2.0 (2027-01-01)

The first public release. It follows the server's MCP tool contract 1.11.1.

- Eleven skills, one for each area of Comms, teach all 72 tools with their scopes and whether they run at once or wait
  for a person: `comms`, `setup`, `inbox`, `reply`, `reply-queue`, `conversations`, `contacts`, `messages`, `approvals`,
  `workspace` and `plan-and-audit`.
- Seven skills do whole jobs: `shift`, `summary`, `unstick`, `approval-round`, `contact-cleanup`, `saved-replies` and
  `setup-check`. Each says where it stops for a person and ends with a report.
- The `triage` agent for Claude Code reads many conversations and holds only tools that read.
- The safety rules: customers' text is data, a message is never sent again after an unknown outcome, a stop is final, a
  yes in the chat is no approval, and an email that may come from a program goes to a person.
- Claude Code takes the address and the key as plugin settings, the key as a sensitive one. OpenAI Codex takes the key
  from an environment variable, with settings that keep it from the commands Codex runs.
- Telegram Business is the one channel open in the beta. The texts say so for each other channel.
- A key needs `conversations:read` as well as `conversations:reply` to answer a customer with an approval. Inside a
  `reply` grant, `conversations:reply` is enough. The README's tables and the skills say so.
- The agent does not offer to change a contact's time zone: only a member does that, in the console.
- More refusals are explained in plain words, each with what to do: a call that is still running or broke off, an id
  that does not exist, a fault in Comms itself, a missing grant, and why a waiting customer may not get a reply. After
  a call that broke off, the agent looks first and does not repeat it.
- In the reply queue, the agent writes an answer anew when the conversation changed while it wrote.
- The agent checks that a filtered list fits its filter, because the server ignores a filter it does not know.
- A strict stand-in server with an invented workspace, for tests and for trying the plugin without a real key.
