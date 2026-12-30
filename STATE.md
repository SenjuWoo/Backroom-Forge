# State

Version 0.6.3. Release path: `AGENTS.md`, "Release". Gate: `python tests/check_units.py`.

## Map
The forge is one file, `backroom.py` (CLI, MCP server, chat page, model
install, bundle). `presets/` system presets, `tests/check_units.py` offline units.

## Dead ends and holds
- mmap loads from a hard drive ran at 12-16 MB/s against 89 MB/s for plain
  reads: `--load-mode none` is the default.
- `-np 1` was no faster than llama-server's defaults.
- `-ngl` is unset by default: the 16 GB default does not fit fully on the card,
  and the sibling Hermes-Vision-Forge measured forced layers at about 2 tokens/s
  next to another loaded model.

## Current task
None. Open work: `PLAN.md`.
