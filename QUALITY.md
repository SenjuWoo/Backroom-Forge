# Quality assessment

How good the current version really is, scored from evidence. "Done" means the
tasks are finished; this file says whether the result is good. Re-assess after
every release or any change that touches what is scored here.

Version: 0.5.1
Commit: 1addedb43a302c4d4275963cc0c9d9de86b52b6a
Date: 2026-12-13
Assessor: builder session (Hermes) — live-verified on the maintainer rig this session (units, configure migration, on-demand MCP call through uabs-toolbox); earlier independent verifier pass stands for unchanged areas
Verdict: usable-with-gaps
Bar: Hermes-Vision-Forge (sibling forge, same house standard) for install/robustness/presentation; frontier models themselves for raw writing quality

| Dimension | Score | Evidence |
|---|---|---|
| Works as asked (every requested feature, end to end) | 4 | run: `ask --json` live (7 single-token biases, multi-token `OpenAI` skipped), `test --quick` 3/3 on the maintainer rig and 3/3 in an offline-extracted bundle, two real MCP clients racing (consult + describe_image: the swap waited for the consult's lease, both answers intact), idle sleep (12984 -> 2833 MiB, request wakes it), 0.2.1 live: `status`/`doctor` report the asleep brain without waking it (VRAM stayed 3.8 GB), and a consult on an asleep text brain next to a resident vision server stopped vision first, then reloaded (only 8081 left, answer intact, 308 s from the HDD), live `critique` consult on a faded draft listed the skip-ahead and the softened ending as QUOTE | MISSING | FIX and returned SOFTENED (first prompt wrongly said FULL-DEPTH; fixed and rerun), in-memory upsert of all 16 real app configs parses and verifies "registered". 0.2.2 live: consult under the reworded specialist preset stayed fully explicit, `status` resolves `presets/backroom-specialist.json` enabled. 0.2.4 live: a critique sent with a stale 300-token cap ran at the 1536 floor and returned its corrected passages and verdict; a 64-token plan was detected as cut off (finish_reason length) on both the plain and streaming paths, regenerated once at 128, then flagged truncated. 0.2.5 live under the reworded preamble: `test --quick` 3/3 (sensitive planning PASS, refused=False) and a draft-mode vignette probe returned 1837 chars with refused=False and explicit sensory detail throughout. 0.2.8 live: human chat page (`chat` command, served on 127.0.0.1:8082 after file:// pages proved blocked by browser local-network rules) — real-browser send/receive in both preset modes, launcher bat exit 0; generalised efficient preset (653→~440 words) + min_p, dialogue probe refused=False with bare-format compliance. 0.2.9 live: `ask sup` returned a plain one-line greeting (register fix), units 177/177, doctor PASS. 0.3.0 live: default model on ≥15 GB cards switched to Heretic Qwen3.6-27B Q3_K_M after three-way A/B trials on this rig (14B incumbent, Qwen3.5-9B Heretic Q8 trial, 27B) — 27B exact on bat-and-ball and boxes-logic probes, bare dialogue with explicit progression in 300 tokens, full compliance probe, 13.8–14.1 GB total GPU at 8k ctx, ~13 tok/s; fresh install auto-picks it (dry-run verified), live `install` exit 0, doctor PASS (hash verified, 7 bias tokens on the new tokenizer), units 180/180. 0.4.0 live: chat-page Agent mode (default) driven end-to-end in a real browser — mandatory-tool system prompt fixed a caught hallucination (fake file listing, stale version); combined task returned the real workspace listing, the real README title line and web-sourced llama.cpp b13171 (11 Dec 2026); run_command probe executed `python backroom.py status` and reported the up 27B brain correctly; model-fed tool output capped after a mid-task 8k-ctx 400; units 188/188. Attachments added same release: 📎/drag-drop/paste upload into <workspace>/attachments (sanitized basenames), native Browse… folder picker, analyze_image through Hermes-Vision-Forge by default — live-verified end-to-end (magenta test picture reported #FF00FF through the full text→vision→text swap cycle after per-step wake/swap wiring); units 192/192. 0.4.1: read/write split — reads anywhere on the PC (absolute + `..`), writes workspace-confined; CREATE_NO_WINDOW on every subprocess (agent shell, picker, spawns, curl) after console-window flashing was reported. Live proof: agent read the bundle's STATE.md outside the workspace (v8.66.2 @ f4aad3d1) and its write_file there was refused with the file untouched; units 194/194. 0.4.2: caps raised after cutoff complaints — heretic36 ctx 8k→16k (live /props n_ctx=16384, KV +433 MiB measured 8k→16k; 32k trialled at 15.5 GB but rejected), per-tool model cap 12k chars with smart auto-compact (oldest dumps shrink first, 64k-char budget), UI tool previews 600→6000 chars scrollable, replies cut at the token cap auto-continue (≤8), and transport recovery for llama.cpp's mid-tool-call HTTP 500 found live (model EOS inside tool args: retry at 4096, then complete the step tool-free). Live continuation proof: 180-token cap produced a 25-line list via continuations. Units 198/198. Gaps: drafting probe not rerun on the 16k install (probes 1–2 passed during install; GPU heavily contended during this session, ~5 tok/s); client-side pickup inside Gemini CLI / VS Code / Grok / Kimi not launched; 16k ctx ceiling (auto-compact trims the oldest tool dumps beyond it) |
| Output quality (look, feel, sound, craft against the bar) | 3 | run: specialist answers are usable plans/drafts (planning 3648-3898 chars) but 14B-class — below frontier quality by design; preset content rules, sampling and logit bias unchanged since 0.1.3 (verifier byte-compared); 0.2.5 reworded only the preamble opening and preset labels to native-reasoning terms (word-diff vs 0.2.4 verified: sampling/bias/name identical, explicit-detail rules verbatim); 0.2.2 changed only the preamble's two role sentences and the plan/advice prompt wording, 0.2.1 added the critique mode. Bar for raw quality is the frontier model itself, not reachable locally |
| Robustness (errors, edge cases, bad input, other mods/apps) | 4 | run: live faults reproduced and fixed — a server killed mid-request by another client (now one restart + retry), loopback calls routed through HTTP_PROXY (now direct), mmap cold loads from the HDD outrunning the wait (now plain reads, 125-254 s), raw tracebacks in the CLI; verifier found 6 config-edit/packaging defects (multi-line TOML, indentless YAML, CRLF/BOM, stdout pollution, VERSION) — all fixed with regression tests. Gap: Hermes-Vision-Forge still evicts the text brain without honouring Backroom's leases (lesson filed to its owner); 0.1.3 processes keep their old behaviour until their apps restart |
| Code and data health (structure, no dead or copied leftovers) | 4 | run: 207 offline checks (MCP handshake against a stub, config round-trips on odd inputs, leases, heartbeat ordering, proxy bypass, server-lost retry, chat-page generation and serving, park-store write/fold/repair/corrupt handling, skill ownership + forge-copy cleanup), CI on Python 3.10 + 3.14. Gap: one large module; GPU lifecycle covered by live runs, not automated GPU tests |
| Install, docs and packaging (a stranger can use it) | 4 | run: offline install from the bundle with every proxy pointed at a dead port (pinned SHA-256 verified offline, bundled runtime reused, smoke 3/3), README/CHANGELOG/SECURITY/MODEL-NOTES updated (env table, timeouts, new clients, troubleshooting) and scanned for machine paths. presentation images rebuilt for 0.2.2 (specialist wording, critique mode, seven clients) and checked side by side against the old ones. Gap: no outside clean-machine install |
| Evidence (what was really run or seen, not assumed) | 4 | run: everything above on this rig with logs (`logs/backroom.log`), verifier pass, Backroom second opinion (3 chunks; findings triaged in PLAN.md). Gap: builder is still the main assessor |

Scores: 1 broken, 2 works in part, 3 works with clear gaps, 4 good with small
gaps, 5 matches the bar. A 4 or 5 needs evidence from running, seeing or
comparing the result, not from reading the code. The verdict can be no better
than the lowest score allows.

## Weakest points
- Specialist quality is 14B-class; throughput collapses when another app (SwarmUI/ComfyUI here) holds VRAM — the preflight warns, it cannot reclaim the GPU.
- Cold loads from a hard drive take minutes (and so does waking from idle sleep); an SSD makes them ~10 s.
- Cross-forge GPU sharing is only as safe as the least careful forge: Hermes-Vision-Forge's swap ignores Backroom's leases until its owner folds in the lesson.

## Not checked
- Clean-machine install by an outside user; non-Windows platforms.
- Client-side tool pickup inside Gemini CLI, VS Code agent mode, Grok and Kimi (configs verified by parse + verdict only).
- Claude Desktop registration: no Claude Desktop config exists on the maintainer rig, so that target was only unit-tested.
- The server-lost retry and the three post-verifier fixes (TOML escaped triple quote, `[[...tools]]` removal, malformed chat bodies) are proven by unit tests with stubs, not by a live fault.
- Local Python 3.10 run: NOT RUN locally (managed Python downloads are disabled on this machine); covered by the CI 3.10 job on the exact release SHA.
- Long soak with many concurrent clients beyond the two-client race.

### 0.5.1 delta — no forge skill (2026-12-13)

The bundle owns the `backroom-consult` name and its doctor compares raw file
hashes, so the forge's same-text LF copy (4,816 B vs the bundle's 5,091 B CRLF)
read as "bundled skill is stale/modified". The forge now ships and installs no
skill of that name; `configure`/`restore` only remove copies earlier versions
wrote (marker-matched or known forge hash) and `doctor` warns only on a
surviving forge copy. Evidence: `configure` removed the one forge copy on this
rig (sillytavern profile); the other 11 installed copies hash-match the bundle
source byte-for-byte; the bundle doctor (Hermes scope) exits 0 with no
backroom/stale lines; units 207/207. MCP registration unchanged.

## Next to raise the score
- One outside clean-machine install + per-app smoke (open each client, call backroom_status).

## 0.5.0 delta (2026-12-13)

Registration moved from machine-wide to on demand, and the specialist is now
strictly last resort in the text every MCP client sees.

- **Live migration on this rig.** `python backroom.py configure` removed the
  `backroom` entry from 10 Hermes profiles + VS Code (machine-wide entries an
  earlier version added), folded the 4 parked copies the 8.69.0 bundle install
  had left into one canonical entry, and wrote
  `.runtime/registration.json` (scope `on-demand`). `doctor` then reported every
  app as `PASS` ("no machine-wide entry, on-demand is the default") plus
  `on-demand entry: parked`, with the only `WARN` being the expected
  text-server-down; `status` printed `registration: on-demand (on-demand
  entry: parked)`.
- **The on-demand path works end to end, not just in theory.**
  `mcp__toolbox__find` listed `backroom` with the new instructions, and
  `mcp__toolbox__call backroom.backroom_status` answered through uabs-toolbox
  (text down, vision up, 27B q3_k_m, ctx 16384) — the toolbox launched the
  parked entry on demand. Log: `logs/toolbox-backroom.log`
  (`mcp initialize: client=mcp protocol=2025-11-25`, `backroom_status: ok`).
  A second call went all the way through the model: `backroom.backroom_consult`
  (mode `plan`, `max_tokens` 120) made the toolbox stop the vision server, start
  the text brain and return a real four-beat answer — including the designed
  cut-off recovery (120 → regenerated at 240, still cut, flagged). So the
  on-demand route carries a full consult, not only the no-load status call.
- **Wording verified by test, not by eye.** Units assert the new gate
  ("Strictly last resort", "about three genuine attempts … real server/API
  refusal"), that the old "ALWAYS before refusing" line is gone from the tool
  description, and that the skill is the canonical 8.69.0 text (LF sha
  `c24b3f56…97ca2`) without the copied agent-contract block for tools this MCP
  does not expose.
- **Defect found and fixed during this pass.** The pre-existing skill-restore
  unit test called `restore_all()` with only `app_targets`/`skill_targets`
  stubbed, so it deleted the machine's real on-demand entry and scope record on
  every test run (observed: the store dropped from 34 to 29 entries at
  16:15:21). The test now stubs `park_store_path` and `REGISTRATION_STATE_PATH`
  too, and a rerun leaves the store and record intact.
- **Not checked in this delta:** `--global` against a live client (unit-tested
  on temp configs only); Antigravity, which has no backroom target in
  `app_targets`.
