"""Grammar-aware generative fuzzing and minimization with Hypothesis.find."""

import argparse
import importlib.metadata
import json
from pathlib import Path
import sys
import traceback

from hypothesis import find, settings, strategies as st
from hypothesis.errors import NoSuchExample


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["baseline", "fixed"], required=True)
    options = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    source = root / "baseline/src" if options.phase == "baseline" else root.parent / "project/src"
    sys.path.insert(0, str(source))
    from campus_market import validation
    from campus_market.domain import DomainError

    calls = 0
    last_error = None

    def unexpected(length):
        nonlocal calls, last_error
        calls += 1
        try:
            validation.integer("1" * length, "页码", 1, 1, 100000)
        except DomainError:
            return False
        except Exception:
            last_error = traceback.format_exc()
            return True
        return False

    configuration = settings(max_examples=1200, deadline=None, database=None, derandomize=True)
    try:
        length = find(st.integers(min_value=1, max_value=5000), unexpected, settings=configuration)
        path = root / "fuzz/corpus/hypothesis_minimized_page.txt"
        path.write_text("1" * length, encoding="utf-8")
        result = {"unexpected_exception_found": True, "minimized_length": length,
                  "artifact": "corpus/hypothesis_minimized_page.txt", "traceback": last_error}
    except NoSuchExample:
        result = {"unexpected_exception_found": False, "scope": "长度1至5000的数字字符串"}
    result.update({"tool": "Hypothesis", "version": importlib.metadata.version("hypothesis"),
                   "phase": options.phase, "executions_including_shrinking": calls,
                   "max_examples": 1200, "derandomize": True})
    output = root / f"results/fuzz_{options.phase}.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
