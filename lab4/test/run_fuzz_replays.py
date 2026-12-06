"""Run crash reproduction in child processes and retain exact exit codes."""

import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
results = []
for phase, arguments, expected in [("baseline", ["--baseline"], 1), ("fixed", [], 0)]:
    command = [sys.executable, "test/fuzz/replay.py", *arguments]
    process = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8", check=False)
    results.append({"phase": phase, "command": command[1:], "exit_code": process.returncode,
                    "expected_exit_code": expected, "stdout": process.stdout, "stderr": process.stderr})
    assert process.returncode == expected
output = ROOT / "test/results/fuzz_replays.json"
output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(results, ensure_ascii=False, indent=2))
