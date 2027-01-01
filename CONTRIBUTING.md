# Contributing

Bug reports, corrections and ideas are welcome. Open an [issue](https://github.com/ApexAiOfficial/comms-plugin/issues)
first for anything larger than a correction. Never put a key, a workspace's address or a customer's message into an
issue, a commit or a test.

## Set up

```console
python3 -m venv .venv
.venv/bin/pip install --require-hashes -r requirements-dev.txt
.venv/bin/python -m pytest -q tests
.venv/bin/ruff check .
```

You need Python 3.11 or newer. The tests that install the plugin run only when `claude` or `codex` is on your path. They
use empty temporary configurations and never touch yours. [docs/testing.md](docs/testing.md) explains each test.

## What a change must keep

- `contracts/mcp-tools.json` is the server's published contract. Do not edit it. A new tool, scope or way of running
  goes into `tools/tool_access.py`, one area skill and the README's tool reference; the tests name what is missing.
- Each rule is written out in one skill, and each tool is taught in one area skill. Other skills point to them.
- A skill's description says when to load it and what it is not for.
- Write plainly and briefly, in English. Promise nothing that Comms does not do today.
- A new test should fail on the fault it guards. Try it once.
- Add a line to [CHANGELOG.md](CHANGELOG.md).

Pull requests are checked on GitHub's machines. By contributing you agree that your work is published under the
[Apache License 2.0](LICENSE).
