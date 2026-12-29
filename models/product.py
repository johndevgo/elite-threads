from .database import get_db


def list_products(category="", include_inactive=False, limit=-1):
    return get_db().execute(
        """SELECT * FROM products WHERE (is_active = 1 OR ?)
           AND (? = '' OR category = ?) ORDER BY id LIMIT ?""",
        (include_inactive, category, category, limit),
    ).fetchall()


def get(product_id):
    return get_db().execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()


def save(data, product_id=None):
    with get_db() as db:
        if product_id is None:
            db.execute(
                """INSERT INTO products (name, description, category, price, stock, image, is_active)
                   VALUES (:name, :description, :category, :price, :stock, :image, :is_active)""", data)
        else:
            db.execute(
                """UPDATE products SET name=:name, description=:description, category=:category,
                   price=:price, stock=:stock, image=:image, is_active=:is_active WHERE id=:id""",
                {**data, "id": product_id})


def deduct_stock(item):
    result = get_db().execute(
        """UPDATE products SET stock = stock - ?
           WHERE id = ? AND is_active = 1 AND stock >= ?""",
        (item["quantity"], item["product_id"], item["quantity"]),
    )
    return result.rowcount == 1


def restore_stock(item):
    get_db().execute("UPDATE products SET stock = stock + ? WHERE id = ?",
                     (item["quantity"], item["product_id"]))
