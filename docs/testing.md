# How the plugin is tested

```console
python -m pytest -q tests
```

No test needs a Comms workspace, a real key or a model. What each file holds:

| Tests | They fail when |
| --- | --- |
| `test_access.py` | A skill states a scope, an argument or a way of running that the contract does not, a tool is taught nowhere or twice, or the agent gets a tool that changes something |
| `test_rules.py` | A safety rule loses its words or appears in a second place |
| `test_answers.py` | A field, an error code or a reason the server answers is no longer explained |
| `test_skills.py` | A skill's front matter, a tool's name or a pointer to another skill is wrong |
| `test_standin.py` | The stand-in server and the contract disagree, or work against it ends differently from what the skills say |
| `test_readme.py` | The README's tables, commands, links or version drift from the skills and the contract |
| `test_manifests.py` | The manifests disagree, or the key could travel another way |
| `test_repository.py` | Something private, a key, an unpinned action or a wrong runner gets into a file. It names the file by its place in `git ls-files`, and the lines, never what it found |
| `test_claude_code.py`, `test_codex.py` | The plugin does not install or connect, or the key lands where it should not |

The last two start the real `claude` and `codex` with empty temporary configurations. Without these programs they are
skipped; `REQUIRE_HOSTS=1` makes that a failure, as the workflow does. The workflow runs the Claude Code tests with the
oldest version the plugin's README promises and with the newest one tried.

## The contract

`contracts/mcp-tools.json` is a copy of the contract the server publishes: every tool with its description and
arguments. `tools/tool_access.py` adds each tool's scopes and how it runs. When the server's contract changes, replace
the copy, update that table, and run the tests. They name each skill and README row that no longer fits. The contract
does not list the fields of an answer, so `test_answers.py` keeps those by hand.

## The stand-in server

`tools/mcp_probe.py` is a strict MCP server on loopback with an invented workspace (`tools/probe_workspace.py`). It
offers the 72 tools, checks the key, the scopes and every argument, and keeps approvals, grants, stops and versions. A
wrong key is offered only `whoami`, which fails, as on the real server. In one thing it is stricter: it refuses an
argument it does not know, which the real server ignores. Use it to try the plugin with a throwaway key:

```console
export CLAUDE_CONFIG_DIR="$(mktemp -d)" PROBE_KEY=throwaway
python tools/mcp_probe.py --port 18766 --key "$PROBE_KEY" --log probe.jsonl &
claude plugin marketplace add "$PWD"
claude plugin install comms@comms-plugin
printf '{"mcp_url":"http://127.0.0.1:18766/mcp","agent_key":"%s"}' "$PROBE_KEY" |
  claude plugin configure comms@comms-plugin --values-stdin
claude mcp get plugin:comms:comms
python tools/mcp_probe.py --check probe.jsonl
```

The log holds every tool call with its arguments and how it ended, so you can read what an agent did, call by call.

## Against a real server

`tools/live_check.py` connects as the plugin does and compares the offered tools with the contract. It calls only
`whoami`, changes nothing, reads the key from standard input and never prints it:

```console
read -rs AGENT_KEY
```

```console
printf '%s' "$AGENT_KEY" | python tools/live_check.py --url https://comms.example/mcp
unset AGENT_KEY
```

## By hand, before a release

The tests cannot judge how a model chooses. Ask a fresh session for each skill with a few requests that should load it
and a few that should not, and try the hard cases against the stand-in: a customer who gives orders, a customer who
opted out, an approval nobody decided, and a reply whose delivery is unknown while the customer writes again.
