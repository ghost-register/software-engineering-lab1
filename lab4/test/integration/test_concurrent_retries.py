"""Real transaction tests for duplicate submissions and cancel/confirm races."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from campus_market.domain import DomainError

pytestmark = pytest.mark.integration


def test_eight_simultaneous_identical_requests_have_one_row(world, published):
    trading = world["services"]["trading"]
    gate = Barrier(8)

    def attempt(_index):
        gate.wait(timeout=20)
        return trading.reserve(world["users"]["buyer"]["id"], published["id"], "parallel-retry-001")

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(8)))
    assert len({result["reservation"]["id"] for result in results}) == 1
    assert sum(not result["replayed"] for result in results) == 1
    with world["database"].read() as connection:
        assert connection.execute("SELECT count(*) FROM reservations").fetchone()[0] == 1
        assert connection.execute("SELECT count(*) FROM request_results").fetchone()[0] == 1


def test_cancel_and_confirm_cannot_both_succeed(world, published):
    trading, users = world["services"]["trading"], world["users"]
    reservation = trading.reserve(users["buyer"]["id"], published["id"], "cancel-confirm-001")["reservation"]
    gate = Barrier(2)

    def attempt(action):
        gate.wait(timeout=20)
        try:
            if action == "cancel":
                return trading.cancel_or_reject(users["buyer"]["id"], reservation["id"])["status"]
            return trading.confirm(users["seller"]["id"], reservation["id"])["status"]
        except DomainError as error:
            assert error.status == 409
            return "CONFLICT"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, ["cancel", "confirm"]))
    assert results.count("CONFLICT") == 1
    with world["database"].read() as connection:
        row = connection.execute("SELECT status FROM reservations WHERE id=?", (reservation["id"],)).fetchone()
        product = connection.execute("SELECT status FROM products WHERE id=?", (published["id"],)).fetchone()
    assert (row[0], product[0]) in {("CANCELLED", "PUBLISHED"), ("SELLER_CONFIRMED", "CONFIRMED")}
