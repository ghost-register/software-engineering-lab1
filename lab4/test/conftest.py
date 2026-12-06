"""Fast independent database fixtures without repeatedly hashing the same accounts."""

from io import BytesIO
import shutil

from PIL import Image
import pytest

from campus_market.web import create_app


@pytest.fixture(scope="session")
def identity_template(tmp_path_factory):
    directory = tmp_path_factory.mktemp("identities")
    app = create_app(directory, testing=True)
    auth = app.extensions["market"]["auth"]
    users = {"admin": auth.create_admin("lab4_admin", "Lab4Test2026")}
    for kind in ("seller", "buyer", "other"):
        users[kind] = auth.register({"username": f"lab4_{kind}", "password": "Lab4Test2026"})
    destination = directory / "template.sqlite3"
    app.extensions["database"].backup(destination)
    return destination, users


@pytest.fixture
def world(tmp_path, identity_template):
    database, identities = identity_template
    shutil.copy2(database, tmp_path / "market.sqlite3")
    app = create_app(tmp_path, testing=True)
    return {"app": app, "services": app.extensions["market"], "users": identities,
            "database": app.extensions["database"]}


@pytest.fixture
def image_data():
    stream = BytesIO()
    Image.new("RGB", (32, 32), "green").save(stream, format="PNG")
    return stream.getvalue()


@pytest.fixture
def published(world, image_data):
    services, users = world["services"], world["users"]
    product = services["products"].create(users["seller"]["id"], {
        "title": "原公开标题", "description": "原公开描述", "category": "数码电子",
        "condition": "9成新", "price": "20.00",
    })
    services["products"].upload(users["seller"]["id"], product["id"], image_data)
    product = services["queries"].product(users["seller"]["id"], product["id"])
    services["products"].submit(users["seller"]["id"], product["id"], product["version"])
    review = services["queries"].admin_list(users["admin"]["id"], "reviews")[0]
    return services["products"].review(users["admin"]["id"], review["id"], "APPROVED")
