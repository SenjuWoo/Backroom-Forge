# Quality assessment

How good the current version really is, scored from evidence. "Done" means the
tasks are finished; this file says whether the result is good. Re-assess after
every release or any change that touches what is scored here.

Version: 0.1.1
Commit: e7a5b328ab8
Date: 2026-12-08
Assessor: Hermes Agent (tinsel-alpha), builder-run verification on the maintainer rig — not an independent assessor
Verdict: usable-with-gaps
Bar: Hermes-Vision-Forge (sibling forge, same house standard) for install/presentation; frontier models themselves for raw advisor quality

| Dimension | Score | Evidence |
|---|---|---|
| Works as asked (every requested feature, end to end) | 4 | run: full install on RTX 4080 SUPER rig (download+SHA-256+register into Hermes/Claude/Codex/Grok/Kimi); live MCP round-trips — consult auto-started text brain after swapping vision down, describe_image returned a correct description, verify_caption caught a fake caption as WRONG+OMITTED. Gap: single rig/GPU; Grok/Kimi config entries parse-verified, client pickup not launched here |
| Output quality (look, feel, sound, craft against the bar) | 3 | seen: presentation cards inspected pixel-wise and fixed (chip overflow, line wrap); run: advisor answers are usable plans/drafts but 14B-class — below frontier quality by design. Bar for raw quality is the frontier model itself, not reachable locally |
| Robustness (errors, edge cases, bad input, other mods/apps) | 4 | run: think-budget empty-answer bug found+fixed (enable_thinking off + retry); orphaned double-bound servers found+fixed (port-aware stop, adopt-on-start); VRAM preflight observed warning under contention from another GPU app. Gap: concurrent multi-client races only partly exercised |
| Code and data health (structure, no dead or copied leftovers) | 4 | run: single stdlib-only module, pure helpers (quant picker, estimators, spawn-arg builders, config round-trips) unit-tested in CI — 33/33 offline checks pass; file: structure read during scrub. Gap: server-lifecycle code covered by live runs, not automated GPU tests |
| Install, docs and packaging (a stranger can use it) | 5 | seen: rebuilt presentation (app-mark hero, architecture flow, terminal screenshots) inspected pixel-wise with defects fixed, design detector clean, presentation_check --kind tool PASS; run: INSTALL.bat end-to-end on rig incl. smoke test, dry-run verified headless, README quick start/requirements/rollback with no machine paths. Gap: no outside clean-machine install yet |
| Evidence (what was really run or seen, not assumed) | 4 | run: units 33/33, live probe suite PASS, MCP handshake + live round-trips, status/preflight outputs captured into presentation cards; seen: hero/status/smoke images inspected. Gap: builder is the assessor; no independent second run |

Scores: 1 broken, 2 works in part, 3 works with clear gaps, 4 good with small
gaps, 5 matches the bar. A 4 or 5 needs evidence from running, seeing or
comparing the result, not from reading the code. The verdict can be no better
than the lowest score allows.

## Weakest points
- Advisor quality is 14B-class and throughput collapses when another app holds VRAM (observed ~8 tok/s under contention vs ~40+ free); the preflight warns but cannot reclaim the GPU.

## Not checked
- Clean-machine install by an outside user (only the maintainer rig, already-provisioned Windows + Python).
- Client-side tool pickup inside Grok/Kimi themselves (config entries verified by parse + registration markers, apps not launched in this session).
- Non-Windows platforms (claimed Windows-only) and long-running soak / concurrent multi-client use.

## Next to raise the score
- One independent clean-machine install + per-app smoke (open each client, call backroom_status), which would lift Works/Install/Evidence from 4 toward 5.
