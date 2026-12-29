CREATE TABLE IF NOT EXISTS admins (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    price INTEGER NOT NULL CHECK (price > 0),
    stock INTEGER NOT NULL CHECK (stock >= 0),
    image TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS guest_carts (
    guest_id TEXT PRIMARY KEY NOT NULL,
    cart TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    guest_id TEXT REFERENCES guest_carts(guest_id),
    order_reference TEXT UNIQUE NOT NULL,
    tracking_code TEXT UNIQUE NOT NULL,
    customer_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    address TEXT NOT NULL,
    city TEXT NOT NULL,
    notes TEXT,
    total_amount INTEGER NOT NULL CHECK (total_amount > 0),
    payment_status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (payment_status IN ('Pending', 'Verified', 'Rejected')),
    purchase_status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (purchase_status IN ('Pending', 'Confirmed', 'Completed', 'Cancelled')),
    delivery_status TEXT NOT NULL DEFAULT 'Not Started'
        CHECK (delivery_status IN ('Not Started', 'Processing', 'Delivering', 'Reached Location', 'Delivered')),
    stock_deducted INTEGER NOT NULL DEFAULT 0 CHECK (stock_deducted IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    product_name TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price > 0),
    subtotal INTEGER NOT NULL CHECK (subtotal = quantity * unit_price),
    UNIQUE (order_id, product_id)
);
