#!/usr/bin/env python3
"""Run offline helper tests and scan the public checkout from any directory."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-pwsh", action="store_true", help="Fail if PowerShell is unavailable")
    args = parser.parse_args()
    commands = [[sys.executable, str(p.relative_to(ROOT))]
                for p in sorted(ROOT.glob("tools/*/tests/test_*.py"))]
    if not commands:
        parser.error("No Python tests found")
    pwsh = shutil.which("pwsh")
    if pwsh:
        commands.append([pwsh, "-NoProfile", "-NonInteractive", "-File",
                         "tools/status/tests/test_status.ps1"])
    elif args.require_pwsh:
        parser.error("PowerShell 7 is required for the status tests")
    else:
        print("SKIP PowerShell status tests (pwsh unavailable)", flush=True)
    commands.append([sys.executable, "tools/public-boundary/check_public_boundary.py"])
    for command in commands:
        print("+ " + " ".join(command), flush=True)
        result = subprocess.run(command, cwd=ROOT)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
