import json

from .database import get_db


def load_cart(guest_id):
    row = get_db().execute("SELECT cart FROM guest_carts WHERE guest_id = ?", (guest_id,)).fetchone()
    return json.loads(row["cart"]) if row else None


def save_cart(guest_id, cart):
    get_db().execute(
        """INSERT INTO guest_carts (guest_id, cart) VALUES (?, ?)
           ON CONFLICT(guest_id) DO UPDATE SET cart = excluded.cart""",
        (guest_id, json.dumps(cart)),
    )
