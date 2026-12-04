from datetime import datetime
import os, re, base64, html, hashlib, streamlit as st, pandas as pd, plotly.express as px
import database as db, authentication as au, demand_engine as de, notification_service as ns, payment_simulator as ps
from sample_data import seed
st.set_page_config(page_title="CravePool AI", page_icon="🍽️", layout="wide")
st.markdown("""<style>
[data-testid=stHeader]{display:none}
.block-container{max-width:1240px;padding-top:1.2rem;padding-bottom:3rem}
[data-testid=stVerticalBlockBorderWrapper]{background:#fff;border:1px solid #EAE2DA;border-radius:16px;box-shadow:0 2px 12px rgba(36,27,21,.05)}
[data-baseweb=input],[data-baseweb=select]>div{border:1px solid #EAE2DA;border-radius:10px}
.stButton>button,[data-testid=stFormSubmitButton]>button{border-radius:10px;font-weight:600;border:1px solid #F0C9AE}
.stButton>button:hover{border-color:#FC4C02;color:#FC4C02}
.stButton>button[kind=primary],[data-testid=stFormSubmitButton]>button[kind=primary]{color:#fff;border:0}
.stButton>button[kind=primary]:hover{color:#fff;background:#E84400}
div[role=radiogroup]{gap:.4rem;flex-wrap:wrap}
div[role=radiogroup] label{background:#fff;border:1px solid #EAE2DA;border-radius:999px;padding:.3rem .95rem;margin:0;cursor:pointer}
div[role=radiogroup] label>div>div:first-child{display:none}
div[role=radiogroup] label[data-selected=true]{background:#FC4C02;border-color:#FC4C02}
div[role=radiogroup] label[data-selected=true] *{color:#fff!important}
.brand{text-align:center;margin-bottom:.5rem}.brand .logo{font-size:2.4rem}.brand h1{font-size:1.9rem;margin:0;padding:0}.brand p{margin:.2rem 0 0;opacity:.7}
.cp-card{background:#fff;border:1px solid #EAE2DA;border-radius:16px;box-shadow:0 2px 12px rgba(36,27,21,.06);overflow:hidden;margin-bottom:.5rem}
.cp-body{padding:.75rem .95rem}.cp-title{font-weight:700;font-size:1.05rem}.cp-sub{color:#756D66;font-size:.85rem;margin-top:.1rem}.cp-price{margin:.3rem 0}.cp-price s{color:#756D66}.cp-price b{color:#241B15;font-size:1.2rem}
.cp-save{color:#198754;font-weight:700;font-size:.85rem;margin-left:.4rem}
.cp-bar{height:6px;background:#F3E9DF;border-radius:4px;margin:.45rem 0}.cp-bar i{display:block;height:100%;background:#FC4C02;border-radius:4px}
.cp-badge{display:inline-block;color:#fff;font-size:.72rem;padding:2px 9px;border-radius:10px;margin:.35rem .3rem 0 0}
.cp-top{font-size:1.25rem;font-weight:700}.cp-top span{display:block;color:#756D66;font-size:.78rem;font-weight:400}
.hero{background:#FC4C02;border-radius:20px;padding:2rem 2.2rem;display:flex;gap:1.5rem;flex-wrap:wrap;align-items:center;justify-content:space-between;margin-bottom:1rem}
.hero h1,.hero p,.hero b{color:#fff!important;margin:0}.hero h1{font-size:2.1rem;line-height:1.15;padding:0}.hero p{margin:.6rem 0 1rem;max-width:520px;opacity:.95}
.hero a{display:inline-block;padding:.55rem 1.1rem;border-radius:10px;font-weight:700;text-decoration:none;margin:0 .5rem .4rem 0;background:#fff;color:#E84400!important}.hero a.ghost{background:transparent;border:1.5px solid #fff;color:#fff!important}
.hstat{background:rgba(255,255,255,.16);border-radius:14px;padding:.8rem 1.2rem;color:#fff;min-width:170px}.hstat b{font-size:1.6rem}
.how{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:.8rem;margin:.4rem 0 1.2rem}
.step{background:#fff;border:1px solid #EAE2DA;border-radius:14px;padding:.9rem}.step span{display:inline-block;width:26px;height:26px;border-radius:50%;background:#FC4C02;color:#fff;text-align:center;line-height:26px;font-weight:700;font-size:.85rem}
.step b{display:block;margin:.4rem 0 .1rem}.step p{margin:0;color:#756D66;font-size:.85rem}
</style>""", unsafe_allow_html=True)
LOGIN_CSS = "<style>.block-container{max-width:460px;padding-top:2.5rem}</style>"
if not os.path.exists(db.DB): seed()
de.expire()
S = st.session_state
def flash(m, ok=True): S["flash"] = (m, ok)
def go(**k): S.update(k); st.rerun()
def attempt(e, p):
    u = au.login(e, p)
    if u: S.update(u); st.rerun()
    else: st.error("Wrong email or password.")
BADGE = {"OPEN": "#D89B00", "ACCEPTED": "#198754", "CONFIRMED": "#198754", "PREPARING": "#FC4C02", "READY": "#FC4C02", "COMPLETED": "#756D66", "CANCELLED": "#D93636", "REJECTED": "#D93636"}
CATCOL = {"Biryani": "#F3D9A8", "Rice": "#F4E7A3", "Dosa": "#EBCFA5", "Breakfast": "#F1DFB0", "Meals": "#CFE3C8", "Rolls": "#EFCBB0", "Sandwiches": "#DCE8B8"}
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "food")
def local_img(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    for ext, mime in (("jpg", "jpeg"), ("jpeg", "jpeg"), ("png", "png"), ("webp", "webp")):
        f = os.path.join(ASSETS, f"{slug}.{ext}")
        if os.path.exists(f): return f"data:image/{mime};base64," + base64.b64encode(open(f, "rb").read()).decode()
def tile(name, url=None, h=110, cat=None):
    """Food image: local photo from assets/food if present, else a neutral placeholder (no cartoons, no network)."""
    url = url or local_img(name); n = html.escape(name); col = CATCOL.get(cat, "#EADFD3")
    im = f'<img src="{html.escape(url, quote=True)}" alt="{n}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover" onerror="this.remove()">' if url else ""
    return (f'<div style="position:relative;height:{h}px;border-radius:16px 16px 0 0;overflow:hidden;background:{col};background-image:repeating-linear-gradient(45deg,rgba(255,255,255,.28) 0 10px,transparent 10px 20px);'
            f'display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:8px"><div style="color:#8a5a2b;font-size:.7rem;font-weight:600">{html.escape(cat or "Food")}</div>'
            f'<div style="color:#3a2a1d;font-weight:700;font-size:1rem">{n}</div>{im}</div>')
def grid(items, n, render):
    for i in range(0, len(items), n):
        for c, it in zip(st.columns(n), items[i:i + n]):
            with c: render(it)
def pool_card(p, k=None):
    price = p["accepted_price"] or p["proposed_price"]; pct = min(100, int(100 * p["interested"] / p["min_qty"])); left = max(0, p["max_cap"] - p["interested"]); need = max(0, p["min_qty"] - p["interested"])
    more = f"{need} more needed" if need else "Minimum reached"
    st.markdown(f'''<div class="cp-card">{tile(p["item"], p["mimg"], 130, p["category"])}<div class="cp-body"><div class="cp-title">{html.escape(p["item"])}</div><div class="cp-sub">{html.escape(p["rname"])}</div>
<div class="cp-sub">{p["slot"]} · {html.escape(p["zone"])}</div><div class="cp-price"><s>₹{p["regular_price"]:g}</s> <b>₹{price:g}</b><span class="cp-save">Save ₹{p["regular_price"] - price:g}</span></div>
<div class="cp-bar"><i style="width:{pct}%"></i></div><div class="cp-sub">{p["interested"]} interested · {p["paid"]} confirmed · minimum {p["min_qty"]}</div>
<div class="cp-sub">{more} · {left} spots left</div><div class="cp-sub">{html.escape(de.join_left(p))}</div>
<span class="cp-badge" style="background:{BADGE[p["status"]]}">{de.LABEL[p["status"]]}</span></div></div>''', unsafe_allow_html=True)
    return k is not None and st.button("View deal", key=f"v{k}", width="stretch")
ORD_MSG = {"CONFIRMED": "Your order is confirmed. Please arrive at the pickup point at {slot}.", "PREPARING": "Food is being prepared.", "READY": "Your food is ready for pickup.", "COMPLETED": "Delivered. Enjoy! You can rate it in My orders."}
def pool_detail(pid):
    p = db.stats(pid); uid = S.uid
    if not p: st.error("This pool no longer exists."); return
    price = p["accepted_price"] or p["proposed_price"]; need = max(0, p["min_qty"] - p["interested"])
    l, r = st.columns([2, 3])
    l.markdown(tile(p["item"], p["mimg"], 230, p["category"]), unsafe_allow_html=True)
    with r:
        st.markdown(f"## {p['item']}"); st.write(f"{p['rname']} · 🕐 {p['slot']} · 📍 {p['zone']}")
        st.markdown(f"~~₹{p['regular_price']:g}~~ **₹{price:g}** · <span style='color:#198754;font-weight:700'>Save ₹{p['regular_price'] - price:g}</span>", unsafe_allow_html=True)
        st.progress(min(1.0, p["interested"] / p["min_qty"]))
        st.write(f"**{p['interested']} students are interested. {p['paid']} have confirmed their orders.** " + (f"{need} more needed to reach the minimum of {p['min_qty']}." if need else "The minimum has been reached."))
        st.markdown(f'<span class="cp-badge" style="background:{BADGE[p["status"]]}">{de.LABEL[p["status"]]}</span>', unsafe_allow_html=True)
        st.caption(de.join_left(p) + (f" Payment deadline {p['pay_deadline'][11:16]}" if p["pay_deadline"] else ""))
    c = st.columns(4); c[0].metric("Interested", p["interested"]); c[1].metric("Confirmed (paid)", p["paid"]); c[2].metric("Minimum", p["min_qty"]); c[3].metric("Spots left", max(0, p["max_cap"] - (p["interested"] if p["status"] == "OPEN" else p["paid"])))
    st.info(de.insight(p)); st.caption("Interested = joined, not yet paid. Confirmed = restaurant accepted and the student paid (simulated).")
    part = db.q("SELECT qty FROM pool_participants WHERE pool_id=? AND user_id=?", (pid, uid))
    order = db.q("SELECT * FROM orders WHERE pool_id=? AND user_id=? AND pay_status='PAID'", (pid, uid))
    refunded = db.q("SELECT 1 FROM orders WHERE pool_id=? AND user_id=? AND pay_status='REFUNDED'", (pid, uid))
    if order:
        o = order[0]; st.success(ORD_MSG.get(o["status"], "").format(slot=p["slot"])); st.write(f"{o['qty']} × ₹{o['unit_price']:g} = **₹{o['total']:g}** · status {o['status']}")
        if p["status"] == "ACCEPTED" and st.button("Cancel order (refund)"): flash(ps.cancel_order(uid, o["id"])[1]); st.rerun()
    elif refunded: st.warning("This order was cancelled and your payment was refunded (simulated).")
    elif part and p["status"] == "ACCEPTED":
        st.warning(f"Pay before {p['pay_deadline'][11:16]} to confirm.")
        st.write(f"{p['rname']} · {p['item']} · {part[0]['qty']} × ₹{p['accepted_price']:g} · {p['slot']} · **Total ₹{part[0]['qty'] * p['accepted_price']:g}**"); st.caption(ps.LABEL)
        if st.button("Pay and confirm order", type="primary"): ok, m = ps.pay(uid, pid); flash(m, ok); st.rerun()
    elif part and p["status"] == "OPEN":
        st.write("Waiting for restaurant approval. No payment is taken yet.")
        if st.button("Leave pool"): de.leave(uid, pid); st.rerun()
    elif p["status"] == "OPEN" and not de.join_left(p).startswith("Joining closed"):
        qty = st.number_input("Quantity", 1, 3, 1)
        if st.button("Join this pool", type="primary"): ok, m = de.join(uid, pid, int(qty)); flash(m, ok); st.rerun()
    else: st.warning("This pool is closed. Browse other deals on the home page.")
def student():
    pg = sidebar(["Home", "Restaurants", "My orders", "Notifications"])
    if S.get("_lastnav") not in (None, pg): S.open_pool = None   # changing tab always leaves the pool page
    S["_lastnav"] = pg
    if S.get("open_pool"):
        pool_detail(S.open_pool)
        if st.button("← Back to deals"): go(open_pool=None)
        return
    {"Home": home, "Restaurants": restaurants_page, "My orders": orders_page, "Notifications": notif_page}[pg]()
def to_menu(i): S.update(nav="Restaurants", _lastnav="Restaurants", open_pool=None, restsel=i)
STEPS = [("Choose", "Pick your favourite food and restaurant."), ("Join", "Join a scheduled food pool with other students."), ("Approval", "The restaurant reviews and approves the offer."),
         ("Pay", "Confirm your order with a simulated advance payment."), ("Collect", "Pick up your food at the scheduled time.")]
def home():
    live = db.q("SELECT COUNT(*) n FROM pools WHERE status IN ('OPEN','ACCEPTED')")[0]["n"]; joined = db.q("SELECT COUNT(DISTINCT user_id) n FROM pool_participants")[0]["n"]
    st.markdown(f'''<div class="hero"><div><h1>Your campus. Your cravings. Better deals.</h1><p>Join scheduled food pools, unlock restaurant offers, and get your favourite meals at better prices.</p>
<a href="#deals">Explore food deals</a><a class="ghost" href="#how">How CravePool works</a></div><div class="hstat"><b>{live}</b> live pools<br><b>{joined}</b> students pooling<br><span style="font-size:.75rem">📍 {html.escape(S.campus)} · simulated demo</span></div></div>''', unsafe_allow_html=True)
    qs = st.text_input("Search", placeholder="Search restaurants, dishes, cuisines or deals…", label_visibility="collapsed").lower()
    cats = ["All"] + [r["category"] for r in db.q("SELECT DISTINCT category FROM menu_items WHERE available=1 AND category IS NOT NULL ORDER BY 1")]
    cat = st.radio("Category", cats, horizontal=True, label_visibility="collapsed")
    for o in db.q("""SELECT o.*,m.name item,p.slot FROM orders o JOIN pools p ON p.id=o.pool_id JOIN menu_items m ON m.id=p.menu_item_id
                     WHERE o.user_id=? AND o.pay_status='PAID' AND o.status!='COMPLETED'""", (S.uid,)): st.success(f"Your order: {o['qty']} × {o['item']} at {o['slot']} — {o['status']}")
    st.markdown('<div id="deals"></div>', unsafe_allow_html=True); st.subheader("Active food pools")
    pools = [db.stats(r["id"]) for r in db.q("SELECT id FROM pools WHERE status IN ('OPEN','ACCEPTED') ORDER BY id DESC")]
    pools = [p for p in pools if (cat == "All" or p["category"] == cat) and qs in (p["item"] + p["rname"] + (p["category"] or "")).lower()]
    if not pools: st.info("No active pools match. Open a restaurant menu and start one. Your friends can join it.")
    def one(p):
        if pool_card(p, p["id"]): go(open_pool=p["id"])
    grid(pools, 3, one)
    st.subheader("Restaurants near you"); st.caption("Sample restaurants with simulated data.")
    rs = [r for r in db.q("SELECT * FROM restaurants WHERE is_open=1") if not qs or qs in (r["name"] + r["cuisine"]).lower()]
    def rest(r):
        deals = db.q("SELECT COUNT(*) n FROM pools WHERE restaurant_id=? AND status IN ('OPEN','ACCEPTED')", (r["id"],))[0]["n"]
        st.markdown(f'<div class="cp-card">{tile(r["name"], r["image_url"], 110, r["cuisine"].split("·")[-1].strip())}<div class="cp-body"><div class="cp-title">{html.escape(r["name"])}</div><div class="cp-sub">{html.escape(r["cuisine"])}</div><div class="cp-sub">{deals} active deals · pickup at campus points</div></div></div>', unsafe_allow_html=True)
        st.button("View menu", key=f"rest{r['id']}", width="stretch", on_click=to_menu, args=(r["id"],))
    grid(rs, 3, rest)
    st.markdown('<div id="how"></div>', unsafe_allow_html=True); st.subheader("How CravePool works")
    st.markdown('<div class="how">' + "".join(f'<div class="step"><span>{i}</span><b>{t}</b><p>{d}</p></div>' for i, (t, d) in enumerate(STEPS, 1)) + '</div>', unsafe_allow_html=True)
def restaurants_page():
    st.header("Restaurants on campus"); st.caption("Sample restaurants with simulated data. Food images are placeholders unless photos are added to assets/food.")
    c = st.columns([2, 1]); qs = c[0].text_input("Search", placeholder="Search restaurants or dishes", label_visibility="collapsed").lower()
    rs = db.q("SELECT * FROM restaurants WHERE is_open=1"); cu = c[1].selectbox("Cuisine", ["All"] + sorted({r["cuisine"] for r in rs}), label_visibility="collapsed")
    rs = [r for r in rs if (cu == "All" or r["cuisine"] == cu) and (not qs or qs in r["name"].lower() or db.q("SELECT 1 FROM menu_items WHERE restaurant_id=? AND available=1 AND lower(name) LIKE ?", (r["id"], f"%{qs}%")))]
    if not rs: st.info("No restaurants match your search. Clear the search or choose another cuisine."); return
    names = {r["id"]: r["name"] for r in rs}
    sel = st.radio("Restaurant", list(names), horizontal=True, format_func=names.get, label_visibility="collapsed", key="restsel"); r = next(x for x in rs if x["id"] == sel)
    st.markdown(f'<div class="cp-card">{tile(r["name"], r["image_url"], 150, r["cuisine"].split("·")[-1].strip())}<div class="cp-body"><div class="cp-title" style="font-size:1.4rem">{html.escape(r["name"])}</div>'
                f'<div class="cp-sub">{html.escape(r["cuisine"])} · Pickup points: {", ".join(de.ZONES)}</div><div class="cp-sub">Time slots: {", ".join(de.SLOTS)} · Simulated restaurant</div></div></div>', unsafe_allow_html=True)
    items = db.q("SELECT * FROM menu_items WHERE restaurant_id=? AND available=1 ORDER BY category,name", (r["id"],))
    mq = st.text_input("Search menu", placeholder="Search this menu", label_visibility="collapsed", key="menuq").lower()
    mc = st.radio("Menu category", ["All"] + sorted({i["category"] for i in items}), horizontal=True, label_visibility="collapsed", key="menucat")
    items = [m for m in items if (mc == "All" or m["category"] == mc) and mq in m["name"].lower()]
    if not items: st.info("No dishes match.")
    def dish(m):
        veg = '<span class="cp-badge" style="background:%s">%s</span>' % (("#198754", "Veg") if m["veg"] else ("#D93636", "Non-veg"))
        st.markdown(f'<div class="cp-card">{tile(m["name"], m["image_url"], 120, m["category"])}<div class="cp-body"><div class="cp-title">{html.escape(m["name"])} {veg}</div>'
                    f'<div class="cp-sub">{html.escape(m["description"] or "")}</div><div class="cp-price"><s>₹{m["price"]:g}</s> <b>₹{m["pool_price"]:g}</b><span class="cp-save">Save ₹{m["price"] - m["pool_price"]:g} with a pool</span></div><div class="cp-sub">Pool starts when {m["min_qty"]} students join</div></div></div>', unsafe_allow_html=True)
        with st.expander("Create or join a pool"):
            a, b, c = st.columns(3); zone = a.selectbox("Pickup point", de.ZONES, key=f"z{m['id']}"); slot = b.selectbox("Time", de.SLOTS, key=f"s{m['id']}"); qty = int(c.number_input("Qty", 1, 3, 1, key=f"q{m['id']}"))
            ex = db.q("SELECT id FROM pools WHERE restaurant_id=? AND menu_item_id=? AND zone=? AND slot=? AND status='OPEN'", (r["id"], m["id"], zone, slot))
            if ex: ep = db.stats(ex[0]["id"]); st.info(f"A matching pool exists: {ep['interested']} interested. {de.join_left(ep)}. You will join it.")
            else: st.info(f"You will start a new pool. It needs {m['min_qty']} students and accepts joiners for {de.JOIN_MIN} minutes.")
            st.write(f"**Summary:** {qty} × {m['name']} · {r['name']} · {slot} · {zone} · ₹{m['pool_price'] * qty:g} (regular ₹{m['price'] * qty:g})")
            if st.button("Join pool" if ex else "Create pool", type="primary", key=f"b{m['id']}", width="stretch"):
                ok, msg, pid = de.create_or_join(S.uid, r["id"], m["id"], zone, slot, qty); flash(msg, ok)
                if pid: go(open_pool=pid)
                else: st.rerun()
    grid(items, 2, dish)
def orders_page():
    st.header("My orders")
    os_ = db.q("""SELECT o.*,m.name item,m.category,m.image_url mimg,r.name rname,p.slot,p.zone,pay.ref,pay.status paystat FROM orders o JOIN pools p ON p.id=o.pool_id JOIN menu_items m ON m.id=p.menu_item_id
                  JOIN restaurants r ON r.id=p.restaurant_id LEFT JOIN payments pay ON pay.order_id=o.id WHERE o.user_id=? ORDER BY o.id DESC""", (S.uid,))
    up = [db.stats(r["pool_id"]) for r in db.q("""SELECT pp.pool_id FROM pool_participants pp JOIN pools p ON p.id=pp.pool_id WHERE pp.user_id=? AND p.status IN ('OPEN','ACCEPTED')
                  AND NOT EXISTS(SELECT 1 FROM orders o WHERE o.pool_id=pp.pool_id AND o.user_id=pp.user_id AND o.pay_status='PAID')""", (S.uid,))]
    t = st.tabs(["Active", "Upcoming", "Completed", "Cancelled"])
    def card(o):
        a, b = st.columns([1, 3]); a.markdown(tile(o["item"], o["mimg"], 90, o["category"]), unsafe_allow_html=True)
        with b:
            st.markdown(f"**{o['item']}** · {o['rname']}"); st.write(f"{o['qty']} × ₹{o['unit_price']:g} = ₹{o['total']:g} · 🕐 {o['slot']} · 📍 {o['zone']}"); st.caption(f"Order: **{o['status']}** · Payment: {o['paystat']} · Ref {o['ref']}")
            if st.button("View details", key=f"o{o['id']}"): go(open_pool=o["pool_id"])
            if o["status"] == "COMPLETED" and not db.q("SELECT 1 FROM reviews WHERE order_id=?", (o["id"],)):
                rt = st.slider("Rate this order", 1, 5, 5, key=f"r{o['id']}")
                if st.button("Submit rating", key=f"rb{o['id']}"): db.x("INSERT INTO reviews(order_id,rating) VALUES(?,?)", (o["id"], rt)); st.rerun()
    for tab, sts, empty in ((t[0], ("CONFIRMED", "PREPARING", "READY"), "No active orders. Join a pool to get started."), (t[2], ("COMPLETED",), "Completed orders appear here."), (t[3], ("CANCELLED",), "No cancelled orders.")):
        with tab:
            rows = [o for o in os_ if o["status"] in sts]
            if not rows: st.info(empty)
            for o in rows:
                with st.container(border=True): card(o)
    with t[1]:
        if not up: st.info("Pools you have joined but not paid for appear here.")
        def upc(p):
            if pool_card(p, f"u{p['id']}"): go(open_pool=p["id"])
        grid(up, 3, upc)
def open_notif(n):
    ns.mark(S.uid, n["id"])
    if S.role == "student":
        if n["pool_id"]: S.update(open_pool=n["pool_id"], nav="Home", _lastnav="Home")
    else: S.nav = "Fulfilment" if "Payment window closed" in n["msg"] else "Dashboard"
def notif_page():
    st.header("Notifications"); rows = ns.mine(S.uid)
    if not rows: st.info("Nothing yet. Updates about your deals and orders appear here.")
    for n in rows:
        with st.container(border=True):
            st.write(("🔵 " if not n["read"] else "") + n["msg"]); st.caption(n["created_at"] + " UTC")
            st.button("Open", key=f"n{n['id']}", on_click=open_notif, args=(n,))
def queue(pools):
    rows = sorted([p for p in pools if p["status"] in ("CONFIRMED", "PREPARING", "READY")], key=lambda p: datetime.strptime(p["slot"], "%I:%M %p"))
    if not rows: st.info("Nothing to prepare yet. Accepted pools appear here once their payment window closes."); return
    st.dataframe(pd.DataFrame([{"Time": p["slot"], "Item": p["item"], "Portions": p["paid"], "Pickup point": p["zone"], "Status": p["status"]} for p in rows]), hide_index=True, width="stretch")
def restaurant():
    pg = sidebar(["Dashboard", "Fulfilment", "Menu & settings", "Notifications"]); rid = S.rid
    pools = de.restaurant_pools(rid)
    if pg == "Dashboard":
        rn = db.q("SELECT name FROM restaurants WHERE id=?", (rid,))[0]["name"]; st.header(f"🏪 {rn}")
        rev = db.q("SELECT COALESCE(SUM(o.total),0) t FROM orders o JOIN pools p ON p.id=o.pool_id WHERE p.restaurant_id=? AND o.pay_status='PAID'", (rid,))[0]["t"]
        c = st.columns(4); c[0].metric("Pending pools", sum(p["status"] == "OPEN" for p in pools)); c[1].metric("Confirmed orders", sum(p["paid"] for p in pools)); c[2].metric("Portions to prepare", sum(p["paid"] for p in pools if p["status"] in ("CONFIRMED", "PREPARING"))); c[3].metric("Simulated revenue", f"₹{rev:g}")
        st.subheader("Preparation queue"); queue(pools)
        if not any(p["status"] in ("OPEN", "ACCEPTED") for p in pools): st.info("No pools need review right now. New student demand will appear here.")
        for p in pools:
            if p["status"] not in ("OPEN", "ACCEPTED"): continue
            pool_card(p); st.caption(de.insight(p))
            if p['status'] == 'OPEN': st.info(de.recommend(p))
            if p["status"] == "OPEN":
                c = st.columns(3); price = c[0].number_input("Offer or counter price ₹", 1.0, float(p["regular_price"]), float(p["proposed_price"]), key=f"p{p['id']}")
                cap = c[1].number_input("Capacity", 1, 200, int(p["max_cap"]), key=f"c{p['id']}")
                st.caption(f"By accepting you confirm you can make {p['item']} for {p['slot']}. Payment window: 15 minutes. Price is frozen after acceptance.")
                if c[0].button("Accept offer", key=f"a{p['id']}"): ok, m = de.accept(rid, p["id"], price, int(cap)); flash(m, ok); st.rerun()
                if c[1].button("Reject / close pool", key=f"r{p['id']}"): de.reject(rid, p["id"]); st.rerun()
            else:
                st.write(f"Payment deadline {p['pay_deadline'][11:16]}")
                if st.button("Cancel offer (refunds students)", key=f"co{p['id']}"): de.cancel_offer(rid, p["id"]); st.rerun()
                if st.button("Close payment window now (demo shortcut)", key=f"x{p['id']}"): de.close_payment(p["id"]); st.rerun()
    elif pg == "Fulfilment":
        st.header("Confirmed orders"); queue(pools)
        for p in pools:
            if p["status"] not in ("CONFIRMED", "PREPARING", "READY", "COMPLETED"): continue
            pool_card(p)
            for new, lbl in (("PREPARING", "Mark preparing"), ("READY", "Mark ready"), ("COMPLETED", "Mark delivered")):
                if de.FLOW[new] == p["status"] and st.button(lbl, key=f"{new}{p['id']}"): de.advance(rid, p["id"], new); st.rerun()
            st.dataframe(pd.DataFrame(db.q("SELECT id AS order_no,qty,status FROM orders WHERE pool_id=? AND pay_status='PAID'", (p["id"],))), hide_index=True)
    elif pg == "Menu & settings":
        st.header("Menu & pool settings")
        for m in db.q("SELECT * FROM menu_items WHERE restaurant_id=?", (rid,)):
            c = st.columns([3, 2, 2, 2, 2]); c[0].write(f"**{m['name']}** (₹{m['price']:g})")
            pp = c[1].number_input("Pool ₹", 1.0, float(m["price"]), float(m["pool_price"]), key=f"mp{m['id']}"); mn = c[2].number_input("Min", 1, 200, m["min_qty"], key=f"mn{m['id']}")
            mx = c[3].number_input("Max", 1, 500, m["max_cap"], key=f"mx{m['id']}")
            if c[4].button("Save", key=f"ms{m['id']}"): db.x("UPDATE menu_items SET pool_price=?,min_qty=?,max_cap=? WHERE id=? AND restaurant_id=?", (pp, mn, mx, m["id"], rid)); st.toast("Saved")
        o = db.q("SELECT is_open FROM restaurants WHERE id=?", (rid,))[0]["is_open"]
        if st.toggle("Accepting pools", bool(o)) != bool(o): db.x("UPDATE restaurants SET is_open=? WHERE id=?", (1 - o, rid)); st.rerun()
    else: notif_page()
def admin():
    sidebar(["Analytics"]); st.header("Campus analytics"); st.caption("Aggregate data only. All figures come from simulated demo activity.")
    n = lambda w, t="pools": db.q(f"SELECT COUNT(*) n FROM {t} WHERE {w}")[0]["n"]
    ok, bad = n("status IN ('CONFIRMED','PREPARING','READY','COMPLETED')"), n("status='CANCELLED'")
    rev = db.q("SELECT COALESCE(SUM(total),0) t FROM orders WHERE pay_status='PAID'")[0]["t"]
    M = [("Demo students", n("role='student'", "users")), ("Restaurants", n("1=1", "restaurants")), ("Pools created", n("1=1")), ("Active pools", n("status IN ('OPEN','ACCEPTED')")),
         ("Confirmed orders", n("pay_status='PAID'", "orders")), ("Completed", n("status='COMPLETED'", "orders")), ("Cancelled pools", bad), ("Refunds", n("pay_status='REFUNDED'", "orders")),
         ("Conversion", f"{ok/(ok+bad):.0%}" if ok + bad else "n/a"), ("Revenue (simulated)", f"₹{rev:g}")]
    for i in range(0, len(M), 4):
        for c, (l, v) in zip(st.columns(4), M[i:i + 4]): c.metric(l, v)
    base = "FROM pool_participants pp JOIN pools p ON p.id=pp.pool_id JOIN menu_items m ON m.id=p.menu_item_id JOIN restaurants r ON r.id=p.restaurant_id"
    for title, col, key in (("Most requested items", "m.name", "Item"), ("Demand by time slot", "p.slot", "Slot"), ("Demand by restaurant", "r.name", "Restaurant")):
        d = pd.DataFrame(db.q(f"SELECT {col} {key},SUM(pp.qty) Interested {base} GROUP BY 1 ORDER BY 2 DESC"))
        if len(d): st.subheader(title); st.plotly_chart(px.bar(d, x=key, y="Interested", color_discrete_sequence=["#FC4C02"], template="simple_white"), width="stretch")
    st.subheader("Demand intelligence (rule-based, not a trained model)")
    for p in de.ranked_open(): st.write(f"**{p['item']} · {p['rname']} · {p['slot']}** — {de.insight(p)}")
    if st.button("Reset demo data"): seed(); S.clear(); st.rerun()
def sidebar(pages):
    n = ns.unread(S.uid) if S.role != "admin" else 0
    a, b, c = st.columns([2, 5, 1], vertical_alignment="center")
    a.markdown(f'<div class="cp-top">🍽️ CravePool AI<span>{html.escape(S.name)} · {S.role}</span></div>', unsafe_allow_html=True)
    with b: pg = st.radio("Menu", pages, horizontal=True, label_visibility="collapsed", key="nav", format_func=lambda x: f"{x} ({n})" if x == "Notifications" and n else x)
    if c.button("Log out", key="logout", width="stretch"): S.clear(); st.rerun()
    return pg
if "flash" in S:
    m, ok = S.pop("flash"); (st.success if ok else st.error)(m)
if "uid" not in S:
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown('<div class="brand"><div class="logo">🍽️</div><h1>CravePool AI</h1><p>Campus food deals, unlocked.</p></div>', unsafe_allow_html=True)
        t1, t2 = st.tabs(["Log in", "Register"])
        with t1:
            e = st.text_input("Email", placeholder="you@college.edu"); p = st.text_input("Password", type="password", placeholder="Enter your password")
            if st.button("Log in", type="primary", width="stretch"): attempt(e, p)
            st.caption("Try a demo account · password: **demo123**")
            demo = [("Student A", "studentA@demo.edu"), ("Student B", "studentB@demo.edu"), ("ABC Restaurant", "abc@demo.in"), ("Admin", "admin@demo.in")]
            for row in (demo[:2], demo[2:]):
                for col, (l, em) in zip(st.columns(2), row):
                    if col.button(l, key=l, width="stretch"): attempt(em, "demo123")
            st.caption("Demo data is simulated. No real payments.")
        with t2:
            with st.form("reg", border=False):
                n = st.text_input("Full name"); ph = st.text_input("Phone (10 digits)"); em = st.text_input("College email"); ca = st.text_input("College / campus"); pw = st.text_input("Password", type="password")
                if st.form_submit_button("Create account", type="primary", width="stretch"):
                    ok, m = au.register(n, ph, em, ca, pw); (st.success if ok else st.error)(m)
else: {"student": student, "restaurant": restaurant, "admin": admin}[S.role]()
