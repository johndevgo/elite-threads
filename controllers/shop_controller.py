import hashlib
import re
import secrets

from flask import Blueprint, Response, abort, current_app, flash, g, redirect, render_template, request, session, url_for

from controllers import CATEGORIES, DELIVERIES
from models import database, guest, order, product

shop = Blueprint("shop", __name__)


def guest_id(key):
    return hashlib.sha256(key.encode()).hexdigest()


@shop.before_request
def load_guest():
    # Only the shopping cookie persists. Admin sessions expire independently.
    key = request.cookies.get("shopping_key", "")
    saved = guest.load_cart(guest_id(key)) if re.fullmatch("[a-f0-9]{64}", key) else None
    g.key = key if saved is not None else None
    if saved:
        session["cart"] = saved
    else:
        session.pop("cart", None)


@shop.after_request
def remember_guest(response):
    if g.get("key") and g.key != request.cookies.get("shopping_key"):
        response.set_cookie("shopping_key", g.key, max_age=365 * 86400,
                            httponly=True, samesite="Lax", secure=current_app.config["SESSION_COOKIE_SECURE"])
    return response


def save_cart(cart):
    if not g.key:
        g.key = secrets.token_hex(32)
    with database.transaction():
        guest.save_cart(guest_id(g.key), cart)
    session["cart"] = cart


@shop.get("/history")
def history():
    records = order.history(guest_id(g.key)) if g.key else []
    return render_template("history.html", orders=records)


@shop.post("/history/download")
def download_recovery():
    if not g.key:
        abort(404)
    return Response(g.key, mimetype="text/plain", headers={
        "Content-Disposition": "attachment; filename=elite-threads-recovery.txt"
    })


@shop.post("/history/restore")
def restore():
    upload = request.files.get("recovery")
    data = upload.read(65) if upload else b""
    if not re.fullmatch(b"[a-f0-9]{64}", data) or guest.load_cart(guest_id(data.decode())) is None:
        flash("We couldn't recognize this file. Select the original Elite Threads recovery file.", "danger")
    else:
        g.key = data.decode()
        session.pop("payment", None)
        flash("Your saved cart and order history are available again.", "success")
    return redirect(url_for("shop.history"))


@shop.get("/")
def home():
    return render_template("home.html", products=product.list_products(limit=4))


@shop.get("/products")
def products():
    category = request.args.get("category", "")
    return render_template("products.html", products=product.list_products(category),
                           categories=CATEGORIES, category=category)


@shop.post("/cart/add/<int(min=1,max=9223372036854775807):product_id>")
def add(product_id):
    item = product.get(product_id)
    cart = session.get("cart", {})
    key = str(product_id)
    quantity = request.form.get("quantity", type=int) if "quantity" in request.form else 1
    if not quantity or quantity < 1:
        flash("Enter a positive whole quantity.", "danger")
    elif not item or not item["is_active"] or cart.get(key, 0) + quantity > item["stock"]:
        flash("There is not enough stock for this quantity.", "danger")
    else:
        cart[key] = cart.get(key, 0) + quantity
        save_cart(cart)
    return redirect(url_for("shop.cart"))


@shop.post("/cart/update/<int(min=1,max=9223372036854775807):product_id>")
def update_cart(product_id):
    cart = session.get("cart", {})
    key = str(product_id)
    if key not in cart:
        abort(404)

    if request.form.get("action") == "remove":
        del cart[key]
    else:
        item = product.get(product_id)
        quantity = request.form.get("quantity", type=int)
        if not quantity or quantity < 1:
            flash("Enter a positive whole quantity.", "danger")
        elif not item or not item["is_active"] or quantity > item["stock"]:
            flash("There is not enough stock for this quantity.", "danger")
        else:
            cart[key] = quantity
    save_cart(cart)
    return redirect(url_for("shop.cart"))


def cart_details():
    items = []
    for key, quantity in session.get("cart", {}).items():
        item = product.get(int(key))
        if item is None:
            continue
        available = item["is_active"] and 0 < quantity <= item["stock"]
        items.append({**item, "quantity": quantity, "available": available,
                      "subtotal": quantity * item["price"]})
    return items, sum(item["subtotal"] for item in items)


@shop.get("/cart")
def cart():
    items, total = cart_details()
    return render_template("cart.html", items=items, total=total)


def customer_details():
    limits = {"customer_name": 100, "phone": 24, "email": 254,
              "address": 250, "city": 80, "notes": 500}
    data = {name: request.form.get(name, "").strip() for name in limits}
    if any(len(data[name]) > limit for name, limit in limits.items()):
        raise ValueError("Please shorten the delivery details to fit the indicated limits.")
    if any(len(data[name]) < 2 for name in ("customer_name", "city", "address")):
        raise ValueError("Enter your full name, delivery address and city.")
    if not all(any(c.isalpha() for c in data[name]) for name in ("customer_name", "city")):
        raise ValueError("Name and city must contain letters.")
    phone = data["phone"].replace(" ", "").replace("-", "")
    if not re.fullmatch(r"\+?[0-9]{7,15}", phone):
        raise ValueError("Enter a valid phone number with 7 to 15 digits.")
    if data["email"] and not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", data["email"]):
        raise ValueError("Enter a valid email address or leave it blank.")
    return data


@shop.route("/checkout", methods=["GET", "POST"])
def checkout():
    with database.transaction():
        items, total = cart_details()
        if not items or any(not item["available"] for item in items) or guest.load_cart(guest_id(g.key)) != session["cart"]:
            flash("Check the items and available stock in your cart before checkout.", "danger")
            return redirect(url_for("shop.cart"))
        if request.method == "POST":
            try:
                customer = customer_details()
            except ValueError as error:
                flash(str(error), "danger")
            else:
                code = "ET-" + secrets.token_hex(10).upper()
                order.create(customer, items, total, code, guest_id(g.key))
                guest.save_cart(guest_id(g.key), {})
                session["payment"] = code
                session.pop("cart")
                return redirect(url_for("shop.payment"))
    return render_template("checkout.html", items=items, total=total)


@shop.get("/payment")
def payment():
    if "payment" not in session:
        return redirect(url_for("shop.track"))
    record = order.track(session["payment"])
    if record is None:
        abort(404)
    return render_template("payment.html", order=record)


@shop.route("/track", methods=["GET", "POST"])
def track():
    record = None
    items = []
    if request.method == "POST":
        code = request.form.get("tracking_code", "").strip().upper()
        record = order.track(code)
        if record:
            items = order.get_items(record["id"])
        else:
            flash("No match. Check the tracking code on your payment page.", "danger")
    return render_template("track.html", order=record, items=items, stages=DELIVERIES)
