"""Unit under test: TradingService.reserve, with no SQLite or session dependency."""

import hashlib
import json
from types import SimpleNamespace

import pytest

from campus_market.domain import DomainError, User
from campus_market.trading import TradingService

pytestmark = pytest.mark.unit


class MemoryRepository:
    """Only the collaborator contract needed by reserve is implemented."""

    def __init__(self):
        self.products = {"product-a": {"id": "product-a", "seller_id": "seller",
                         "status": "PUBLISHED", "version": 7, "price_cents": 1999,
                         "title": "公开商品"}}
        self.reservations = {}
        self.cached = None
        self.occupied = None
        self.deleted_cache = False
        self.connection = self

    def one(self, _sql, _parameters):
        return self.cached

    def execute(self, sql, _parameters):
        assert sql.startswith("DELETE FROM request_results")
        self.deleted_cache = True
        self.cached = None

    def get(self, table, identifier):
        collection = self.products if table == "products" else self.reservations
        if identifier not in collection:
            raise DomainError("记录不存在", 404, "NOT_FOUND")
        return dict(collection[identifier])

    def update(self, table, identifier, values):
        assert table == "products"
        self.products[identifier].update(values)

    def insert(self, table, values):
        if table == "reservations":
            self.reservations[values["id"]] = dict(values)
        else:
            assert table == "request_results"
            self.cached = dict(values)

    def active_reservation(self, _product):
        return self.occupied


@pytest.fixture
def isolated(monkeypatch):
    repository = MemoryRepository()
    service = TradingService(None)
    actor = User("buyer", "lab4_buyer", "USER", "ACTIVE")
    calls = []

    def perform(actor_id, action, object_id, operation):
        calls.append((actor_id, action, object_id))
        return operation(repository, actor).value

    monkeypatch.setattr(service, "perform", perform)
    return SimpleNamespace(repo=repository, service=service, calls=calls)


def reserve(case, product="product-a", key="unit-key-0001"):
    return case.service.reserve("buyer", product, key)


def test_creates_one_pending_reservation(isolated):
    result = reserve(isolated)
    assert len(isolated.repo.reservations) == 1
    assert result["reservation"]["status"] == "PENDING_SELLER"
    assert isolated.calls == [("buyer", "RESERVE", "product-a")]


def test_changes_product_state_and_version(isolated):
    reserve(isolated)
    assert isolated.repo.products["product-a"]["status"] == "RESERVED"
    assert isolated.repo.products["product-a"]["version"] == 8


def test_copies_server_price_snapshot(isolated):
    result = reserve(isolated)
    assert result["reservation"]["price_snapshot"] == 1999


def test_result_retention_is_at_least_one_day(isolated):
    from datetime import datetime
    reserve(isolated)
    cached = isolated.repo.cached
    elapsed = datetime.fromisoformat(cached["expires_at"]) - datetime.fromisoformat(cached["created_at"])
    assert elapsed.total_seconds() >= 24 * 3600


def test_same_key_replays_without_insertion(isolated):
    first = reserve(isolated)
    second = reserve(isolated)
    assert first["reservation"] == second["reservation"]
    assert second["replayed"] is True
    assert len(isolated.repo.reservations) == 1


def test_old_key_reports_current_cancelled_state(isolated):
    first = reserve(isolated)
    identifier = first["reservation"]["id"]
    isolated.repo.reservations[identifier]["status"] = "CANCELLED"
    isolated.repo.products["product-a"]["status"] = "PUBLISHED"
    replay = reserve(isolated)
    assert replay["reservation"]["status"] == "PENDING_SELLER"
    assert replay["current_reservation"]["status"] == "CANCELLED"
    assert isolated.repo.products["product-a"]["status"] == "PUBLISHED"


def test_same_key_different_parameters_rejected(isolated):
    reserve(isolated)
    with pytest.raises(DomainError, match="不同商品"):
        reserve(isolated, "product-b")
    assert len(isolated.repo.reservations) == 1


def test_expired_result_is_removed_before_new_work(isolated):
    isolated.repo.cached = {"expires_at": "2000-01-01T00:00:00+00:00"}
    reserve(isolated)
    assert isolated.repo.deleted_cache
    assert len(isolated.repo.reservations) == 1


def test_cannot_reserve_own_product(isolated):
    isolated.repo.products["product-a"]["seller_id"] = "buyer"
    with pytest.raises(DomainError) as error:
        reserve(isolated)
    assert error.value.status == 403


@pytest.mark.parametrize("status", ["DRAFT", "PENDING_REVIEW", "RESERVED", "CONFIRMED", "COMPLETED", "OFFLINE"])
def test_non_public_product_rejected(isolated, status):
    isolated.repo.products["product-a"]["status"] = status
    with pytest.raises(DomainError):
        reserve(isolated)
    assert not isolated.repo.reservations


def test_existing_active_reservation_rejected(isolated):
    isolated.repo.occupied = {"id": "already-reserved"}
    with pytest.raises(DomainError):
        reserve(isolated)
    assert not isolated.repo.reservations


@pytest.mark.parametrize("key", [None, "short", "bad key here", "x" * 101])
def test_invalid_request_key_rejected(isolated, key):
    with pytest.raises(DomainError):
        reserve(isolated, key=key)


def test_missing_product_is_not_found(isolated):
    with pytest.raises(DomainError) as error:
        reserve(isolated, product="missing-product")
    assert error.value.status == 404


def test_cached_payload_is_an_original_copy(isolated):
    result = reserve(isolated)
    cached = json.loads(isolated.repo.cached["response_json"])
    assert set(cached) == {"reservation"}
    assert isolated.repo.cached["parameter_hash"] == hashlib.sha256(b"product-a").hexdigest()
    assert result["replayed"] is False
