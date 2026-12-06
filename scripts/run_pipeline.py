"""One-command preparation, one fixed-grid Ridge model and Python/JavaScript cross-check."""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
for command in [
    [sys.executable, "scripts/prepare.py"],
    [sys.executable, "scripts/model.py"],
    [sys.executable, "scripts/enrich_properties.py"],
    ["node", "scripts/crosscheck.mjs"],
    [sys.executable, "scripts/build_about.py"],
    [sys.executable, "scripts/make_preview.py"],
]:
    subprocess.run(command, cwd=ROOT, check=True)
