import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.craft_bridge import get_craft_anything_status, run_craft_anything


def test_get_craft_anything_status(tmp_path):
    (tmp_path / "craft-anything").mkdir()
    st = get_craft_anything_status(craft_dir=tmp_path / "craft-anything")
    assert st["repo_present"] is True


def test_run_craft_anything_with_cargo(tmp_path):
    repo = tmp_path / "craft-anything"
    repo.mkdir()
    with patch("tools.craft_bridge.shutil.which", side_effect=[None, None, "/usr/bin/cargo"]), \
         patch("tools.craft_bridge.subprocess.run", return_value=MagicMock(returncode=0, stdout="ok", stderr="")) as m:
        res = run_craft_anything(["--help"], craft_dir=repo)
    assert res["status"] == "success"
    assert "craft-anything-cli" in m.call_args.args[0]
