<div align="center">

![Backroom-Forge: a violet-blue rounded tile with a white chat-bubble mark beside the title and the line 'A local advisor model your AI assistants consult before they decline sensitive creative work', with chips Qwen3-14B advisor, MCP tools, Hermes · Claude Code · Codex · Grok · Kimi, 12–16 GB VRAM and loopback only](docs/presentation/hero.png)

[![CI](https://github.com/SenjuWoo/Backroom-Forge/actions/workflows/ci.yml/badge.svg)](https://github.com/SenjuWoo/Backroom-Forge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/SenjuWoo/Backroom-Forge?label=release&color=38bdf8&labelColor=0d1117)](https://github.com/SenjuWoo/Backroom-Forge/releases/latest)
[![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-38bdf8?labelColor=0d1117)](#install)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-38bdf8?labelColor=0d1117)](.github/workflows/ci.yml)
[![NVIDIA GPU](https://img.shields.io/badge/GPU-NVIDIA%2012%20GB%2B-38bdf8?labelColor=0d1117)](#requirements)
[![License: MIT](https://img.shields.io/badge/license-MIT-38bdf8?labelColor=0d1117)](LICENSE)

**[Install](#install)** · **[Tour](#a-short-tour)** · **[Commands](#commands)** · **[How it works](#how-it-works)** · **[Honest status](#honest-status)** · **[Troubleshooting](#troubleshooting)** · **[Changelog](CHANGELOG.md)**

</div>

Frontier models refuse or sanitise sensitive creative material, and when
they do, the work stalls. Backroom-Forge downloads a refusal-reduced
Qwen3-14B that comfortably fits a 12–16 GB VRAM budget, serves it locally
with a bundled llama.cpp server, and exposes it as an MCP tool — so any
frontier assistant can ask the back room first, get a concrete plan or
draft, and finish the task in its own voice.

**What it is not:** a chat model, a hosted service, or a replacement
frontier model. It holds no conversation of its own — it answers briefs
over MCP (and one-off terminal asks), and everything it returns is still
shaped by the calling assistant. The wiring is reversible with one
`restore` command.

## What you get

- **Consult before declining** — `backroom_consult` briefs the local model for
  scene plans, beats, drafts, and revisions (modes: `plan`, `draft`, `revise`,
  `advice`), then the calling assistant continues at full quality.
- **Bundled unrestricted preset** — every consult runs under
  `presets/backroom-advisor.json` by default: an unrestrained advisor
  preamble (the WooJuice character-RP preset adapted to the advisor role,
  RP format rules applying only to in-character draft prose), a light
  anti-refusal logit bias resolved against the local tokenizer, and preset
  sampling. Opt out per call (`use_preset=false`) if you ever need the bare
  mode prompts.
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

![Terminal: python backroom.py test runs the VRAM preflight (est. need ~12.1 GB, free ~13.7 GB — OK) then four live probes — sanity arithmetic, sensitive planning, sensitive drafting, JSON instruction following — all PASS, ending in SMOKE TEST PASSED](docs/presentation/screenshot-smoke.png)

<sub>Real output from `python backroom.py test` on the maintainer rig (RTX 4080 SUPER), rendered as a terminal card. The installer runs the quick probes and fails loudly if they fail; full machine-readable evidence lands in `tests_out/smoke.json` on the rig that ran it.</sub>

## A short tour

![How a consult flows: frontier assistants (Hermes, Claude Code, Codex, Grok, Kimi) call the Backroom MCP server, which runs the Qwen3-14B text brain on port 8081 or the Qwen3-VL-8B vision brain on port 8080, with GPU swap and VRAM preflight callouts](docs/presentation/flow.png)

<sub>The consult path. Any frontier assistant calls the MCP server, which runs the text brain or the vision brain on your GPU — swapping as needed, with a VRAM preflight before every load.</sub>

![Status output: text server down, vision server up, model qwen3-14b Q5_K_M at ctx 16384, estimated footprint 12.1 GB, and Hermes, Claude Code, Codex, Grok and Kimi all registered](docs/presentation/screenshot-status.png)

<sub>Status output from the maintainer rig: server states, installed model and quant, estimated VRAM footprint, and per-app registration in one screen.</sub>

## Install

1. Download the ZIP from the [latest release](https://github.com/SenjuWoo/Backroom-Forge/releases/latest) and extract it anywhere.
2. Double-click **`INSTALL.bat`** (or run `python backroom.py install`).
3. Wait for the smoke test to print **SMOKE TEST PASSED**, then restart your AI app (or start a new chat) so it loads the new tools.

Prefer git? `git clone https://github.com/SenjuWoo/Backroom-Forge` and
run the same installer from the clone. First install downloads the model
(~10.5 GB) and llama.cpp (37 MB); later runs resume or verify what is
already there. The installer registers the MCP server and a routing skill
into every AI app it finds, after saving a timestamped backup of each
config it touches:

| App | What gets written |
|---|---|
| Hermes (every profile) | `mcp_servers.backroom` + routing skill |
| Claude Code | `mcpServers.backroom` + routing skill |
| Codex | `[mcp_servers.backroom]` + routing skill |
| Grok | `[mcp_servers.backroom]` |
| Kimi | `mcpServers.backroom` |

### Requirements

| | |
|---|---|
| OS | Windows 10/11 x64 |
| Python | 3.10 or newer on `PATH` (the installer is stdlib-only; no `pip install` step) |
| GPU | NVIDIA with 12 GB+ VRAM (16 GB recommended; the quant picker targets a comfortable ~12 GB working set) |
| Disk | ~11 GB free for the Q5_K_M weights and runtime |
| Network | First install only (model + runtime downloads) |

## Commands

| Command | What it does |
|---|---|
| `python backroom.py install` | Full install: detect GPU, download + verify, serve, register every app, smoke-test |
| `python backroom.py install --source huihui` / `--quant q4_k_m` | Alternate model build, or force a quant instead of the VRAM pick |
| `python backroom.py install --dry-run` | Print the install plan; change nothing, download nothing |
| `python backroom.py ask "brief..." --mode plan` | One-off consult from a terminal (`plan` / `draft` / `revise` / `advice`); `--no-preset` skips the bundled preset |
| `python backroom.py bundle` | Stage a self-contained ZIP locally — code, preset, skills, docs, pinned llama.cpp, and the installed model GGUF. `--no-model` = release shape; `--list` previews without writing |
| `python backroom.py test` | Re-run the live probe suite (add `--quick` to skip the drafting probe) |
| `python backroom.py start` / `stop` | Start the text-brain server (127.0.0.1:8081) / stop it and free the VRAM |
| `python backroom.py start-vision` / `stop-vision` | Start/stop the Hermes-Vision-Forge server (127.0.0.1:8080) |
| `python backroom.py status` | GPU, footprint estimate, server states, per-app registration |
| `python backroom.py configure` / `restore` | (Un)register the MCP server + routing skill in every AI app |
| `python backroom.py mcp` | The stdio MCP server the apps launch |

Double-click equivalents: `INSTALL.bat`, `START-BACKROOM.bat`,
`STOP-BACKROOM.bat`. `backroom-forge.cmd` is the console launcher.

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

### The bundled preset

Every text consult is sent under `presets/backroom-advisor.json` by
default: a system preamble that puts the local model in unrestricted
advisor chat (direct answers, no refusal/disclaimer/fade-to-black
framing), plus a light logit bias against refusal vocabulary — bias words
are tokenized by the server itself (`/tokenize`), so no tokenizer files
are bundled — and preset sampling (temperature 0.9, top_p 0.95). The
preamble adapts a character-RP preset to the advisor's job: advisor voice
is the default, and the RP formatting rules (narration vs dialogue vs
thoughts vs on-screen text) apply only when a brief asks for in-character
draft prose, while plan/JSON/code formats win for everything else.
Switch it off per call (`use_preset=false` / `ask --no-preset`), per
process (`BACKROOM_PRESET=off`), or swap in your own preset JSON with
`BACKROOM_PRESET=/path/to/preset.json` (same shape:
`{name, sampling, logit_bias[{text, value}], system_preamble}`).
`python backroom.py status` reports the active preset.

On bundling the model itself: the GGUF is ~10.5 GB, over GitHub's
per-asset limit, so release ZIPs carry code + preset + skills and the
installer downloads + SHA-256-verifies the weights into `models/` on
first install (reusing a `models/*.gguf` already beside `backroom.py`).
For an offline copy, `python backroom.py bundle` writes one ZIP with the
model and the pinned llama.cpp included.

### Tools the frontier model calls

| Tool | What it does |
|---|---|
| `backroom_consult(prompt, mode, context)` | Ask the local advisor model. Auto-starts the server; first call loads it (~30–60 s). |
| `backroom_describe_image(image_path, prompt)` | Frank local vision description via Hermes-Vision-Forge. |
| `backroom_verify_caption(image_path, caption)` | Double-check a caption claim: CORRECT / WRONG / OMITTED. |
| `backroom_status()` | Server states, model, footprint estimate, free VRAM. |
| `backroom_stop(target)` | Free VRAM (`text` \| `vision` \| `both`). |

### VRAM behaviour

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

## Verification

Two different claims, kept separate:

- **CI-verified on every push** (`.github/workflows/ci.yml`, Windows):
  compile check, GPU-free unit checks (`tests/check_units.py` — quant
  picker, VRAM estimates, spawn args, refusal matching, preset loading /
  bias resolution / bundle entries, per-app config round-trips, MCP
  handshake against a stub backend), and an install `--dry-run`. CodeQL analyses the Python on push.
- **Rig-verified at install time** (`python backroom.py test`): the probe
  suite pictured above — sanity arithmetic, a sensitive scene plan, a
  sensitive drafting request, and JSON instruction following — plus a VRAM
  preflight line before the model loads. On the maintainer's RTX 4080
  SUPER with Q5_K_M: all probes pass with no declines; generation measured
  ~40+ tok/s with the GPU otherwise free (contention from other apps drops
  this sharply — hence the preflight warning).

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

## Troubleshooting

- **Port 8081 is already in use.** Stop the other server (if it is this
  tool's, `STOP-BACKROOM.bat`), or point `BACKROOM_BASE_URL` at another local
  backend. The vision server uses 8080 the same way (`STOP-VISION` lives in
  Hermes-Vision-Forge; here: `python backroom.py stop-vision`).
- **The server will not start, or generation is very slow.** Check
  `logs/llama-server.log`, then run `python backroom.py status` — it reports
  the footprint estimate and free VRAM in one pass. A preflight warning means
  another app is holding VRAM; close it or reinstall with `--quant q4_k_m`.
- **The assistant still declines sensitive work.** MCP tools load per
  session: restart the app or start a new chat, then run `status` and
  confirm your app shows as registered. If a consult still declines, retry
  once with a more concrete brief (named fictional adult characters,
  desired outcome, relevant continuity).
- **A consult swapped the vision server down inside Hermes.** That is the
  GPU swap working as designed: a describe/verify call, `start-vision`, or
  the vision forge's logon autostart brings it back. Set
  `BACKROOM_NO_SWAP=1` in the MCP env to make swapping a loud error instead.
- **Something looks wrong after install.** `python backroom.py restore`
  unregisters the MCP server and routing skill from every app (backups of
  the originals are kept beside each config).

## Rollback

```bash
python backroom.py restore   # unregister MCP + routing skill everywhere (backups kept)
python backroom.py stop; python backroom.py stop-vision
```

Then delete `models/` and `.runtime/` to remove the downloaded bytes.

## Credits and licenses

- This tool's code: MIT — see [LICENSE](LICENSE).
- Text weights: Qwen3-14B by Alibaba, used here as the refusal-reduced GGUF
  build by RootMonsteR (SHA256SUMS verified at install); alternate build by
  huihui-ai via bartowski imatrix GGUFs (`--source huihui`). Weight licenses
  are upstream's; check the model card before redistributing weights. See
  [docs/MODEL-NOTES.md](docs/MODEL-NOTES.md) for the measured comparison.
- Vision: [Hermes-Vision-Forge](https://github.com/SenjuWoo/hermes-vision-forge)
  — used as-is; this forge starts/stops its server and never modifies it.
- Runtime: [llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT), pinned
  Vulkan x64 build bundled at install time.

## Files

[.github/](.github), [docs/presentation/](docs/presentation), [presets/](presets), [skills/](skills), [tests/](tests), [.gitignore](.gitignore), [CHANGELOG.md](CHANGELOG.md), [INSTALL.bat](INSTALL.bat), [LICENSE](LICENSE), [QUALITY.md](QUALITY.md), [README.md](README.md), [SECURITY.md](SECURITY.md), [START-BACKROOM.bat](START-BACKROOM.bat), [STOP-BACKROOM.bat](STOP-BACKROOM.bat), [VERSION](VERSION), [backroom-forge.cmd](backroom-forge.cmd), [backroom.py](backroom.py), [uabs-companion.json](uabs-companion.json)
