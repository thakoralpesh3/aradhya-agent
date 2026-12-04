"""Craft-Anything Bridge for Aradhya Agent: integrates storytold/craft-anything."""

import shutil
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional


DEFAULT_CRAFT_DIR = Path.home() / "craft-anything"


def get_craft_anything_status(craft_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Reports local craft-anything repo and Rust/CLI binary availability."""
    repo = craft_dir or DEFAULT_CRAFT_DIR
    cli_bin = shutil.which("craft-anything-cli") or shutil.which("craft-anything")
    cargo_bin = shutil.which("cargo")
    return {
        "repo_present": repo.exists(),
        "repo_path": str(repo),
        "cli_binary": cli_bin,
        "cargo_available": cargo_bin is not None,
        "ready": repo.exists() and (cli_bin is not None or cargo_bin is not None),
    }


def run_craft_anything(
    args: List[str],
    craft_dir: Optional[Path] = None,
    timeout: int = 120,
) -> Dict[str, Any]:
    """Runs craft-anything-cli directly or via `cargo run -p craft-anything-cli`."""
    repo = craft_dir or DEFAULT_CRAFT_DIR
    if not repo.exists():
        return {"status": "error", "error": f"craft-anything repo not found at {repo}"}

    cli_bin = shutil.which("craft-anything-cli") or shutil.which("craft-anything")
    if cli_bin:
        cmd = [cli_bin, *args]
    else:
        cargo = shutil.which("cargo")
        if not cargo:
            return {
                "status": "error",
                "error": "Neither craft-anything-cli nor cargo is installed. Install Rust (rustup) and run `cargo install --path apps/craft-anything-cli`.",
            }
        cmd = [cargo, "run", "--release", "-p", "craft-anything-cli", "--", *args]

    res = subprocess.run(cmd, cwd=str(repo), capture_output=True, text=True, timeout=timeout)
    return {
        "status": "success" if res.returncode == 0 else "failed",
        "returncode": res.returncode,
        "stdout": res.stdout[-2000:],
        "stderr": res.stderr[-2000:],
    }
