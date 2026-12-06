"""One real HTTP workflow crosses authentication, product, trade, query and persistence."""

from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import sys

import pytest

pytestmark = pytest.mark.integration


def login(app, username):
    client = app.test_client()
    csrf = client.get("/api/session").get_json()["csrf_token"]
    response = client.post("/api/auth/login", json={"username": username, "password": "Lab4Test2026"},
                           headers={"X-CSRF-Token": csrf})
    assert response.status_code == 200
    return client


def write(client, url, payload=None, data=None):
    csrf = client.get("/api/session").get_json()["csrf_token"]
    return client.post(url, json=payload if data is None else None, data=data,
                       headers={"X-CSRF-Token": csrf})


def test_end_to_end_workflow_across_real_modules(world, image_data):
    modules = Counter()
    observations = []
    previous = sys.getprofile()

    def trace(frame, event, _argument):
        path = frame.f_code.co_filename.replace("\\", "/")
        if event == "call" and "/campus_market/" in path:
            modules[path.rsplit("/", 1)[-1]] += 1

    sys.setprofile(trace)
    try:
        seller = login(world["app"], "lab4_seller")
        buyer = login(world["app"], "lab4_buyer")
        admin = login(world["app"], "lab4_admin")
        response = write(seller, "/api/products", {
            "title": "集成测试台灯", "description": "完整流程测试", "category": "生活用品",
            "condition": "9成新", "price": "45.60",
        })
        assert response.status_code == 201
        identifier = response.get_json()["id"]
        observations.append({"step": "创建草稿", "expected": "DRAFT", "actual": response.get_json()["status"]})
        assert write(seller, f"/api/products/{identifier}/images", data={
            "image": (BytesIO(image_data), "lamp.png")}).status_code == 201
        row = seller.get(f"/api/products/{identifier}").get_json()
        assert write(seller, f"/api/products/{identifier}/submit", {"version": row["version"]}).status_code == 200
        review = admin.get("/api/admin/lists/reviews").get_json()["items"][0]
        response = write(admin, f"/api/admin/reviews/{review['id']}/decision", {"decision": "APPROVED"})
        assert response.get_json()["status"] == "PUBLISHED"
        observations.append({"step": "审核发布", "expected": "PUBLISHED", "actual": response.get_json()["status"]})
        listing = buyer.get("/api/products", query_string={"keyword": "台灯", "minimum": "45.60"}).get_json()
        assert listing["total"] == 1
        response = write(buyer, f"/api/products/{identifier}/reservations", {"request_key": "integration-key-001"})
        assert response.status_code == 201
        reservation_id = response.get_json()["reservation"]["id"]
        replay = write(buyer, f"/api/products/{identifier}/reservations", {"request_key": "integration-key-001"})
        assert replay.get_json()["reservation"]["id"] == reservation_id
        assert replay.get_json()["replayed"] is True
        assert write(seller, f"/api/reservations/{reservation_id}/confirm").status_code == 200
        assert write(buyer, f"/api/reservations/{reservation_id}/cancel").status_code == 409
        response = write(buyer, f"/api/reservations/{reservation_id}/complete")
        assert response.get_json()["status"] == "COMPLETED"
        observations.append({"step": "买家完成", "expected": "COMPLETED", "actual": response.get_json()["status"]})
        stats = admin.get("/api/admin/statistics", query_string={"start": "2020-01-01", "end": "2100-01-01"}).get_json()
        assert stats["completed_trades"] == 1 and stats["amount_cents"] == 4560
        logs = admin.get("/api/admin/logs").get_json()
        assert any(row["action"] == "COMPLETE" and row["result"] == "SUCCESS" for row in logs["items"])
        observations.append({"step": "统计金额", "expected": 4560, "actual": stats["amount_cents"]})
    finally:
        sys.setprofile(previous)
    required = {"web.py", "auth.py", "products.py", "trading.py", "queries.py", "repository.py", "database.py"}
    assert required.issubset(modules)
    assert len(modules) >= 5
    output = Path(__file__).resolve().parents[1] / "results/integration_trace.json"
    output.write_text(json.dumps({"method": "真实HTTP自顶向下集成", "module_calls": modules,
                                  "module_count": len(modules), "steps": observations},
                                 ensure_ascii=False, indent=2), encoding="utf-8")
