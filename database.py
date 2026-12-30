"""All SQL of the program. Weights are whole grams, times are ISO texts."""

import sqlite3

from labels import build_label
from shifts import build_pallet_code, get_shift, get_shift_date
from weights import calculate_net

# Name and tare weight in grams.
EXAMPLE_PRODUCTS = [
    ("Schrauben", 400),
    ("Rohr 20 mm", 350),
    ("Tassen mit Logo", 500),
]

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    tare_g INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pallets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE,
    status TEXT NOT NULL,
    opened_at TEXT NOT NULL,
    closed_at TEXT
);
CREATE TABLE IF NOT EXISTS boxes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pallet_id INTEGER NOT NULL REFERENCES pallets (id),
    product_id INTEGER NOT NULL REFERENCES products (id),
    gross_g INTEGER NOT NULL,
    tare_g INTEGER NOT NULL,
    net_g INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS labels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pallet_id INTEGER NOT NULL REFERENCES pallets (id),
    box_count INTEGER NOT NULL,
    total_net_g INTEGER NOT NULL,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def connect(path):
    """Open the database file and return the connection."""
    db = sqlite3.connect(path)
    # Lets us write row["name"] instead of row[1].
    db.row_factory = sqlite3.Row
    # SQLite checks REFERENCES only if this is switched on.
    db.execute("PRAGMA foreign_keys = ON")
    return db


def create_tables(db):
    """Create the tables if they do not exist yet."""
    db.executescript(CREATE_TABLES_SQL)


def add_example_products(db, now):
    """Save the example products. Products that already exist are skipped."""
    with db:
        for name, tare in EXAMPLE_PRODUCTS:
            db.execute(
                "INSERT OR IGNORE INTO products (name, tare_g, created_at) VALUES (?, ?, ?)",
                (name, tare, format_time(now)),
            )


def format_time(now):
    """Turn a date and time into a text like "2026-12-27T14:05:00"."""
    return now.isoformat(timespec="seconds")


def get_products(db):
    """Return all products."""
    return db.execute("SELECT * FROM products ORDER BY id").fetchall()


def get_open_pallet(db):
    """Return the open pallet, or None if there is none."""
    return db.execute("SELECT * FROM pallets WHERE status = 'open'").fetchone()


def check_pallet_is_open(db, pallet_id):
    """Raise a ValueError if this pallet is not the open one."""
    pallet = get_open_pallet(db)
    if pallet is None or pallet["id"] != pallet_id:
        raise ValueError(f"Pallet {pallet_id} is not open.")


def open_pallet(db, now):
    """Return the internal id of the open pallet. Create one if there is none."""
    pallet = get_open_pallet(db)
    if pallet is not None:
        return pallet["id"]
    with db:
        cursor = db.execute(
            "INSERT INTO pallets (status, opened_at) VALUES ('open', ?)",
            (format_time(now),),
        )
    return cursor.lastrowid


def save_box(db, pallet_id, product, gross, now):
    """Save one box on the open pallet immediately and return its ID."""
    check_pallet_is_open(db, pallet_id)
    tare = product["tare_g"]
    net = calculate_net(gross, tare)
    with db:
        cursor = db.execute(
            "INSERT INTO boxes (pallet_id, product_id, gross_g, tare_g, net_g, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (pallet_id, product["id"], gross, tare, net, format_time(now)),
        )
    return cursor.lastrowid


def get_pallet_totals(db, pallet_id):
    """Return the number of boxes and the total net weight of a pallet."""
    row = db.execute(
        "SELECT COUNT(*) AS box_count, SUM(net_g) AS total_net FROM boxes WHERE pallet_id = ?",
        (pallet_id,),
    ).fetchone()
    # SUM returns None if there are no boxes, so we use 0 instead.
    return row["box_count"], row["total_net"] or 0


def get_product_counts(db, pallet_id):
    """Return a list of (product name, number of boxes) for a pallet."""
    rows = db.execute(
        "SELECT products.name, COUNT(*) AS box_count"
        " FROM boxes JOIN products ON products.id = boxes.product_id"
        " WHERE boxes.pallet_id = ?"
        " GROUP BY products.id ORDER BY products.id",
        (pallet_id,),
    ).fetchall()
    return [(row["name"], row["box_count"]) for row in rows]


def get_next_number(db, shift_date, shift):
    """Return the next pallet number in this shift, starting at 1."""
    # Pallets are never deleted, so counting them is enough.
    row = db.execute(
        "SELECT COUNT(*) AS pallet_count FROM pallets WHERE code LIKE ?",
        (f"{shift_date.isoformat()}-{shift}-%",),
    ).fetchone()
    return row["pallet_count"] + 1


def close_pallet(db, pallet_id, now):
    """Close the open pallet and return the label text, or None if it has no boxes."""
    check_pallet_is_open(db, pallet_id)
    box_count, total_net = get_pallet_totals(db, pallet_id)
    if box_count == 0:
        return None

    shift = get_shift(now)
    shift_date = get_shift_date(now)
    number = get_next_number(db, shift_date, shift)
    code = build_pallet_code(shift_date, shift, number)
    text = build_label(code, box_count, total_net, get_product_counts(db, pallet_id))

    # One transaction: if one command fails, "with db" undoes both.
    with db:
        db.execute(
            "UPDATE pallets SET code = ?, status = 'closed', closed_at = ? WHERE id = ?",
            (code, format_time(now), pallet_id),
        )
        db.execute(
            "INSERT INTO labels (pallet_id, box_count, total_net_g, text, created_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (pallet_id, box_count, total_net, text, format_time(now)),
        )
    return text
