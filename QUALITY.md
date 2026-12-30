# Quality assessment

How good the current version really is, scored from evidence. "Done" means the
tasks are finished; this file says whether the result is good. Re-assess after
every release or any change that touches what is scored here.

Version: 0.6.3
Commit: 600024659ade
Date: 2026-12-30
Assessor: maintainer session (offline gate, install dry-runs, the new llama.cpp runtime refreshed on this rig through the forge's own code and run live through its start/consult/sleep/stop path with a small Qwen3 test model, doctor through the installed shim); the 0.6.0 assessment stands for everything 0.6.1 does not touch; 0.6.2 changes only the shipped AGENTS.md (learning loop), no code: on 11c0355 `python tests/check_units.py` 248 passed and `install --dry-run` exit 0, so the 0.6.1 scores stand; 0.6.3 drops the forced GPU layers and reroutes status questions: `python tests/check_units.py` 251 passed, `install --dry-run` and `bundle --no-model` exit 0; no model loaded, so speed and placement without `-ngl` are unmeasured
Verdict: usable-with-gaps
Bar: Hermes-Vision-Forge (sibling forge, same house standard) for install/robustness/presentation; frontier models themselves for raw writing quality

| Dimension | Score | Evidence |
|---|---|---|
| Works as asked (every requested feature, end to end) | 4 | run: (0.5.0/0.5.1, maintainer rig) `test --quick` 3/3, a full `backroom_consult` through uabs-toolbox on demand (vision swapped out, 27B loaded, cut-off recovery fired), two-client race with leases, idle sleep and wake, critique mode, chat page Agent mode with attachments in a real browser. run (0.6.0): `doctor`, `status`, `capabilities`, `plan`, `install --dry-run` and every `--json` envelope. run (0.6.1, llama.cpp b13368): `ensure_runtime` replaced the unmarked b13056 runtime on this rig (30.7 MB download, SHA-256 match, `llama-server --version` build 13368); `start_text_server` with the forge's real flags loaded a Qwen3-0.6B Q3_K_M test model in 40 s, `/props` build b13368, two `consult` calls answered (plan 763-1135 chars, not refused), after 12 s idle the server read `asleep` three times and `/props` + `/health` left it asleep, the next consult woke it (1.5-4.8 s), `stop` freed the port. Gap: the 27B weights are still absent, so the default brain itself did not run on b13368 |
| Output quality (look, feel, sound, craft against the bar) | 3 | run: (0.3.0 A/B on this rig) 27B exact on two logic probes, bare dialogue with explicit progression in 300 tokens, full compliance probe; specialist answers are usable plans and drafts, below frontier quality by design. seen (0.6.0): hero, flow and status images re-rendered and checked at full size |
| Robustness (errors, edge cases, bad input, other mods/apps) | 4 | run: live faults reproduced and fixed in earlier releases (server killed mid-request, loopback through HTTP_PROXY, HDD mmap loads, raw tracebacks); 0.6.0: unknown commands, bad arguments and an empty `ask` brief return one JSON envelope with exit 2 and empty stderr; missing weights and a Hermes-Vision-Forge record naming a deleted model are reported by name with their fix instead of a misleading FAIL / "not installed"; 0.6.1: a runtime of an older or unrecorded build is replaced on the next start or install instead of being reused, and doctor names the build (units cover replace, reuse and the WARN). Gap: GPU lifecycle faults are covered by live runs, not automated tests |
| Code and data health (structure, no dead or copied leftovers) | 4 | cmd: `python tests/check_units.py` (offline units incl. MCP handshake against a stub, config round-trips, leases, park store, agent contract, byte ceilings, public-text guard, release-zip contents), CI on Python 3.10 + 3.14 (Windows). Gap: one large module (backroom.py) |
| Install, docs and packaging (a stranger can use it) | 4 | run: `install --dry-run`, `configure` (exit 0, 0 changes, on-demand entry current) and `doctor --json` on this rig; the model-free release zip built by `bundle --no-model` is checked by a unit for every file README and AGENTS.md name; README/MODEL-NOTES describe the 27B default. Gap: no outside clean-machine install; the full `install` (13.3 GB download + smoke) was not rerun in 0.6.0 |
| Evidence (what was really run or seen, not assumed) | 4 | run: everything above on this rig with logs (`logs/backroom.log`, `logs/llama-server.log`); independent verifier pass on 0.6.0; 0.6.1 gate `python tests/check_units.py` 248 passed, `install --dry-run` and `INSTALL.bat --dry-run` exit 0, `backroom-forge doctor --json` verdict WARN, forge health PASS, runtime row PASS (b13368). Release v0.6.1 = 73c8ee5: CI 3.10/3.14 and CodeQL green on that SHA, 0 open Dependabot/code-scanning/secret-scanning alerts, `backroom-forge-v0.6.1.zip` (1,719,441 B, sha256 ac808ac9…6e8470) re-downloaded and matching the published digest; `configure` exit 0, the installed shim reports `backroom-forge 0.6.1`, and `backroom-forge doctor --json` gives verdict WARN with forge health PASS (warnings: model weights, vision forge). Gap: no model-loading run in 0.6.0 |

Scores: 1 broken, 2 works in part, 3 works with clear gaps, 4 good with small
gaps, 5 matches the bar. A 4 or 5 needs evidence from running, seeing or
comparing the result, not from reading the code. The verdict can be no better
than the lowest score allows.

## Weakest points
- Specialist quality is local-model class (27B Q3 on 16 GB, 14B below); throughput collapses when another app holds VRAM — the preflight warns, it cannot reclaim the GPU.
- Cold loads from a hard drive take minutes (and so does waking from idle sleep); an SSD makes them about 10 s.

## Not checked
- The default 27B/14B brains on llama.cpp b13368 (`test --quick`, a live consult, `install` end to end): NOT RUN — the weights are not on this rig (removed 2026-12-14, owner decision pending; 13.3 GB). The runtime itself ran live with a small Qwen3 test model.
- Clean-machine install by an outside user; non-Windows platforms.
- Client-side tool pickup inside Gemini CLI, VS Code agent mode, Grok and Kimi; Claude Desktop (no config on the maintainer rig, unit-tested only).
- Local Python 3.10 run (covered by the CI 3.10 job).
- Long soak with many concurrent clients beyond the two-client race.

## Next to raise the score
- Restore the weights (`backroom-forge install --no-configure --source heretic36`) and rerun `test --quick` plus one consult through uabs-toolbox.
- One outside clean-machine install + per-app smoke.
