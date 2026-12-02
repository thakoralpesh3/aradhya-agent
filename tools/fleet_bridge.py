"""Fleet Bridge for Aradhya Agent: discover and dispatch tasks to sibling local agents."""

import subprocess
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

AGENT_ENTRYPOINTS: Dict[str, str] = {
    "apk-tv-converter-agent": "agent.py",
    "book-publishing-agent": "main.py",
    "mint-agent-os": "agent/cli.py",
    "web-to-apk-agent": "agent.py",
    "web-to-ipa-agent": "agent.py",
    "youtube-agent": "agent.py",
}


def list_fleet_agents(base_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Lists known sibling agent repositories and whether their entrypoint exists."""
    root = base_dir or Path.home()
    fleet: List[Dict[str, Any]] = []
    for name, rel_entry in AGENT_ENTRYPOINTS.items():
        agent_dir = root / name
        entry = agent_dir / rel_entry
        fleet.append({
            "name": name,
            "path": str(agent_dir),
            "entrypoint": str(entry),
            "available": entry.exists(),
        })
    return fleet


def dispatch_agent_command(
    agent_name: str,
    args: List[str],
    base_dir: Optional[Path] = None,
    timeout: int = 30,
) -> Dict[str, Any]:
    """Safely dispatches a CLI command to a sibling agent without shell=True."""
    if agent_name not in AGENT_ENTRYPOINTS:
        return {"status": "error", "error": f"Unknown agent: {agent_name}"}

    root = base_dir or Path.home()
    agent_dir = root / agent_name
    entry = agent_dir / AGENT_ENTRYPOINTS[agent_name]
    if not entry.exists():
        return {"status": "error", "error": f"Entrypoint not found: {entry}"}

    venv_py = agent_dir / ".venv" / "bin" / "python"
    py_bin = str(venv_py) if venv_py.exists() else sys.executable

    res = subprocess.run(
        [py_bin, str(entry), *args],
        cwd=str(agent_dir),
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return {
        "status": "success" if res.returncode == 0 else "failed",
        "returncode": res.returncode,
        "stdout": res.stdout[-2000:],
        "stderr": res.stderr[-2000:],
    }
