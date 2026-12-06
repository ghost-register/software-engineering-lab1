"""Old databases upgrade without inventing historical title snapshots."""

from pathlib import Path
import sqlite3

from campus_market.database import Database


def test_legacy_schema_adds_nullable_snapshot_idempotently(tmp_path):
    baseline = Path(__file__).resolve().parents[1] / "baseline/src/campus_market/schema.sql"
    path = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.executescript(baseline.read_text(encoding="utf-8"))
        connection.execute("INSERT INTO users VALUES ('seller','seller','hash','USER','ACTIVE','2020')")
        connection.execute("INSERT INTO users VALUES ('buyer','buyer','hash','USER','ACTIVE','2020')")
        connection.execute("INSERT INTO products (id,seller_id,title,status,created_at,updated_at) "
                           "VALUES ('p','seller','私人新标题','DRAFT','2020','2020')")
        connection.execute("INSERT INTO reservations (id,product_id,buyer_id,price_snapshot,status,created_at) "
                           "VALUES ('r','p','buyer',100,'CANCELLED','2020')")
    database = Database(path)
    database.initialize()
    database.initialize()
    with database.read() as connection:
        row = connection.execute("SELECT * FROM reservations WHERE id='r'").fetchone()
        assert row["title_snapshot"] is None and row["price_snapshot"] == 100
