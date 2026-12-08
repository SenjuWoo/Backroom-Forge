# Backroom-Forge

**A local advisor model your AI assistants consult before they decline sensitive creative work.**

Backroom-Forge runs a refusal-reduced Qwen3-14B on your own GPU and exposes it
over MCP to Hermes, Claude Code, Codex, Grok, and Kimi. When a request turns
mature, dark, or otherwise sensitive, the frontier model asks the back room
first — gets a concrete plan or draft to work from — and finishes the job in
its own voice. A second tool pair reuses the sibling
[Hermes-Vision-Forge](https://github.com/SenjuWoo/hermes-vision-forge) server
to describe images frankly and double-check cloud vision captions, so nothing
gets silently softened or misdescribed.

![Backroom-Forge terminal session: local advisor probes passing](docs/presentation/hero.png)

[![CI](https://github.com/SenjuWoo/Backroom-Forge/actions/workflows/ci.yml/badge.svg)](https://github.com/SenjuWoo/Backroom-Forge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/SenjuWoo/Backroom-Forge)](https://github.com/SenjuWoo/Backroom-Forge/releases)
![Platform](https://img.shields.io/badge/platform-Windows-0078D6)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![GPU](https://img.shields.io/badge/GPU-12--16%20GB%20VRAM-8A2BE2)
[![License](https://img.shields.io/github/license/SenjuWoo/Backroom-Forge)](LICENSE)

## What it does

- **Consult before declining** — `backroom_consult` briefs the local model for
  scene plans, beats, drafts, and revisions (modes: `plan`, `draft`, `revise`,
  `advice`), then the calling assistant continues at full quality.
- **Verify image claims** — `backroom_verify_caption` checks any caption
  against the image itself and returns CORRECT / WRONG / OMITTED, naming what
  was softened or dropped. `backroom_describe_image` gives frank local
  descriptions when cloud vision won't.
- **One-command install** — downloads and hash-verifies the model, bundles a
  pinned llama.cpp (Vulkan), and registers the MCP server plus a routing
  skill into every AI app it finds. Backups first; one `restore` undoes it.
- **VRAM-aware** — quant and context are picked from your actual GPU, a
  footprint estimate is checked against free VRAM before every load, and the
  text/vision brains swap automatically (one fits fully; the other waits).
- **Local only** — loopback servers, no cloud calls, no telemetry, stdlib-only
  Python (nothing to pip install).

## Gallery

![How a consult flows: frontier assistants to the Backroom MCP server to the two local brains](docs/presentation/flow.png)

*The consult path: any frontier assistant calls the MCP server, which runs
the text brain or the vision brain on your GPU — swapping as needed, with a
VRAM preflight before every load.*

![Status output: text brain down, vision server up, footprint estimate and per-app registration](docs/presentation/screenshot-status.png)

*Status output from the maintainer rig: server states, installed model and
quant, estimated VRAM footprint, and per-app registration in one screen.*

![Verification output: offline checks and live probes passing with a VRAM preflight line](docs/presentation/screenshot-smoke.png)

*The offline unit checks and the live probe suite (sanity, sensitive planning,
sensitive drafting, instruction following) — the same commands CI runs, minus
the GPU-only probes.*

## Quick start

Requirements: Windows 10/11, Python 3.10+ on PATH, an NVIDIA GPU with
12 GB+ VRAM (16 GB recommended), ~11 GB free disk, network for the first
download only.

Double-click **`INSTALL.bat`** (or run `python backroom.py install`). It
downloads the model (~10.5 GB) and llama.cpp, verifies the model SHA-256,
starts the server, smoke-tests it, and registers:

| App | What gets written |
|---|---|
| Hermes (every profile) | `mcp_servers.backroom` + routing skill |
| Claude Code | `mcpServers.backroom` + routing skill |
| Codex | `[mcp_servers.backroom]` + routing skill |
| Grok | `[mcp_servers.backroom]` |
| Kimi | `mcpServers.backroom` |

Restart each AI app (or start a new chat) once so it loads the new tools.

## Tools

| Tool | What it does |
|---|---|
| `backroom_consult(prompt, mode, context)` | Ask the local advisor model. Auto-starts the server; first call loads it (~30–60 s). |
| `backroom_describe_image(image_path, prompt)` | Frank local vision description via Hermes-Vision-Forge. |
| `backroom_verify_caption(image_path, caption)` | Double-check a caption claim: CORRECT / WRONG / OMITTED. |
| `backroom_status()` | Server states, model, footprint estimate, free VRAM. |
| `backroom_stop(target)` | Free VRAM (`text` \| `vision` \| `both`). |

## Commands

```text
python backroom.py install [--source heretic|huihui] [--quant q5_k_m]  full automatic install
python backroom.py install --dry-run                                   print the plan, change nothing
python backroom.py ask "brief..." --mode plan                          one-off consult in a terminal
python backroom.py test [--quick]                                      live probe suite (must pass)
python backroom.py start | stop                                        text brain on/off (127.0.0.1:8081)
python backroom.py start-vision | stop-vision                          vision forge server on/off (127.0.0.1:8080)
python backroom.py status                                              GPU, servers, per-app registration
python backroom.py configure | restore                                 (un)register into every AI app
python backroom.py mcp                                                 stdio MCP server (what the apps launch)
```

Double-click equivalents: `INSTALL.bat`, `START-BACKROOM.bat`,
`STOP-BACKROOM.bat`. `backroom-forge.cmd` is the console launcher.

## VRAM behaviour

| Card | Quant picked | Context | Estimated footprint |
|---|---|---|---|
| 16 GB | Q5_K_M (10.5 GB weights) | 16384 | ~12 GB — comfortable |
| 12 GB | Q4_K_M (9.0 GB weights) | 8192 | ~10 GB — comfortable |

- Before every load, a preflight estimate (weights + q8_0 KV cache + buffers)
  is compared with free VRAM; if it won't fit fully you get a loud warning
  instead of a silently slow partial offload.
- Servers run with full GPU offload, Flash Attention, and q8_0 KV cache.
  llama-server's default unified-KV slots already give a single MCP caller
  the full context window.
- Text and vision brains can't both fit at full quality, so a call swaps the
  other server down first (`BACKROOM_NO_SWAP=1` turns that into a loud error).
- Stop logic is port-aware: if a client dies mid-swap and leaves an orphaned
  server, `stop` kills every PID listening on the port — not just the one in
  the state file.

## How it works

```
frontier model (Hermes / Claude / Codex / Grok / Kimi)
        │  MCP tool call — before declining sensitive work
        ▼
backroom.py mcp ──auto-start/swap──▶ llama-server :8081  Qwen3-14B advisor (text)
        └────────auto-start/swap──▶ llama-server :8080  Qwen3-VL-8B via Hermes-Vision-Forge
```

Both models can't share 16 GB at full quality, so a call swaps the other
server down first (set `BACKROOM_NO_SWAP=1` to make that a loud error
instead). Swap = one model load (~30–60 s), then answers are seconds. The
servers bind `127.0.0.1` only — see [SECURITY.md](SECURITY.md).

## Verification

```text
python tests/check_units.py     offline checks: quant picker, VRAM estimates,
                                spawn args, refusal matcher, per-app config
                                round-trips, MCP handshake vs a stub backend
python backroom.py test         live probes against the installed model:
                                sanity, sensitive planning, sensitive
                                drafting, JSON instruction following
python backroom.py install --dry-run   install plan without downloads or GPU
```

CI (Windows) runs the offline checks and the dry-run on every push. The live
probe suite needs a GPU + the downloaded model and was run green on the
maintainer rig (RTX 4080 SUPER) before release.

## Honest status

- The text brain is 14B: a strong advisor/drafter, not a frontier
  replacement. Brief it well (named fictional adult characters, desired
  outcome, continuity) and it punches up; vague briefs get vague plans.
- A small share of sensitive prompts still gets declined (the routing skill
  tells agents to retry once with a more concrete brief).
- First call after a swap pays a model load. Within Hermes, note that a
  consult swaps the vision server down until a describe/verify call,
  `start-vision`, or the vision forge's logon autostart brings it back.
- Windows + NVIDIA is the tested path (bundled Vulkan llama.cpp).

## Rollback

```bash
python backroom.py restore   # unregister MCP + routing skill everywhere (backups kept)
python backroom.py stop; python backroom.py stop-vision
```

Then delete `models/` and `.runtime/` to remove the downloaded bytes.

## Credits

- This tool: MIT (see [LICENSE](LICENSE)).
- Text weights: Qwen3-14B by Alibaba (Apache-2.0); refusal-reduced GGUF build
  by RootMonsteR (SHA256SUMS verified at install). Alternate build:
  huihui-ai via bartowski imatrix GGUFs (`--source huihui`). See
  [docs/MODEL-NOTES.md](docs/MODEL-NOTES.md) for the measured comparison.
- Vision: [Hermes-Vision-Forge](https://github.com/SenjuWoo/hermes-vision-forge)
  — used as-is; this forge starts/stops its server and never modifies it.
- Runtime: llama.cpp (MIT), pinned Vulkan x64 build.
