import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import current_app, g
from werkzeug.security import generate_password_hash


def get_db():
    if "db" not in g:
        config = current_app.config
        if config["TURSO_DATABASE_URL"]:
            # A Vercel function cannot persist a local SQLite file.
            import turso_serverless

            g.db = turso_serverless.connect(config["TURSO_DATABASE_URL"], auth_token=config["TURSO_AUTH_TOKEN"])
            g.db.row_factory = turso_serverless.Row
        else:
            g.db = sqlite3.connect(config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def transaction():
    # Lock before reading stock so two confirmations cannot use the same units.
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        yield db  # SQLite commits on success and rolls back on an exception.


def init_db():
    schema = Path(current_app.root_path) / "database" / "schema.sql"
    get_db().executescript(schema.read_text(encoding="utf-8"))
    with transaction() as db:
        # Older orders remain accessible with their original private tracking code.
        if "guest_id" not in [row["name"] for row in db.execute("PRAGMA table_info(orders)")]:
            db.execute("ALTER TABLE orders ADD COLUMN guest_id TEXT REFERENCES guest_carts(guest_id)")

        if not db.execute("SELECT 1 FROM admins LIMIT 1").fetchone():
            password = current_app.config["ADMIN_PASSWORD"]
            db.execute("INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                       ("admin", generate_password_hash(password)))

        if not db.execute("SELECT 1 FROM products LIMIT 1").fetchone():
            db.executemany(
                """INSERT INTO products (name, description, category, price, stock, image)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                [
                    ("Banarasi Silk Saree", "Crimson silk with a wide gold zari border.", "Saree", 8500, 8, "banarasi.jpg"),
                    ("Sage Kurta Set", "Floral embroidery with a sheer matching dupatta.", "Kurta Suruwal", 3600, 12, "sage.jpg"),
                    ("Classic Daura Suruwal", "An ivory set paired with a charcoal blazer.", "Daura Suruwal", 6200, 6, "daura.jpg"),
                    ("Rose Lehenga", "Blush pink with intricate golden embroidery.", "Lehenga", 12500, 4, "rose.jpg"),
                    ("Dhaka Topi", "A traditional cap in red, ivory and charcoal.", "Traditional Accessories", 950, 20, "topi.jpg"),
                    ("Haku Patasi", "A Newari black saree with a bold red border.", "Saree", 4500, 7, "haku.jpg"),
                    ("Teal Kurta Set", "Peacock teal kurta and dupatta with gold detail.", "Kurta Suruwal", 4100, 9, "teal.jpg"),
                    ("Festive Gunyu Cholo", "A maroon cholo with a woven skirt and patuka.", "Gunyu Cholo", 5400, 5, "gunyu.jpg"),
                ],
            )
