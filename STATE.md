# State

Version 0.6.3. Release path: `AGENTS.md`, "Release". Gate: `python tests/check_units.py`.

## Map
The forge is one file, `backroom.py` (CLI, MCP server, chat page, model
install, bundle). `presets/` system presets, `tests/check_units.py` offline units.

## Dead ends and holds
- mmap loads from a hard drive ran at 12-16 MB/s against 89 MB/s for plain
  reads: `--load-mode none` is the default.
- `-np 1` was no faster than llama-server's defaults.
- All layers forced onto the GPU overflowed a 16 GB card: `-ngl` is unset by default.

## Current task
None. Open work: `PLAN.md`.
