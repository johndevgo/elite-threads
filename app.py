import os
import secrets
from datetime import datetime, timedelta
from getpass import getpass
from pathlib import Path

from flask import Flask, abort, request, session

from controllers.admin_controller import admin
from controllers.shop_controller import shop
from models import admin as accounts
from models import database

app = Flask(__name__)
hosted = os.getenv("VERCEL") == "1" or bool(os.getenv("TURSO_DATABASE_URL"))
if hosted:
    for name in ("SECRET_KEY", "ADMIN_PASSWORD", "TURSO_DATABASE_URL", "TURSO_AUTH_TOKEN"):
        if not os.getenv(name):
            raise RuntimeError(f"Set {name} before hosting Elite Threads.")
    if len(os.environ["ADMIN_PASSWORD"]) < 12 or len(os.environ["SECRET_KEY"]) < 32:
        raise RuntimeError("Use a strong admin password and a random session key for hosting.")

app.config.update(
    DATABASE=Path(app.root_path) / "database" / "elite_threads.db",
    TURSO_DATABASE_URL=os.getenv("TURSO_DATABASE_URL"),
    TURSO_AUTH_TOKEN=os.getenv("TURSO_AUTH_TOKEN"),
    SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
    ADMIN_PASSWORD=os.getenv("ADMIN_PASSWORD") or "admin123",  # Local demo only
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=hosted or os.getenv("HTTPS_ONLY") == "1",
    MAX_CONTENT_LENGTH=64 * 1024,
    CONTACT_EMAIL="contact@neurerohan.com.np",
    SOCIAL_LINKS={
        "Instagram": "https://www.instagram.com/rohan.wonders/",
        "LinkedIn": "https://www.linkedin.com/in/growthbyrohan/",
    },
    DEMO_QR=True,
)

app.register_blueprint(shop)
app.register_blueprint(admin, url_prefix="/admin")
app.teardown_appcontext(database.close_db)


@app.before_request
def protect_forms():
    if request.method == "POST":
        token = request.form.get("csrf_token", "")
        if not token or not secrets.compare_digest(token.encode(), session.get("csrf", "").encode()):
            abort(400, "Invalid or expired form. Reload the page and try again.")


@app.context_processor
def template_values():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(32)
    return {"csrf_token": session["csrf"], "cart_count": sum(session.get("cart", {}).values())}


@app.after_request
def protect_private_pages(response):
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.template_filter("npr")
def npr(value):
    return f"NPR {value:,}"


@app.template_filter("nepal_time")
def nepal_time(value):
    # SQLite CURRENT_TIMESTAMP uses UTC.
    local = datetime.fromisoformat(value) + timedelta(hours=5, minutes=45)
    return local.strftime("%d %b %Y, %H:%M")


@app.cli.command("change-password")
def change_password():
    """Replace the local admin password without resetting the database."""
    password = getpass("New admin password: ")
    if len(password) < 12 or password != getpass("Repeat password: "):
        print("No change. Enter at least 12 characters and match both entries.")
        return
    accounts.change_password(password)
    print("Admin password updated.")


with app.app_context():
    database.init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
