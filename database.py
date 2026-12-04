import sqlite3, os, threading
LOCK = threading.RLock()  # serialises capacity-sensitive writes (join/pay) inside the app process
from datetime import datetime
DB = os.environ.get("CRAVEPOOL_DB", "cravepool.db")
FMT = "%Y-%m-%d %H:%M:%S"
def now(): return datetime.now().strftime(FMT)
def conn():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; c.execute("PRAGMA foreign_keys=ON"); return c
def q(sql, a=()):
    c = conn(); rows = [dict(r) for r in c.execute(sql, a).fetchall()]; c.close(); return rows
def x(sql, a=()):
    c = conn()
    with c: cur = c.execute(sql, a)
    i = cur.lastrowid; c.close(); return i
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, role TEXT NOT NULL, name TEXT, phone TEXT, email TEXT UNIQUE, campus TEXT,
 pw_hash TEXT, salt TEXT, restaurant_id INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS restaurants(id INTEGER PRIMARY KEY, name TEXT, cuisine TEXT, emoji TEXT, is_open INTEGER DEFAULT 1, image_url TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS menu_items(id INTEGER PRIMARY KEY, restaurant_id INTEGER REFERENCES restaurants(id), name TEXT, price REAL,
 pool_price REAL, min_qty INTEGER, max_cap INTEGER, veg INTEGER, category TEXT, description TEXT, image_url TEXT, available INTEGER DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS pools(id INTEGER PRIMARY KEY, restaurant_id INTEGER REFERENCES restaurants(id), menu_item_id INTEGER REFERENCES menu_items(id),
 zone TEXT, slot TEXT, join_deadline TEXT, regular_price REAL, proposed_price REAL, accepted_price REAL, min_qty INTEGER, max_cap INTEGER, pay_deadline TEXT,
 status TEXT DEFAULT 'OPEN', approval TEXT DEFAULT 'PENDING', created_by INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS pool_participants(id INTEGER PRIMARY KEY, pool_id INTEGER REFERENCES pools(id), user_id INTEGER REFERENCES users(id),
 qty INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(pool_id,user_id));
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), pool_id INTEGER REFERENCES pools(id), qty INTEGER,
 unit_price REAL, total REAL, pay_status TEXT, status TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id), ref TEXT, amount REAL, status TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), msg TEXT, pool_id INTEGER, order_id INTEGER,
 read INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, order_id INTEGER UNIQUE REFERENCES orders(id), rating INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""
def init():
    c = conn(); c.executescript(SCHEMA)
    for t, col in [("menu_items", "category TEXT"), ("menu_items", "description TEXT"), ("menu_items", "image_url TEXT"), ("menu_items", "available INTEGER DEFAULT 1"), ("restaurants", "image_url TEXT"), ("pools", "join_deadline TEXT")]:
        try: c.execute(f"ALTER TABLE {t} ADD COLUMN {col}")   # safe migration for older databases
        except sqlite3.OperationalError: pass
    c.commit(); c.close()
def stats(pid):
    p = q("""SELECT p.*,r.name rname,r.emoji,m.name item,m.image_url mimg,m.category FROM pools p JOIN restaurants r ON r.id=p.restaurant_id
             JOIN menu_items m ON m.id=p.menu_item_id WHERE p.id=?""", (pid,))
    if not p: return None
    p = p[0]
    p["interested"] = q("SELECT COALESCE(SUM(qty),0) n FROM pool_participants WHERE pool_id=?", (pid,))[0]["n"]
    p["paid"] = q("SELECT COALESCE(SUM(qty),0) n FROM orders WHERE pool_id=? AND pay_status='PAID'", (pid,))[0]["n"]
    return p   # aggregate only: no participant identities
