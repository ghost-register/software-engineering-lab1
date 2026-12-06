"""Capture raw analyzer output without hiding a nonzero diagnostic exit status."""

import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
commands = []
for label, target in [("baseline", "test/baseline/src/campus_market"),
                      ("fixed", "project/src/campus_market"),
                      ("injected", "analyze/injected/before/seed_cases.py"),
                      ("injected_fixed", "analyze/injected/after/seed_cases.py")]:
    commands.extend([
        ("Pylint", label, [sys.executable, "-m", "pylint", "--rcfile=project/pyproject.toml",
                           "--ignore-none=no", "--output-format=json", target]),
        ("Bandit", label, [sys.executable, "-m", "bandit", "-r", target, "-f", "json", "-q"]),
    ])
log = []
for tool, label, command in commands:
    environment = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    process = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8", env=environment,
                             check=False)
    # Invalid JSON is an execution failure, not an empty report.
    raw = json.loads(process.stdout)
    (ROOT / "analyze" / tool / f"{label}_raw.json").write_text(
        json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    log.append({"tool": tool, "phase": label, "command": command[1:], "exit_code": process.returncode,
                "stderr": process.stderr, "alerts": len(raw if tool == "Pylint" else raw["results"])})
    print(tool, label, log[-1]["alerts"], "alerts", "exit", process.returncode)
(ROOT / "analyze/commands.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
