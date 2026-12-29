from .database import get_db


def create(customer, items, total, code, guest_id):
    db = get_db()
    # Keep the original schema compatible. New orders use a single code in both fields.
    result = db.execute(
        """INSERT INTO orders (customer_name, phone, email, address, city, notes,
                               total_amount, order_reference, tracking_code, guest_id)
           VALUES (:customer_name, :phone, :email, :address, :city, :notes,
                   :total, :code, :code, :guest_id)""",
        {**customer, "total": total, "code": code, "guest_id": guest_id},
    )
    db.executemany(
        """INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, subtotal)
           VALUES (?, ?, ?, ?, ?, ?)""",
        [(result.lastrowid, item["id"], item["name"], item["quantity"], item["price"], item["subtotal"])
         for item in items],
    )


def get(order_id):
    return get_db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()


def track(code):
    return get_db().execute(
        "SELECT * FROM orders WHERE tracking_code = ?", (code,),
    ).fetchone()


def history(guest_id):
    return get_db().execute(
        """SELECT tracking_code, created_at, total_amount, purchase_status, delivery_status
           FROM orders WHERE guest_id = ? ORDER BY id DESC""", (guest_id,)
    ).fetchall()


def get_items(order_id):
    return get_db().execute(
        "SELECT * FROM order_items WHERE order_id = ? ORDER BY id", (order_id,)
    ).fetchall()


def list_orders(payment="", purchase="", delivery="", limit=-1):
    return get_db().execute(
        """SELECT * FROM orders
           WHERE (? = '' OR payment_status = ?)
             AND (? = '' OR purchase_status = ?)
             AND (? = '' OR delivery_status = ?)
           ORDER BY id DESC LIMIT ?""",
        (payment, payment, purchase, purchase, delivery, delivery, limit),
    ).fetchall()


def update_status(order_id, payment, purchase, delivery, deducted):
    get_db().execute(
        """UPDATE orders SET payment_status = ?, purchase_status = ?, delivery_status = ?,
           stock_deducted = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?""",
        (payment, purchase, delivery, deducted, order_id),
    )
