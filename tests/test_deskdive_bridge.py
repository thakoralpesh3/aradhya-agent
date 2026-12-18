import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.deskdive_bridge import (
    DeskDiveMCPClient,
    deskdive_annotate,
    deskdive_click,
    deskdive_doctor,
    deskdive_hotkey,
    deskdive_observe,
    deskdive_type,
    find_deskdive_bin,
)


def test_deskdive_binary_installed():
    assert find_deskdive_bin() is not None


def test_deskdive_doctor_runs():
    sample = json.dumps({"checks": [{"name": "Display session", "ok": True}], "status": "ok"})
    with patch("tools.deskdive_bridge.subprocess.run", return_value=MagicMock(returncode=0, stdout=sample, stderr="")):
        out = deskdive_doctor()
    data = json.loads(out)
    assert "checks" in data


def test_mcp_client_call_tool_parses_id2():
    resp_lines = "\n".join([
        json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2024-11-05"}}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text": "ok"}]}}),
    ])
    with patch("tools.deskdive_bridge.subprocess.run", return_value=MagicMock(returncode=0, stdout=resp_lines, stderr="")):
        res = DeskDiveMCPClient(deskdive_bin="/usr/bin/deskdive").call_tool("session_status")
    assert res["id"] == 2


def test_deskdive_wrappers_clamp_and_format():
    with patch("tools.deskdive_bridge.DeskDiveMCPClient.call_tool", return_value={"id": 2, "result": {}}) as m:
        deskdive_click(1.5, -0.2, button="left", count=1)
        sent = m.call_args.args[1]["action"]["click"]["target"]["point"]
        assert sent == {"x": 1.0, "y": 0.0}
        deskdive_type("hello")
        deskdive_hotkey(["Control_L", "c"])
        deskdive_annotate("Checking", 0.5, 0.5)
        deskdive_observe()
    assert m.call_count == 5


def test_aradhya_registers_deskdive_tools():
    from config.settings import JarvisConfig
    from core.agent import JarvisAgent
    agent = JarvisAgent(JarvisConfig())
    for name in (
        "deskdive_doctor",
        "deskdive_observe",
        "deskdive_click",
        "deskdive_type",
        "deskdive_hotkey",
        "deskdive_annotate",
        "deskdive_run_session",
    ):
        assert name in agent.registry.tools
