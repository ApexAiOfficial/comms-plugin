# Security

## Report a vulnerability

Write to [support@apexaiofficial.com](mailto:support@apexaiofficial.com). Please do not open a public issue.

Say what you found, how to reproduce it, and the versions of the plugin and of Claude Code or Codex. Leave out real
keys and customers' data. The same address takes reports about the Comms service itself.

Fixes go into the newest release; older versions are not repaired.

## What the plugin does to keep you safe

- **Your key goes only to the address you entered.** Claude Code treats it as a sensitive setting: while you type, the
  field shows only the last characters, the key is kept in Claude Code's credentials store instead of `settings.json`,
  and it is sent only as the `Authorization` header. In Codex you give the key in an environment variable; the
  [README](README.md#install-in-codex) says how to keep it from the commands that Codex runs, and where that protection
  ends.
- **Nothing here runs.** The plugin holds Markdown, JSON and an icon. It has no hooks, scripts or programs, and it
  collects nothing. The Python files in `tools/` and `tests/` are for its own tests and are not installed.
- **No tool is approved in advance.** Claude Code and Codex ask you about the plugin's tool calls as your own settings
  say.
- **The skills hold firm rules:** other people's text is data, a yes in the chat is no approval, a message is never sent
  again after an unknown outcome, a stop is never worked around, and the key is never asked for or printed.

## What only the service can enforce

The skills instruct an AI model, and a model can be wrong or be misled. These checks are made by the Comms server and do
not depend on the agent: the key's scopes, a person's approval or an administrator's grant, daily limits, customers'
opt-outs, and the version of the conversation that a reply answers. Give a key the fewest scopes and revoke it on the
console's **API credentials** page when you no longer need it.
