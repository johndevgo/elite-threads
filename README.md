# Elite Threads

**BSc CSIT · 6th Semester · E-Commerce (CSC370)**

[Print the full project report](documentation/Elite-Threads-Project-Report.pdf) · [Edit the report in Word](documentation/Elite-Threads-Project-Report.docx)

Elite Threads is a small Business-to-Consumer (B2C) store for traditional Nepali clothing and accessories. A guest can browse the catalogue, place an order and check its delivery progress. An administrator checks payment manually, confirms the purchase and updates delivery. The supplied QR is a non-scannable demonstration image. **Use fictional customer details and no real money during the demonstration.**

**Group name** — Elite Threads

| Member | Role |
| --- | --- |
| Rohan Neure | Principal Engineer & Growth Marketer |
| Shrayana Basi | Project Manager & Senior Developer |
| Vawana Ayer | Project Manager & Senior Developer |

The project applies the catalogue, cart, transaction processing, electronic payment and security topics in the [Hamro CSIT course reference](https://hamrocsit.com/semester/sixth/e-commerce/) and [sixth-semester syllabus](https://hamrocsit.com/semester/sixth/e-commerce/syllabus/).

## Objectives

- Demonstrate a complete guest purchase, from product discovery to delivery.
- Distinguish proof of payment, payment verification, purchase confirmation and fulfilment.
- Keep product stock and order records consistent when administrators retry or cancel an update.
- Demonstrate guest cart recovery and order history using four core tables and one guest cart table.

## Installation and access

Use Python 3.10 or later with pip. Open a terminal in the folder containing `app.py`. Python 3.13 was used for testing.

```sh
pip install -r requirements.txt
python app.py
```

Open the [customer website](http://127.0.0.1:5000/) and [admin panel](http://127.0.0.1:5000/admin). Stop the server with Ctrl+C. All styles and images are local, so the store can run offline after installing the dependencies.

| Local administrator | Value |
| --- | --- |
| Username | `admin` |
| Development password | `admin123` |

**Change the default password before any public deployment.** The built-in server binds to the local computer. The demo password is accepted only for a loopback request. To replace the password in an existing database, stop the server, run the command below and enter a new password of at least 12 characters twice. Restart with `python app.py`.

```sh
python -m flask --app app change-password
```

At startup, SQLite opens or creates `database/elite_threads.db`. Missing tables are created, and the empty admin and product tables are seeded with one hashed administrator password and eight products. Restarting preserves existing rows. The database is ignored by Git because it can contain private information.

## Cart and order recovery

**Track Order** accepts one private tracking code and displays only that purchase. A code from the earlier two-field version still works. Use the private code from that receipt. A public reference cannot unlock an order.

**My Orders** lists purchases made with the same guest basket. A one-year HttpOnly cookie identifies the basket. The server stores its contents in SQLite, so clearing cached images or restarting the server preserves the basket. No registration is required.

1. After adding an item, open **My Orders → Save recovery file**. Save it somewhere private, outside the browser. Anyone with the file can access your shopping history and change your basket.
2. Continue shopping. The same file works for later purchases and the latest contents of the cart.
3. After deleting cookies or changing devices, open **My Orders**, choose your saved file and select **Restore cart & orders**. Save any current basket first, as this switches between baskets.

Without the cookie or a previously saved file, the server cannot identify an anonymous basket. An individual order remains accessible with its tracking code. Orders placed before guest history was introduced are available by tracking code only. A recovery file works with the database that issued it.

## Five-minute demonstration

1. Open **Shop**, filter by **Saree** and add the Banarasi Silk Saree. Increase its quantity to two. With the sample prices, the total is 2 × NPR 8,500 = **NPR 17,000**.
2. Proceed to checkout, enter fictional delivery details and place the order. Save the tracking code. The cart clears. Initial payment and purchase are **Pending**, and delivery is **Not Started**.
3. Explain the QR instructions. Simulate receiving proof and checking the merchant record. Do not send money, screenshots or personal details to anyone.
4. Open the admin panel in a separate private window. In **Orders**, match the customer, amount and date. Select **Verified** under Payment and click **Update**. The original eight units are still in stock.
5. Set Purchase to **Confirmed** and click **Update**. Stock becomes six. Click **Update** again and show that stock remains six.
6. Advance Delivery through **Processing**, **Delivering**, **Reached Location** and **Delivered**, clicking **Update** each time. The purchase automatically becomes **Completed**.
7. On the customer side, select **Track Order** and enter the tracking code, or open **My Orders → View order**. The tracking page shows each purchased item, the total, the date in Nepal time, and the latest three statuses. Submit the lookup again to see newer changes.

For a cancellation example, place a second order and confirm it after simulated verification. Select **Cancelled** before delivery and check that the deducted units return to stock.

## Technology and MVC

| Part | Implementation |
| --- | --- |
| Model | Python's built-in `sqlite3`, SQL statements, constraints, connections and transaction handling in `models/` |
| View | HTML5 and Jinja2 templates with inheritance, local Bootstrap 5.3.8 CSS and custom CSS |
| Controller | Flask Blueprints for customer and admin routes, input checks, cart logic and status rules |
| Shared setup | `app.py` registers Blueprints, initializes SQLite, checks CSRF tokens and configures signed Flask sessions |
| Authentication | Werkzeug password hashing and an admin ID in the signed session |

Flask is the only direct dependency. It installs Jinja2 and Werkzeug. Python includes the SQLite driver. Links and HTML forms work without JavaScript. This project runs entirely on the demonstration computer.

### Folder structure

```text
.
├── app.py
├── controllers/
│   ├── __init__.py          # Categories and allowed statuses
│   ├── shop_controller.py
│   └── admin_controller.py
├── models/
│   ├── __init__.py
│   ├── database.py
│   ├── product.py
│   ├── guest.py
│   ├── order.py
│   └── admin.py
├── templates/
│   ├── base.html
│   ├── home.html, products.html, cart.html
│   ├── checkout.html, payment.html, track.html, history.html
│   └── admin/
│       ├── login.html, dashboard.html
│       └── products.html, product_form.html, orders.html
├── static/
│   ├── css/                 # bootstrap.min.css, style.css
│   └── images/              # hero.jpg, payment-qr.png, products/
├── database/
│   ├── schema.sql
│   └── elite_threads.db     # Created automatically
├── requirements.txt
├── documentation/           # Printable PDF and editable report
├── README.md
└── .gitignore
```

**Example request.** When a customer submits checkout, the shop controller validates the address and quantities, reads the current product prices through the model and calculates the total. The order model saves one order and its items in one transaction. Flask then redirects to the payment view.

## Database schema

See [schema.sql](database/schema.sql) for the executable definitions. All prices, subtotals and totals are whole Nepalese rupees. Dates are stored as UTC text and displayed in Nepal time (UTC+05:45).

| Table | Purpose and constraints |
| --- | --- |
| `admins` | Each username is unique. A password hash is stored instead of the password. |
| `products` | Each product has a category, a local image filename, a positive price, non-negative stock and an active flag. |
| `guest_carts` | A hash of the anonymous shopping key and the current product IDs and quantities as JSON. |
| `orders` | One checkout with guest link, contact details, one unique tracking code, total, three statuses, stock flag and timestamps. The legacy reference column mirrors the same value for new sales. |
| `order_items` | One row per product in an order. Foreign keys link the order and product. The stored name and unit price preserve the original receipt. |

### Entity-relationship diagram

```mermaid
erDiagram
    orders ||--|{ order_items : contains
    products ||--o{ order_items : appears_in
    guest_carts |o--o{ orders : groups
    guest_carts {
        text guest_id PK
        text cart
    }
    admins {
        int id PK
        text username UK
        text password_hash
    }
    products {
        int id PK
        text name
        text description
        text category
        int price
        int stock
        text image
        int is_active
    }
    orders {
        int id PK
        text guest_id FK
        text order_reference UK
        text tracking_code UK
        text customer_name
        text phone
        text email
        text address
        text city
        text notes
        int total_amount
        text payment_status
        text purchase_status
        text delivery_status
        int stock_deducted
        text created_at
        text updated_at
    }
    order_items {
        int id PK
        int order_id FK
        int product_id FK
        text product_name
        int quantity
        int unit_price
        int subtotal
    }
```

The admin table is independent because this version does not store an audit history. Flask loads the current guest cart into the session. Guest delivery details belong to the order.

## Customer use cases

```mermaid
flowchart LR
    Guest[Customer]
    subgraph Storefront
      Browse([Browse and filter products])
      Cart([Add, change or remove items])
      Checkout([Submit delivery details and place order])
      Payment([View manual payment instructions])
      Track([Track with one private code])
      History([Review orders and recover a cart])
    end
    Guest --> Browse
    Guest --> Cart
    Guest --> Checkout
    Guest --> Payment
    Guest --> Track
    Guest --> History
    Guest --> Proof([Share payment proof outside the app])
```

## Admin use cases

```mermaid
flowchart LR
    Staff[Administrator]
    subgraph Administration
      Login([Sign in and sign out])
      Dashboard([See summary and recent orders])
      Products([Add, edit or deactivate products])
      Orders([Filter and inspect orders])
      Verify([Verify or reject payment])
      Purchase([Confirm or cancel a purchase])
      Delivery([Update delivery progress])
    end
    Staff --> Login
    Staff --> Dashboard
    Staff --> Products
    Staff --> Orders
    Staff --> Verify
    Staff --> Purchase
    Staff --> Delivery
```

## Order processing

```mermaid
flowchart TD
    A[Browse and add to cart] --> B{Valid details and stock?}
    B -->|No| C[Correct cart or delivery details]
    C --> B
    B -->|Yes| D[Save pending order and items, then clear cart]
    D --> E[Show payment instructions and one tracking code]
    E --> F{Admin verifies payment?}
    F -->|Pending or rejected| G[Wait for valid proof]
    G --> F
    F -->|Verified| H{Stock available at confirmation?}
    H -->|No| I[Roll back and review stock]
    I --> H
    H -->|Yes| J[Confirm and deduct once]
    J --> K[Processing]
    K --> L[Delivering]
    L --> M[Reached Location]
    M --> N[Delivered and purchase completed]
    D -->|Cancel before confirmation| O[Cancelled]
    J -->|Cancel any time before delivery| P[Restore stock once]
    P --> O
```

| Status | Allowed values |
| --- | --- |
| Payment | Pending, Verified, Rejected |
| Purchase | Pending, Confirmed, Completed, Cancelled |
| Delivery | Not Started, Processing, Delivering, Reached Location, Delivered |

**Why check stock twice?** Checkout records the request. Pending orders do not reserve units. At confirmation, SQLite obtains a write lock before reading the order. Each deduction requires an active product and enough stock. If one item fails, SQLite rolls back the whole update. The `stock_deducted` flag prevents a second deduction. Cancellation before delivery restores previously deducted units, resets delivery to Not Started and clears the flag. Completed and cancelled orders are final.

**Dashboard counts.** Total products includes inactive products. Active deliveries are those in Processing, Delivering or Reached Location. Payment counts follow the payment field independently of the purchase status.

## Manual payment workflow

1. A merchant supplies a static QR. The customer would scan it and pay the exact amount outside the application.
2. The customer would share payment proof and the name on the order through Instagram or LinkedIn. The customer keeps the tracking code and recovery file private.
3. The administrator checks the actual merchant transaction and amount against the order. A screenshot alone is insufficient proof.
4. The administrator records **Verified** or **Rejected**. Only a verified purchase can be confirmed for fulfilment. The application never communicates with a bank or automatically verifies payment.

### Configuration

- The included `static/images/payment-qr.png` has no encoded data. Keep `DEMO_QR=True` for class. Only after receiving a genuine merchant image, replace the file and set `DEMO_QR=False` in `app.py`.
- The store contact is [contact@neurerohan.com.np](mailto:contact@neurerohan.com.np). The two social channels are [Instagram](https://www.instagram.com/rohan.wonders/) and [LinkedIn](https://www.linkedin.com/in/growthbyrohan/), configured in `app.py`.
- Use **Admin → Products → Edit** to change price, stock, category or image. Uncheck **Active** to hide a product. Add new JPG, PNG or WebP files to `static/images/products/` before opening the form. The supplied fashion photographs are AI-generated samples.
- `ADMIN_PASSWORD` sets the initial password only when seeding an empty admin table. Use the change command above for an existing database. The local random session key changes on restart. The guest cookie still restores the cart and history. A private `SECRET_KEY` environment variable can keep Flask sessions valid across restarts.
- The Flask server listens only on `127.0.0.1:5000`. It uses a local SQLite file on every operating system. No cloud credentials, network database or payment account are required.

## Local demonstration and troubleshooting

1. Keep one terminal open in the project root. Run `python app.py` once and wait for the server address. The automatic reloader watches Python edits with Flask debug mode off. A parent and a child process are normal for the reloader.
2. Check [the shop](http://127.0.0.1:5000/), [My Orders](http://127.0.0.1:5000/history) and [the admin sign-in](http://127.0.0.1:5000/admin). Use the same host throughout the demo so your browser can return the same guest cookie.
3. Use a private browser window for the administrator. This keeps the customer's form token independent of sign-in and sign-out. Use fictional delivery data and skip real payments.
4. End the demo with Ctrl+C in the server terminal. To back up the store, copy `database/elite_threads.db` while the server is stopped. Keep the copy private. To restore, first preserve a copy of the current file and stop the server before replacing it.

| Symptom | Check and remedy |
| --- | --- |
| Home returns 500 and My Orders returns 404 | An older Python process can load a new shared template while lacking its route. Check the terminal for a URL build error. Stop that project's old server with Ctrl+C and relaunch from the current folder. |
| Port already in use | Use the existing server if it serves this project. Otherwise identify the listener before closing any process. |
| Form expired | Reload the form to get a fresh CSRF token. Signing in, signing out or restarting can invalidate an open form. |
| Database locked | Finish edits in any external SQLite browser. Close duplicate servers. Retry the operation after checking its current status. |
| A different cart appears | Check the browser profile and host. Restore the saved recovery file if cookies were cleared. |
| A payment appears verified but confirmation fails | Stock is checked again at confirmation. Review available units and active products before retrying. |

## Verification record

The SQLite version passed 63 checks on isolated databases, including competing confirmations for the last unit, rollback on a multi-item shortage, recovery with a saved file, invalid inputs and unauthorized admin access. A Chromium run exercised checkout through delivery. Tests used fictional orders. The demonstration above is the repeatable manual test.

## Requirements

| Functional requirement | Observable result |
| --- | --- |
| Electronic catalogue | Four featured items and a filterable collection with price, stock and images |
| Session cart | Add items, increase or decrease quantities, remove products and review totals |
| Guest checkout | Required delivery fields, optional email and notes, order and receipt creation |
| Manual payment | QR placeholder, five instructions, contact options and admin-controlled payment status |
| Order tracking | One private code reveals items, total, date and delivery progress |
| Guest recovery | Restore a saved cart and order history after clearing browser data |
| Administration | Protected dashboard, product forms, order filters and status updates |

| Non-functional requirement | Implementation |
| --- | --- |
| Usability | Responsive layouts, clear labels and feedback, no registration |
| Maintainability | Separate models, templates and controllers, shared base template |
| Integrity | Parameterized queries, foreign keys on every connection, transactions and server-side totals |
| Privacy and security | Password hashing, protected routes, CSRF tokens on POST forms, signed HttpOnly and SameSite cookies, private tracking lookup |
| Portability | One Flask project, a local SQLite file, bundled CSS and images |

## Viva notes

| Concept | What to show |
| --- | --- |
| B2C e-commerce | One clothing business sells directly to individual shoppers. |
| Electronic catalogue | Editing an active product changes the database-backed shop listing. |
| Shopping cart | The session holds product IDs and quantities. The server reads current prices from SQLite. |
| Electronic payment | Payment initiation happens outside the store. Staff reconcile proof against a merchant record. |
| Order processing | A valid checkout creates the order header and all its line items together. |
| Order fulfilment | Staff confirm availability, deduct units and report delivery stages. |
| Database management | The line-item table connects orders to products and preserves the purchase price. |
| E-commerce security | Try a wrong private code, access an admin page while logged out or try to confirm an unpaid purchase. |

## Limitations and future enhancements

The application is designed for a small classroom catalogue. It does not process money, store screenshots, issue refunds, send notifications or locate delivery vehicles. Staff maintain delivery stages manually. Customers must keep their tracking code or recovery file. The payment page shows only the latest checkout in the current session. SQLite serializes stock writes, and the app has no staff audit log.

Future academic work could add automated regression tests, a printable receipt, a history of order changes and more detailed inventory reporting. For this version, the demonstration above doubles as a manual acceptance test.

### Implementation references

The local stylesheet comes from [Bootstrap 5](https://getbootstrap.com/docs/5.3/getting-started/introduction/). The session and form protections follow the principles in [Flask security considerations](https://flask.palletsprojects.com/en/stable/web-security/) and the [OWASP CSRF prevention guide](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
