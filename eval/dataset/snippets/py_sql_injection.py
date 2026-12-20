import sqlite3


def find_orders(db_path: str, customer: str) -> list[tuple]:
    with sqlite3.connect(db_path) as conn:
        query = f"SELECT id, total FROM orders WHERE customer = '{customer}'"
        return conn.execute(query).fetchall()
