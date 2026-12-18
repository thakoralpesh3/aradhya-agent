"""DeskDive Bridge for Aradhya Agent: integrates lymvista/deskdive (<6ms X11 capture & MCP desktop control)."""

import base64
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional


def find_deskdive_bin() -> Optional[str]:
    """Finds the native deskdive binary in PATH or ~/.local/bin."""
    found = shutil.which("deskdive")
    if found:
        return found
    local_bin = Path.home() / ".local" / "bin" / "deskdive"
    return str(local_bin) if local_bin.exists() else None


class DeskDiveMCPClient:
    """Line-delimited JSON-RPC client for `deskdive mcp`."""

    def __init__(self, deskdive_bin: Optional[str] = None, timeout: int = 15):
        self.bin = deskdive_bin or find_deskdive_bin()
        self.timeout = timeout

    def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Spawns `deskdive mcp`, initializes, calls one MCP tool, and returns the parsed response."""
        if not self.bin:
            return {"status": "error", "error": "deskdive binary not found. Run ~/deskdive/scripts/install.sh."}

        init_req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "aradhya-agent", "version": "1.0"},
            },
        }
        inited_notif = {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}
        call_req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments or {}},
        }
        stdin_payload = "\n".join(json.dumps(m) for m in (init_req, inited_notif, call_req)) + "\n"

        proc = subprocess.run(
            [self.bin, "mcp"],
            input=stdin_payload,
            capture_output=True,
            text=True,
            timeout=self.timeout,
        )
        for line in reversed(proc.stdout.splitlines()):
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
                if msg.get("id") == 2:
                    return msg
            except json.JSONDecodeError:
                continue
        return {
            "status": "error",
            "returncode": proc.returncode,
            "stdout": proc.stdout[-500:],
            "stderr": proc.stderr[-500:],
        }


def deskdive_doctor() -> str:
    """Checks DeskDive desktop, X11 capture, audio, and model readiness via `deskdive doctor --json`."""
    bin_path = find_deskdive_bin()
    if not bin_path:
        return "Error: deskdive binary not installed."
    try:
        res = subprocess.run([bin_path, "doctor", "--json"], capture_output=True, text=True, timeout=60)
        return res.stdout.strip() or res.stderr.strip()
    except subprocess.TimeoutExpired:
        return json.dumps({"status": "error", "error": "deskdive doctor timed out after 60s"})


def deskdive_observe(save_path: Optional[str] = None) -> str:
    """Captures the desktop screen (<6 ms via DeskDive MIT-SHM) without HUD overlays."""
    res = DeskDiveMCPClient().call_tool("desktop_observe", {})
    if save_path and isinstance(res, dict):
        content = res.get("result", {}).get("content", [])
        for item in content:
            if isinstance(item, dict) and item.get("type") == "image" and item.get("data"):
                out = Path(save_path).expanduser()
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(base64.b64decode(item["data"]))
                return f"Screen captured and saved to {out}"
    return json.dumps(res)[:2000]


def deskdive_click(x_norm: float, y_norm: float, button: str = "left", count: int = 1) -> str:
    """Clicks on screen using DeskDive normalized coordinates (0.0 to 1.0)."""
    x = max(0.0, min(1.0, float(x_norm)))
    y = max(0.0, min(1.0, float(y_norm)))
    args = {
        "action": {
            "click": {
                "target": {"point": {"x": x, "y": y}},
                "button": button,
                "count": int(count),
            }
        }
    }
    return json.dumps(DeskDiveMCPClient().call_tool("desktop_act", args))[:2000]


def deskdive_type(text: str) -> str:
    """Types Unicode text onto the active desktop window via DeskDive."""
    return json.dumps(DeskDiveMCPClient().call_tool("desktop_act", {"action": {"text": text}}))[:2000]


def deskdive_hotkey(keys: List[str]) -> str:
    """Presses a real key chord (e.g. ['Control_L', 'c'] or ['Return']) via DeskDive."""
    return json.dumps(DeskDiveMCPClient().call_tool("desktop_act", {"action": {"key": {"chord": keys}}}))[:2000]


def deskdive_annotate(label_text: str, x_norm: float = 0.5, y_norm: float = 0.5) -> str:
    """Draws a non-blocking click-through HUD label on the desktop via DeskDive overlay."""
    args = {
        "shapes": [
            {
                "label": {
                    "at": {"x": max(0.0, min(1.0, float(x_norm))), "y": max(0.0, min(1.0, float(y_norm)))},
                    "text": label_text,
                }
            }
        ]
    }
    return json.dumps(DeskDiveMCPClient().call_tool("overlay_annotate", args))[:2000]


def deskdive_run_session(text_only: bool = True) -> str:
    """Launches a DeskDive autonomous desktop session in the background."""
    bin_path = find_deskdive_bin()
    if not bin_path:
        return "Error: deskdive binary not installed."
    cmd = [bin_path, "run"] + (["--text-only"] if text_only else [])
    proc = subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return f"Started DeskDive session (PID {proc.pid}, text_only={text_only})."
