from werkzeug.security import generate_password_hash

from .database import get_db


def find_by_username(username):
    return get_db().execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()


def change_password(password):
    with get_db() as db:
        db.execute("UPDATE admins SET password_hash = ? WHERE username = ?",
                   (generate_password_hash(password), "admin"))


def dashboard_counts():
    return get_db().execute("""
        SELECT (SELECT COUNT(*) FROM products) AS products,
               COUNT(*) AS orders,
               COUNT(*) FILTER (WHERE payment_status = 'Pending') AS pending,
               COUNT(*) FILTER (WHERE payment_status = 'Verified') AS verified,
               COUNT(*) FILTER (WHERE delivery_status IN
                   ('Processing', 'Delivering', 'Reached Location')) AS active,
               COUNT(*) FILTER (WHERE delivery_status = 'Delivered') AS delivered
        FROM orders
    """).fetchone()
