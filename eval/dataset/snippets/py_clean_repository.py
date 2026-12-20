import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    id: int
    total_cents: int


def find_orders(db_path: str, customer: str) -> list[Order]:
    """Return a customer's orders, newest first."""
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, total_cents FROM orders WHERE customer = ? ORDER BY id DESC",
            (customer,),
        ).fetchall()
    return [Order(id=row[0], total_cents=row[1]) for row in rows]
