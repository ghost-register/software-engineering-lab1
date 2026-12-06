"""Replay a corpus item; an unexpected original exception exits the worker with status 1."""

import argparse
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--baseline", action="store_true")
options = parser.parse_args()
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "baseline/src" if options.baseline else root.parent / "project/src"))
from campus_market import validation
from campus_market.domain import DomainError

payload = (root / "fuzz/corpus/hypothesis_minimized_page.txt").read_text(encoding="utf-8")
try:
    validation.integer(payload, "页码", 1, 1, 100000)
except DomainError:
    print("Controlled DomainError rejection; no worker crash.")
