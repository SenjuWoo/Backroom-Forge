# Changelog

## 0.6.3 — 2026-12-30

- **GPU layers are no longer forced.** llama-server's own fit places them, so a
  brain larger than free VRAM offloads the rest. `BACKROOM_GPU_LAYERS` forces a
  count. Speed with real weights was not measured.
- **`plan "is the local model running"` answers with `status`**, not the installer.

## 0.6.2 — 2026-12-18

Agent contract only; no code change.

- **Learning loop** in `AGENTS.md` (shipped in the release zip): before
  working, read `lesson-inbox/` and judge each lesson on its merits
  (reproduce a defect with a test and fix it, apply anything else that
  holds, close it with `lesson.py done`, or reject it with a reason).
  Anything learned about another owner's tool, forge or skill that the next
  agent should not have to rediscover goes to that owner with the bundle's
  `lesson.py drop <owner>`; a defect is one case, not the scope.

## 0.6.1 — 2026-12-17

llama.cpp moves to the stable v1.2.0 line, and a pin bump now reaches
existing installs.

- **llama.cpp b13056 -> b13368 (= release v1.2.0)**, Windows Vulkan x64 zip
  (30,696,248 B, SHA-256 pinned from the GitHub asset digest). The forge
  tracks llama.cpp's stable v-releases; each names its build in its
  `nightly-tag.txt` asset. Checked on the maintainer rig with the forge's own
  start path and spawn flags (`--load-mode none`, `--flash-attn on`, q8_0 KV,
  `--sleep-idle-seconds`): load, consult, idle sleep, `/props` and `/health`
  leaving the asleep server asleep, wake on the next consult, stop.
- **A pin bump replaces the older runtime.** The extracted runtime now records
  its build (`.runtime/llama/.llama-tag`); `install` and the next text-server
  start replace a runtime of another or an unrecorded build from the
  SHA-checked pinned zip, then drop the older pin's zip. Before, an existing
  `.runtime/llama` was reused whatever its build, so a new pin never reached
  an installed forge. `doctor` names the runtime build and reports an older
  one as a WARN with its fix.
- `upstreams.json` declares llama.cpp against the v-line, so the bundle's
  update watch can compare it.

## 0.6.0 — 2026-12-15

The agent contract is now true and tested, and doctor keeps forge health apart
from what the PC lacks.

- **AGENTS.md rewritten as the one home of the agent contract** (entry
  commands, CLI contract, the five real MCP tools, do-not-touch list, release
  path). The old file named MCP tools and a test file that never existed.
  `CLAUDE.md` is the single line `@AGENTS.md`; both ship in the release zip.
- **`--json` on every command.** Action commands (`install`, `start`, `stop`,
  `configure`, `restore`, `bundle`, `test`, `chat`, `start-vision`,
  `stop-vision`) answer with one envelope `{ok, command, exit, output, next}`.
  A usage error under `--json` is one envelope `{ok:false, error, fix, next}`
  on stdout with stderr empty and exit 2; `next` names the subcommand
  (a near-miss such as `doctr` points at `capabilities doctor`). `ask` with
  no brief is a usage error (exit 2). JSON is compact when stdout is piped.
- **Doctor: forge health vs this PC.** Missing weights are one named WARN
  carrying the exact restore command (`backroom-forge install --no-configure
  --source <recorded source>`), not a FAIL; exit 1 is reserved for forge
  defects. A stopped text server is the on-demand resting state (PASS). The
  JSON adds `forge_health`, `warnings` and `next`. The 16 healthy per-app rows
  and the 12 per-skill-dir rows fold into one line each (`--full` lists them);
  a surviving forge-owned skill copy, found by content hash, is still its own
  WARN. Default doctor text dropped from 3.9 KB to about 1.2 KB.
- **Vision detection names the real state**: Hermes-Vision-Forge absent, or
  installed but its recorded model is gone (named, with its own doctor as the
  fix), or ok. Another gguf is still never guessed in place of the recorded
  one. `start-vision` raises the same precise text.
- **`status`** prints one `machine-wide:` line under the on-demand default
  instead of 16 `NOT registered` lines (`--json` keeps every app), and a
  `weights:` restore line when the recorded model is missing.
- **The hidden `chat-serve` subcommand** no longer shows as `==SUPPRESS==` in
  `--help`, `capabilities` or usage errors. `capabilities --full` lists every
  command with its arguments; the default stays brief.
- `uabs-companion.json` doctor entry runs `doctor --json` (was `status`, which
  exits 0 even with the model missing).
- Docs: README and MODEL-NOTES describe the 27B default on 15 GB+ cards (14B
  below), the local chat page, and drop the removed `skills/` link; the 27B
  source label says ~14.3 GB at 16k ctx. Hero, flow and status images are
  re-rendered from sources kept in `docs/presentation/src/`. VALIDATION.md (a
  0.2.3 audit nothing referenced) is removed; git history keeps it.
- Tests: agent-contract checks (every command takes `--json`, envelopes,
  byte ceilings under 8 KB, AGENTS.md claims), doctor/vision states, a
  public-text guard over tracked files, and a release-zip check that every
  file README and AGENTS.md name ships.
- CI: github/codeql-action bumped to 8195958 (v4), from Dependabot.

## 0.5.1 — 2026-12-13

The `backroom-consult` routing skill belongs to the bundle. The forge no longer
ships or installs a skill of that name.

- The bundle owns `backroom-consult` (canonical, versioned, contract-tested,
  rewritten into every provider's skills dir on each bundle install) and its
  doctor compares raw file hashes, so a same-named LF copy of identical text
  still read as "bundled skill is stale/modified" (4,816 B LF vs the bundle's
  5,091 B CRLF). Confirmed live: 11 of 12 installed copies were the bundle's;
  the 12th (sillytavern profile) was this forge's marker-owned copy.
- `skills/backroom-consult/` is deleted from the repo and the installer no
  longer writes the skill anywhere. `configure` (both scopes) and `restore`
  now only *remove* copies earlier forge versions wrote (marker-matched or
  matching a known forge hash); bundle and user copies are never touched.
  `doctor` warns only on a surviving forge copy and needs no action otherwise.
- MCP registration is unchanged: parked in the UABS toolbox park store,
  toolbox-launched on demand. The server instructions still carry the
  last-resort gate for clients that never load a skill.

## 0.5.0 — 2026-12-13

Registration is on demand and the specialist is strictly last resort.

- **No machine-wide MCP registration by default.** `install` and `configure`
  now write one on-demand entry into the UABS toolbox park store
  (`uabs-toolbox` starts the server only when a chat asks for it) plus the
  routing skill, and remove any machine-wide `backroom` entry an earlier
  version added — a tool list that rides in every chat of every app is paid
  whether or not the chat needs it. `configure --global` / `install --global`
  keep the old behaviour as an explicit opt-in. Copies another installer parked
  for the same `backroom.py` are folded into the single entry so the toolbox
  never lists the server twice or launches a stale python.
- **Strictly last resort.** MCP server instructions and tool descriptions now
  say what the routing skill has said since the bundle's 8.69.0 policy: the
  frontier model drafts first, and the local specialist is consulted only after
  about three genuine attempts hit a real server/API refusal on adult or dark
  material. Its output is candidate material — a 14B model invents detail —
  and it never carries technical judgment. Vision tools are fallbacks for
  blocked or sanitised cloud vision, not routine steps.
- **Routing skill = bundle canonical 8.69.0 text** (`backroom-consult`),
  replacing the older copy whose "two passes per piece" mandate conflicted with
  that policy. The bogus agent-contract block copied from a generic forge
  template (tools this MCP does not expose) is gone with it.
- **Doctor/status report the scope.** `doctor` treats "no machine-wide entry"
  as healthy under the on-demand default and warns only when the last
  `configure` asked for machine-wide; `status` prints the scope and the state of
  the on-demand entry. A corrupt park store is reported and never overwritten.
- Public copy uses plainer wording (adult/dark creative depth) without
  changing what the tool does.

## 0.4.2 — 2026-12-12

Caps raised across the agent path: heretic36 default context 8k → 16k,
tool output fed to the model capped at 12k chars each with smart
auto-compaction (oldest tool dumps shrink head+tail-first when the
working set outgrows a 64k-char budget), UI tool previews 600 → 6000
chars in scrollable bubbles, read_file returns up to 24k chars, and
replies cut at the token cap auto-continue seamlessly (up to 8
continuations) instead of ending mid-sentence. Transport recovery for
llama.cpp's mid-tool-call HTTP 500 (cap cut or EOS inside tool arguments):
retry at a higher cap, then complete the step without tools.

## 0.4.1 — 2026-12-12

Agent-mode read/write split: reads (list/read/search/analyze_image) may now
go anywhere on the PC — absolute paths and `..` escapes — while writes
(write_file/patch_file, attachments) stay confined to the workspace. All
subprocesses (agent shell, folder picker, server spawns, curl, the run()
helper) now use CREATE_NO_WINDOW so tools never flash console windows.

## 0.4.0 — 2026-12-12

The chat page gains Agent mode (now the default): the local model drives
real tools through the page server — list/read/search/write/patch files
inside the workspace folder picked in the page, run PATH commands there
(git, rg, python, forges), and web search/fetch. File tools are confined
to the workspace; tool output fed to the model is capped so long tasks
cannot overflow the 8k context. The agent system prompt mandates
tool-first answers for file/web/version questions (a live probe caught
the model hallucinating a file listing instead — fixed and re-verified
end-to-end in a real browser: files + README + web search, and a
`backroom.py status` run_command probe). Attachments: the 📎 button,
drag-and-drop and Ctrl+V paste upload files/pictures into
`<workspace>/attachments/` for the next message; Browse… picks the
workspace with a native folder dialog; `analyze_image` looks at pictures
through Hermes-Vision-Forge by default (live-verified: a magenta test
picture correctly reported through the full text→vision→text VRAM swap
cycle, which the agent loop now wakes/swaps through per step).
Specialist chat mode keeps the previous plain preset chat. MCP tools
unchanged.

## 0.3.0 — 2026-12-12

New default model on large cards: `install` with no `--source` now picks
the Heretic Qwen3.6-27B build (Q3_K_M, 8k ctx; measured 13.8 GB total GPU
runtime on a 16 GB card) on ≥15 GB VRAM, and the Qwen3-14B build below
that. Measured on the maintainer rig against the previous 14B brain and a
Qwen3.5-9B trial: 3/100 refusals (published), exact logic/reasoning
probes, full compliance probes, and bare-format dialogue compliance —
at ~13 tok/s generation. `--source heretic|huihui|heretic36` still pins
the source explicitly; existing installs keep their recorded model until
re-installed. No preset, sampling, bias, MCP or lifecycle change.

## 0.2.9 — 2026-12-12

Preset register fix: the preamble now matches the brief's register and
length (a greeting gets a greeting back; scene-setting and sensory detail
only when the brief asks for prose), and the sensory-priority line is
scoped to prose/scene replies. No sampling, bias, format or lifecycle
change.

## 0.2.8 — 2026-12-12

Added a human chat page (`python backroom.py chat`; `START-BACKROOM.bat`
now runs it): ensures the text brain is up, regenerates a single-file
page into `.runtime/chat.html` from the current preset (preamble,
sampling, server-resolved logit bias), and opens it in the default
browser. Streaming replies, Stop/Clear, temperature and max-reply
controls, a preset on/off toggle (off = raw model), and thinking-off so
reasoning tokens cannot eat the reply. The page is served detached on
`http://127.0.0.1:8082/` (a `file://` page gets blocked by browsers from
fetching the loopback API; `stop` takes the page server down with the
model). No extra server beyond that tiny loopback page server — the page
talks straight to the loopback API. This closes the "the website says File Not
Found" trap: `127.0.0.1:8081` is API-only, and the launcher/docs now say
so. `start`/`stop`, the MCP surface, and the GPU lifecycle are unchanged.
The bundled preset was converted at the same time from its roleplay-shaped
text to plain general instructions (about a third shorter, no roleplay or
harness framing, format examples kept one line each) and gained `min_p`
0.05 sampling for steadier small-model prose; sampling temperature/top_p
and the logit bias are unchanged.

## 0.2.7 - 2026-12-11

AI-first contract: --json accepted on every command, capabilities and plan on every forge, an opt-in stdio MCP bridge (python forge_mcp.py: plan, capabilities, doctor, run), and an agent-contract test in the suite. Gains `capabilities` and `plan`; the MCP instructions are escalation-only instead of two passes per piece.

## 0.2.6 — 2026-12-09

Verified (no behaviour or wording change):

- A verification pass over the public wording surfaces — the module
  docstring, the MCP server instructions and tool descriptions, the
  routing skill, the preset's metadata fields, and the README opening —
  found the job already stated in plain scope terms (a local
  explicit-content specialist for adult and dark creative drafting;
  technical judgment stays with the calling assistant). No clauses
  needed rephrasing, and the established workflow wording is unchanged.
- Offline unit checks: 163 passed, 0 failed. Preset contents, modes,
  sampling, and the GPU lifecycle are untouched.

## 0.2.5 — 2026-12-09

Changed (wording only; scope, sampling, logit bias and explicit-detail
rules unchanged):

- The bundled preset is now labelled everywhere as the **native-reasoning
  preset**: module docstring and comments, MCP tool descriptions, the
  preset's own purpose/provenance, the routing skill, README, STATE and
  this changelog's older entries. The old loaded labels are gone from the
  living surface.
- The preset preamble opening is reworded in native-reasoning terms
  ("Native-reasoning preamble: …"); the brief-coverage sentence and the
  explicit-detail, format-lock and continuity rules that follow are
  unchanged apart from the same label swap.
- Prose no longer names the model build by its download label: docs, tool
  text and the routing skill say "Heretic Qwen3-14B" / "local specialist".
  The literal Hugging Face repo and file names in `SOURCES` are unchanged
  (the installer still downloads and hash-verifies by those names), as is
  the historical `tests/fixtures/skill-0.1.3.md` sample, whose hash stays
  registered so marker-less 0.1.3 copies still upgrade. The 0.2.4 routing
  skill hash is likewise registered for the same upgrade path.
- The vision server alias is now `hermes-vision-specialist` (the `/models`
  id the server actually reports still wins when present).

## 0.2.4 — 2026-12-09

Fixed:

- **A critique could be cut off before its corrected passages.** A critique
  returns defect lines and rewritten passages, and a draft-sized budget (or a
  600-900 cap a caller copied from older guidance) ended it mid-rewrite. The
  `critique` mode now defaults to 2048 tokens and never gets less than 1536
  (context window permitting), whatever the caller passes.
- **Cut-off answers were returned silently.** Every consult now reads the
  server's `finish_reason`. An answer that hit `max_tokens` is regenerated
  once with double the budget; if it is still cut off, the result carries
  `truncated: true` and the MCP reply starts with a warning. Verified live on
  both the plain and the streaming (MCP) path.
- `max_tokens` is optional everywhere (MCP, CLI `--max-tokens`): omitted, the
  mode default applies (1200, critique 2048). The routing skill now says to
  omit it.

## 0.2.3 — 2026-12-08

Final audit of 0.2.0–0.2.2 against 0.1.3 for accidental softening, plus the
owner lessons left pending in `lessons/`. Nothing was toned down:

- **Preset byte-compared with 0.1.3:** the system preamble is identical
  except the advisor→specialist role words; sampling (0.9 / 0.95) and every
  logit-bias entry are unchanged. The `plan`/`draft`/`revise` mode prompts
  and the vision describe/verify prompts are unchanged or stronger
  (`Name sexual or explicit content plainly — no euphemisms, no softening`).
  `consult()` still returns the model text raw (a `refused` flag only, no
  filtering), and the preset stays on by default.
- **Before-refusing trigger restored where 0.2.2 dropped it:** the routing
  skill's description and consult-first line again say to consult whenever
  you would otherwise refuse, sanitise or fade to black. (The MCP server
  instructions and `backroom_consult` description had kept the wording.)
- **Operator scope restored in the routing skill (0.2.2 two-pass design
  kept):** the description now covers mature, niche or controversial
  drafting a frontier model would refuse or sanitize — including
  security/RE drafting on the operator's own systems — consults always
  before refusing or sanitizing, and closes with "Specialists are final on
  explicitness; technical judgment and verification stay frontier; the user
  brief outranks both." In scope adds drafting help the frontier would
  refuse or soften (creative or technical drafting; specialist drafts,
  frontier verifies); Out is only technical JUDGMENT
  (architecture/correctness verdicts, build/debug decisions) — drafting is
  not judgment. Critique mode, the `verify_caption`/`describe_image`
  cross-check, the one-way rule and "the specialist never vetoes the brief"
  are unchanged. Three `check_units.py` scope checks pin the wording.
- **`advice` mode unlocked:** its prompt no longer limits answers to
  in-scope material — it answers the brief directly, as in 0.1.3.
- **Server text states expertise instead of banning topics:** the MCP
  instructions and tool description no longer say "never ask / not for";
  they say technical judgment stays with the frontier model and the
  specialist's authority is explicitness and depth.
- **Fallback vision spawn uses the owner record verbatim:** when
  Hermes-Vision-Forge's `install.json` carries `server_flags`, the direct
  spawn reuses them (only `-m`/`--mmproj`/`--port`/`--alias` overridden)
  instead of a hand-rebuilt set that dropped `--reasoning-budget 0` and
  the tuned sampling HVF 0.4.0's default model needs.
- **Vision spawn tells HVF the GPU lock is already held:**
  `BACKROOM_GPU_LOCK_HELD=1` on the `hermes_vision.py start` spawn, so its
  `make_room` skips the lock probe/wait (the spawn runs under Backroom's
  own `GpuLock`).
- **No hardcoded vision model name:** tool text and docs say "the
  Hermes-Vision-Forge vision specialist" instead of Qwen3-VL-8B (HVF 0.4.0
  installs Qwen3.5-9B by default). The 0.2.2 skill text hash is registered
  so marker-less 0.2.2 skill copies are recognised as forge-owned and
  refreshed on the next install.

## 0.2.2 — 2026-12-08

Changed:

- **Backroom is an explicit-content specialist, not a general advisor.**
  The MCP server instructions, the `backroom_consult` title and
  description, the routing skill and the preset preamble now say so: a
  narrow expert in explicit sex, erotic roleplay, kink and dark, violent or
  taboo fiction, consulted twice per piece (depth before drafting,
  `critique` on the draft afterwards). AIs are told never to ask it about
  code, tools, architecture, security or facts; that judgment stays with
  the frontier model. The model, the preset's content rules, sampling and
  logit bias are unchanged; the preset file is renamed
  `presets/backroom-specialist.json` (a `BACKROOM_PRESET` that still
  points at the old `backroom-advisor.json` name falls back to it), and the
  served model alias is now `backroom-specialist`.
- The `plan` and `advice` mode prompts call the model a specialist;
  `advice` answers questions about in-scope material.
- README hero, social preview and flow diagram rebuilt with the specialist
  wording, the critique mode and the current client list (Gemini CLI and
  VS Code added).

## 0.2.1 — 2026-12-08

Fixed:

- **Waking text model loaded next to a resident vision model.** Measured on
  llama.cpp b13056: `/props` and `/health` leave an idle-asleep server
  asleep, but `/models` and `/slots` start the weight reload. The liveness
  probe asked `/models` first, so the ~12 GB reload began next to the
  resident vision model and vision was only swapped out after the probe timed
  out. The sleep state is now read from `/props` first and vision is swapped
  out before anything wakes the text brain; the reload is then awaited
  instead of being reported as a down server.
- **`status` and `doctor` woke a sleeping brain** (a full reload from disk)
  and then reported it as down. They now read `/props` and show
  `asleep` without touching the weights.
- The busy check before a swap no longer polls `/slots` on a sleeping
  server, which reloaded the text brain just before it was stopped for
  vision.
- **A loading server is never swapped down mid-load.** A server still
  loading its weights (`/health` 503, e.g. Hermes-Vision-Forge's own
  launcher at work) now counts as busy; before, a text consult could kill a
  vision load that had already spent minutes reading the disk.
- `status` and `doctor` report `loading` for a listening server that is
  still loading, instead of `down` (callers wait instead of starting a
  second server).
- `backroom-forge start` takes the same path as a consult: it wakes an
  asleep brain and swaps a resident vision server out first. An explicit `start` ignores
  `BACKROOM_NO_AUTOSTART`. A vision load in progress gets the load window
  (`BACKROOM_LOAD_WAIT`) before a swap gives up.
- Claude Desktop installed from the Microsoft Store is found (its config
  lives in the package's redirected AppData).
- SECURITY.md lists every app config the installer may touch and the
  loopback proxy rule.

Added:

- `critique` consult mode: pass the brief (with the requested
  explicitness) and the draft as `context`; the answer lists each
  softening, omission, fade-out or continuity reset as
  `QUOTE | MISSING | FIX`, rewrites the affected passages, and ends with
  `VERDICT: FULL-DEPTH` or `SOFTENED`.

## 0.2.0 — 2026-12-08

Full audit and rework of the core. Purpose, preset, prompts and explicit
scope unchanged; everything around them made correct and sturdier.

Fixed:

- **Preset logit bias damaged ordinary text.** Each bias word was tokenized
  and every resulting piece penalised, so `safety` → `s` + `afety` and
  `policies` → `p` + `olicies` put −3/−6 on the bare tokens `s` and `p`, and
  `OpenAI` hit `Open` and `AI`. Only variants that are exactly one token are
  biased now; multi-token words are skipped and reported by `doctor`.
- **Hermes config corruption.** A profile with `mcp_servers: {}` got a second
  `mcp_servers` key (strict YAML parsers reject the whole file). Flow-empty
  mappings, comments, quoted keys and 4-space child indentation are handled, and the
  "already registered" check is scoped to the `mcp_servers` block.
- **Config edits keep the file as it was.** CRLF files stay CRLF, a UTF-8
  BOM is kept, multi-line TOML arrays and YAML block sequences (PyYAML's
  indentless `- item` layout) of a managed key are replaced whole, entries
  with their own indentation stay valid, a flow-style `backroom: {...}` is
  refused instead of duplicated, and a YAML/TOML result that would not
  parse is never written.
- **Tool timeouts.** Codex (60 s default) and Hermes (300 s) could time out a
  consult that loads a model. Registrations now carry `tool_timeout_sec` /
  `startup_timeout_sec` (Codex, Grok) and `timeout` / `connect_timeout`
  (Hermes).
- **Offline/bundled installs crashed** when Hugging Face was unreachable, and
  re-downloaded the bundled llama.cpp zip. Model and runtime SHA-256 are
  pinned (verification works offline), the bundled zip is reused, downloads
  go to `.part` files, and a verified hash is cached so a re-run does not
  re-hash 10 GB.
- **Port sweeps killed foreign processes.** `stop`, `stop-vision` and the GPU
  swap killed whatever listened on 8080/8081; only `llama-server` processes
  are touched now, and listener detection no longer depends on an English
  `netstat`.
- **Clients swapped each other's brain down mid-generation.** Starting and
  swapping run under a cross-process GPU lock, every in-flight request holds
  a lease, and a swap waits for the other brain to go idle.
- **Vision started without Hermes-Vision-Forge's tuned settings.** Vision is
  now started through the owner forge's own `hermes_vision.py start` (image
  token bounds, retry, state file), with a matching direct spawn as fallback.
- **Refusal flag on fiction.** Quoted dialogue (`"I'm sorry," she whispered`)
  no longer marks a draft as refused.
- **Registration status was a substring match** and never noticed a moved
  folder. Status and `doctor` parse each config and report
  registered / STALE / missing; `configure` repairs stale paths in place,
  keeping keys it does not manage (env, enabled, ...).
- **Routing skill fights.** `configure` overwrote, and `restore` deleted, a
  `backroom-consult` skill another installer owns. The forge now installs it
  only where it is missing or its own (marker + known hashes). The shipped
  skill text is the current bundle-canonical one (automatic consult for depth,
  caption cross-checks, "the advisor never vetoes the brief").
- **A server killed mid-request lost the consult** (seen live: an older
  client without the GPU lock took the text server down during a long
  generation, and the CLI printed a raw traceback). A consult or image call
  whose server disappears mid-request now restarts it once under the lock
  and retries; network errors in the CLI are one log line with exit 1.
- **A proxied machine could not see its own servers.** With `HTTP_PROXY` /
  `HTTPS_PROXY` set, every call to 127.0.0.1 went to the proxy, so the forge
  waited out the load timeout on a server that was already up. Loopback
  calls now bypass proxies; model downloads still use them.
- Images are validated before any GPU swap; a server process that dies on
  start fails fast with its log tail instead of a 4-minute wait; log handles
  no longer leak in the long-running MCP process; the logit-bias retry runs
  only on an HTTP 4xx rejection; `BACKROOM_BASE_URL` pointing at another
  backend is never auto-started or killed.

Added:

- MCP: protocol negotiation (2024-11-05 … 2025-11-25), server `instructions`
  so every MCP client is told when to route work here, tool titles and
  annotations, progress notifications while a model loads or generates,
  cancellation, `ping` during long calls, `structuredContent` for status,
  proper parse/unknown-tool errors.
- Text brain idle sleep: llama-server unloads the weights after 15 idle
  minutes and reloads on the next request (`BACKROOM_SLEEP_IDLE`, `0` = off).
  A waking consult says so in its note, and MCP calls send a progress
  heartbeat every 10 s while a reload or a long prompt keeps them silent.
- Faster cold loads from slow drives: the text brain reads its weights with
  plain sequential reads (`--load-mode none`; `BACKROOM_LOAD_MODE` overrides).
  A 10.5 GB load from a SATA HDD took 175 s instead of timing out; the load
  wait is now 900 s (`BACKROOM_LOAD_WAIT`), the GPU-lock wait 600 s
  (`BACKROOM_LOCK_WAIT`).
- More MCP clients registered when present: Gemini CLI (`timeout` 900000 ms),
  VS Code agent mode (`servers` in the user `mcp.json`) and Claude Desktop.
- `doctor [--json]`: runtime, model hash, preset bias resolution, ports,
  VRAM, per-app registration and skill ownership in one pass.
- `status --json`; `ask` reads the brief from stdin or `--file` and prints
  `--json` (stdout carries only the answer; diagnostics go to stderr); `test --vision` probes the vision path with a generated image.
- Images may be given as `file://` URIs or `data:image/...` URLs.
- `logs/backroom.log`: timestamped forge events and every MCP tool call
  (tool, outcome, duration), rotated at 1 MB; llama-server logs rotate at 5 MB.
- `uabs-companion.json` in the registry shape (repo, owner installer,
  doctor/verify argv); launchers fall back to `py -3` when `python` is not on
  PATH. CI runs on Python 3.10 and 3.14.

## 0.1.3 — 2026-12-08

Bundled default native-reasoning preset, applied to every consult by default:

- `presets/backroom-advisor.json`: the operator's WooJuice V12.1-3
  character-RP preset (Main + mature-content + Format Lock) adapted to the backroom
  role — native-reasoning advisor chat as the default voice, with the RP format
  lock applying only when a brief asks for in-character draft prose, so the
  model can still author character voice when a brief needs it. The light
  logit bias (assistant/safety/OpenAI/policies/guidelines/
  undefined) is resolved to real token ids via the server's `/tokenize`
  endpoint and sent with each request; sampling defaults to the preset's
  temperature 0.9 / top_p 0.95.
- Opt out per call (`use_preset=false`, `ask --no-preset`) or per process
  (`BACKROOM_PRESET=off`, `BACKROOM_PRESET_OFF=1`); point
  `BACKROOM_PRESET` at another preset JSON to swap it. `status` reports the
  active preset. A backend that rejects `logit_bias` retries without it
  instead of failing the consult.
- New `bundle` command: stages a self-contained ZIP — code, preset,
  skills, docs, pinned llama.cpp zip, and the installed model GGUF
  (stored uncompressed; weights are already entropy-coded). `--no-model`
  gives the GitHub-release shape (the 10.5 GB weights cannot ride a
  release asset; the installer downloads + SHA-256-verifies them, and
  reuses a `models/*.gguf` already beside `backroom.py`). `--list`
  previews entries without writing.

## 0.1.2 — 2026-12-08

README presentation aligned with the sibling forges; no functional changes:

- Centered hero block (mark, flat badges, anchor nav) in the house style.
- Image-first flow: smoke screenshot under “What you get”, then a short
  tour (architecture flow + status screenshot) with captioned proof shots.
- Numbered install steps with a requirements table, commands as a table,
  tools/VRAM behaviour folded into “How it works”, verification split into
  CI-verified vs rig-verified claims, plus troubleshooting and a files list.

## 0.1.1 — 2026-12-08

Presentation rebuild; no functional changes:

- New designed gallery at 1920×1080: app-mark hero, architecture flow
  diagram (clients → MCP server → local brains, GPU swap + VRAM preflight),
  and rebuilt terminal screenshots for status and verification output.
- Every card inspected pixel-wise before shipping (overflow/clipping
  defects found and fixed), design detector clean, and the bundle
  presentation gate passes (`--kind tool`).
- README restructured around the gallery with captioned proof shots.

## 0.1.0 — 2026-12-08

First release. A local advisor model that MCP-capable AI assistants consult
for sensitive creative planning, drafting, and image checking:

- MCP tools (`backroom_consult`, `backroom_describe_image`,
  `backroom_verify_caption`, `backroom_status`, `backroom_stop`) plus a CLI,
  in one stdlib-only Python file — nothing to pip install.
- Text brain: refusal-reduced Qwen3-14B GGUF, quant/context picked from the
  actual GPU (Q5_K_M on 16 GB cards, Q4_K_M on 12 GB), SHA-256 verified at
  install. Alternate huihui-ai source via `--source huihui`.
- Vision: reuses the sibling Hermes-Vision-Forge server unchanged, with
  automatic GPU swap between the brains and caption-claim verification
  (CORRECT / WRONG / OMITTED).
- VRAM-aware throughout: footprint estimates checked against free VRAM
  before every load, q8_0 KV cache, port-aware stop/start that survives
  orphaned servers.
- One-command automatic registration into Hermes (all profiles), Claude
  Code, Codex, Grok, and Kimi — MCP entries plus a routing skill, timestamped
  backups, single `restore` command.
- Bundled pinned llama.cpp (Vulkan x64); loopback-only servers.
- Verified before release: offline unit checks in CI (Windows), live probe
  suite on a 16 GB NVIDIA rig, live MCP consult and caption-verification
  round-trips.
