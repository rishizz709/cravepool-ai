from database import q, x   # persistent in-app notifications only (no SMS/WhatsApp/push)
def notify(uid, msg, pool_id=None, order_id=None):
    x("INSERT INTO notifications(user_id,msg,pool_id,order_id) VALUES(?,?,?,?)", (uid, msg, pool_id, order_id))
def notify_restaurant(rid, msg, pool_id=None):
    for u in q("SELECT id FROM users WHERE restaurant_id=?", (rid,)): notify(u["id"], msg, pool_id)
def notify_pool(pid, msg):
    for r in q("SELECT user_id FROM pool_participants WHERE pool_id=?", (pid,)): notify(r["user_id"], msg, pid)
def mine(uid): return q("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC", (uid,))
def unread(uid): return q("SELECT COUNT(*) n FROM notifications WHERE user_id=? AND read=0", (uid,))[0]["n"]
def mark(uid, nid): x("UPDATE notifications SET read=1 WHERE id=? AND user_id=?", (nid, uid))
