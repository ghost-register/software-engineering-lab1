"""Repaired fixtures; expression language and command capabilities are deliberately narrow."""

import ast
import json
from pathlib import Path
import subprocess


def evaluate_expression(expression):
    """Accept Python literals, not executable expression syntax."""
    return ast.literal_eval(expression)


def run_command(command):
    """A fixed executable and an argument allowlist replace a shell command string."""
    if command != "version":
        raise ValueError("Only the version operation is supported")
    return subprocess.run(["git", "--version"], shell=False, check=True, capture_output=True)


def read_name():
    """Use a valid value before applying the string operation."""
    value = "campus"
    return value.upper()


def read_without_closing(path):
    """Transfer file ownership to a context manager."""
    with Path(path).open(encoding="utf-8") as handle:
        return handle.read()


def load_untrusted(data):
    """Use a non-executable interchange format for incoming data."""
    return json.loads(data)
