"""Deliberately unsafe, isolated analyzer fixtures; never imported by the application."""

import pickle
import subprocess

OPEN_HANDLES = []


def evaluate_expression(expression):
    """I-01: unrestricted evaluation of caller-controlled input."""
    return eval(expression)


def run_command(command):
    """I-02: shell interpretation of caller-controlled input."""
    return subprocess.run(command, shell=True, check=False, capture_output=True)


def read_name():
    """I-03: dereference a known None value."""
    value = None
    return value.upper()


def read_without_closing(path):
    """I-04: leave ownership of an open file handle unresolved."""
    handle = open(path, encoding="utf-8")
    OPEN_HANDLES.append(handle)
    return handle.read()


def load_untrusted(data):
    """I-05: executable pickle deserialization at an untrusted boundary."""
    return pickle.loads(data)
