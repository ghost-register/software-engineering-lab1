"""Check statement coverage of the selected method, not unrelated trade methods."""

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "project/src/campus_market/trading.py"
tree = ast.parse(source.read_text(encoding="utf-8"))
method = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "reserve")
data = json.loads((ROOT / "test/results/unit_coverage.json").read_text(encoding="utf-8"))
file = next(value for name, value in data["files"].items() if name.replace("\\", "/").endswith("campus_market/trading.py"))
executed = {line for line in file["executed_lines"] if method.lineno <= line <= method.end_lineno}
missing = {line for line in file["missing_lines"] if method.lineno <= line <= method.end_lineno}
ratio = len(executed) / len(executed | missing)
result = {"object": "TradingService.reserve", "metric": "statement coverage within AST method range, including inner operation",
          "start_line": method.lineno, "end_line": method.end_lineno, "covered": len(executed),
          "statements": len(executed | missing), "percent": round(ratio * 100, 2), "missing_lines": sorted(missing)}
(ROOT / "test/results/unit_method_coverage.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result))
assert ratio >= 0.8, "Selected method statement coverage is below 80%"
