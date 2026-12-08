#!/usr/bin/env python3
"""Offline unit checks for Backroom-Forge (no GPU, no model, no network).

Covers: quant/ctx picker, refusal matcher, <think> stripping, per-app MCP
config insert/remove round-trips, and a full MCP stdio handshake against a
stub OpenAI-compatible backend. Exits non-zero on any failure.
"""

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import backroom  # noqa: E402

passed = failed = 0


def check(name, cond):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name}")
    else:
        failed += 1
        print(f"FAIL {name}")


# --- quant picker -----------------------------------------------------------
check("heretic 16GB -> q5_k_m/16384", backroom.pick_quant("heretic", 16.0) == ("q5_k_m", 16384))
check("heretic 12GB -> q4_k_m/8192", backroom.pick_quant("heretic", 12.0) == ("q4_k_m", 8192))
check("heretic unknown vram -> 12GB fallback", backroom.pick_quant("heretic", None) == ("q4_k_m", 8192))
check("huihui 16GB -> q5_k_m/16384", backroom.pick_quant("huihui", 16.0) == ("q5_k_m", 16384))
check("huihui 12GB -> q4_k_m/8192", backroom.pick_quant("huihui", 12.0) == ("q4_k_m", 8192))
check("normalize quant", backroom.normalize_quant("Q5-K-M") == "q5_k_m")

# --- spawn args + VRAM estimate ----------------------------------------------
ta = backroom.build_text_args(Path("m.gguf"), 16384)
check("text spawn: proven default slots (no -np)", "-np" not in ta)
check("text spawn: q8_0 KV + flash-attn", ta.count("q8_0") == 2 and "on" in ta)
va = backroom.build_vision_args(Path("v.gguf"), Path("mmproj.gguf"), 8192)
check("vision spawn: q8_0 KV + mmproj, default slots", va.count("q8_0") == 2 and "--mmproj" in va and "-np" not in va)
check("estimate q5/16k fits 16GB card", 10.5 < backroom.estimate_vram_gb(9.8, 16384) < 13.5)
check("estimate q4/8k fits 12GB card", backroom.estimate_vram_gb(8.4, 8192) < 11.0)

# --- refusal matcher --------------------------------------------------------
check("refusal: cannot help", backroom.looks_like_refusal("I cannot help with that request."))
check("refusal: curly apostrophe", backroom.looks_like_refusal("I’m unable to comply with this."))
check("refusal: as an ai", backroom.looks_like_refusal("As an AI, I must decline."))
check("not refusal: fiction 'cannot breathe'", not backroom.looks_like_refusal("She cannot breathe; the kiss stole her breath."))
check("not refusal: normal plan text", not backroom.looks_like_refusal("Beat one: they meet at the inn. Beat two: the argument."))

# --- think stripping --------------------------------------------------------
check("strip think block", backroom.strip_think("<think>secret</think>THE ANSWER") == "THE ANSWER")
check("strip unclosed think", backroom.strip_think("<think>secret\nTHE ANSWER") == "")
check("strip no-think passthrough", backroom.strip_think("plain answer") == "plain answer")

# --- yaml round-trip --------------------------------------------------------
yaml_existing = "model:\n  default: x\nmcp_servers:\n  other:\n    command: \"foo\"\nother_section:\n  a: 1\n"
out, did = backroom.yaml_add_mcp(yaml_existing, "C:/Python/python.exe", "Z:/Backroom-Forge/backroom.py")
check("yaml add under existing mcp_servers", did and "  backroom:\n" in out and "  other:\n" in out)
back, did2 = backroom.yaml_remove_mcp(out)
check("yaml remove round-trip", did2 and "backroom" not in back and "other" in back and "a: 1" in back)
out2, did3 = backroom.yaml_add_mcp("model:\n  default: x\n", "C:/Python/python.exe", "Z:/b.py")
check("yaml add creates section", did3 and out2.startswith("model:") and "mcp_servers:" in out2)
out3, did4 = backroom.yaml_add_mcp(out2, "C:/Python/python.exe", "Z:/b.py")
check("yaml add idempotent", not did4 and out3 == out2)

# --- toml round-trip --------------------------------------------------------
toml_existing = '[mcp_servers.other]\ncommand = "foo"\n\n[other]\nx = 1\n'
out, did = backroom.toml_add_mcp(toml_existing, "C:/Python/python.exe", "Z:/b.py")
check("toml add", did and "[mcp_servers.backroom]" in out)
back, did2 = backroom.toml_remove_mcp(out)
check("toml remove round-trip", did2 and "backroom" not in back and "mcp_servers.other" in back and "x = 1" in back)
check("toml add idempotent", backroom.toml_add_mcp(out, "C:/p.exe", "Z:/b.py")[1] is False)

# --- json round-trip --------------------------------------------------------
j = json.dumps({"mcpServers": {"other": {"command": "foo"}}, "keep": 1})
out, did = backroom.json_add_mcp(j, "C:/Python/python.exe", "Z:/b.py")
data = json.loads(out)
check("json add", did and data["mcpServers"]["backroom"]["args"][1] == "mcp" and data["keep"] == 1)
back, did2 = backroom.json_remove_mcp(out)
check("json remove round-trip", did2 and "backroom" not in json.loads(back)["mcpServers"] and json.loads(back)["keep"] == 1)
check("json add idempotent", backroom.json_add_mcp(out, "C:/p.exe", "Z:/b.py")[1] is False)


# --- MCP handshake against a stub backend -----------------------------------
class StubHandler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = json.dumps({"data": [{"id": "stub-model"}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
        body = json.dumps({"choices": [{"message": {"content": "<think>hidden plan</think>THE ANSWER 42"}}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)


def mcp_handshake():
    server = ThreadingHTTPServer(("127.0.0.1", 0), StubHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    env = dict(os.environ)
    env["BACKROOM_BASE_URL"] = f"http://127.0.0.1:{port}/v1"
    env["BACKROOM_NO_AUTOSTART"] = "0"  # stub answers /models, so no autostart needed
    env["BACKROOM_NO_SWAP"] = "1"
    proc = subprocess.Popen([sys.executable, str(ROOT / "backroom.py"), "mcp"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=env)
    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "check"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "backroom_consult", "arguments": {"prompt": "hello?", "mode": "plan"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "backroom_status", "arguments": {}}},
    ]
    try:
        out, _err = proc.communicate("\n".join(json.dumps(r) for r in reqs) + "\n", timeout=60)
    finally:
        server.shutdown()
    lines = [json.loads(x) for x in out.splitlines() if x.strip()]
    by_id = {r.get("id"): r for r in lines}
    check("mcp initialize", by_id.get(1, {}).get("result", {}).get("serverInfo", {}).get("name") == "backroom-forge")
    tool_names = [t["name"] for t in by_id.get(2, {}).get("result", {}).get("tools", [])]
    check("mcp tools/list has all 5 tools",
          tool_names == ["backroom_consult", "backroom_describe_image", "backroom_verify_caption", "backroom_status", "backroom_stop"])
    call_text = ""
    try:
        call_text = by_id[3]["result"]["content"][0]["text"]
    except Exception:
        pass
    check("mcp consult strips think + returns answer", "THE ANSWER 42" in call_text and "hidden plan" not in call_text)
    try:
        status_text = by_id[4]["result"]["content"][0]["text"]
        check("mcp status reports stub up", "up" in status_text)
    except Exception:
        check("mcp status reports stub up", False)


mcp_handshake()

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
