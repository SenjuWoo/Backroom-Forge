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
  `logs/`, `tests_out/`), the `backroom` entry in the MCP config of each AI
  app whose config file already exists (Hermes profiles, Claude Code, Claude
  Desktop, Kimi, Gemini CLI, VS Code, Codex, Grok — each preceded by a
  `<config>.backroom-backup-<timestamp>` copy; line endings, BOM and every
  other key are kept, and an edit that would not parse is not written), and the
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
  llama.cpp b13368 (v1.2.0) Vulkan zip from ggml-org releases. Both are checked
  against SHA-256 values pinned in `backroom.py` (plus GGUF magic and exact
  size) before use, so a bundled offline install verifies without network.
  No telemetry, no other network calls. Downloads honour `HTTP(S)_PROXY`;
  calls to the local servers on 127.0.0.1 always go direct, never through a
  proxy.
- Model weights keep their upstream licences (Qwen3 Apache-2.0 line); check
  the model card before redistributing weights. This forge's code is MIT.

## Reporting a vulnerability

Please report suspected vulnerabilities privately through GitHub's private
vulnerability reporting on this repository (Security → Report a
vulnerability) rather than opening a public issue. Expect an acknowledgement
on the report; fixes land as normal commits/releases with credit in the
changelog unless you prefer otherwise.
