import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.fleet_bridge import list_fleet_agents, dispatch_agent_command


def test_list_fleet_agents(tmp_path):
    (tmp_path / "youtube-agent").mkdir()
    (tmp_path / "youtube-agent" / "agent.py").write_text("print('ok')")
    fleet = list_fleet_agents(base_dir=tmp_path)
    yt = next(a for a in fleet if a["name"] == "youtube-agent")
    assert yt["available"] is True


def test_dispatch_agent_command_rejects_unknown():
    res = dispatch_agent_command("nonexistent-agent", ["--help"])
    assert res["status"] == "error"


def test_dispatch_agent_command_runs_without_shell(tmp_path):
    (tmp_path / "web-to-apk-agent").mkdir()
    (tmp_path / "web-to-apk-agent" / "agent.py").write_text("print('ok')")
    mock_res = MagicMock(returncode=0, stdout="ok", stderr="")
    with patch("tools.fleet_bridge.subprocess.run", return_value=mock_res) as run_mock:
        res = dispatch_agent_command("web-to-apk-agent", ["--help"], base_dir=tmp_path)
    assert res["status"] == "success"
    run_mock.assert_called_once()
    assert "shell" not in run_mock.call_args.kwargs or run_mock.call_args.kwargs["shell"] is False
