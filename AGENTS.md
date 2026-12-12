# Backroom-Forge — agent notes

## Agent contract (all forges)

- Every command accepts `--json` (JSON on stdout; errors are one JSON envelope on stdout, stderr stays empty, exit 2 = usage). `--version` exits 0.
- ``python backroom.py <cmd>`` — `capabilities` is brief by default (full dump behind its flag); `doctor` and `plan "<task>"` exist on every forge.
- MCP: native MCP server (`backroom.py mcp`): tools `plan` / `capabilities` / `doctor` / `run`, stdio, never auto-started.
- Conformance: this repo's `test_agent_contract.py` runs in its suite/CI.
