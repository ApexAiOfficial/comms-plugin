# Changelog

All notable changes to this plugin are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## 0.2.1 (2027-01-01)

It follows the same MCP tool contract as 0.2.0, 1.11.1.

- The agent no longer answers a chat that somebody else answered while it wrote. When a conversation changed, it reads
  it again and writes a new answer only if the customer's newest message is newer than the newest answer. Otherwise it
  sends nothing and says who or what answered. The `reply`, `reply-queue`, `shift`, `comms` and `approvals` skills say
  so. Until now they sent it back to write a new answer, or did not say what to look for.
- An approved action whose outcome nobody knows is reported as unknown. The `approvals` skill called it failed, and the
  report of `approval-round` had no word for it. For a reply or a message, a person looks before anything is sent again.
- `draft_reply` is not available in the beta yet. The README's scope table and tool reference, and the `reply` and
  `setup` skills now say so. Asked for such a draft, the agent says that and writes one itself from the conversation.
- The tests in the workflow also install and connect the plugin with Claude Code 2.1.275, the oldest version that the
  plugin's own README names, besides 2.1.358.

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
