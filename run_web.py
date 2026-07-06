"""Start the FastAPI web UI and keep the Vue build fresh."""

from __future__ import annotations

import os
import subprocess
import sys
import webbrowser
from pathlib import Path

import uvicorn

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

VUE_DIR = ROOT / "frontend"
VUE_DIST = VUE_DIR / "dist"
VUE_INDEX = VUE_DIST / "index.html"
WATCHED_FRONTEND_PATHS = [
    VUE_DIR / "src",
    VUE_DIR / "public",
    VUE_DIR / "package.json",
    VUE_DIR / "package-lock.json",
    VUE_DIR / "vite.config.js",
    VUE_DIR / "index.html",
]


def _latest_mtime(path: Path) -> float:
    if not path.exists():
        return 0.0
    if path.is_file():
        return path.stat().st_mtime
    latest = path.stat().st_mtime
    for child in path.rglob("*"):
        if child.is_file():
            latest = max(latest, child.stat().st_mtime)
    return latest


def _run(command: list[str], cwd: Path) -> None:
    subprocess.run(command, cwd=str(cwd), check=True)


def build_vue_if_needed(force: bool = False) -> None:
    """Install dependencies and rebuild Vue when source files changed."""
    if not VUE_DIR.exists():
        print("  Vue frontend directory not found; using legacy HTML template.")
        return

    if not (VUE_DIR / "node_modules").exists():
        print("  Installing Vue dependencies...")
        _run(["npm", "install"], VUE_DIR)

    dist_mtime = _latest_mtime(VUE_INDEX)
    source_mtime = max(_latest_mtime(path) for path in WATCHED_FRONTEND_PATHS)
    needs_build = force or not VUE_INDEX.exists() or source_mtime > dist_mtime

    if needs_build:
        print("  Building Vue frontend...")
        _run(["npm", "run", "build"], VUE_DIR)
        print("  Vue build complete.")
    else:
        print("  Vue build is up to date.")


if __name__ == "__main__":
    force_build = os.getenv("BUILD_FRONTEND", "").lower() in {"1", "true", "yes"}
    build_vue_if_needed(force=force_build)

    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8765"))
    url = f"http://{host}:{port}"

    frontend_type = "Vue 3" if VUE_INDEX.exists() else "legacy HTML"
    print()
    print(f"  AI Novel To Script - Web UI ({frontend_type})")
    print(f"  Open browser: {url}")
    print()

    webbrowser.open(url)
    uvicorn.run("src.web.server:app", host=host, port=port, reload=True)
