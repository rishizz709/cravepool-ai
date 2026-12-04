import uuid, database as db, notification_service as ns
from database import q, x
LABEL = "DEMO PAYMENT — no real money is processed and no card/UPI details are collected."
def pay(uid, pid):
    with db.LOCK: return _pay(uid, pid)
def _pay(uid, pid):
    p = db.stats(pid)
    if not p or p["status"] != "ACCEPTED": return False, "Payment is not open for this pool."
    if db.now() > p["pay_deadline"]: return False, "The payment deadline has passed."
    part = q("SELECT qty FROM pool_participants WHERE pool_id=? AND user_id=?", (pid, uid))
    if not part: return False, "You have not joined this pool."
    if q("SELECT 1 FROM orders WHERE pool_id=? AND user_id=? AND pay_status='PAID'", (pid, uid)): return False, "Already paid."
    qty = part[0]["qty"]
    if p["paid"] + qty > p["max_cap"]: return False, "Restaurant capacity reached."
    total = qty * p["accepted_price"]
    oid = x("INSERT INTO orders(user_id,pool_id,qty,unit_price,total,pay_status,status) VALUES(?,?,?,?,?,'PAID','CONFIRMED')", (uid, pid, qty, p["accepted_price"], total))
    ref = "DEMO-" + uuid.uuid4().hex[:8].upper()
    x("INSERT INTO payments(order_id,ref,amount,status) VALUES(?,?,?,'SUCCESS (SIMULATED)')", (oid, ref, total))
    ns.notify(uid, f"Your order is confirmed. Please arrive at the selected delivery point at {p['slot']}.", pid, oid)
    ns.notify_restaurant(p["restaurant_id"], f"New paid order: {qty} x {p['item']} ({p['paid']+qty} confirmed).", pid)
    return True, f"Demo payment successful. Reference {ref}."
def _refund(o, why):
    x("UPDATE orders SET pay_status='REFUNDED',status='CANCELLED' WHERE id=?", (o["id"],))
    x("UPDATE payments SET status='REFUNDED (SIMULATED)' WHERE order_id=?", (o["id"],))
    ns.notify(o["user_id"], f"{why} Your simulated refund of ₹{o['total']:g} is completed.", o["pool_id"], o["id"])
def refund_pool(pid):
    for o in q("SELECT * FROM orders WHERE pool_id=? AND pay_status='PAID'", (pid,)): _refund(o, "Pool cancelled.")
def cancel_order(uid, oid):
    o = q("SELECT o.*,p.status pstatus FROM orders o JOIN pools p ON p.id=o.pool_id WHERE o.id=? AND o.user_id=?", (oid, uid))
    if not o or o[0]["pay_status"] != "PAID" or o[0]["pstatus"] != "ACCEPTED": return False, "Cancellation is only allowed while the payment window is open."
    _refund(o[0], "Order cancelled."); return True, "Order cancelled and refunded (simulated)."
