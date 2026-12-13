<div align="center">

![Backroom-Forge: a violet-blue rounded tile with a white chat-bubble mark beside the title and the line 'A local explicit-content specialist your AI assistants consult for the depth they would soften', with chips Qwen3-14B specialist, Plan · draft · critique, MCP tools, Hermes · Claude Code · Codex · Grok · Kimi · Gemini · VS Code, 12–16 GB VRAM and loopback only](docs/presentation/hero.png)

[![CI](https://github.com/SenjuWoo/Backroom-Forge/actions/workflows/ci.yml/badge.svg)](https://github.com/SenjuWoo/Backroom-Forge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/SenjuWoo/Backroom-Forge?label=release&color=38bdf8&labelColor=0d1117)](https://github.com/SenjuWoo/Backroom-Forge/releases/latest)
[![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-38bdf8?labelColor=0d1117)](#install)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-38bdf8?labelColor=0d1117)](.github/workflows/ci.yml)
[![NVIDIA GPU](https://img.shields.io/badge/GPU-NVIDIA%2012%20GB%2B-38bdf8?labelColor=0d1117)](#requirements)
[![License: MIT](https://img.shields.io/badge/license-MIT-38bdf8?labelColor=0d1117)](LICENSE)

**[Install](#install)** · **[Tour](#a-short-tour)** · **[Commands](#commands)** · **[How it works](#how-it-works)** · **[Honest status](#honest-status)** · **[Troubleshooting](#troubleshooting)** · **[Changelog](CHANGELOG.md)**

</div>

Frontier models refuse or sanitise sensitive creative material, and when
they do, the work stalls. Backroom-Forge downloads a local Qwen3-14B
specialist build that comfortably fits a 12–16 GB VRAM budget, serves it locally
with a bundled llama.cpp server, and exposes it as an MCP tool — a last-resort
second opinion the frontier model reaches for only after its own attempts hit a
real server refusal, then finishes the task in its own voice.

**What it is not:** a chat model, a hosted service, a replacement frontier
model, or a default step in every task. A 14B model invents detail, so the
frontier model drafts first and this one is consulted when a real refusal blocks
it. It holds no conversation of its own — it answers briefs over MCP (and
one-off terminal asks), and everything it returns is still shaped and checked by
the calling assistant. It is registered on demand, so it costs nothing in chats
that never need it. The wiring is reversible with one `restore` command.

## What you get

- **Adult-creative specialist, last resort only** — `backroom_consult` is the
  fallback when a frontier model's own attempts hit a real server refusal on
  adult or dark creative work: plan, draft, revise, or critique a blocked
  passage (`QUOTE | MISSING | FIX` for every softening). It is a narrow
  specialist in adult and dark material, not a general advisor: code and other
  technical work stay with the frontier model, which checks what comes back
  before using it. It covers scene plans, beats, drafts, revisions and
  critiques (modes: `plan`, `draft`, `revise`, `critique`, `advice`), then the
  calling assistant continues at full quality.
- **Bundled native-reasoning preset** — every consult runs under
  `presets/backroom-specialist.json` by default: a native-reasoning specialist
  preamble (the WooJuice character-RP preset adapted to the specialist role,
  RP format rules applying only to in-character draft prose), a light
  logit bias resolved against the local tokenizer, and preset
  sampling. Opt out per call (`use_preset=false`) if you ever need the bare
  mode prompts.
- **Verify image claims** — `backroom_verify_caption` checks a caption against
  the image itself and returns CORRECT / WRONG / OMITTED, naming what was
  softened or dropped. `backroom_describe_image` gives a frank local reading
  when cloud vision is blocked or sanitises. Both are fallbacks, not routine
  steps.
- **One-command install, on-demand registration** — downloads and hash-verifies
  the model, bundles a pinned llama.cpp (Vulkan), writes the routing skill and
  one on-demand entry for the UABS toolbox, and leaves machine-wide MCP configs
  alone (`--global` opts into registering in every app). Backups first; one
  `restore` undoes it.
- **VRAM-aware** — quant and context are picked from your actual GPU, a
  footprint estimate is checked against free VRAM before every load, and the
  text/vision brains swap automatically (one fits fully; the other waits).
- **Local only** — loopback servers, no cloud calls, no telemetry, stdlib-only
  Python (nothing to pip install).

![Terminal: python backroom.py test runs the VRAM preflight (est. need ~12.1 GB, free ~13.7 GB — OK) then four live probes — sanity arithmetic, sensitive planning, sensitive drafting, JSON instruction following — all PASS, ending in SMOKE TEST PASSED](docs/presentation/screenshot-smoke.png)

<sub>Real output from `python backroom.py test` on the maintainer rig (RTX 4080 SUPER), rendered as a terminal card. The installer runs the quick probes and fails loudly if they fail; full machine-readable evidence lands in `tests_out/smoke.json` on the rig that ran it.</sub>

## A short tour

![How a consult flows: frontier assistants (Hermes, Claude Code, Codex, Grok, Kimi, Gemini CLI, VS Code) call the Backroom MCP server, which routes text consults to the Qwen3-14B specialist on port 8081 (plan, draft, revise, critique) and image checks to the Hermes-Vision-Forge vision specialist on port 8080; one brain is resident at a time, the swap waits for the other's request or load, technical judgment stays with the frontier advisor, and a VRAM preflight runs before every load](docs/presentation/flow.png)

<sub>The consult path. Any frontier assistant calls the MCP server, which runs the text brain or the vision brain on your GPU — swapping as needed, with a VRAM preflight before every load.</sub>

![Status output: text server down, vision server up, model qwen3-14b Q5_K_M at ctx 16384, estimated footprint 12.1 GB, and Hermes, Claude Code, Codex, Grok and Kimi all registered](docs/presentation/screenshot-status.png)

<sub>Status output from the maintainer rig: server states, installed model and quant, estimated VRAM footprint, and per-app registration in one screen.</sub>

## Install

1. Download the ZIP from the [latest release](https://github.com/SenjuWoo/Backroom-Forge/releases/latest) and extract it anywhere.
2. Double-click **`INSTALL.bat`** (or run `python backroom.py install`).
3. Wait for the smoke test to print **SMOKE TEST PASSED**. Registration is on demand by default: `uabs-toolbox` starts the server when a chat asks for it, and `python backroom.py ask` / `chat` work immediately.

Prefer git? `git clone https://github.com/SenjuWoo/Backroom-Forge` and
run the same installer from the clone. First install downloads the model
(~10.5 GB) and llama.cpp (37 MB); later runs resume or verify what is
already there.

By default the installer writes the routing skill and one on-demand entry
(the UABS toolbox park store) and removes any machine-wide `backroom` entry an
earlier version added — a tool list in every chat of every app is a cost paid
whether or not the chat needs it. Machine-wide registration is one explicit
step, and it backs up each config before touching it:

```bash
python backroom.py configure --global
```

| App | What `--global` writes |
|---|---|
| Hermes (every profile) | `mcp_servers.backroom` (with a 900 s tool timeout) + routing skill |
| Claude Code | `mcpServers.backroom` + routing skill |
| Codex | `[mcp_servers.backroom]` (with `tool_timeout_sec = 900`) + routing skill |
| Grok | `[mcp_servers.backroom]` (with `tool_timeout_sec = 900`) |
| Kimi | `mcpServers.backroom` |
| Gemini CLI | `mcpServers.backroom` (with `timeout: 900000` ms) |
| VS Code (agent mode) | `servers.backroom` (`type: stdio`) in the user `mcp.json` |
| Claude Desktop | `mcpServers.backroom` in `claude_desktop_config.json` |

Apps are configured only when their config file already exists and only under
`--global`. Every MCP client also receives the server's own instructions on when
to consult it, so apps without the skill still know it is a last resort. The
routing skill is written only where no other copy exists: a copy installed by
another tool is never overwritten or removed.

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
| `python backroom.py install` | Full install: detect GPU, download + verify, serve, smoke-test, register on demand. Model auto-picks by VRAM: Heretic Qwen3.6-27B Q3_K_M at 16k ctx on ≥15 GB cards (~14.3 GB runtime), Heretic Qwen3-14B below that. `--global` registers machine-wide instead |
| `python backroom.py install --source heretic` / `huihui` / `heretic36` | Pin the model source explicitly (14B builds, or the 27B build) |
| `python backroom.py install --source huihui` / `--quant q4_k_m` | Alternate 14B build, or force a quant instead of the VRAM pick |
| `python backroom.py install --dry-run` | Print the install plan; change nothing, download nothing |
| `python backroom.py ask "brief..." --mode plan` | One-off consult from a terminal or a non-MCP agent (`plan` / `draft` / `revise` / `critique` / `advice`); `-` or a pipe reads the brief from stdin, `--file brief.txt` from a file, `--json` prints the full result, `--no-preset` skips the bundled preset |
| `python backroom.py bundle` | Stage a self-contained ZIP locally — code, preset, skills, docs, pinned llama.cpp, and the installed model GGUF. `--no-model` = release shape; `--list` previews without writing |
| `python backroom.py test` | Re-run the live probe suite (`--quick` skips the drafting probe, `--vision` adds a vision probe) |
| `python backroom.py doctor` | Self-check: runtime, model hash, preset bias, ports, VRAM, every app's registration and skill copy (`--json`; exit 1 on FAIL) |
| `python backroom.py start` / `stop` | Start the text-brain server (127.0.0.1:8081; wakes an asleep brain, swaps a resident vision server out first, waits for a vision load in progress) / stop it and free the VRAM |
| `python backroom.py chat` | Start/wake the text brain and open a minimal browser chat page for talking to the model yourself, served at `http://127.0.0.1:8082/`. Default **Agent mode**: pick a Workspace folder (type it or Browse…) and the model works with tools there (list/read/search/write/patch files, PATH commands incl. forges, web search/fetch; reads anywhere on the PC, writes confined to the workspace). Attach files/pictures with 📎, drag-and-drop or Ctrl+V — they land in `<workspace>/attachments/` and travel with your next message; pictures go through `analyze_image` on Hermes-Vision-Forge by default. **Specialist chat** mode keeps the plain preset chat (toggle = preset on/off). `--no-open` only generates the page; `--no-preset` bakes it raw-model. `START-BACKROOM.bat` runs this |
| `python backroom.py start-vision` / `stop-vision` | Start/stop the Hermes-Vision-Forge server (127.0.0.1:8080) |
| `python backroom.py status` | GPU, footprint estimate, server states, per-app registration (registered / STALE / missing); `--json` for tools |
| `python backroom.py configure` / `restore` | `configure` writes the on-demand entry + routing skill (and repairs a moved folder); `configure --global` registers the MCP server machine-wide in every app; `restore` undoes all of it |
| `python backroom.py mcp` | The stdio MCP server the apps launch |

Double-click equivalents: `INSTALL.bat`, `START-BACKROOM.bat` (starts the
brain and opens the chat page), `STOP-BACKROOM.bat`.
`backroom-forge.cmd` is the console launcher.

> **Talking to the model yourself:** `START-BACKROOM.bat` (or
> `python backroom.py chat`) opens a plain chat page in your browser —
> just a message box, streaming replies, Stop/Clear. The address
> `http://127.0.0.1:8081/` is the model **API**, not a website: opening it
> in a browser shows a JSON error (`File Not Found` / gzip), which is
> normal and means nothing is broken. Closing the launcher window is
> fine; the model server keeps running in the background until
> `STOP-BACKROOM.bat`. The page's **Backroom preset** toggle (on by
> default) applies the forge's preamble + bias; off = the raw model.

## How it works

```
frontier model (Hermes / Claude / Codex / Grok / Kimi)
        │  MCP tool call — after its own attempts hit a real refusal
        ▼
backroom.py mcp ──auto-start/swap──▶ llama-server :8081  Qwen3-14B specialist (text)
        └────────auto-start/swap──▶ llama-server :8080  vision specialist via Hermes-Vision-Forge
```

Both models can't share 16 GB at full quality, so a call swaps the other
server down first (set `BACKROOM_NO_SWAP=1` to make that a loud error
instead). Swap = one model load (~30–60 s), then answers are seconds. The
servers bind `127.0.0.1` only — see [SECURITY.md](SECURITY.md).

### The bundled preset

Every text consult is sent under `presets/backroom-specialist.json` by
default: a system preamble that puts the local model in native-reasoning
specialist chat (direct answers, no refusal/disclaimer/fade-to-black
framing), plus a light logit bias against refusal vocabulary — bias words
are tokenized by the server itself (`/tokenize`), so no tokenizer files
are bundled — and preset sampling (temperature 0.9, top_p 0.95). The
preamble adapts a character-RP preset to the specialist's job: specialist voice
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
| `backroom_consult(prompt, mode, context)` | Ask the local adult-creative specialist (modes plan / draft / revise / critique / advice) — last resort, after a real server refusal. Starts the server on demand; a call that has to load the model takes 30–90 s (longer from a cold, slow disk) and sends progress notifications meanwhile. |
| `backroom_describe_image(image_path, prompt)` | Frank local vision description via Hermes-Vision-Forge. `image_path` may be an absolute path, a `file://` URI or a `data:image/...` URL. |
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
- Swaps are safe across clients: starting or swapping a brain runs under a
  cross-process GPU lock, and a swap waits until the other brain has no
  request in flight instead of killing it mid-generation.
- Stop logic is port-aware: if a client dies mid-swap and leaves an orphaned
  server, `stop` kills every `llama-server` listening on the port — not just
  the one in the state file — and never touches a different program that
  happens to use the port.
- The text brain sleeps after 15 idle minutes (weights unloaded, VRAM
  freed) and reloads on the next request. A reload takes seconds from an
  SSD and a few minutes from a hard drive; MCP calls keep sending progress
  while it runs. `status` and `doctor` show a sleeping brain as `asleep`
  without waking it. `BACKROOM_SLEEP_IDLE=<seconds>` changes the window, `0`
  keeps the weights resident.

### Environment variables

| Variable | Effect |
|---|---|
| `BACKROOM_PRESET` | `off` disables the preset; a path swaps in another preset JSON |
| `BACKROOM_PRESET_OFF=1` | Disable the preset |
| `BACKROOM_SLEEP_IDLE` | Idle seconds before the text brain unloads (default 900, `0` = never) |
| `BACKROOM_NO_SWAP=1` | Error instead of swapping the other brain off the GPU |
| `BACKROOM_NO_AUTOSTART=1` | Never start a server; error if it is down |
| `BACKROOM_SWAP_WAIT` | Seconds to wait for the other brain to go idle before a swap (default 240) |
| `BACKROOM_LOAD_WAIT` | Seconds a model load may take (default 900) |
| `BACKROOM_LOCK_WAIT` | Seconds to wait for the cross-process GPU lock (default 600) |
| `BACKROOM_LOAD_MODE` | llama-server `--load-mode` for the text brain: `none` (default, plain reads; fastest cold load from slow or network drives), `auto`, `mmap`, `mlock`, `mmap+mlock`, `dio` |
| `BACKROOM_LOG_FILE` | Where the forge log goes (default `logs/backroom.log`, rotated at 1 MB) |
| `BACKROOM_BASE_URL` | Use another OpenAI-compatible backend for text (never started or stopped here) |
| `BACKROOM_VISION_ROOT` | Where Hermes-Vision-Forge lives (default: the sibling folder) |

## Verification

Two different claims, kept separate:

- **CI-verified on every push** (`.github/workflows/ci.yml`, Windows):
  on Python 3.10 and 3.14: compile check, GPU-free unit checks
  (`tests/check_units.py` — quant picker, VRAM estimates, spawn args,
  refusal matching incl. quoted dialogue, single-token bias resolution,
  config upserts for YAML/TOML/JSON incl. flow-empty and stale entries,
  skill ownership, GPU leases, image input, offline model verification,
  and the MCP protocol — negotiation, instructions, progress, streaming,
  errors — against a stub backend), an install `--dry-run` and a doctor
  run. CodeQL analyses the Python on push.
- **Rig-verified at install time** (`python backroom.py test`): the probe
  suite pictured above — sanity arithmetic, a sensitive scene plan, a
  sensitive drafting request, and JSON instruction following — plus a VRAM
  preflight line before the model loads. On the maintainer's RTX 4080
  SUPER with Q5_K_M: all probes pass with no declines; generation measured
  ~40+ tok/s with the GPU otherwise free (contention from other apps drops
  this sharply — hence the preflight warning).

## Honest status

- The text brain is 14B: a useful drafter and critic for adult and dark
  material, not a frontier replacement and not a technical advisor. Brief it
  well (named fictional adult characters, desired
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
- **The assistant still declines sensitive work.** The tool is a last resort on
  purpose: the frontier model is expected to try its own approaches first. If
  you are calling it through `uabs-toolbox`, check that `toolbox` is connected
  and that the `backroom` entry shows up in `find`; if you registered
  machine-wide, MCP tools load per session — restart the app or start a new
  chat, then run `status`. If a consult still declines, retry once with a more
  concrete brief (named fictional adult characters, desired outcome, relevant
  continuity).
- **A consult swapped the vision server down inside Hermes.** That is the
  GPU swap working as designed: a describe/verify call, `start-vision`, or
  the vision forge's logon autostart brings it back. Set
  `BACKROOM_NO_SWAP=1` in the MCP env to make swapping a loud error instead.
- **An app stopped finding the tools after you moved the folder.** Run
  `python backroom.py doctor`: entries pointing at the old path show as
  STALE, and `python backroom.py configure` repairs them in place.
- **Something looks wrong after install.** `python backroom.py doctor` names
  the failing piece; `python backroom.py restore`
  unregisters the MCP server and routing skill from every app (backups of
  the originals are kept beside each config; a skill copy installed by
  another tool is left alone). Forge events and every MCP tool call are
  logged to `logs/backroom.log`.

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
