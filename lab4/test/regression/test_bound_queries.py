"""Check the concrete parameter boundary reviewed for Bandit B608."""

import pytest

from campus_market.domain import DomainError


def test_sql_looking_keyword_is_literal_not_a_predicate(world, published):
    queries = world["services"]["queries"]
    assert queries.products(None, {"keyword": "' OR 1=1 --"})["total"] == 0
    assert queries.products(None, {"keyword": "%"})["total"] == 0
    assert queries.products(None, {})["total"] == 1
    with pytest.raises(DomainError):
        queries.products(None, {"sort": "price_cents; DROP TABLE products;--"})
    assert queries.products(None, {})["items"][0]["id"] == published["id"]
