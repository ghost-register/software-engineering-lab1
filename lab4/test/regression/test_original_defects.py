"""Executable expectations for the three defects found in lab3-final."""

from io import BytesIO
from pathlib import Path

from PIL import Image
import pytest

from campus_market import validation
from campus_market.domain import DomainError

pytestmark = pytest.mark.regression


def test_long_page_is_a_validation_error_not_a_python_exception():
    with pytest.raises(DomainError):
        validation.integer("1" * 4301, "页码", 1, 1, 100000)


def test_long_page_http_returns_422(world):
    response = world["app"].test_client().get("/api/products", query_string={"page": "1" * 4301})
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "VALIDATION"


def test_cancelled_buyer_cannot_read_a_new_unreviewed_revision(world, published):
    services, users = world["services"], world["users"]
    reservation = services["trading"].reserve(users["buyer"]["id"], published["id"], "privacy-case-001")
    services["trading"].cancel_or_reject(users["buyer"]["id"], reservation["reservation"]["id"])
    row = services["queries"].product(users["seller"]["id"], published["id"])
    services["products"].edit(users["seller"]["id"], published["id"], {
        "title": "尚未公开的新版标题", "description": "尚未公开的新版描述", "category": "数码电子",
        "condition": "8成新", "price": "30.00", "version": row["version"],
    })
    with pytest.raises(DomainError) as error:
        services["queries"].product(users["buyer"]["id"], published["id"])
    assert error.value.status == 403


def test_historical_title_does_not_follow_private_edits(world, published):
    services, users = world["services"], world["users"]
    result = services["trading"].reserve(users["buyer"]["id"], published["id"], "snapshot-case-001")
    services["trading"].cancel_or_reject(users["buyer"]["id"], result["reservation"]["id"])
    row = services["queries"].product(users["seller"]["id"], published["id"])
    services["products"].edit(users["seller"]["id"], published["id"], {
        "title": "私人编辑标题", "description": "修改尚待审核", "category": "数码电子",
        "condition": "8成新", "price": "30.00", "version": row["version"],
    })
    listing = services["queries"].reservations(users["buyer"]["id"])
    detail = services["queries"].reservation(users["buyer"]["id"], result["reservation"]["id"])
    assert listing[0]["title"] == published["title"]
    assert detail["title"] == published["title"]


def test_truncated_jpeg_is_rejected_before_persistence(world):
    damaged = Path(__file__).resolve().parents[1] / "fuzz/corpus/truncated.jpg"
    with pytest.raises(DomainError):
        world["services"]["products"].image_store.validate(damaged.read_bytes())


def test_valid_jpeg_can_be_fully_decoded(world):
    stream = BytesIO()
    Image.new("RGB", (32, 32), "blue").save(stream, format="JPEG")
    assert world["services"]["products"].image_store.validate(stream.getvalue()) == ("image/jpeg", ".jpg")


def test_active_buyer_can_still_view_the_reserved_product(world, published):
    services, users = world["services"], world["users"]
    services["trading"].reserve(users["buyer"]["id"], published["id"], "active-case-001")
    assert services["queries"].product(users["buyer"]["id"], published["id"])["status"] == "RESERVED"


@pytest.mark.parametrize("value, expected", [("000001", 1), (5, 5), ("100000", 100000)])
def test_valid_integer_inputs_keep_their_behavior(value, expected):
    assert validation.integer(value, "页码", 1, 1, 100000) == expected
