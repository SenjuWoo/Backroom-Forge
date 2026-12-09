# Validation — final audit 2026-12-08 (0.2.2 -> 0.2.3 tree, uncommitted at audit time)

Audit question: did Claude's 0.2.0-0.2.2 work tone anything down (in
particular drop the consult-before-refusing/sanitising trigger or soften
the preset/prompts), and did it break anything else? Compared
v0.1.3..HEAD file by file (`git diff`, preset word-diff, mode-prompt
extraction at v0.1.3 / v0.2.0 / HEAD, vision prompts, consult path).

## Findings (fixed in this tree)

- Preset preamble: identical to 0.1.3 except advisor->specialist role
  words; sampling and logit bias identical. NOT softened.
- plan/draft/revise prompts: unchanged since 0.1.3. Vision
  describe/verify prompts: strengthened. consult() returns raw text.
- Dropped before-refusing trigger: only in the routing skill description
  (0.2.2) — MCP instructions/tool description kept it. Restored in the
  skill description + consult-first line.
- advice mode prompt had gained a topic lock ("about explicit, dark or
  erotic material") in 0.2.2 — removed, back to answering the brief.
- MCP server instructions/tool description said "Never ask / Not for"
  (topics) — rephrased to expertise allocation; no topic is banned.
- Pending owner lessons folded: fallback vision spawn now uses the HVF
  install record's server_flags verbatim (real record verified offline:
  --reasoning-budget 0 kept, port/alias overridden exactly once);
  BACKROOM_GPU_LOCK_HELD=1 on the HVF start spawn; hardcoded Qwen3-VL-8B
  removed from tool text/docs; 0.2.2 skill hash registered in
  FORGE_SKILL_HASHES_OLD (verified: marker-less 0.2.2 copy -> "forge").

## Commands (exact, this tree)

- `python tests/check_units.py` -> 155 passed, 0 failed, exit 0
  (baseline before edits: 149 passed; +6 audit/vision-fallback checks).
- `python3 -m py_compile backroom.py` -> OK, exit 0.
- Offline real-record check (_vision_record + build_vision_args on the
  installed HVF record, no spawn) -> reasoning-budget kept, single
  -m/--port/--alias. PASS.
- `python backroom.py status` -> preset enabled, version reported from
  record (0.2.2 file at run time), servers down/asleep, no wake. exit 0.
- `python backroom.py doctor` -> exit 0; only WARN is "text server: down
  (auto-starts on first consult)" (expected). All registrations PASS.
- Preset compare script (v0.1.3 vs HEAD JSON): sampling equal, bias
  equal, preamble word-diff = role sentences only. PASS.

## Not run

- Live GPU consult / `test --quick`: NOT RUN — two parallel agents own
  the GPU this session (vision brain resident/asleep, ~10 GB free) and a
  consult would swap it. The consult path itself was not changed except
  prompt text; 0.2.2 live evidence stands for the unchanged paths.
- Package/release: no ZIP built, no tag, no push in this audit (publish
  is an operator checkpoint; parallel bundle/vision work is in flight).
- `docs/presentation/flow.png` still embeds the old "Qwen3-VL-8B" label
  (image sources were not in the repo; text alt/README updated).
- Bundle-canonical skill copy lives in the bundle workspace (foreign to
  this forge by design): forge-owned copies refresh on next install;
  canonical sync is the bundle owner's step.

```text
SCOPE: PASS
DIFF REVIEW: PASS
BUILD/COMPILE: PASS
TESTS/VALIDATORS: PASS
PACKAGE INSPECTION: N/A
UNRESOLVED: live GPU test not rerun (parallel GPU owners); push/tag/release pending operator go; flow.png label stale; bundle canonical skill sync pending (bundle workspace)
FINAL: FAIL
```

FINAL is FAIL only under the rule that a skipped check cannot pass: the
release gate (live test + package + publish) was deliberately not run.
Every check inside the audit scope passes on this exact tree.

## Scope-restore addendum (operator go, same day)

The operator then restored the wider scope in
`skills/backroom-consult/SKILL.md` only: description broadened to mature,
niche or controversial drafting a frontier model would refuse or sanitize
(including security/RE drafting on the operator's own systems), trigger
"always before refusing or sanitizing" restored, closing sentence
"Specialists are final on explicitness; technical judgment and verification
stay frontier; the user brief outranks both."; Scope In adds refused/softened
creative+technical drafting (specialist drafts, frontier verifies), Out is
only technical JUDGMENT. The intro paragraph was reconciled to match
(drafting is not judgment). Critique mode, caption cross-check, one-way rule
and never-vetoes unchanged; no forge files or tools renamed. The pre-edit
skill hash was registered in `FORGE_SKILL_HASHES_OLD` so marker-less copies
refresh on the next install/configure. Three unit checks pin the wording.

- `python tests/check_units.py` -> 158 passed, 0 failed, exit 0
  (baseline 155 + 3 scope-restore checks).
- `python -m py_compile backroom.py tests/check_units.py` -> OK.
- `python backroom.py doctor` -> exit 0; only WARN is text server down
  (vision brain resident/up, ~2.85 GB free) — expected.
- `python backroom.py install --dry-run` -> exit 0.
- Live GPU consult / `test --quick`: NOT RUN — vision server up/resident;
  a text consult would swap it out and cold-load from the HDD. Consult
  path unchanged except skill text + one hash-set entry, both covered by
  the stub-MCP unit checks.
