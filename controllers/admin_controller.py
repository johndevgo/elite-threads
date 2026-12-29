from pathlib import Path

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from controllers import CATEGORIES, DELIVERIES, PAYMENTS, PURCHASES
from models import admin as accounts
from models import database, order, product

admin = Blueprint("admin", __name__)


@admin.before_request
def require_login():
    if request.endpoint != "admin.login" and "admin_id" not in session:
        return redirect(url_for("admin.login"))


@admin.route("/login", methods=["GET", "POST"])
def login():
    if "admin_id" in session:
        return redirect(url_for("admin.dashboard"))
    if request.method == "POST":
        account = accounts.find_by_username(request.form.get("username", "").strip())
        password = request.form.get("password", "")
        local_demo = not current_app.config["TURSO_DATABASE_URL"] and request.remote_addr in ("127.0.0.1", "::1")
        if password == "admin123" and not local_demo:
            flash("The demo password can only be used on this computer.", "danger")
        elif account and check_password_hash(account["password_hash"], password):
            session.pop("csrf", None)
            session["admin_id"] = account["id"]
            return redirect(url_for("admin.dashboard"))
        else:
            flash("Incorrect username or password.", "danger")
    return render_template("admin/login.html")


@admin.post("/logout")
def logout():
    session.pop("admin_id")
    session.pop("csrf", None)
    return redirect(url_for("admin.login"))


@admin.get("", strict_slashes=False)
def dashboard():
    return render_template("admin/dashboard.html", counts=accounts.dashboard_counts(),
                           orders=order.list_orders(limit=5))


@admin.get("/products")
def products():
    return render_template("admin/products.html", products=product.list_products(include_inactive=True))


@admin.route("/products/new", methods=["GET", "POST"])
@admin.route("/products/<int(min=1,max=9223372036854775807):product_id>/edit", methods=["GET", "POST"])
def product_form(product_id=None):
    item = product.get(product_id) if product_id is not None else {"is_active": 1}
    if item is None:
        abort(404)
    folder = Path(current_app.static_folder) / "images" / "products"
    images = sorted(p.name for p in folder.iterdir()
                    if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
    if request.method == "POST":
        item = {key: request.form.get(key, "").strip()
                for key in ("name", "description", "category", "image")}
        item["is_active"] = int("is_active" in request.form)
        item["price"] = request.form.get("price", 0, type=int)
        item["stock"] = request.form.get("stock", -1, type=int)
        if not 1 <= len(item["name"]) <= 100 or not 1 <= len(item["description"]) <= 300:
            flash("Enter a product name and a short description.", "danger")
        elif item["category"] not in CATEGORIES or item["image"] not in images:
            flash("Choose a listed category and local image.", "danger")
        elif not 1 <= item["price"] <= 99999999 or not 0 <= item["stock"] <= 999999:
            flash("Enter a positive whole NPR price and a non-negative whole stock count.", "danger")
        else:
            product.save(item, product_id)
            flash("Product saved.", "success")
            return redirect(url_for("admin.products"))
    return render_template("admin/product_form.html", item=item, editing=product_id is not None,
                           categories=CATEGORIES, images=images)


def order_filters():
    return {key: request.args[key] for key in ("payment", "purchase", "delivery") if request.args.get(key)}


@admin.get("/orders")
def orders():
    filters = order_filters()
    records = order.list_orders(**filters)
    items = {record["id"]: order.get_items(record["id"]) for record in records}
    return render_template("admin/orders.html", orders=records, items=items, filters=filters,
                           choices={"payment": PAYMENTS, "purchase": PURCHASES, "delivery": DELIVERIES})


def change_status(record, payment, purchase, delivery):
    if payment not in PAYMENTS or purchase not in PURCHASES or delivery not in DELIVERIES:
        raise ValueError("Choose a valid payment, purchase and delivery status.")

    previous = record["purchase_status"]
    stage = record["delivery_status"]
    if previous in ("Cancelled", "Completed"):
        if (payment, purchase, delivery) != (record["payment_status"], previous, stage):
            raise ValueError("A cancelled or completed order is final.")
        return

    if purchase == "Cancelled":
        if delivery not in ("Not Started", stage):
            raise ValueError("A cancelled order cannot advance to delivery.")
        delivery = "Not Started"
    else:
        if previous == "Confirmed" and purchase == "Pending":
            raise ValueError("Cancel the confirmed order to return its stock.")
        if purchase == "Completed" and (previous != "Confirmed" or delivery != "Delivered"):
            raise ValueError("Complete a confirmed purchase by marking it delivered.")
        if purchase != "Pending" and payment != "Verified":
            raise ValueError("Verify payment before confirming the purchase.")
        if delivery != "Not Started" and purchase == "Pending":
            raise ValueError("Confirm the purchase before starting delivery.")
        if DELIVERIES.index(delivery) < DELIVERIES.index(stage):
            raise ValueError("Delivery cannot move backwards.")
        if delivery == "Delivered":
            purchase = "Completed"

    deducted = record["stock_deducted"]
    if purchase in ("Confirmed", "Completed") and not deducted:
        for item in order.get_items(record["id"]):
            if not product.deduct_stock(item):
                raise ValueError(f"Insufficient stock or inactive product: {item['product_name']}.")
        deducted = 1
    elif purchase == "Cancelled" and deducted:
        for item in order.get_items(record["id"]):
            product.restore_stock(item)
        deducted = 0
    order.update_status(record["id"], payment, purchase, delivery, deducted)


@admin.post("/orders/<int(min=1,max=9223372036854775807):order_id>/update")
def update_order(order_id):
    try:
        with database.transaction():
            record = order.get(order_id)
            if record is None:
                abort(404)
            change_status(record, request.form.get("payment_status"),
                          request.form.get("purchase_status"), request.form.get("delivery_status"))
    except ValueError as error:
        flash(str(error), "danger")
    else:
        flash(f"Order {record['tracking_code']} updated.", "success")
    return redirect(url_for("admin.orders", **order_filters()))
