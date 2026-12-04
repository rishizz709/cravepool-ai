import os
from datetime import datetime, timedelta
JOIN_MIN = int(os.environ.get('CRAVEPOOL_JOIN_MINUTES', 60))  # how long a new pool accepts joiners
import database as db, notification_service as ns, payment_simulator as ps
from database import q, x
LABEL = {"OPEN": "Open — waiting for restaurant review", "ACCEPTED": "Restaurant accepted — payment open", "CONFIRMED": "Confirmed — awaiting preparation",
         "PREPARING": "Preparing", "READY": "Ready", "COMPLETED": "Completed", "CANCELLED": "Cancelled — minimum threshold not met", "REJECTED": "Rejected by restaurant"}
ZONES = ["Main Hostel Gate", "Library Block", "Sports Complex"]
SLOTS = ["12:30 PM", "1:00 PM", "1:30 PM", "8:00 PM"]
def _join(uid, pid, qty):
    p = db.stats(pid)
    if not p or p["status"] != "OPEN": return False, "This pool is not open for joining."
    if p.get("join_deadline") and db.now() > p["join_deadline"]: return False, "Joining has closed for this pool."
    if not 1 <= qty <= 3: return False, "Quantity must be 1 to 3."
    if q("SELECT 1 FROM pool_participants WHERE pool_id=? AND user_id=?", (pid, uid)): return False, "You already joined this pool."
    if p["interested"] + qty > p["max_cap"]: return False, "This pool is full."
    b = p["interested"]
    x("INSERT INTO pool_participants(pool_id,user_id,qty) VALUES(?,?,?)", (pid, uid, qty))
    if b < p["min_qty"] <= b + qty:
        ns.notify_restaurant(p["restaurant_id"], f"Pool for {p['item']} at {p['slot']} reached its threshold of {p['min_qty']}. Please review.", pid)
    return True, "You're in. No payment is taken until the restaurant accepts."
def join(uid, pid, qty):
    with db.LOCK: return _join(uid, pid, qty)
def create_or_join(uid, rid, mid, zone, slot, qty):
    r = q("SELECT 1 FROM restaurants WHERE id=? AND is_open=1", (rid,)); m = q("SELECT * FROM menu_items WHERE id=? AND restaurant_id=?", (mid, rid))
    if not r or not m or zone not in ZONES or slot not in SLOTS or not 1 <= qty <= 3: return False, "Invalid or unavailable selection.", None
    m = m[0]
    f = q("SELECT id FROM pools WHERE restaurant_id=? AND menu_item_id=? AND zone=? AND slot=? AND status='OPEN'", (rid, mid, zone, slot))
    if f: pid = f[0]["id"]
    else:
        pid = x("INSERT INTO pools(restaurant_id,menu_item_id,zone,slot,regular_price,proposed_price,min_qty,max_cap,created_by,join_deadline) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (rid, mid, zone, slot, m["price"], m["pool_price"], m["min_qty"], m["max_cap"], uid, (datetime.now() + timedelta(minutes=JOIN_MIN)).strftime(db.FMT)))
        ns.notify_restaurant(rid, f"New pool: {m['name']} at {slot} ({zone}).", pid)
    ok, msg = join(uid, pid, qty); return ok, msg, pid
def join_left(p):
    jd = p.get("join_deadline")
    if p["status"] != "OPEN" or not jd: return ""
    m = int((datetime.strptime(jd, db.FMT) - datetime.now()).total_seconds() // 60)
    return f"Joining closes {jd[11:16]} · {m + 1} min left" if m >= 0 else "Joining closed · awaiting restaurant review"
def leave(uid, pid):
    p = db.stats(pid)
    if p and p["status"] == "OPEN": x("DELETE FROM pool_participants WHERE pool_id=? AND user_id=?", (pid, uid))
def accept(rid, pid, price, cap, mins=15):
    p = db.stats(pid)
    if not p or p["restaurant_id"] != rid or p["status"] != "OPEN": return False, "Pool not available for acceptance."
    if not 0 < price <= p["regular_price"] or cap < max(1, p["interested"]): return False, "Price must be ≤ regular price and capacity ≥ current interest."
    dl = datetime.now() + timedelta(minutes=mins)
    x("UPDATE pools SET accepted_price=?,max_cap=?,pay_deadline=?,status='ACCEPTED',approval='ACCEPTED' WHERE id=?", (price, cap, dl.strftime(db.FMT), pid))
    ns.notify_pool(pid, f"Your CravePool deal is approved! {p['item']} is available for ₹{price:g} at {p['rname']}. Pay before {dl.strftime('%I:%M %p')} to confirm your order for {p['slot']}.")
    return True, "Offer accepted. Price, time and item are now frozen."
def reject(rid, pid):
    p = db.stats(pid)
    if not p or p["restaurant_id"] != rid or p["status"] != "OPEN": return False
    x("UPDATE pools SET status='REJECTED',approval='REJECTED' WHERE id=?", (pid,))
    ns.notify_pool(pid, f"{p['rname']} could not accept the {p['item']} pool for {p['slot']}. No payment was taken."); return True
def close_payment(pid):
    p = db.stats(pid)
    if not p or p["status"] != "ACCEPTED": return
    if p["paid"] >= p["min_qty"]:
        x("UPDATE pools SET status='CONFIRMED' WHERE id=?", (pid,))
        ns.notify_restaurant(p["restaurant_id"], f"Payment window closed: {p['paid']} paid portions of {p['item']} for {p['slot']}. Ready for preparation.", pid)
    else:
        x("UPDATE pools SET status='CANCELLED' WHERE id=?", (pid,)); ps.refund_pool(pid)
        ns.notify_pool(pid, "Pool cancelled — minimum order threshold not met. No student is charged.")
def cancel_offer(rid, pid):
    p = db.stats(pid)
    if not p or p["restaurant_id"] != rid or p["status"] != "ACCEPTED": return False
    x("UPDATE pools SET status='CANCELLED' WHERE id=?", (pid,)); ps.refund_pool(pid)
    ns.notify_pool(pid, f"{p['rname']} cancelled the {p['item']} offer. Any payment was refunded (simulated). A new pool needs fresh confirmation."); return True
def remind():
    soon = (datetime.now() + timedelta(minutes=5)).strftime(db.FMT)
    for r in q("SELECT id FROM pools WHERE status='ACCEPTED' AND pay_deadline<=? AND pay_deadline>=?", (soon, db.now())):
        for u in q("SELECT user_id FROM pool_participants pp WHERE pool_id=? AND NOT EXISTS(SELECT 1 FROM orders o WHERE o.pool_id=pp.pool_id AND o.user_id=pp.user_id AND o.pay_status='PAID')", (r["id"],)):
            if not q("SELECT 1 FROM notifications WHERE user_id=? AND pool_id=? AND msg LIKE 'Reminder%'", (u["user_id"], r["id"])):
                ns.notify(u["user_id"], "Reminder: your payment deadline is within 5 minutes.", r["id"])
def recommend(p):
    """Rule-based offer recommendation (documented thresholds: >=100% accept, >=60% counter at midpoint, else wait)."""
    if p["status"] != "OPEN": return "No action needed."
    pr = p["interested"] / p["min_qty"]; mid = round((p["proposed_price"] + p["regular_price"]) / 2)
    if pr >= 1: return f"Recommended: accept at ₹{p['proposed_price']:g}. {p['interested']} students meet your minimum of {p['min_qty']}, so volume covers the discount."
    if pr >= .6: return f"Recommended: counter at ₹{mid:g}. Interest is {pr:.0%} of your minimum; a smaller discount protects margin and should still fill."
    return f"Recommended: wait. Only {pr:.0%} of the minimum ({p['interested']}/{p['min_qty']}) is interested so far."
def expire():
    remind()
    for r in q("SELECT id FROM pools WHERE status='ACCEPTED' AND pay_deadline<?", (db.now(),)): close_payment(r["id"])
FLOW = {"PREPARING": "CONFIRMED", "READY": "PREPARING", "COMPLETED": "READY"}
MSG = {"PREPARING": "is being prepared", "READY": "is ready", "COMPLETED": "has been delivered. Enjoy!"}
def advance(rid, pid, new):
    p = db.stats(pid)
    if not p or p["restaurant_id"] != rid or p["status"] != FLOW.get(new): return False
    x("UPDATE pools SET status=? WHERE id=?", (new, pid))
    x("UPDATE orders SET status=? WHERE pool_id=? AND pay_status='PAID'", (new, pid))
    for o in q("SELECT id,user_id FROM orders WHERE pool_id=? AND pay_status='PAID'", (pid,)): ns.notify(o["user_id"], f"Your {p['item']} order {MSG[new]}", pid, o["id"])
    return True
def insight(p):
    """Transparent rule-based explanation (no trained ML model)."""
    if p["status"] != "OPEN": return f"{LABEL[p['status']]}. {p['paid']} of {p['min_qty']} required portions paid."
    need = max(0, p["min_qty"] - p["interested"]); prog = p["interested"] / p["min_qty"]
    disc = round(100 * (1 - (p["accepted_price"] or p["proposed_price"]) / p["regular_price"]))
    a = f"This pool has {p['interested']} interested and needs {need} more to reach the minimum of {p['min_qty']}. " if need else f"Threshold reached ({p['interested']}/{p['min_qty']}). "
    return a + f"The offer is {disc}% below the regular price. Likelihood of success: {'High' if prog >= .8 else 'Medium' if prog >= .4 else 'Low'} (rule: {prog:.0%} of threshold)."
def restaurant_pools(rid): return [db.stats(r["id"]) for r in q("SELECT id FROM pools WHERE restaurant_id=? ORDER BY id DESC", (rid,))]
def ranked_open(): return sorted([db.stats(r["id"]) for r in q("SELECT id FROM pools WHERE status='OPEN'")], key=lambda p: -p["interested"] / p["min_qty"])
