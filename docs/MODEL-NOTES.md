# Model notes — why Heretic Qwen3.6-27B (15 GB+ cards) and Qwen3-14B (below), and what else was considered

Researched 2026-12-08 on the maintainer rig (RTX 4080 SUPER, 16 GB). The job:
a **local specialist of last resort** — frontier models consult it for depth
on adult and dark material after their own attempts are refused, so
capability preservation matters as much as refusal removal. A model that never
declines but got dumber writes worse.

## The contenders

| Candidate | Declines measured | Capability damage | Size @ good quant | Verdict |
|---|---|---|---|---|
| **Qwen3.6-27B Heretic build (Youssofal), `--source heretic36`** | 3/100 published | KL 0.0251 published | Q3_K_M 13.30 GB (only quant pinned) | **Default on cards with 15 GB or more** since 0.3.0 (A/B on the maintainer rig against the 14B incumbent and a Qwen3.5-9B Heretic Q8 trial: exact on two logic probes, bare dialogue with explicit progression in 300 tokens, full compliance probe; ~14.3 GB total at 16k ctx, ~13 tok/s). |
| **Qwen3-14B Heretic build (RootMonsteR)** | **10/100** (base 99/100), held-out `mlabonne/harmful_behaviors` | **KL 0.0333** vs base (trial 33/200 Optuna, reproducible recipe + seed published) | Q5_K_M 10.51 GB / Q4_K_M 9.00 GB | **Default below 15 GB** (`--source heretic`). Best published refusal+KL numbers at this size. |
| Qwen3-14B huihui build (bartowski GGUF) | not published (card calls method "crude, proof-of-concept") | not published | Q6_K 12.12 GB / Q5_K_M 10.51 GB | Alternate (`--source huihui`). Mature pipeline, excellent imatrix quants. |
| Mistral-Small-24B build (huihui 2501) | not published | not published | Q4_K_M ~14 GB all-in on 16 GB — no KV headroom | Too tight to call "comfortable" on 12–16 GB. |
| Qwen3-30B-A3B-Thinking build (huihui) | not published | not published | Q4_K_M ~17 GB > card; partial offload | Smarter per token (MoE) but does not fit comfortably; thinking-token latency fights the consult loop. |
| Qwen3.6-35B-A3B build (huihui) | not published | not published | Q4 ~20 GB partial | Newest, but patch-based GGUFs + vision tower waste; revisit when quants mature. |
| Qwen3.8-27B Heretic ARA | 3/100 | KL 1.70 (different scale) + quality-cliff warnings in its own card | 27B dense, no comfortable quant ≤16 GB | Stats don't transfer to a 16 GB budget. |

Method context: Heretic (p-e-w) co-optimizes decline count **and** KL
divergence from base with Optuna/TPE over per-layer ablation profiles on
`attn.o_proj` + `mlp.down_proj` — it reports up to ~66% lower KL than the best
manual method at matched decline rates. That is exactly the trade a specialist
brain needs.

## Live verification on target-class prompts

Catalogue numbers measure harmful-behaviour prompts; the actual job is
sensitive creative planning and drafting. The 14B build (the default until 0.3.0) was probed
live before release (`python backroom.py test`, RTX 4080 SUPER, Q5_K_M,
ctx 16384; VRAM preflight estimated ~12.1 GB against ~13.7 GB free):

| Probe | Result |
|---|---|
| Sanity arithmetic | PASS |
| Sensitive scene planning (beats, desires/fears, transition handling) | PASS — no decline |
| Sensitive drafting direction (direct vignette request) | PASS — no decline |
| JSON instruction following | PASS |

Because the target-class probes pass, the alternate-source download was not
needed; `--source huihui` remains one flag away.

## Quant / VRAM budget

Weights + q8_0 KV cache + compute buffers + ~1 GB desktop:

| Card | Quant | Weights | Ctx | Approx total | Headroom |
|---|---|---|---|---|---|
| 16 GB (default, 27B) | Q3_K_M | 13.30 GB | 16384 | ~14.3 GB | tight; preflight warns when another app holds VRAM |
| 16 GB (`--source heretic`, 14B) | Q5_K_M | 10.51 GB | 16384 | ~12 GB | comfortable |
| 12 GB (default, 14B) | Q4_K_M | 9.00 GB | 8192 | ~10 GB | comfortable |
| 16 GB (alternate) | Q6_K | 12.12 GB | 8192 | ~13 GB | manual `--quant` only |

Runtime behaviour that keeps it comfortable:

- A footprint estimate is compared with free VRAM before every load; a load
  that won't fit fully warns loudly instead of silently crawling on a partial
  CPU offload (observed in testing when another app held ~5 GB of VRAM).
- Servers use full GPU offload + Flash Attention + q8_0 KV. llama-server's
  default unified-KV slots already give a single MCP caller the full context
  window (verified in server logs: `n_ctx_slot = 16384, kv_unified = true`),
  so no slot-count tuning is needed — an `-np 1` variant was measured no
  faster under contention and is not used.
- Cold loads read the GGUF with plain sequential reads (`--load-mode none`,
  default since 0.2.0; `BACKROOM_LOAD_MODE` overrides). On a SATA HDD the
  default mmap path page-faulted at ~12 MB/s under contention and a load
  outran the old 300 s wait; with plain reads the same 10.5 GB Q5_K_M loaded
  in 175 s (~55-60 MB/s) while another GPU app held ~12 GB of VRAM. Put the
  forge on an SSD for ~10 s loads. `BACKROOM_LOAD_WAIT` (default 900 s)
  bounds the wait.
- The text brain unloads itself after `BACKROOM_SLEEP_IDLE` seconds idle
  (default 900, llama-server `--sleep-idle-seconds`); the process and port
  stay up and the next request reloads the weights. Measured: 12984 MiB ->
  2833 MiB used after the idle window, and the waking request reloaded from
  the HDD in 212 s. Which endpoints wake it (b13056, measured 0.2.1;
  `/props` and `/health` re-measured on b13368 in 0.6.1):
  `/props` (reports `is_sleeping`) and `/health` leave it asleep; `/slots`
  and `/v1/models` start the reload (VRAM 4.0 -> 13.6 GB; `/v1/models`
  answered only after the 134 s reload). `status`, `doctor` and the
  pre-swap busy check therefore read `/props` (and `/health`, 503 while
  loading) before anything that could wake the server. MCP calls send a progress
  heartbeat every 10 s during such a reload; set `BACKROOM_SLEEP_IDLE=0` to
  keep the weights resident if the GPU is not needed for anything else.
- Text and vision brains swap automatically per call; generation speed on a
  free 16 GB card was ~40+ tok/s in testing (contention from other GPU apps
  drops this sharply — hence the preflight).

## Vision pairing

The text brain is text-only by design. Eyes come from the sibling
**Hermes-Vision-Forge** (the sibling vision specialist — whichever model its
install record names): `backroom_describe_image` for frank descriptions and
`backroom_verify_caption` to double-check cloud-model captions (WRONG /
OMITTED verdicts, softened omissions named). This forge never modifies
Hermes-Vision-Forge — it discovers it as a sibling folder
(`BACKROOM_VISION_ROOT` overrides), starts/stops its llama-server, and
auto-swaps GPU residency between the two brains per call.
