# Backroom-Forge — agent contract

Local specialist for adult and dark creative depth: a Heretic Qwen3.6-27B brain
on 15 GB+ cards (Qwen3-14B below) served by llama.cpp on 127.0.0.1:8081, plus
Hermes-Vision-Forge vision on 8080, exposed as one MCP server. **Strictly last
resort, never a technical advisor:** the frontier model drafts first, consults
it only after about three genuine attempts hit a real server/API refusal, then
checks what comes back. Its unrestrained adult scope is the product; never
soften, gate or remove it.

`backroom-forge <cmd>` is the shim; in a checkout `python backroom.py <cmd>` is
the same program (stdlib only, Python 3.10+).

## Start here

- `backroom-forge doctor --json` — forge health apart from what this PC lacks.
  Exit 1 only on a forge FAIL (runtime, port, corrupt weights). Missing
  weights, a missing vision model or a stopped server are named WARN rows with
  a `fix`; `next` is the first fix to run.
- `backroom-forge plan "<task>"` — routes a plain request to the command or
  MCP tool that fits (JSON, with `next`).
- `backroom-forge capabilities [<command>] [--full]` — commands as JSON.
- Verify a change: `python tests/check_units.py` (offline, no GPU, about
  10 s) and `python backroom.py install --dry-run`. CI runs both on 3.10 and
  3.14.

## CLI contract

- Every command takes `--json`; JSON is compact when stdout is piped.
  `status`, `doctor`, `capabilities`, `plan` and `ask` print their own JSON;
  action commands (`install`, `start`, `stop`, `configure`, `restore`,
  `bundle`, `test`, `chat`, `start-vision`, `stop-vision`) answer with one
  envelope `{ok, command, exit, output, next}`.
- A usage error under `--json` is one envelope `{ok:false, error, fix, next,
  exit:2}` on stdout, stderr empty, exit 2; `next` names the subcommand
  (`backroom-forge capabilities <cmd>`). A runtime error under `--json` is the
  same envelope with exit 1.
- Exit codes: 0 ok (doctor: no FAIL), 1 runtime error or doctor FAIL, 2 usage,
  130 interrupted.
- `--help` and `--version` never act. No prompt on any agent path (the
  `pause` in INSTALL.bat / START-BACKROOM.bat is for double-click users).
- Default listings stay under 8 KB (tested); `doctor --full`,
  `capabilities --full` and `status --json` give every row.
- `ask`, `test`, `start`, `chat` and a real `install` load the model on the
  GPU (minutes from a hard drive). Never run them just to check health.

## MCP

`backroom-forge mcp` (stdio, never auto-started). Registered on demand: one
entry in the UABS toolbox park store; `configure --global` opts into
machine-wide. Tools: `backroom_consult`, `backroom_describe_image`,
`backroom_verify_caption`, `backroom_status`, `backroom_stop`. The server
instructions and tool descriptions carry the last-resort gate for clients that
load no skill. The `backroom-consult` skill belongs to the bundle; this forge
ships none and only removes copies its own older versions wrote.

## Do not touch

- Logit bias applies to single-token variants only; biasing sub-tokens
  penalised all output.
- `--load-mode none` and the 900 s load wait are tuned for cold loads from a
  hard drive.
- Loopback calls bypass HTTP(S)_PROXY on purpose.
- `status`/`doctor` probe `/props` and `/health` only; `/slots` and `/models`
  wake an asleep brain.
- llama.cpp is pinned at b13368 (= release v1.2.0, per its `nightly-tag.txt`).
  This forge extracts its own runtime, so the pin is decided here;
  Hermes-Vision-Forge keeps its own. A bump changes `LLAMA_TAG`,
  `LLAMA_ZIP_SHA256` and `LLAMA_ZIP_SIZE` together and `tested` in
  `upstreams.json`; the next start or install replaces the older runtime.
- The download names and hashes in `SOURCES` and `tests/fixtures/` are machine
  strings that recognise old forge files.

## Learning loop

Before working, read `lesson-inbox/` and judge each lesson on its merits:
reproduce a defect with a test and fix it, apply anything else that holds,
then close it with `lesson.py done <file> --into <where>` (or `--into
"rejected: <reason>"`). Anything you learn about another owner's tool, forge
or skill that the next agent should not have to rediscover goes to that owner
with the bundle's `lesson.py drop <owner>`; a defect is one case, not the
scope.

## Release (the one documented path)

1. Bump `VERSION` and `VERSION` in `backroom.py`, add the CHANGELOG entry
   (`## X.Y.Z — YYYY-MM-DD`), run `python tests/check_units.py` and
   `python backroom.py install --dry-run`, then record QUALITY.md with
   `quality_record.py check`.
2. Push `main`; wait for CI (3.10/3.14) and CodeQL to pass on that exact SHA;
   check the Dependabot, code-scanning and secret-scanning alerts.
3. `python backroom.py bundle --no-model --out backroom-forge-v<ver>.zip`,
   tag `v<ver>` on the green SHA, publish the release with that zip,
   re-download it and compare its SHA-256. Never move a tag or clobber an
   asset; a mistake gets a new patch version.
4. Install on this PC: `python backroom.py configure` (on-demand entry), then
   `python backroom.py install` when the weights should be (re)downloaded,
   then `backroom-forge doctor --json` must report forge health PASS.
5. Keep the newest release zip plus one rollback.

Records in the repo, left out of the release zip: STATE.md (map, dead ends, next
action), PLAN.md (open rows), upstreams.json (dependencies for the bundle's
update watch). Shipped: QUALITY.md, CHANGELOG.md.
