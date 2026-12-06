"""Structured generative fuzzing: rejected input must remain a domain error."""

from hypothesis import given, settings, strategies as st
import pytest

from campus_market import validation
from campus_market.domain import DomainError

pytestmark = pytest.mark.fuzz


@settings(max_examples=500, deadline=None, derandomize=True, database=None)
@given(st.one_of(st.text(max_size=5000), st.integers(min_value=-(10**100), max_value=10**100),
                 st.floats(allow_nan=True, allow_infinity=True), st.booleans(), st.none()))
def test_integer_never_raises_an_unexpected_exception(value):
    try:
        result = validation.integer(value, "页码", 1, 1, 100000)
        assert type(result) is int and 1 <= result <= 100000
    except DomainError as error:
        assert error.status == 422


@settings(max_examples=300, deadline=None, derandomize=True, database=None)
@given(st.text(max_size=300))
def test_request_key_never_raises_an_unexpected_exception(value):
    try:
        key = validation.request_key(value)
        assert 8 <= len(key) <= 100 and key.isascii()
    except DomainError as error:
        assert error.status == 422
