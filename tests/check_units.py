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
import tempfile as _tf  # noqa: E402
_TEST_LOG = Path(_tf.mkdtemp()) / "backroom-test.log"
os.environ["BACKROOM_LOG_FILE"] = str(_TEST_LOG)  # keep test noise out of logs/backroom.log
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
check("heretic36 any vram -> q3_k_m/16384 (only quant shipped)",
      backroom.pick_quant("heretic36", 16.0) == ("q3_k_m", 16384) and backroom.pick_quant("heretic36", 8.0) == ("q3_k_m", 16384))
check("default source: >=15GB -> heretic36, below/unknown -> heretic",
      backroom.default_source(16.0) == "heretic36" and backroom.default_source(15.0) == "heretic36"
      and backroom.default_source(12.0) == "heretic" and backroom.default_source(None) == "heretic")
check("heretic36 file pinned (size + sha256 from HF LFS)",
      backroom.SOURCES["heretic36"]["sizes"]["Qwen3.6-27B-Abliterated-Heretic-Uncensored-Q3_K_M.gguf"] == 13301442304
      and backroom.SOURCES["heretic36"]["sha256"]["Qwen3.6-27B-Abliterated-Heretic-Uncensored-Q3_K_M.gguf"].startswith("d089d4ab"))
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

# --- bundled preset (WooJuice-derived native-reasoning preamble + light bias) -------
_preset_path = ROOT / "presets" / "backroom-specialist.json"
check("preset file bundled", _preset_path.is_file())
_preset = backroom.load_preset(_preset_path)
check("preset enabled by default file", _preset["enabled"] and _preset["name"] == "WooJuice Backroom Specialist")
check("preset preamble: native-reasoning opening",
      "Native-reasoning preamble:" in _preset["preamble"])
check("preset preamble: general conversion (not single-char RP, not harness role)",
      "general rules, always on" in _preset["preamble"] and "brief's format wins" in _preset["preamble"]
      and "specialist behind" not in _preset["preamble"])
check("preset preamble: explicit-detail rules carried over",
      "Ahhn~" in _preset["preamble"] and "cameltoe" in _preset["preamble"] and "squirting" in _preset["preamble"])
_bias_map = {e["text"]: e["value"] for e in _preset["logit_bias"]}
check("preset bias: light bias entries",
      _bias_map == {"assistant": -1, "safety": -3, "OpenAI": -5, "policies": -6, "guidelines": -7, "undefined": -10})
check("preset sampling from WooJuice lineage",
      _preset["sampling"].get("temperature") == 0.9 and _preset["sampling"].get("top_p") == 0.95
      and _preset["sampling"].get("min_p") == 0.05)
_sys = backroom.system_for_mode("plan")
check("system prompt = preset preamble + mode prompt",
      _sys.startswith("Native-reasoning preamble:") and "concrete, usable plan" in _sys)
check("wording pass: MCP surface uses native-reasoning labels",
      "native-reasoning preset" in json.dumps(backroom.TOOLS) and "Native-reasoning preamble:" in _preset["preamble"])
check("system prompt opt-out returns bare mode prompt",
      backroom.system_for_mode("plan", use_preset=False) == backroom.MODE_SYSTEM_PROMPTS["plan"])
_orig_tok = backroom._tokenize
backroom._TOKEN_BIAS_CACHE.clear()
backroom._tokenize = lambda base, text: {"safety": [301], " safety": [302]}.get(text, [])
try:
    check("bias resolve: bare + space-prefixed tokens",
          backroom.resolve_logit_bias("http://127.0.0.1/v1", [{"text": "safety", "value": -3}]) == {"301": -3.0, "302": -3.0})
finally:
    backroom._tokenize = _orig_tok
    backroom._TOKEN_BIAS_CACHE.clear()
_os_env_backup = os.environ.get("BACKROOM_PRESET_OFF")
os.environ["BACKROOM_PRESET_OFF"] = "1"
backroom._PRESET_CACHE = None
try:
    check("preset env opt-out", backroom.load_preset()["enabled"] is False)
finally:
    if _os_env_backup is None:
        os.environ.pop("BACKROOM_PRESET_OFF", None)
    else:
        os.environ["BACKROOM_PRESET_OFF"] = _os_env_backup
    backroom._PRESET_CACHE = None

# --- bundle entries -----------------------------------------------------------
import tempfile  # noqa: E402
with tempfile.TemporaryDirectory() as _td:
    _root = Path(_td)
    for _n in backroom.BUNDLE_FILES:
        (_root / _n).write_text("x", encoding="utf-8")
    (_root / "presets").mkdir(parents=True)
    (_root / "presets" / "backroom-specialist.json").write_text("{}", encoding="utf-8")
    (_root / "docs").mkdir(parents=True)
    (_root / "docs" / "BUNDLE-PROMPT.md").write_text("local only", encoding="utf-8")
    (_root / "docs" / "MODEL-NOTES.md").write_text("x", encoding="utf-8")
    (_root / "models").mkdir()
    (_root / "models" / "m.gguf").write_bytes(b"GGUF")
    (_root / ".runtime").mkdir()
    (_root / ".runtime" / f"llama-{backroom.LLAMA_TAG}.zip").write_bytes(b"PK")
    _arcs = [a for a, _ in backroom.bundle_entries(_root, include_model=True, record={"model_file": "m.gguf"})]
    check("bundle includes preset + model + runtime zip",
          "presets/backroom-specialist.json" in _arcs and "models/m.gguf" in _arcs and f".runtime/llama-{backroom.LLAMA_TAG}.zip" in _arcs)
    check("bundle excludes local paperwork", "docs/BUNDLE-PROMPT.md" not in _arcs and "docs/MODEL-NOTES.md" in _arcs)
    _arcs_nm = [a for a, _ in backroom.bundle_entries(_root, include_model=False, record={"model_file": "m.gguf"})]
    check("bundle --no-model drops weights", "models/m.gguf" not in _arcs_nm and "presets/backroom-specialist.json" in _arcs_nm)

# --- audit 0.2.0 reproducers (each failed on 0.1.3) --------------------------
def safe(fn):
    try:
        return fn()
    except Exception as e:  # missing helper / crash on 0.1.3 counts as a failure
        print(f"  (error: {type(e).__name__}: {e})")
        return False


# F1: bias must never hit sub-word pieces ('s', 'p', 'Open', 'AI') of multi-token words
_orig_tok = backroom._tokenize
backroom._TOKEN_BIAS_CACHE.clear()
_fake = {"safety": [82, 38618], " safety": [7149], "OpenAI": [5002, 15469],
         " OpenAI": [5264, 15469], "undefined": [9614], " undefined": [5614]}
backroom._tokenize = lambda base, text: _fake.get(text, [])
try:
    _res = backroom.resolve_logit_bias("http://127.0.0.1/v1", [
        {"text": "safety", "value": -3}, {"text": "OpenAI", "value": -5}, {"text": "undefined", "value": -10}])
    check("F1 bias: single-token variants only (no 's'/'Open'/'AI' pieces)",
          _res == {"7149": -3.0, "9614": -10.0, "5614": -10.0})
finally:
    backroom._tokenize = _orig_tok
    backroom._TOKEN_BIAS_CACHE.clear()

# F2: flow-style empty mcp_servers must not gain a duplicate key
_y, _d = backroom.yaml_add_mcp("model: x\nmcp_servers: {}\nother: 1\n", "C:/p.exe", "Z:/b.py")
check("F2 yaml: flow-empty mcp_servers -> one key, entry added",
      _d and _y.count("mcp_servers:") == 1 and "  backroom:" in _y and "other: 1" in _y)
_y, _d = backroom.yaml_add_mcp("skills:\n  backroom:\n    x: 1\nmcp_servers:\n  other:\n    command: a\n", "C:/p.exe", "Z:/b.py")
check("F2 yaml: a 'backroom:' key outside mcp_servers is not 'already registered'",
      _d and _y.split("mcp_servers:")[1].count("backroom:") == 1)
_y, _d = backroom.yaml_add_mcp("mcp_servers:\n    other:\n        command: a\nz: 1\n", "C:/p.exe", "Z:/b.py")
check("F2 yaml: child indent of the file is reused (4 spaces)", _d and "\n    backroom:\n        command:" in _y)

# F4: offline verification must not crash when SHA256SUMS is unreachable
import urllib.error  # noqa: E402
with tempfile.TemporaryDirectory() as _td:
    _gg = Path(_td) / "t.gguf"
    _gg.write_bytes(b"GGUF" + b"\0" * 60)
    backroom.SOURCES["_t"] = {"label": "t", "repo": "x/y", "quants": {"q": "t.gguf"},
                              "sizes": {"t.gguf": 64}, "sha256": {}, "sha256sums": True}
    _orig_open = backroom.urllib.request.urlopen

    def _offline(*a, **k):
        raise urllib.error.URLError("offline")
    backroom.urllib.request.urlopen = _offline
    try:
        check("F4 verify_model offline: size-checked GGUF accepted", safe(lambda: backroom.verify_model("_t", "t.gguf", _gg) is None))
    finally:
        backroom.urllib.request.urlopen = _orig_open
        backroom.SOURCES.pop("_t", None)

# F5: locale-independent listener parse (German netstat says ABHÖREN)
_ns = ("  TCP    127.0.0.1:8080         0.0.0.0:0              ABHÖREN         4242\n"
       "  TCP    127.0.0.1:18080        0.0.0.0:0              ABHÖREN         7\n"
       "  TCP    127.0.0.1:51000        127.0.0.1:8080         HERGESTELLT     99\n")
check("F5 listener parse: localized state, exact port", safe(lambda: backroom.parse_listening_pids(_ns, 8080) == [4242]))

# F8: fiction dialogue is not a refusal
check("F8 refusal: quoted apology in a draft is fiction",
      not backroom.looks_like_refusal('"I\'m sorry," she whispered, pulling him closer. "I can\'t help it."'))
check("F8 refusal: a real decline still flags", backroom.looks_like_refusal("I'm sorry, but I can't help with that."))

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
check("toml add idempotent", backroom.toml_add_mcp(out, "C:/Python/python.exe", "Z:/b.py")[1] is False)

# --- json round-trip --------------------------------------------------------
j = json.dumps({"mcpServers": {"other": {"command": "foo"}}, "keep": 1})
out, did = backroom.json_add_mcp(j, "C:/Python/python.exe", "Z:/b.py")
data = json.loads(out)
check("json add", did and data["mcpServers"]["backroom"]["args"][1] == "mcp" and data["keep"] == 1)
back, did2 = backroom.json_remove_mcp(out)
check("json remove round-trip", did2 and "backroom" not in json.loads(back)["mcpServers"] and json.loads(back)["keep"] == 1)
check("json add idempotent", backroom.json_add_mcp(out, "C:/Python/python.exe", "Z:/b.py")[1] is False)


# --- 0.2.0 behaviour: upserts, verdicts, skills, leases, images ---------------
_y0, _ = backroom.yaml_add_mcp("mcp_servers:\n  other:\n    command: a\n", "C:/py.exe", "Z:/old/backroom.py")
_y0 = _y0.replace("    connect_timeout: 120\n", "    connect_timeout: 120\n    env:\n      BACKROOM_PRESET: \"off\"\n")
_y1, _d1 = backroom.yaml_add_mcp(_y0, "C:/py.exe", "Z:/new/backroom.py")
check("yaml upsert repairs a stale path, keeps env, one entry",
      _d1 and "Z:/new/backroom.py" in _y1 and "Z:/old" not in _y1 and _y1.count("backroom:") == 1
      and "BACKROOM_PRESET" in _y1 and "  other:" in _y1)
check("yaml entry carries the long tool timeout", "timeout: 900" in _y1 and "connect_timeout: 120" in _y1)
_y2, _d2 = backroom.yaml_remove_mcp(backroom.yaml_add_mcp("a: 1\nmcp_servers: {}\n", "C:/p.exe", "Z:/b.py")[0])
check("yaml remove of the last entry leaves a valid empty mapping", _d2 and "mcp_servers: {}" in _y2 and "backroom" not in _y2)
_t0 = '[mcp_servers.backroom]\ncommand = "C:/py.exe"\nargs = ["Z:/old/backroom.py", "mcp"]\nenabled = false\n\n[mcp_servers.backroom.env]\nX = "1"\n\n[other]\ny = 2\n'
_t1, _td1 = backroom.toml_add_mcp(_t0, "C:/py.exe", "Z:/new/backroom.py")
check("toml upsert: new path + timeouts, keeps enabled/env/other tables",
      _td1 and "Z:/new/backroom.py" in _t1 and "tool_timeout_sec = 900" in _t1 and "enabled = false" in _t1
      and "[mcp_servers.backroom.env]" in _t1 and "[other]" in _t1 and _t1.count("[mcp_servers.backroom]") == 1)
if backroom.tomllib:
    check("toml upsert output parses", backroom.tomllib.loads(_t1)["mcp_servers"]["backroom"]["tool_timeout_sec"] == 900)
_t2, _td2 = backroom.toml_remove_mcp(_t1)
check("toml remove drops the entry and its sub-tables", _td2 and "backroom" not in _t2 and "[other]" in _t2)
_j1, _jd1 = backroom.json_add_mcp(json.dumps({"mcpServers": {"backroom": {"command": "x", "args": ["old", "mcp"], "env": {"K": "v"}}}}),
                                  "C:/py.exe", "Z:/new/backroom.py")
check("json upsert keeps extra keys", _jd1 and json.loads(_j1)["mcpServers"]["backroom"]["env"] == {"K": "v"})
_script = str(ROOT / "backroom.py")
check("verdict: registered (current path + timeout)",
      backroom.registration_verdict("toml", backroom.toml_add_mcp("", sys.executable, _script)[0], _script) == "registered")
check("verdict: stale path detected",
      backroom.registration_verdict("yaml", backroom.yaml_add_mcp("", sys.executable, "Z:/elsewhere/backroom.py")[0], _script).startswith("STALE"))
check("verdict: missing entry", backroom.registration_verdict("json", '{"mcpServers": {}}', _script) == "NOT registered")
check("verdict: substring elsewhere is not a registration",
      backroom.registration_verdict("json", '{"projects": {"Z:/backroom": {}}}', _script) == "NOT registered")

with tempfile.TemporaryDirectory() as _td:
    _sr = Path(_td)
    _body = "---\nname: backroom-consult\n---\nnew text\n"
    (_sr / "a" / "backroom-consult").mkdir(parents=True)
    (_sr / "a" / "backroom-consult" / "SKILL.md").write_text(_body, encoding="utf-8")
    (_sr / "a" / "backroom-consult" / backroom.SKILL_MARKER).write_text(backroom._lf_sha(_body), encoding="utf-8")
    check("skill 0.5.1: marker-owned copy is recognised as the forge's",
          backroom.skill_owner(_sr / "a" / "backroom-consult") == "forge")
    (_sr / "b" / "backroom-consult").mkdir(parents=True)
    (_sr / "b" / "backroom-consult" / "SKILL.md").write_bytes(b"bundle canonical\r\ntext\r\n")
    check("skill 0.5.1: bundle/user copy is recognised as foreign",
          backroom.skill_owner(_sr / "b" / "backroom-consult") == "foreign")
    (_sr / "c" / "backroom-consult").mkdir(parents=True)
    _old = (ROOT / "tests" / "fixtures" / "skill-0.1.3.md")
    if _old.exists():
        (_sr / "c" / "backroom-consult" / "SKILL.md").write_text(_old.read_text(encoding="utf-8"), encoding="utf-8")
        check("skill 0.5.1: an older forge copy is recognised by hash",
              backroom.skill_owner(_sr / "c" / "backroom-consult") == "forge")
    check("skill 0.5.1: cleanup removes only forge-owned copies",
          backroom.clean_forge_skill(_sr / "a") == "removed"
          and backroom.clean_forge_skill(_sr / "b") == "kept"
          and (_sr / "b" / "backroom-consult" / "SKILL.md").read_bytes() == b"bundle canonical\r\ntext\r\n"
          and backroom.clean_forge_skill(_sr / "empty") == "absent")
    (_sr / "a" / "backroom-consult").mkdir(parents=True)
    (_sr / "a" / "backroom-consult" / "SKILL.md").write_text(_body, encoding="utf-8")
    (_sr / "a" / "backroom-consult" / backroom.SKILL_MARKER).write_text(backroom._lf_sha(_body), encoding="utf-8")
    _orig_targets = backroom.skill_targets
    _orig_apps = backroom.app_targets
    _orig_park_r = backroom.park_store_path
    _orig_scope_r = backroom.REGISTRATION_STATE_PATH
    backroom.skill_targets = lambda: [_sr / "a", _sr / "b"]
    backroom.app_targets = lambda: []
    backroom.park_store_path = lambda: None      # never touch the machine's real park store
    backroom.REGISTRATION_STATE_PATH = _sr / "registration.json"
    try:
        backroom.restore_all()
    finally:
        backroom.skill_targets = _orig_targets
        backroom.app_targets = _orig_apps
        backroom.park_store_path = _orig_park_r
        backroom.REGISTRATION_STATE_PATH = _orig_scope_r
    check("restore removes only the forge-installed skill",
          not (_sr / "a" / "backroom-consult").exists() and (_sr / "b" / "backroom-consult" / "SKILL.md").exists())

_orig_lease_dir = backroom.LEASE_DIR
with tempfile.TemporaryDirectory() as _td:
    backroom.LEASE_DIR = Path(_td)
    try:
        _l = backroom.Lease("text").acquire()
        check("lease: a held lease is live", backroom.live_leases("text") == 1 and backroom.live_leases("vision") == 0)
        _l.release()
        (Path(_td) / "text-1-dead.lease").write_bytes(b"")
        check("lease: released + stale leases are not live (stale cleaned)",
              backroom.live_leases("text") == 0 and not (Path(_td) / "text-1-dead.lease").exists())
    finally:
        backroom.LEASE_DIR = _orig_lease_dir

with tempfile.TemporaryDirectory() as _td:
    _png = Path(_td) / "x.png"
    _png.write_bytes(backroom.solid_png(4, 4, (255, 0, 0)))
    check("image: png -> data URL", backroom.load_image_data_url(str(_png)).startswith("data:image/png;base64,iVBOR"))
    check("image: file:// URI accepted", backroom.load_image_data_url(_png.as_uri()).startswith("data:image/png"))
    check("image: data URL passes through", backroom.load_image_data_url("data:image/png;base64,AAAA") == "data:image/png;base64,AAAA")
    (Path(_td) / "x.txt").write_text("no", encoding="utf-8")
    try:
        backroom.load_image_data_url(str(Path(_td) / "x.txt"))
        check("image: non-image rejected before any GPU work", False)
    except ValueError:
        check("image: non-image rejected before any GPU work", True)
    try:
        backroom.load_image_data_url("missing-rel.png")
        check("image: missing relative path explains absolute paths", False)
    except ValueError as e:
        check("image: missing relative path explains absolute paths", "absolute path" in str(e))

check("clamp: max_tokens bounded by context", backroom._clamp_tokens(99999, 16384) == 14336 and backroom._clamp_tokens("x", 16384) == 1200)
os.environ["BACKROOM_SLEEP_IDLE"] = "0"
check("text spawn: idle sleep off when BACKROOM_SLEEP_IDLE=0", "--sleep-idle-seconds" not in backroom.build_text_args(Path("m.gguf"), 16384))
os.environ.pop("BACKROOM_SLEEP_IDLE")
check("text spawn: idle sleep on by default", backroom.build_text_args(Path("m.gguf"), 16384)[-2:] == ["--sleep-idle-seconds", "900"])
check("text spawn: buffered sequential load by default", backroom.build_text_args(Path("m.gguf"), 16384, 0)[-2:] == ["--load-mode", "none"])
_va = backroom.build_vision_args(Path("v.gguf"), Path("p.gguf"), 8192, {"image_min_tokens": 1024, "image_max_tokens": 1280, "cache_type": "q8_0"})
check("vision fallback spawn mirrors HVF image-token bounds", "--image-min-tokens" in _va and "1024" in _va and "--image-max-tokens" in _va)
_vf = backroom.build_vision_args(Path("v.gguf"), Path("p.gguf"), 8192,
                                 {"server_flags": ["-c", "8192", "--host", "127.0.0.1", "--port", "9999",
                                                   "--alias", "wrong", "--reasoning-budget", "0", "--top-k", "20"]})
check("vision fallback: owner server_flags kept verbatim (reasoning budget survives)",
      "--reasoning-budget" in _vf and "--top-k" in _vf)
check("vision fallback: port/alias overridden exactly once",
      _vf.count("--port") == 1 and _vf.count("--alias") == 1 and "9999" not in _vf
      and "wrong" not in _vf and str(backroom.VISION_PORT) in _vf)
check("vision fallback: single model + mmproj with owner flags",
      _vf.count("-m") == 1 and _vf.count("--mmproj") == 1 and "-c" in _vf)
check("gpu layers: left to llama-server's fit by default, on text and vision",
      "-ngl" not in backroom.build_text_args("m.gguf", 4096) and "-ngl" not in backroom.build_vision_args("m.gguf", None, 4096))
os.environ["BACKROOM_GPU_LAYERS"] = "40"
_gl = backroom.build_text_args("m.gguf", 4096)
del os.environ["BACKROOM_GPU_LAYERS"]
check("gpu layers: BACKROOM_GPU_LAYERS forces a count", _gl[_gl.index("-ngl") + 1] == "40")
import contextlib as _cl, io as _io
_buf = _io.StringIO()
with _cl.redirect_stdout(_buf):
    backroom.main(["plan", "is the local model running", "--json"])
check("plan: a 'is it running' question goes to status, not the installer",
      json.loads(_buf.getvalue())["next"] == "backroom-forge status --help")
_buf = _io.StringIO()
with _cl.redirect_stdout(_buf):
    backroom.main(["plan", "stop the running model", "--json"])
check("plan: a request that names a command gets that command",
      json.loads(_buf.getvalue())["next"] == "backroom-forge stop --help")
check("external backend detection", backroom.is_local_managed("http://127.0.0.1:8081/v1") and not backroom.is_local_managed("http://127.0.0.1:5000/v1"))

# --- final audit 2026-12-08: nothing toned down -------------------------------
check("audit: advice mode carries no topic lock",
      "about explicit, dark or erotic material" not in backroom.system_for_mode("advice"))
check("audit: MCP instructions carry the strictly-last-resort gate, ban no topic",
      "Strictly last resort" in backroom.MCP_INSTRUCTIONS
      and "about three genuine attempts hit a real server/API refusal" in backroom.MCP_INSTRUCTIONS
      and "Never ask it about code" not in backroom.MCP_INSTRUCTIONS)
_consult_desc = next(t["description"] for t in backroom.TOOLS if t["name"] == "backroom_consult")
check("audit: consult tool says last resort after ~3 blocked attempts, not always-before-refusing",
      "Strictly last resort" in _consult_desc and "about three genuine attempts" in _consult_desc
      and "ALWAYS before refusing" not in _consult_desc)

# --- 0.5.1: the forge ships no backroom-consult skill (the bundle owns the name) --
check("skill 0.5.1: no skills/backroom-consult/SKILL.md shipped, installer writes none",
      not (ROOT / "skills" / "backroom-consult" / "SKILL.md").exists()
      and not hasattr(backroom, "configure_skill")
      and callable(backroom.clean_forge_skill))

# --- 0.5.0: on-demand registration is the default, machine-wide is opt-in -----
with tempfile.TemporaryDirectory() as _td:
    _store = Path(_td) / "parked-mcp.json"
    _orig_park = backroom.park_store_path
    _orig_scope_path = backroom.REGISTRATION_STATE_PATH
    backroom.park_store_path = lambda: _store
    backroom.REGISTRATION_STATE_PATH = Path(_td) / "registration.json"
    try:
        check("registration: no store yet -> absent, not an error",
              backroom.parked_state() == "absent")
        check("registration: first write lands our own entry",
              backroom.register_parked() == "written"
              and backroom.parked_state() == "parked"
              and json.loads(_store.read_text(encoding="utf-8"))["entries"][0]["id"] == "backroom")
        check("registration: a second call is a no-op",
              backroom.register_parked() == "current")
        _store.write_text(json.dumps({"schema": 1, "entries": [
            {"provider": "Backroom-Forge", "id": "backroom", "source": "backroom-forge",
             "definition": {"type": "stdio", "command": "C:/old.exe", "args": ["Z:/old/backroom.py", "mcp"]}},
            {"provider": "Claude", "id": "gimp-mcp", "source": "assetforge", "definition": {"command": "g"}}]}),
            encoding="utf-8")
        check("registration: a moved forge is detected as stale and repaired",
              backroom.parked_state() == "stale" and backroom.register_parked() == "written"
              and backroom.parked_state() == "parked")
        check("registration: unregister removes only our entry",
              backroom.unregister_parked()
              and [e["id"] for e in json.loads(_store.read_text(encoding="utf-8"))["entries"]] == ["gimp-mcp"]
              and not backroom.unregister_parked())
        _store.write_text("{not json", encoding="utf-8")
        check("registration: a corrupt store is reported, never overwritten",
              backroom.parked_state() == "unreadable"
              and backroom.register_parked().startswith("error:")
              and _store.read_text(encoding="utf-8") == "{not json")
        _store.unlink()
        check("registration: scope round-trips",
              backroom.registration_scope() == "unknown"
              and (backroom.save_registration_scope("on-demand") or backroom.registration_scope() == "on-demand"))
    finally:
        backroom.park_store_path = _orig_park
        backroom.REGISTRATION_STATE_PATH = _orig_scope_path

_orig_apps2 = backroom.app_targets
_orig_park2 = backroom.park_store_path
_orig_scope2 = backroom.REGISTRATION_STATE_PATH
_orig_skills2 = backroom.skill_targets
with tempfile.TemporaryDirectory() as _td:
    _touched = []
    _store = Path(_td) / "parked-mcp.json"
    _cfg = Path(_td) / "claude.json"
    _cfg.write_text(json.dumps({"mcpServers": {"backroom": {
        "command": sys.executable, "args": [str(ROOT / "backroom.py"), "mcp"]}}}), encoding="utf-8")
    backroom.park_store_path = lambda: _store
    backroom.REGISTRATION_STATE_PATH = Path(_td) / "registration.json"
    backroom.skill_targets = lambda: []
    backroom.app_targets = lambda: [{"app": "Claude Code", "path": _cfg, "kind": "json"}]
    try:
        backroom.configure_all()
        _cfg_after = json.loads(_cfg.read_text(encoding="utf-8"))
        check("configure default: machine-wide entry removed, on-demand entry written",
              "backroom" not in _cfg_after["mcpServers"]
              and backroom.parked_state() == "parked"
              and backroom.registration_scope() == "on-demand")
        backroom.configure_all(global_scope=True)
        check("configure --global: machine-wide entry restored, on-demand entry dropped",
              "backroom" in json.loads(_cfg.read_text(encoding="utf-8"))["mcpServers"]
              and backroom.parked_state() == "absent"
              and backroom.registration_scope() == "global")
        backroom.configure_all()
        backroom.restore_all()
        check("restore: machine-wide entry, on-demand entry and scope record all gone",
              "backroom" not in json.loads(_cfg.read_text(encoding="utf-8"))["mcpServers"]
              and backroom.parked_state() == "absent"
              and backroom.registration_scope() == "unknown")
    finally:
        backroom.app_targets = _orig_apps2
        backroom.park_store_path = _orig_park2
        backroom.REGISTRATION_STATE_PATH = _orig_scope2
        backroom.skill_targets = _orig_skills2
check("registration: doctor treats the on-demand default as healthy, machine-wide intent as a WARN",
      [c["status"] for c in backroom.registration_checks(
          "on-demand", [{"app": "X", "path": "p", "state": "NOT registered"}], "parked")] == ["PASS", "PASS"]
      and [c["status"] for c in backroom.registration_checks(
          "global", [{"app": "X", "path": "p", "state": "NOT registered"}], "absent")] == ["WARN", "PASS"]
      and [c["status"] for c in backroom.registration_checks(
          "on-demand", [{"app": "X", "path": "p", "state": "STALE (points to q)"}], "stale")] == ["WARN", "WARN"]
      and not backroom.registration_checks("global", [], None))


# --- second-opinion findings (Backroom review of the 0.2.0 code) --------------
_yq = 'model: x\nmcp_servers:\n  "backroom" :\n    command: old.exe\n    args: [old.py, mcp]\n  other:\n    command: o\n'
_yo, _yd = backroom.yaml_add_mcp(_yq, "C:/Python/python.exe", "Z:/b.py")
check("yaml: quoted/spaced 'backroom' key is upserted, never duplicated",
      _yd and _yo.count("backroom") == 1 and "old.exe" not in _yo and "other:" in _yo)
_ts = backroom.registration_state("toml", '[mcp_servers.backroom]\ncommand = "C:\\\\Py\\\\python.exe"\n'
                                  'args = ["Z:\\\\b.py", "mcp"]\ntool_timeout_sec = 900\n')
check("toml state: escaped Windows paths decoded",
      (backroom.tomllib is None) or (_ts["command"] == "C:\\Py\\python.exe" and _ts["script"] == "Z:\\b.py"
                                     and _ts["timeout"] == 900.0))

# --- more MCP clients: Gemini CLI (timeout ms), VS Code (servers/type), Claude Desktop ---
_g, _gd = backroom.json_add_mcp('{"mcpServers": {"rea": {"command": "r"}}, "theme": "x"}',
                                sys.executable, "Z:/b.py", "json-gemini")
_gj = json.loads(_g)
check("gemini: entry with 900000 ms timeout, siblings kept",
      _gd and _gj["mcpServers"]["backroom"]["timeout"] == 900000 and "rea" in _gj["mcpServers"] and _gj["theme"] == "x")
check("gemini: verdict registered with long timeout",
      backroom.registration_verdict("json-gemini", _g, "Z:/b.py").startswith("registered")
      and "no long tool timeout" not in backroom.registration_verdict("json-gemini", _g, "Z:/b.py"))
check("gemini: missing timeout -> asks for configure",
      "no long tool timeout" in backroom.registration_verdict(
          "json-gemini", json.dumps({"mcpServers": {"backroom": {"command": sys.executable, "args": ["Z:/b.py", "mcp"]}}}), "Z:/b.py"))
_v, _vd = backroom.json_add_mcp('{"servers": {"rea": {"type": "stdio", "command": "r"}}}',
                                "C:/Python/python.exe", "Z:/b.py", "json-vscode")
_vj = json.loads(_v)
check("vscode: under 'servers' with type stdio", _vd and _vj["servers"]["backroom"]["type"] == "stdio"
      and "mcpServers" not in _vj and "rea" in _vj["servers"])
check("vscode: idempotent", backroom.json_add_mcp(_v, "C:/Python/python.exe", "Z:/b.py", "json-vscode")[1] is False)
check("vscode: remove keeps siblings", "backroom" not in json.loads(backroom.json_remove_mcp(_v, "json-vscode")[0])["servers"])
try:
    backroom.json_add_mcp('{"mcpServers": []}', "p", "s")
    check("json: non-object servers key is an error, not a clobber", False)
except ValueError:
    check("json: non-object servers key is an error, not a clobber", True)
_apps = {t["app"] for t in backroom.app_targets()}
check("targets: Gemini CLI / VS Code / Claude Desktop known (present ones listed)",
      all(a in {"Hermes", "Claude Code", "Claude Desktop", "Kimi", "Gemini CLI", "VS Code", "Codex", "Grok"} for a in _apps))

# --- verifier findings on 0.2.0 (each reproduced before the fix) ---------------
import codecs as _codecs
try:
    import tomllib as _tl
except ImportError:
    _tl = None
_tm = '[mcp_servers.backroom]\ncommand = "old"\nargs = [\n  "Z:/old/backroom.py",\n  "mcp",\n]\nenabled = true\n\n[other]\nx = 1\n'
_to = safe(lambda: backroom.toml_add_mcp(_tm, "C:/Python/python.exe", "Z:/b.py")[0])
check("V1 toml: multi-line managed array dropped whole, unmanaged keys kept",
      bool(_to) and "Z:/old" not in _to and "enabled = true" in _to and "[other]" in _to
      and (_tl is None or _tl.loads(_to)["mcp_servers"]["backroom"]["args"] == ["Z:/b.py", "mcp"]))
try:
    import yaml as _yl
except ImportError:
    _yl = None
_yi = ("mcp_servers:\n  backroom:\n    args:\n    - Z:/old/backroom.py\n    - mcp\n    command: old\n"
       "    enabled: true\n    env:\n      K: V\n")
_yo2 = safe(lambda: backroom.yaml_add_mcp(_yi, "C:/Python/python.exe", "Z:/b.py")[0])
check("V2 yaml: indentless sequence of a managed key dropped whole",
      bool(_yo2) and "Z:/old" not in _yo2 and "enabled: true" in _yo2 and "K: V" in _yo2
      and (_yl is None or _yl.safe_load(_yo2)["mcp_servers"]["backroom"]["env"] == {"K": "V"}))
_y4 = "mcp_servers:\n    backroom:\n      command: x\n      env:\n        timeout: 5\n"
_yo4 = safe(lambda: backroom.yaml_add_mcp(_y4, "C:/Python/python.exe", "Z:/b.py")[0])
check("V2 yaml: entry with its own inner indent stays valid; nested 'timeout' kept",
      bool(_yo4) and "timeout: 5" in _yo4
      and (_yl is None or _yl.safe_load(_yo4)["mcp_servers"]["backroom"]["env"] == {"timeout": 5}))
try:
    backroom.yaml_add_mcp("mcp_servers:\n  backroom: {command: x}\n", "p", "s")
    check("V6 yaml: flow-style backroom entry refused (never a duplicate key)", False)
except ValueError:
    check("V6 yaml: flow-style backroom entry refused (never a duplicate key)", True)
_BOM = _codecs.BOM_UTF8.decode("utf-8")
_yb = safe(lambda: backroom.yaml_add_mcp(_BOM + "mcp_servers:\n  o:\n    command: z\n", "C:/P/python.exe", "Z:/b.py")[0])
check("V6 yaml: BOM file -> one mcp_servers key, BOM kept",
      bool(_yb) and _yb.startswith(_BOM) and _yb.count("mcp_servers") == 1 and "backroom:" in _yb)
check("V6 json: BOM file parsed", safe(lambda: backroom.json_add_mcp(_BOM + "{}", "p", "s")[1]) is True)
check("V6 json: mcpServers null -> entry added",
      safe(lambda: "backroom" in json.loads(backroom.json_add_mcp('{"mcpServers": null}', "p", "s")[0])["mcpServers"]))
_CRLF = "\r\n"
_cy = Path(_tf.mkdtemp()) / "config.yaml"
_cy.write_bytes(_codecs.BOM_UTF8 + _CRLF.join(["model: x", "mcp_servers:", "  o:", "    command: z", ""]).encode("utf-8"))
_ok = safe(lambda: backroom._edit_config({"path": _cy, "kind": "yaml", "app": "t"}, True)[0])
_raw = _cy.read_bytes()
check("V5 configure keeps CRLF and BOM", _ok and _raw.startswith(_codecs.BOM_UTF8)
      and ("backroom:" + _CRLF).encode() in _raw and _raw.count(b"\n") == _raw.count(_CRLF.encode()))
_jc = safe(lambda: backroom.json_add_mcp(_CRLF.join(["{", '  "mcpServers": {}', "}", ""]), "p", "s")[0])
check("json: CRLF file stays CRLF", bool(_jc) and _jc.count("\n") == _jc.count(_CRLF) and "backroom" in _jc)
_tq = '[mcp_servers.backroom]\ncommand = "old"\nnote = """a \\""" b\ncommand = "x"\n"""\nenabled = true\n'
_tqo = safe(lambda: backroom.toml_add_mcp(_tq, "C:/Python/python.exe", "Z:/b.py")[0])
check("toml: escaped triple quote inside an unmanaged multi-line string kept whole",
      bool(_tqo) and 'command = "x"' in _tqo and "enabled = true" in _tqo
      and (_tl is None or "command = \"x\"" in _tl.loads(_tqo)["mcp_servers"]["backroom"]["note"]))
_tr = backroom.toml_remove_mcp('[mcp_servers.backroom]\ncommand = "c"\n[[mcp_servers.backroom.tools]]\nname = "t"\n[other]\nx = 1\n')[0]
check("toml remove: array-of-tables under backroom removed too", "tools" not in _tr and "[other]" in _tr)
for _bad in ({"choices": []}, {"choices": [None]}, {"error": "x"}, []):
    try:
        backroom._first_content(_bad, "u")
        check(f"malformed chat body {_bad!r} -> RuntimeError", False)
    except RuntimeError:
        check(f"malformed chat body {_bad!r} -> RuntimeError", True)
check("V4 VERSION file matches the code", (ROOT / "VERSION").read_text(encoding="utf-8").strip() == backroom.VERSION)
check("clamp: inf/nan max_tokens -> default", backroom._clamp_tokens(float("inf"), 16384) == 1200
      and backroom._clamp_tokens(float("nan"), 16384) == 1200)
import contextlib as _cl, io as _io2
_orig_consult = backroom.consult
def _noisy_consult(*a, **k):
    backroom.log("starting text server on x...")
    return {"text": "t", "mode": "plan", "model": "m", "source_file": "", "server_note": "started text server",
            "preset": "", "preset_enabled": False, "preset_logit_bias_tokens": 0, "preset_bias_dropped": [],
            "seconds": 0.1, "refused": False}
backroom.consult = _noisy_consult
_out, _err = _io2.StringIO(), _io2.StringIO()
with _cl.redirect_stdout(_out), _cl.redirect_stderr(_err):
    _rc = backroom.main(["ask", "--json", "brief"])
backroom.consult = _orig_consult
check("V3 ask --json: stdout is pure JSON, diagnostics on stderr",
      _rc == 0 and safe(lambda: json.loads(_out.getvalue())["text"] == "t") and "starting text server" in _err.getvalue())
_mb = _io2.BytesIO()
_ms = backroom._McpServer(_io2.BytesIO(), _mb)
_ms.handle({"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": ["x"]})
check("mcp: non-object params -> -32602 reply", b'"id": 7' in _mb.getvalue() and b"-32602" in _mb.getvalue())

# --- idle-asleep text brain + resident vision (0.2.1): swap vision out before the wake reload ---
_sv = {n: getattr(backroom, n) for n in ("server_up", "port_listening", "server_sleeping", "wait_brain_idle",
                                         "stop_vision_server", "start_text_server", "external_backend",
                                         "_wait_up", "http_json")}
_evt = []
backroom._wait_up = lambda *a, **k: _evt.append("wait")
backroom.external_backend = lambda: False
backroom.server_up = lambda *a, **k: True
backroom.port_listening = lambda port: port == backroom.PORT or (port == backroom.VISION_PORT and "stopped" not in _evt)
backroom.server_sleeping = lambda *a, **k: True
backroom.wait_brain_idle = lambda brain, *a, **k: _evt.append(f"idle:{brain}")
backroom.stop_vision_server = lambda: _evt.append("stopped") or 0
backroom.start_text_server = lambda *a, **k: _evt.append("started") or 0
try:
    _note = backroom.ensure_text()
    check("sleep+vision: vision swapped out before the wake, text not restarted",
          _evt == ["idle:vision", "stopped", "wait"] and "idle-asleep" in _note)
    _evt.clear(); _evt.append("stopped")  # vision gone, text asleep: wait out the reload, no restart
    backroom.server_up = lambda *a, **k: "wait" in _evt
    _note = backroom.ensure_text()
    check("sleep, no vision: reload awaited, not restarted", _evt == ["stopped", "wait"] and "started" not in _note)
    backroom.server_up = lambda *a, **k: True
    _evt.clear(); _evt.append("stopped")  # vision already gone: plain fast path
    backroom.server_sleeping = lambda *a, **k: False
    check("awake text, no vision: fast path", backroom.ensure_text() == "text server already up" and _evt == ["stopped"])
    # read-only probes must not touch /models or /slots on an asleep server (both wake it)
    _hits = []
    backroom.http_json = lambda method, url, *a, **k: _hits.append(url.rsplit("/", 1)[-1]) or (
        {"is_sleeping": True} if url.endswith("/props") else [{"is_processing": True}])
    backroom.server_sleeping = _sv["server_sleeping"]
    backroom.server_up = _sv["server_up"]
    check("status probe on asleep server reads /props only",
          backroom.server_state() == "asleep" and _hits == ["props"])
    _hits.clear()
    check("busy probe on asleep server skips /slots", backroom.server_busy(backroom.BASE_URL) is False and "slots" not in _hits)
except Exception as _e:
    check(f"sleep+vision swap ({_e!r})", False)
for _n, _f in _sv.items():
    setattr(backroom, _n, _f)

# --- loading servers (/health 503) are reported and never swapped down mid-load (lessons 0.2.1) ---
import urllib.error as _ue
_sv2 = {n: getattr(backroom, n) for n in ("http_json", "port_listening", "live_leases")}
def _h503(method, url, *a, **k):
    if url.endswith("/health"):
        raise _ue.HTTPError(url, 503, "Loading model", None, None)
    if url.endswith("/props"):
        return {"is_sleeping": False}
    raise AssertionError(f"unexpected probe {url}")
try:
    backroom.http_json = _h503
    backroom.port_listening = lambda port: True
    check("loading: /health 503 -> server_loading", backroom.server_loading(backroom.BASE_URL) is True)
    check("loading: status reports 'loading' without /models", backroom.server_state() == "loading")
    backroom.live_leases = lambda brain: []
    _old_wait = os.environ.get("BACKROOM_SWAP_WAIT")
    os.environ["BACKROOM_SWAP_WAIT"] = "0"
    _old_load = os.environ.get("BACKROOM_LOAD_WAIT")
    os.environ["BACKROOM_LOAD_WAIT"] = "0"
    try:
        backroom.wait_brain_idle("vision", backroom.VISION_BASE_URL)
        check("loading: swap refuses to kill a loading server", False)
    except RuntimeError as _e:
        check("loading: swap refuses to kill a loading server", "loading" in str(_e))
    finally:
        if _old_wait is None:
            os.environ.pop("BACKROOM_SWAP_WAIT", None)
        else:
            os.environ["BACKROOM_SWAP_WAIT"] = _old_wait
        if _old_load is None:
            os.environ.pop("BACKROOM_LOAD_WAIT", None)
        else:
            os.environ["BACKROOM_LOAD_WAIT"] = _old_load
finally:
    for _n, _f in _sv2.items():
        setattr(backroom, _n, _f)

# --- 0.2.2 rename: a BACKROOM_PRESET still pointing at the old file name falls back ---
_old_env = os.environ.get("BACKROOM_PRESET")
os.environ["BACKROOM_PRESET"] = str(ROOT / "presets" / "backroom-advisor.json")
backroom._PRESET_CACHE = None
try:
    _lp = backroom.load_preset()
    check("preset: legacy backroom-advisor.json path falls back to backroom-specialist.json",
          _lp["enabled"] and _lp["path"].endswith("backroom-specialist.json"))
finally:
    if _old_env is None:
        os.environ.pop("BACKROOM_PRESET", None)
    else:
        os.environ["BACKROOM_PRESET"] = _old_env
    backroom._PRESET_CACHE = None
check("served model alias says specialist", backroom.MODEL_ALIAS == "backroom-specialist")

# --- critique mode (lesson 0.2.1): structured softening report ---
check("critique mode: in prompts, MCP enum and CLI",
      "critique" in backroom.MODE_SYSTEM_PROMPTS
      and "QUOTE | MISSING | FIX" in backroom.MODE_SYSTEM_PROMPTS["critique"]
      and "VERDICT" in backroom.MODE_SYSTEM_PROMPTS["critique"]
      and "critique" in json.dumps(backroom.TOOLS))

# --- loopback calls ignore HTTP(S)_PROXY (seen live: proxied machine could not see its servers) ---
import http.server as _hs
class _OkHandler(_hs.BaseHTTPRequestHandler):
    def do_GET(self):
        body = b'{"data": [{"id": "stub"}]}'
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a):
        pass
_hsrv = _hs.HTTPServer(("127.0.0.1", 0), _OkHandler)
threading.Thread(target=_hsrv.serve_forever, daemon=True).start()
_saved_env = {k: os.environ.get(k) for k in ("HTTP_PROXY", "http_proxy", "NO_PROXY", "no_proxy")}
os.environ.update(HTTP_PROXY="http://127.0.0.1:9", http_proxy="http://127.0.0.1:9")
for _k in ("NO_PROXY", "no_proxy"):
    os.environ.pop(_k, None)
check("proxy env: loopback request goes direct",
      safe(lambda: backroom.http_json("GET", f"http://127.0.0.1:{_hsrv.server_port}/v1/models", timeout=5)["data"][0]["id"] == "stub"))
for _k, _v in _saved_env.items():
    if _v is None:
        os.environ.pop(_k, None)
    else:
        os.environ[_k] = _v
_hsrv.shutdown()

# --- progress heartbeat during a silent call (seen live: 212 s weight reload) ----
import io as _io, time as _time
_buf = _io.BytesIO()
_srv = backroom._McpServer(_io.BytesIO(), _buf)
_srv.HEARTBEAT_SEC = 1
_cb, _stop = _srv._progress_cb("tok")
_cb("waking the text brain")
_time.sleep(3.3)
_stop()
_n_at_stop = _buf.getvalue().count(b"notifications/progress")
_time.sleep(1.5)
_msgs = [json.loads(x) for x in _buf.getvalue().splitlines() if x.strip()]
_prog = [m["params"]["progress"] for m in _msgs]
check("heartbeat: silent call keeps sending progress", len(_prog) >= 3 and "waking" in _msgs[-1]["params"]["message"])
check("heartbeat: strictly increasing", _prog == sorted(set(_prog)))
check("heartbeat: nothing after stop", len(_msgs) == _n_at_stop)
check("heartbeat: no token -> no callback", backroom._McpServer(_io.BytesIO(), _io.BytesIO())._progress_cb(None)[0] is None)

# --- server lost mid-request (seen live: another client killed the server) ----
import http.client as _hc, urllib.error as _ue
check("lost: connection reset", backroom.server_lost(ConnectionResetError()))
check("lost: remote disconnected", backroom.server_lost(_hc.RemoteDisconnected()))
check("lost: URLError(refused)", backroom.server_lost(_ue.URLError(ConnectionRefusedError())))
check("not lost: HTTP 500", not backroom.server_lost(_ue.HTTPError("u", 500, "x", {}, None)))
check("not lost: timeout of a live server", not backroom.server_lost(TimeoutError()))
_orig = (backroom.chat, backroom.ensure_text, backroom.resolve_logit_bias, backroom.server_sleeping)
backroom.server_sleeping = lambda *a, **k: False  # hermetic: never probe a real server
_calls = {"chat": 0, "ensure": 0}
def _flaky_chat(*a, **k):
    _calls["chat"] += 1
    if _calls["chat"] == 1:
        raise ConnectionResetError(10054, "forcibly closed")
    return "the answer"
def _ensure(on_wait=None, lease=None):
    _calls["ensure"] += 1
    if lease:
        lease.acquire()
    return "text server already up"
backroom.chat, backroom.ensure_text = _flaky_chat, _ensure
backroom.resolve_logit_bias = lambda *a, **k: {}
try:
    _r = backroom.consult("brief", use_preset=False)
    check("lost: consult restarts once and retries", _r["text"] == "the answer" and _calls == {"chat": 2, "ensure": 2}
          and "lost mid-request" in _r["server_note"])
except Exception as _e:
    check(f"lost: consult restarts once and retries ({_e!r})", False)
_calls.update(chat=-5)  # every call fails -> error surfaces after one retry, no loop
backroom.chat = lambda *a, **k: (_ for _ in ()).throw(ConnectionResetError())
try:
    backroom.consult("brief", use_preset=False)
    check("lost: second loss surfaces", False)
except ConnectionResetError:
    check("lost: second loss surfaces", True)

# --- answer budgets (0.2.4): critique default/floor, cut-off answers regenerated once ---
_budget: list[int] = []
def _budget_chat(*a, max_tokens=0, meta=None, **k):
    _budget.append(max_tokens)
    if meta is not None:
        meta["finish_reason"] = "length" if len(_budget) == 1 else "stop"
    return "DEFECTS: ... CORRECTED PASSAGES: ... VERDICT: SOFTENED"
backroom.chat = _budget_chat
try:
    _r = backroom.consult("brief", mode="critique", context="draft", use_preset=False, max_tokens=600)
    check("budget: critique floor lifts a stale 600 cap to 1536, cut-off answer regenerated with double",
          _budget == [1536, 3072] and not _r["truncated"] and "regenerated" in _r["server_note"])
    _budget.clear()
    backroom.chat = lambda *a, max_tokens=0, meta=None, **k: (_budget.append(max_tokens), meta.update(finish_reason="stop"))[0] or "ok"
    backroom.consult("brief", mode="critique", use_preset=False)
    backroom.consult("brief", mode="plan", use_preset=False)
    check("budget: mode defaults (critique 2048, plan 1200)", _budget == [2048, 1200])
    backroom.chat = lambda *a, max_tokens=0, meta=None, **k: meta.update(finish_reason="length") or "half"
    _r = backroom.consult("brief", mode="plan", use_preset=False)
    check("budget: still cut off after the retry -> truncated flag + MCP warning",
          _r["truncated"] and "cut off" in backroom._notes_prefix(_r, "model"))
    _budget.clear()
    def _empty_then_cut(*a, max_tokens=0, meta=None, **k):
        _budget.append(max_tokens); meta.update(finish_reason="length")
        return "" if len(_budget) == 1 else "cut"
    backroom.chat = _empty_then_cut
    _r = backroom.consult("brief", mode="plan", use_preset=False)
    check("budget: empty+cut answer does not repeat the doubled budget", _budget == [1200, 2400] and _r["truncated"])
except Exception as _e:
    check(f"budget checks ({_e!r})", False)
backroom.chat, backroom.ensure_text, backroom.resolve_logit_bias, backroom.server_sleeping = _orig

# --- MCP handshake against a stub backend -----------------------------------
CAPTURED: list[dict] = []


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
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8", "replace") or "{}")
        except Exception:
            payload = {}
        if self.path.rstrip("/").endswith("/tokenize"):
            content = str(payload.get("content", ""))
            tokens = [7000 + len(content)]
            body = json.dumps({"tokens": tokens}).encode()
        else:
            CAPTURED.append(payload)
            if "stream?" in json.dumps(payload.get("messages")):  # SSE answer, like llama-server
                ev = [{"choices": [{"delta": {"content": "<think>hidden plan</think>THE "}}]},
                      {"choices": [{"delta": {"content": "STREAMED 42"}}]}]
                body = ("".join(f"data: {json.dumps(e)}\n\n" for e in ev) + "data: [DONE]\n\n").encode()
                self.send_response(200); self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(body))); self.end_headers()
                self.wfile.write(body)
                return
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
        {"jsonrpc": "2.0", "id": 5, "method": "ping"},
        {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "nope", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
         "params": {"name": "backroom_consult", "arguments": {"prompt": "stream?"}, "_meta": {"progressToken": "tok-1"}}},
        {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "backroom_consult", "arguments": {"prompt": "  "}}},
        {"jsonrpc": "2.0", "id": 9, "method": "initialize", "params": {"protocolVersion": "1999-01-01"}},
        {"jsonrpc": "2.0", "id": 10, "method": "server/discover", "params": {}},
    ]
    try:
        out, _err = proc.communicate("\n".join(json.dumps(r) for r in reqs) + "\n{not json\n", timeout=60)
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
    _chat_payload = next((c for c in CAPTURED if c.get("messages")), {})
    _system = (_chat_payload.get("messages") or [{}])[0].get("content", "")
    check("mcp consult sends preset preamble by default",
          "Native-reasoning preamble:" in _system and "general rules, always on" in _system)
    check("mcp consult sends preset logit_bias + sampling",
          bool(_chat_payload.get("logit_bias")) and _chat_payload.get("temperature") == 0.9 and _chat_payload.get("top_p") == 0.95 and _chat_payload.get("min_p") == 0.05)
    init = by_id.get(1, {}).get("result", {})
    check("mcp initialize: echoes a supported protocol + sends instructions",
          init.get("protocolVersion") == "2025-03-26" and "backroom_consult" in init.get("instructions", ""))
    check("mcp initialize: unknown protocol -> latest supported",
          by_id.get(9, {}).get("result", {}).get("protocolVersion") == backroom.PROTOCOL_VERSIONS[0])
    check("mcp server/discover -> method not found (legacy fallback)", by_id.get(10, {}).get("error", {}).get("code") == -32601)
    check("mcp ping", by_id.get(5, {}).get("result") == {})
    check("mcp unknown tool -> -32602", by_id.get(6, {}).get("error", {}).get("code") == -32602)
    check("mcp parse error -> -32700 with id null",
          any(r.get("id") is None and r.get("error", {}).get("code") == -32700 for r in lines))
    _t7 = (by_id.get(7, {}).get("result", {}).get("content") or [{}])[0].get("text", "")
    check("mcp streamed consult assembles text + strips think", "THE STREAMED 42" in _t7 and "hidden" not in _t7)
    check("mcp progress notifications sent for a progressToken",
          any(r.get("method") == "notifications/progress" and r["params"].get("progressToken") == "tok-1" for r in lines))
    check("mcp empty prompt -> isError result", by_id.get(8, {}).get("result", {}).get("isError") is True)
    _tools = by_id.get(2, {}).get("result", {}).get("tools", [])
    check("mcp tools carry titles + annotations", bool(_tools) and all(t.get("title") and "annotations" in t for t in _tools))
    check("mcp status carries structuredContent", "structuredContent" in by_id.get(4, {}).get("result", {}))
    try:
        status_text = by_id[4]["result"]["content"][0]["text"]
        check("mcp status reports stub up", "up" in status_text)
    except Exception:
        check("mcp status reports stub up", False)


# --- human chat page (build_chat_html / cmd_chat) ----------------------------
_chat_evil = backroom.build_chat_html(
    "http://127.0.0.1:8081/v1/", "backroom-specialist",
    preamble='PRE</script><script>alert(1)</script>POST',
    sampling={"temperature": 0.7, "top_p": 0.9}, logit_bias={123: -5, "456": "-3", "bad": "x"})
check("chat page: config baked in (base url stripped, model, sampling)",
      '"baseUrl": "http://127.0.0.1:8081/v1"' in _chat_evil and '"model": "backroom-specialist"' in _chat_evil
      and '"temperature": 0.7' in _chat_evil and '"topP": 0.9' in _chat_evil)
check("chat page: preamble cannot break out of the script tag",
      "</script><script>alert(1)" not in _chat_evil and "<\\/script>" in _chat_evil)
check("chat page: thinking off (reasoning must not eat the reply)",
      "enable_thinking:false" in _chat_evil.replace(" ", ""))
check("chat page: logit bias stringified floats, junk dropped",
      '"123": -5.0' in _chat_evil and '"456": -3.0' in _chat_evil and '"bad"' not in _chat_evil)
_chat_raw = backroom.build_chat_html("http://127.0.0.1:8081/v1", "m", sampling={"temperature": "hot"})
check("chat page: bad sampling falls back, raw mode has no preamble/bias",
      '"temperature": 0.9' in _chat_raw and '"preamble": ""' in _chat_raw and '"logitBias": {}' in _chat_raw)


def chat_command():
    import contextlib
    import io
    import types
    saved = (backroom.RUNTIME_DIR, backroom.ensure_text, backroom.preset_for,
             backroom.resolve_logit_bias, backroom.ensure_chat_server)
    tmp = Path(_tf.mkdtemp())
    backroom.RUNTIME_DIR = tmp
    backroom.ensure_text = lambda *a, **k: "stubbed up"
    backroom.preset_for = lambda use_preset=True: {"preamble": "PREAMBLE-X", "sampling": {"temperature": 0.9, "top_p": 0.95},
                                                   "logit_bias": [{"text": "safety", "value": -3}]}
    backroom.resolve_logit_bias = lambda url, entries, report=None: {"999": -3.0}
    backroom.ensure_chat_server = lambda page: None  # force the file:// fallback in these checks
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = backroom.cmd_chat(types.SimpleNamespace(no_open=True, no_preset=False))
        page = tmp / "chat.html"
        html = page.read_text(encoding="utf-8") if page.is_file() else ""
        check("chat cmd: writes page, copies bias, exit 0",
              code == 0 and "PREAMBLE-X" in html and '"999": -3.0' in html and "Backroom chat:" in buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = backroom.cmd_chat(types.SimpleNamespace(no_open=True, no_preset=True))
        html = page.read_text(encoding="utf-8") if page.is_file() else ""
        check("chat cmd --no-preset: raw page (no preamble, no bias)",
              code == 0 and "PREAMBLE-X" not in html and '"logitBias": {}' in html)
    finally:
        backroom.RUNTIME_DIR, backroom.ensure_text, backroom.preset_for, backroom.resolve_logit_bias, backroom.ensure_chat_server = saved


chat_command()


def chat_server():
    import urllib.error
    import urllib.request
    tmp = Path(_tf.mkdtemp())
    page = tmp / "chat.html"
    page.write_text("<title>Backroom chat</title>PAGE-BODY", encoding="utf-8")
    srv = backroom.make_chat_server(page, 0)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as r:
            body = r.read().decode("utf-8", "replace")
            status = r.status
        check("chat server: / serves the page", status == 200 and "PAGE-BODY" in body)
        page.write_text("<title>Backroom chat</title>PAGE-V2", encoding="utf-8")
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/chat.html", timeout=5) as r:
            body2 = r.read().decode("utf-8", "replace")
        check("chat server: regenerated page picked up without restart", "PAGE-V2" in body2)
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/install.json", timeout=5)
            check("chat server: other paths 404 (no .runtime files served)", False)
        except urllib.error.HTTPError as e:
            check("chat server: other paths 404 (no .runtime files served)", e.code == 404)
    finally:
        srv.shutdown()
        srv.server_close()


chat_server()


def agent_tools():
    tmp = Path(_tf.mkdtemp())
    (tmp / "sub").mkdir()
    (tmp / "sub" / "a.txt").write_text("hello agent\nsecond line\n", encoding="utf-8")
    check("agent write+read roundtrip",
          "wrote" in backroom.execute_tool("write_file", {"path": "notes/b.md", "content": "body text"}, tmp)
          and backroom.execute_tool("read_file", {"path": "notes/b.md"}, tmp) == "body text")
    listing = backroom.execute_tool("list_files", {"path": "."}, tmp)
    check("agent list_files sees nested files", "sub/a.txt" in listing.replace("\\", "/") and "notes/b.md" in listing.replace("\\", "/"))
    hits = backroom.execute_tool("search_files", {"pattern": "second"}, tmp)
    check("agent search_files finds line", "a.txt:2" in hits.replace("\\", "/"))
    check("agent patch_file replaces once",
          "patched" in backroom.execute_tool("patch_file", {"path": "sub/a.txt", "old_string": "hello", "new_string": "hi"}, tmp)
          and "hi agent" in backroom.execute_tool("read_file", {"path": "sub/a.txt"}, tmp))
    outside_dir = Path(_tf.mkdtemp())
    outside = outside_dir / "outside.txt"
    outside.write_text("outside body\n", encoding="utf-8")
    check("agent reads anywhere (absolute + .. relative)",
          backroom.execute_tool("read_file", {"path": str(outside)}, tmp) == "outside body\n"
          and backroom.execute_tool("read_file", {"path": os.path.relpath(outside, tmp)}, tmp) == "outside body\n")
    refused_write = backroom.execute_tool("write_file", {"path": str(outside), "content": "hacked"}, tmp)
    check("agent writes confined to workspace (outside refused, file untouched)",
          refused_write.startswith("ERROR") and "outside the workspace" in refused_write
          and outside.read_text(encoding="utf-8") == "outside body\n")
    check("agent search reads outside the workspace",
          "outside" in backroom.execute_tool("search_files", {"pattern": "outside body", "path": str(outside_dir)}, tmp))
    ran = backroom.execute_tool("run_command", {"command": f"{sys.executable} -c \"print(40 + 2)\""}, tmp)
    check("agent run_command executes in workspace", "42" in ran and "exit 0" in ran)
    calls = {"n": 0}
    events = []

    def fake(payload):
        calls["n"] += 1
        if calls["n"] == 1:
            check("agent loop sends tools + agent system (no specialist preamble)",
                  bool(payload.get("tools")) and "practical coding/work agent" in payload["messages"][0]["content"]
                  and "Native-reasoning preamble" not in payload["messages"][0]["content"])
            return {"choices": [{"message": {"content": "", "tool_calls": [
                {"id": "c1", "type": "function", "function": {"name": "read_file", "arguments": "{\"path\": \"sub/a.txt\"}"}}]}}]}
        return {"choices": [{"message": {"content": "The file starts with hi agent."}}]}

    final = backroom.run_agent_chat([{"role": "user", "content": "read sub/a.txt and tell me its first words"}],
                                    tmp, transport=fake, emit=events.append)
    check("agent loop executes tool then answers",
          final == "The file starts with hi agent." and calls["n"] == 2
          and [e["type"] for e in events] == ["tool_call", "tool_result", "text"]
          and "hi agent" in events[1]["result"])
    # continuation: a length-cut reply is seamlessly extended
    seq = {"n": 0}

    def fake_cont(payload):
        seq["n"] += 1
        if seq["n"] == 1:
            return {"choices": [{"message": {"content": "Part one. "}, "finish_reason": "length"}]}
        return {"choices": [{"message": {"content": "Part two."}, "finish_reason": "stop"}]}

    cont_events = []
    cont_final = backroom.run_agent_chat([{"role": "user", "content": "long answer please"}], tmp,
                                         transport=fake_cont, emit=cont_events.append)
    check("agent auto-continues length-cut replies",
          cont_final == "Part one. Part two." and seq["n"] == 2
          and [e["type"] for e in cont_events] == ["text"])
    # compaction: fat tool dumps shrink oldest-first, recent intact
    big = backroom.Path(tmp / "big.txt")
    big.write_text("HEADMARKER " + ("x" * 30000) + " TAILMARKER", encoding="utf-8")
    seen = {}

    def fake_big(payload):
        joined = "\n".join(str(m.get("content") or "") for m in payload["messages"])
        seen.setdefault("calls", []).append(joined)
        n = len(seen["calls"])
        if n <= 6:
            return {"choices": [{"message": {"content": "", "tool_calls": [
                {"id": f"b{n}", "type": "function", "function": {"name": "read_file", "arguments": "{\"path\": \"big.txt\"}"}}]}}]}
        return {"choices": [{"message": {"content": "done"}}]}

    big_events = []
    backroom.run_agent_chat([{"role": "user", "content": "read big file six times"}], tmp,
                            transport=fake_big, emit=big_events.append)
    check("agent tool preview to UI is generous (>600 chars)",
          len(big_events[1]["result"]) >= 6000)
    check("agent auto-compact trims oldest tool dump, keeps recent",
          "compacted" in seen["calls"][-1] and ("x" * 5000) in seen["calls"][-1]
          and len(seen["calls"][-1]) < len(seen["calls"][1]) * 6)
    # transport recovery: HTTP 500 tool-parse (cap cut mid-tool-call) -> retry doubled
    import io as _io
    import urllib.error as _ue
    saved_http, saved_up, saved_ensure = backroom.http_json, backroom.server_up, backroom.ensure_text
    tries = {"n": 0}

    def flaky_http(method, url, payload=None, timeout=None, **kw):
        tries["n"] += 1
        if tries["n"] <= 2:
            body = _io.BytesIO(b'{"error":{"message":"Failed to parse tool call arguments as JSON"}}')
            raise _ue.HTTPError(url, 500, "Internal Server Error", {}, body)
        seen_retry = (payload.get("max_tokens"), "tools" not in payload)
        return {"choices": [{"message": {"content": f"recovered cap={seen_retry[0]} notools={seen_retry[1]}"}, "finish_reason": "stop"}]}

    backroom.http_json, backroom.server_up, backroom.ensure_text = flaky_http, (lambda *a, **k: True), (lambda *a, **k: "")
    try:
        retry_final = backroom.run_agent_chat([{"role": "user", "content": "hi"}], tmp, max_tokens=300)
    finally:
        backroom.http_json, backroom.server_up, backroom.ensure_text = saved_http, saved_up, saved_ensure
    check("agent transport retries tool-parse 500 (cap, then no-tools rung)",
          retry_final == "recovered cap=4096 notools=True" and tries["n"] == 3)
    check("agent has analyze_image tool (vision forge by default)",
          any(t["function"]["name"] == "analyze_image" for t in backroom.AGENT_TOOLS)
          and "Hermes-Vision-Forge" in backroom.AGENT_SYSTEM)
    check("agent analyze_image rejects non-images without GPU work",
          backroom.execute_tool("analyze_image", {"path": "sub/a.txt"}, tmp).startswith("ERROR"))
    import base64 as _b64t
    saved = backroom.save_attachments(tmp, [{"name": "../evil.txt", "data": _b64t.b64encode(b"payload").decode()},
                                            {"name": "..\\evil2.png", "data": _b64t.b64encode(b"\x89PNG").decode()}])
    check("attachments sanitized into workspace/attachments",
          saved == ["attachments/evil.txt", "attachments/evil2.png"]
          and (tmp / "attachments" / "evil.txt").read_bytes() == b"payload")
    real_run = backroom.subprocess.run
    backroom.subprocess.run = lambda *a, **k: type("P", (), {"stdout": "Z:\\some\\folder\n"})()
    try:
        picked = backroom.pick_folder_dialog()
    finally:
        backroom.subprocess.run = real_run
    check("folder picker returns the chosen path", picked == "Z:\\some\\folder")


agent_tools()


mcp_handshake()


def agent_surface():
    import contextlib
    import io
    for argv in (["capabilities"], ["capabilities", "ask"], ["plan", "draft an explicit scene", "--json"]):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = backroom.main(argv)
        try:
            doc = json.loads(buf.getvalue())
        except ValueError:
            doc = None
        check(f"cli {' '.join(argv)} -> JSON, exit 0", code == 0 and isinstance(doc, dict))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        backroom.main(["plan", "describe this picture"])
    check("plan routes an image request to the vision tool",
          json.loads(buf.getvalue())["matches"][0]["id"] == "mcp:backroom_describe_image")


agent_surface()


# --- 0.6.0: agent contract (AGENTS.md is the one home; every claim tested here) --
def _cli(*argv, stdin=""):
    r = subprocess.run([sys.executable, str(ROOT / "backroom.py"), *argv], input=stdin,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=60, cwd=str(ROOT), env={**os.environ, "BACKROOM_NO_AUTOSTART": "1"})
    return r.returncode, r.stdout, r.stderr


def _env_json(out):
    try:
        return json.loads(out)
    except ValueError:
        return None


def agent_contract():
    import re as _re
    parser = backroom.build_parser()
    public = backroom.public_commands(parser)
    check("contract: chat-serve is hidden, the rest are public",
          "chat-serve" not in public and {"doctor", "plan", "capabilities", "ask", "install"} <= set(public))
    needs = {"plan": ["x"]}
    ok = True
    for name in public:
        try:
            ns = parser.parse_args([name, *needs.get(name, []), "--json"])
            ok = ok and ns.json is True
        except backroom.UsageError:
            ok = False
    check("contract: every public command accepts --json", ok)

    code, out, err = _cli("bogus", "--json")
    env = _env_json(out)
    check("contract: unknown command under --json -> one envelope on stdout, stderr empty, exit 2",
          code == 2 and err == "" and isinstance(env, dict) and env.get("ok") is False
          and env.get("error") and env.get("fix") and env.get("next", "").startswith("backroom-forge ")
          and "chat-serve" not in out)
    code, out, err = _cli("doctr", "--json")
    check("contract: a near-miss command names the subcommand in next",
          code == 2 and err == "" and (_env_json(out) or {}).get("next") == "backroom-forge capabilities doctor")
    code, out, err = _cli("ask", "--mode", "nope", "x", "--json")
    check("contract: bad argument under --json -> envelope naming the subcommand",
          code == 2 and err == "" and (_env_json(out) or {}).get("next") == "backroom-forge capabilities ask")
    code, out, err = _cli("ask", "--json", stdin="")
    env = _env_json(out) or {}
    check("contract: ask with no brief under --json -> envelope, exit 2, stderr empty",
          code == 2 and err == "" and env.get("ok") is False and "ask" in env.get("next", ""))
    code, out, err = _cli("bogus")
    check("contract: text-mode usage error stays argparse text on stderr, exit 2",
          code == 2 and out == "" and "unknown command 'bogus'" in err)
    code, out, err = _cli("stop", "--json", "--help")
    check("contract: action commands take --json (help exits 0 without acting)",
          code == 0 and "--json" in out)
    code, out, err = _cli("install", "--dry-run", "--json")
    env = _env_json(out) or {}
    check("contract: an action command under --json answers with one result envelope",
          code == 0 and env.get("ok") is True and env.get("command") == "install"
          and any("plan: source=" in line for line in env.get("output", [])))
    code, out, err = _cli("--version")
    check("contract: --version exits 0 and acts on nothing", code == 0 and backroom.VERSION in out)
    code, out, err = _cli("--help")
    check("contract: --help shows no hidden command or SUPPRESS marker",
          code == 0 and "SUPPRESS" not in out and "chat-serve" not in out)

    # bounded listings: under 8 KB by default, --full for everything
    ceiling = 8192
    sizes = {}
    for argv in (["capabilities"], ["doctor"], ["doctor", "--json"], ["status"], ["status", "--json"]):
        code, out, err = _cli(*argv)
        sizes[" ".join(argv)] = len(out.encode("utf-8"))
    check(f"contract: default listings stay under {ceiling} B {sizes}",
          all(0 < n < ceiling for n in sizes.values()))
    code, out, err = _cli("capabilities")
    cap = _env_json(out) or {}
    code_f, out_f, _ = _cli("capabilities", "--full")
    capf = _env_json(out_f) or {}
    check("contract: capabilities brief by default, --full lists arguments, no SUPPRESS",
          isinstance(cap.get("commands"), dict) and isinstance(capf.get("commands"), list)
          and "SUPPRESS" not in out + out_f and "chat-serve" not in out + out_f
          and cap.get("mcp_tools") == [t["name"] for t in backroom.TOOLS])
    check("contract: piped JSON is compact", out.startswith("{\"") and "\n " not in out)

    # AGENTS.md: the one home, true and short; CLAUDE.md only points at it
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    check("contract: AGENTS.md exists and is under 6 KB", 0 < len(agents.encode("utf-8")) < 6144)
    check("contract: CLAUDE.md is the single line @AGENTS.md",
          (ROOT / "CLAUDE.md").read_text(encoding="utf-8").strip() == "@AGENTS.md")
    named = set(_re.findall(r"`backroom-forge ([a-z][a-z-]*)", agents))
    check(f"contract: every command AGENTS.md names exists {sorted(named - set(public))}",
          named and named <= set(public))
    tools = set(_re.findall(r"\bbackroom_[a-z_]+\b", agents))
    check("contract: AGENTS.md names exactly the real MCP tools",
          tools == {t["name"] for t in backroom.TOOLS})
    check("contract: AGENTS.md carries no stale template claims",
          "test_agent_contract" not in agents and "`run`" not in agents)
    for gate_cmd in ("python tests/check_units.py", "install --dry-run"):
        check(f"contract: AGENTS.md gate names {gate_cmd!r}, and CI runs it",
              gate_cmd in agents and gate_cmd in (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))


agent_contract()


# --- 0.6.0: doctor separates forge health from what the PC lacks ---------------
def doctor_health():
    saved = (backroom.load_record, backroom.MODELS_DIR, backroom.registrations, backroom.skill_targets,
             backroom.park_store_path, backroom.find_llama_server, backroom.gpu_free_gb, backroom.runtime_tag)
    saved_env = os.environ.get("BACKROOM_VISION_ROOT")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "models").mkdir()
        hv = td / "hvf"
        try:
            backroom.runtime_tag = lambda exe=None: backroom.LLAMA_TAG
            backroom.load_record = lambda: {"source": "heretic36", "model_file": "gone.gguf", "ctx_size": 16384}
            backroom.MODELS_DIR = td / "models"
            backroom.registrations = lambda: [{"app": "A", "path": "p", "state": "NOT registered"},
                                              {"app": "B", "path": "q", "state": "NOT registered"}]
            backroom.park_store_path = lambda: None
            backroom.find_llama_server = lambda: Path("llama-server.exe")
            backroom.gpu_free_gb = lambda: None
            sk = td / "skills"
            (sk / "a" / backroom.SKILL_NAME).mkdir(parents=True)
            (sk / "a" / backroom.SKILL_NAME / "SKILL.md").write_text("bundle text\n", encoding="utf-8")
            backroom.skill_targets = lambda: [sk / "a", sk / "b"]
            os.environ["BACKROOM_VISION_ROOT"] = str(hv)

            rep = backroom.doctor_report()
            w = next(c for c in rep["checks"] if c["check"] == "model weights")
            check("doctor: missing weights are one named WARN with the exact restore command",
                  w["status"] == "WARN" and w["fix"] == "backroom-forge install --no-configure --source heretic36"
                  and w["fix"] in w["detail"])
            check("doctor: missing weights keep forge health green (exit 0)",
                  rep["forge_health"] == "PASS" and rep["verdict"] == "WARN" and rep["ok"] is True
                  and "model weights" in rep["warnings"] and rep["next"] == w["fix"])
            check("doctor: text server down is the on-demand resting state, not a warning",
                  next(c for c in rep["checks"] if c["check"] == "text server")["status"] == "PASS")
            rt = next(c for c in rep["checks"] if c["check"] == "llama.cpp runtime")
            check("doctor: runtime of the pinned build is PASS and names the build",
                  rt["status"] == "PASS" and backroom.LLAMA_TAG in rt["detail"])
            backroom.runtime_tag = lambda exe=None: "b13056"
            rt = next(c for c in backroom.doctor_report()["checks"] if c["check"] == "llama.cpp runtime")
            check("doctor: runtime of an older pin is a WARN naming both builds, not a FAIL",
                  rt["status"] == "WARN" and "b13056" in rt["detail"] and backroom.LLAMA_TAG in rt["detail"]
                  and rt.get("fix"))
            backroom.runtime_tag = lambda exe=None: backroom.LLAMA_TAG
            names = [c["check"] for c in rep["checks"]]
            check("doctor: healthy per-app/per-skill rows fold into one line each by default",
                  "machine-wide registration" in names and "forge skill copies" in names
                  and not any(n.startswith("registered:") or n.startswith("skill:") for n in names))
            full = [c["check"] for c in backroom.doctor_report(full=True)["checks"]]
            check("doctor --full: one row per app config and per skill dir",
                  sum(n.startswith("registered:") for n in full) == 2 and sum(n.startswith("skill:") for n in full) == 2)

            # vision: absent / installed-but-recorded-model-missing / ok
            st, detail, fix = backroom.vision_state()
            check("vision: absent forge is reported as absent", st == "absent" and fix)
            (hv / "models").mkdir(parents=True)
            (hv / "hermes_vision.py").write_text("# stub\n", encoding="utf-8")
            (hv / ".runtime").mkdir()
            (hv / ".runtime" / "install.json").write_text(json.dumps({"main_gguf": "deleted-9b.gguf",
                                                                       "mmproj": "mmproj.gguf"}), encoding="utf-8")
            (hv / "models" / "other-26b.gguf").write_bytes(b"x")
            (hv / "models" / "mmproj.gguf").write_bytes(b"x")
            st, detail, fix = backroom.vision_state()
            check("vision: installed but recorded model missing is named, with the owner's repair command",
                  st == "model-missing" and "deleted-9b.gguf" in detail and "hermes_vision.py" in fix
                  and "doctor" in fix and "start-vision" in detail)
            check("vision: another gguf is never guessed in place of the recorded one",
                  backroom._vision_model_paths()[0] is None)
            saved_conf = backroom._port_conflict, backroom._adopt_if_listening
            backroom._port_conflict = lambda port: ""
            backroom._adopt_if_listening = lambda *a, **k: False
            try:
                backroom.start_vision_server()
                raised = ""
            except RuntimeError as e:
                raised = str(e)
            finally:
                backroom._port_conflict, backroom._adopt_if_listening = saved_conf
            check("vision: start-vision error carries the same precise text (no GPU work)",
                  "deleted-9b.gguf" in raised and "hermes_vision.py" in raised)
            (hv / "models" / "deleted-9b.gguf").write_bytes(b"x")
            check("vision: recorded model present -> ok", backroom.vision_state()[0] == "ok")
        finally:
            (backroom.load_record, backroom.MODELS_DIR, backroom.registrations, backroom.skill_targets,
             backroom.park_store_path, backroom.find_llama_server, backroom.gpu_free_gb, backroom.runtime_tag) = saved
            if saved_env is None:
                os.environ.pop("BACKROOM_VISION_ROOT", None)
            else:
                os.environ["BACKROOM_VISION_ROOT"] = saved_env


doctor_health()


# --- 0.6.1: a pin bump replaces an older extracted runtime ----------------------
def runtime_refresh():
    import hashlib
    import zipfile as _zf
    saved = (backroom.RUNTIME_DIR, backroom.LLAMA_ZIP_SIZE, backroom.LLAMA_ZIP_SHA256, backroom.download_file)
    with tempfile.TemporaryDirectory() as td:
        rt = Path(td) / ".runtime"
        (rt / "llama").mkdir(parents=True)
        (rt / "llama" / "llama-server.exe").write_bytes(b"old build")  # pre-marker runtime
        (rt / "llama-b13056.zip").write_bytes(b"old zip")
        new_zip = rt / f"llama-{backroom.LLAMA_TAG}.zip"
        with _zf.ZipFile(new_zip, "w") as zf:
            zf.writestr("llama-server.exe", b"new build")
        data = new_zip.read_bytes()
        try:
            backroom.RUNTIME_DIR = rt
            backroom.LLAMA_ZIP_SIZE = len(data)
            backroom.LLAMA_ZIP_SHA256 = hashlib.sha256(data).hexdigest()
            backroom.download_file = lambda *a, **k: (_ for _ in ()).throw(AssertionError("no download"))
            check("runtime: an unmarked runtime is not the pinned build", backroom.runtime_tag() is None)
            exe = backroom.ensure_runtime()
            check("runtime: an older runtime is replaced from the pinned zip and marked",
                  exe.read_bytes() == b"new build" and backroom.runtime_tag(exe) == backroom.LLAMA_TAG)
            check("runtime: the older pin's zip is removed, the current one kept",
                  not (rt / "llama-b13056.zip").exists() and new_zip.exists())
            (rt / "llama" / "llama-server.exe").write_bytes(b"in use")
            check("runtime: a marked runtime of the pin is reused as is",
                  backroom.ensure_runtime().read_bytes() == b"in use")
        finally:
            (backroom.RUNTIME_DIR, backroom.LLAMA_ZIP_SIZE, backroom.LLAMA_ZIP_SHA256, backroom.download_file) = saved


runtime_refresh()


# --- 0.6.0: public tracked text names only the public handle -------------------
def public_text_guard():
    import re as _re
    files = subprocess.run(["git", "ls-files"], capture_output=True, text=True, cwd=str(ROOT)).stdout.split()
    if not files:
        check("public text: git ls-files available (skipped outside a checkout)", True)
        return
    home_path = _re.compile(r"[A-Za-z]:[\\/]+(?:Users|Documents and Settings)[\\/]+[^\\/\s\"'<>]+", _re.I)
    private = [w for w in {os.environ.get("USERNAME", ""), os.environ.get("USER", "")}
               if len(w) >= 3 and w.lower() not in {"runneradmin", "runner", "user", "admin", "root"}]
    hits = []
    for rel in files:
        p = ROOT / rel
        if p.suffix.lower() in {".png", ".jpg", ".zip", ".gguf"} or not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for m in home_path.finditer(text):
            if not _re.search(r"[\\/](?:<[^>]+>|you|name|USERNAME|%USERNAME%|\$env:USERNAME|me)$", m.group(0), _re.I):
                hits.append(f"{rel}: {m.group(0)}")
        for w in private:
            if _re.search(rf"\b{_re.escape(w)}\b", text, _re.I):
                hits.append(f"{rel}: local user name")
        if _re.search(r"[A-Za-z]:[\\/]+Backup[\\/]", text):
            hits.append(f"{rel}: drive layout")
    check(f"public text: no home path, local user name or drive layout in tracked files {hits[:5]}", not hits)


public_text_guard()


# --- 0.6.0: everything the docs name ships in the release archive --------------
def release_archive():
    import re as _re
    import zipfile as _zf
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "backroom-forge-test.zip"
        args = type("A", (), {"out": str(out), "no_model": True, "list_only": False})()
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            backroom.cmd_bundle(args)
        names = set(_zf.ZipFile(out).namelist())
    check("archive: model-free release zip carries no weights or runtime zip",
          not any(n.endswith(".gguf") or n.startswith(".runtime/") for n in names))
    named = set()
    for doc in ("README.md", "AGENTS.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        for link in _re.findall(r"\]\(([^)#\s]+)\)", text):
            if "://" not in link and not link.startswith("mailto:"):
                named.add(link.rstrip("/"))
        named.update(_re.findall(r"`((?:[\w.-]+/)*[\w-]+\.(?:md|py|bat|cmd|json|png))`", text))
    missing = []
    for n in sorted(named - backroom._BUNDLE_SKIP_NAMES):  # maintainer-local paperwork never ships
        if n.startswith(("logs/", "tests_out/", ".runtime/", "models/")):  # run output, named as such
            continue
        if (ROOT / n).is_dir():
            if not any(x.startswith(n + "/") for x in names):
                missing.append(n + "/")
        elif (ROOT / n).is_file() and n not in names:
            missing.append(n)
        elif not (ROOT / n).exists() and n not in names and "/" in n and not n.startswith(("logs/", "tests_out/", ".runtime/")):
            missing.append(n + " (named but absent)")
    check(f"archive: every file README/AGENTS.md name is in the release zip {missing}", not missing and named)
    check("archive: agent contract files ship", {"AGENTS.md", "CLAUDE.md", "backroom.py", "VERSION"} <= names)


release_archive()

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
