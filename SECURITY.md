# Security notes

- Both llama-servers bind **127.0.0.1 only** (text :8081, vision :8080).
  Nothing listens on any LAN interface; no API key exists because there is no
  network surface to authenticate.
- The MCP server speaks stdio to its parent AI app. It reads local image
  files only when an agent explicitly calls `backroom_describe_image` /
  `backroom_verify_caption` with a path (≤25 MB; png/jpg/jpeg/webp/bmp/gif
  only, checked before any server starts). Prompts stay on this machine unless the *calling* frontier model
  sends them to its own cloud — that is the calling app's behaviour, not
  this forge's.
- Installer writes are limited to: this folder (`models/`, `.runtime/`,
  `logs/`, `tests_out/`), the AI apps' MCP config sections (each preceded by
  a `<config>.backroom-backup-<timestamp>` copy), and the
  `backroom-consult` routing skill folders (only where no other copy exists;
  a copy another installer owns is never overwritten or deleted). Config
  writes are atomic (temp file + rename). `restore` removes exactly those
  entries again.
- Stopping or swapping a server only ever kills `llama-server` processes
  listening on 8080/8081; any other program on those ports is reported and
  left running.
- `logs/backroom.log` records forge events and MCP tool calls (tool name,
  outcome, duration) — never prompt or image content.
- Downloads at install: the model GGUF from Hugging Face and the pinned
  llama.cpp b13056 Vulkan zip from ggml-org releases. Both are checked
  against SHA-256 values pinned in `backroom.py` (plus GGUF magic and exact
  size) before use, so a bundled offline install verifies without network.
  No telemetry, no other network calls.
- Model weights keep their upstream licences (Qwen3 Apache-2.0 line); check
  the model card before redistributing weights. This forge's code is MIT.

## Reporting a vulnerability

Please report suspected vulnerabilities privately through GitHub's private
vulnerability reporting on this repository (Security → Report a
vulnerability) rather than opening a public issue. Expect an acknowledgement
on the report; fixes land as normal commits/releases with credit in the
changelog unless you prefer otherwise.
