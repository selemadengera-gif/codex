import sqlite3
from flask import current_app, g

SCHEMA = '''
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
 password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','staff')),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS customers (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT DEFAULT '', email TEXT DEFAULT '',
 address TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS suppliers (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT DEFAULT '', email TEXT DEFAULT '',
 address TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS products (
 id INTEGER PRIMARY KEY, sku TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
 category TEXT DEFAULT '', cost_cents INTEGER NOT NULL CHECK(cost_cents>=0),
 price_cents INTEGER NOT NULL CHECK(price_cents>=0),
 stock INTEGER NOT NULL DEFAULT 0 CHECK(stock>=0),
 min_stock INTEGER NOT NULL DEFAULT 0 CHECK(min_stock>=0),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sales (
 id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
 subtotal_cents INTEGER NOT NULL, discount_cents INTEGER NOT NULL,
 tax_cents INTEGER NOT NULL, total_cents INTEGER NOT NULL,
 paid_cents INTEGER NOT NULL, note TEXT DEFAULT '',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, user_id INTEGER REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS sale_items (
 id INTEGER PRIMARY KEY, sale_id INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
 product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL CHECK(quantity>0),
 unit_price_cents INTEGER NOT NULL, unit_cost_cents INTEGER NOT NULL, line_total_cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS purchases (
 id INTEGER PRIMARY KEY, supplier_id INTEGER REFERENCES suppliers(id),
 subtotal_cents INTEGER NOT NULL, discount_cents INTEGER NOT NULL,
 tax_cents INTEGER NOT NULL, total_cents INTEGER NOT NULL,
 paid_cents INTEGER NOT NULL, note TEXT DEFAULT '',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, user_id INTEGER REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS purchase_items (
 id INTEGER PRIMARY KEY, purchase_id INTEGER NOT NULL REFERENCES purchases(id) ON DELETE CASCADE,
 product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL CHECK(quantity>0),
 unit_cost_cents INTEGER NOT NULL, line_total_cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS expenses (
 id INTEGER PRIMARY KEY, description TEXT NOT NULL, amount_cents INTEGER NOT NULL CHECK(amount_cents>0),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, user_id INTEGER REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS audit_log (
 id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), action TEXT NOT NULL,
 details TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(created_at);
CREATE INDEX IF NOT EXISTS idx_purchases_date ON purchases(created_at);
'''

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None: db.close()

def init_db(app):
    with app.app_context():
        db = sqlite3.connect(app.config['DATABASE'])
        db.executescript(SCHEMA)
        from werkzeug.security import generate_password_hash
        row = db.execute("SELECT id FROM users WHERE username='admin'").fetchone()
        if not row:
            db.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                       ('admin', generate_password_hash('Badili123!'), 'admin'))
        db.commit()
        db.close()
    app.teardown_appcontext(close_db)
