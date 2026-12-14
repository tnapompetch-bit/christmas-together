"""Environment discovery & verification script for Christmas Together Stage 2 asset pipeline."""
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BENCHMARK_ROOT = Path(r"C:\Users\Tanakrit\Downloads\christmas-asset-benchmark\christmas-asset-benchmark")
BLENDER_CANDIDATES = [
    Path(r"D:\tools\blender-4.3.2-windows-x64\blender.exe"),
    Path(r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe"),
    Path(r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"),
]


def find_blender() -> str | None:
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    for p in BLENDER_CANDIDATES:
        if p.exists():
            return str(p)
    return None


def run_cmd(cmd: list[str]) -> str:
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=30)
        return out.strip()
    except Exception as e:
        return f"ERROR: {e}"


def main() -> None:
    blender = find_blender()
    report = {
        "os": platform.platform(),
        "python": sys.version,
        "node": run_cmd(["node", "-v"]),
        "npm": run_cmd(["npm.cmd", "-v"]),
        "git": run_cmd(["git", "--version"]),
        "repo_root": str(REPO_ROOT),
        "benchmark_root": str(BENCHMARK_ROOT),
        "benchmark_exists": BENCHMARK_ROOT.exists(),
        "blender_exe": blender,
        "blender_version": None,
    }
    if blender:
        report["blender_version"] = run_cmd([
            blender, "--background", "--python-expr",
            "import bpy, sys; print(f'Blender {bpy.app.version_string} | Python {sys.version.split()[0]}')"
        ])
    out_path = REPO_ROOT / "asset-pipeline" / "environment-report.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
