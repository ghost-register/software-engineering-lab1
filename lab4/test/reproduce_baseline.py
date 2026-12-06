"""Reproduce original defects using only temporary databases and local fixtures."""

from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
import traceback

from PIL import Image

# Reproduction always imports the frozen original, not the installed repair.
sys.path.insert(0, str(Path(__file__).resolve().parent / "baseline/src"))

from campus_market import validation
from campus_market.domain import DomainError
from campus_market.web import create_app


def main():
    """Save evidence; finding a defect is a successful reproduction, not a test pass."""
    root = Path(__file__).resolve().parent
    results = []
    digits = "1" * 4301
    (root / "fuzz/corpus/long_page.txt").write_text(digits, encoding="utf-8")
    try:
        validation.integer(digits, "页码", 1, 1, 100000)
        results.append({"id": "N-01", "reproduced": False, "outcome": "accepted"})
    except DomainError:
        results.append({"id": "N-01", "reproduced": False, "outcome": "controlled rejection"})
    except ValueError:
        results.append({"id": "N-01", "reproduced": True, "exception": "ValueError",
                        "traceback": traceback.format_exc(), "input_length": len(digits)})
    with tempfile.TemporaryDirectory() as directory:
        app = create_app(directory)
        services = app.extensions["market"]
        auth = services["auth"]
        admin = auth.create_admin("lab4_admin", "Lab4Test2026")
        seller = auth.register({"username": "lab4_seller", "password": "Lab4Test2026"})
        buyer = auth.register({"username": "lab4_buyer", "password": "Lab4Test2026"})
        product = services["products"].create(seller["id"], {
            "title": "公开原商品", "description": "公开原描述", "category": "数码电子",
            "condition": "9成新", "price": "20.00",
        })
        image = BytesIO()
        Image.new("RGB", (32, 32), "green").save(image, format="PNG")
        services["products"].upload(seller["id"], product["id"], image.getvalue())
        current = services["queries"].product(seller["id"], product["id"])
        services["products"].submit(seller["id"], product["id"], current["version"])
        review = services["queries"].admin_list(admin["id"], "reviews")[0]
        services["products"].review(admin["id"], review["id"], "APPROVED")
        reservation = services["trading"].reserve(buyer["id"], product["id"], "privacy-check-001")
        services["trading"].cancel_or_reject(buyer["id"], reservation["reservation"]["id"])
        current = services["queries"].product(seller["id"], product["id"])
        edited = services["products"].edit(seller["id"], product["id"], {
            "title": "未审核的新标题", "description": "尚未公开的新修改内容", "category": "数码电子",
            "condition": "8成新", "price": "25.00", "version": current["version"],
        })
        try:
            leaked = services["queries"].product(buyer["id"], product["id"])
            results.append({"id": "N-02", "reproduced": True,
                            "product_state": edited["status"], "former_buyer_title": leaked["title"],
                            "former_buyer_description": leaked["description"]})
        except DomainError as exc:
            results.append({"id": "N-02", "reproduced": False, "status": exc.status})
        jpeg = BytesIO()
        Image.new("RGB", (32, 32), "blue").save(jpeg, format="JPEG")
        original = jpeg.getvalue()
        for removed in range(1, min(100, len(original))):
            damaged = original[:-removed]
            try:
                services["products"].image_store.validate(damaged)
            except DomainError:
                continue
            try:
                with Image.open(BytesIO(damaged)) as opened:
                    opened.load()
            except OSError as exc:
                (root / "fuzz/corpus/truncated.jpg").write_bytes(damaged)
                results.append({"id": "N-03", "reproduced": True, "removed_bytes": removed,
                                "validator": "accepted", "decoder": str(exc),
                                "original_bytes": len(original), "input_bytes": len(damaged)})
                break
        else:
            results.append({"id": "N-03", "reproduced": False})
        response = app.test_client().get("/api/products", query_string={"page": digits})
        results.append({"id": "N-01-HTTP", "status": response.status_code,
                        "process_alive": app.test_client().get("/api/session").status_code == 200})
    destination = root / "results/baseline_reproductions.json"
    destination.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
