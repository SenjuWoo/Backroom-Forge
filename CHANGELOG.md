# Changelog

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
