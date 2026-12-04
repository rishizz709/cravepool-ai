# CravePool AI — campus restaurant demand pooling (Streamlit prototype)
Simulated restaurants, simulated payments, in-app notifications only. No Swiggy integration, no real money, no real SMS.

## Run
    pip install -r requirements.txt
    python sample_data.py        # optional: (re)creates demo DB; app also auto-creates it
    streamlit run app.py
    python test_flow.py && python test_extra.py && python test_ui_flow.py   # (ui_flow drives the real UI end to end) # lifecycle, privacy, deadline, refund, capacity, reset tests

## Demo logins (password `demo123`)
Student A `studentA@demo.edu` · Student B `studentB@demo.edu` · ABC Restaurant `abc@demo.in` · Dosa Corner `dosa@demo.in` · Roll Junction `roll@demo.in` · Admin `admin@demo.in`

## Demo walkthrough (Chicken Biryani at ABC has minimum 2 for the demo)
1. Student A → Restaurants → ABC → Chicken Biryani → 1:00 PM → Create or join pool.
2. Log out; Student B → Home → open the pool → Join. Count rises to 2; no names or phones are visible.
3. ABC Restaurant → Dashboard → Accept offer (₹110). Payment window: 15 min.
4. Student A → Notifications → Open → Pay and confirm order (demo payment). Student B pays too.
5. Restaurant → "Close payment window now" (demo shortcut for the deadline) → Fulfilment → preparing → ready → delivered.
6. Student A → My orders → completed; rate it. Admin → Analytics.

## Architecture
SQLite via `database.py` (parameterised queries; `stats()` returns aggregates only). `authentication.py` PBKDF2 hashing. `demand_engine.py` pool lifecycle + rule-based insights (no trained model). `payment_simulator.py` demo pay/refund. Authorisation is enforced server-side: every student query filters by session `uid`; restaurant actions filter by the `restaurant_id` stored on the logged-in user; restaurants see order numbers and quantities only; admin sees aggregates only.

## Deploy on Streamlit Community Cloud
1. Create a GitHub repo and push this folder (the `.gitignore` excludes local `.db` files).
2. Go to https://share.streamlit.io, sign in with GitHub, click **Create app**, pick the repo and branch, set **Main file path** to `app.py`, then Deploy.
3. No secrets are needed. On first start the app creates the SQLite database and demo accounts itself.
4. Share the `*.streamlit.app` URL that Streamlit gives you. Nothing here is deployed yet, so there is no public URL until you do this.
**SQLite on Community Cloud:** the filesystem is ephemeral. Data (accounts, pools, orders) is lost when the app restarts or redeploys, then the demo data is recreated. That is fine for a demo; for a real pilot, move to a hosted database (Postgres) by replacing `database.py`.

## v2 changes
Light theme pinned in `.streamlit/config.toml`; card UI with image fallback (set `menu_items.image_url` to show real photos; no photos are bundled); search, category and cuisine filters; top navigation; My orders tabs; restaurant counter-price, reject/close pool, cancel offer (refunds); 5-minute payment reminders; join/pay serialised with a lock so capacity cannot be exceeded; expanded admin analytics (aggregate, simulated).
Recommendation rule: interest >= minimum -> accept at proposed price; >= 60% -> counter at midpoint; else wait. It is rule-based, not ML.

## Known limitations
No 'dispatched' status (pickup model); no join-window countdown; no real-time push (pages refresh on interaction); capacity lock works within one app process only; on mobile, Log out is in the collapsed sidebar; one campus; restaurant data is synthetic; session lives in Streamlit (no cookie persistence across refresh); SQLite is single-node; demand logic is rules, not ML.

## v3 changes
Join window: new pools accept joiners for 60 minutes (`CRAVEPOOL_JOIN_MINUTES`); the closing time and minutes left show on every card and joining is blocked server-side afterwards. It is calculated on each page load, not a ticking timer. Logout is in the top bar on every screen. Food art is a local inline illustration (works offline; not restaurant photography); set `menu_items.image_url` to override. Pool details show interested / paid / minimum / spots left and the payment deadline. Restaurant dashboard and fulfilment show a preparation queue sorted by time. Payment reminders fire once per student (tested).

## v4 changes (premium redesign)
Wide responsive layout (max 1240px) with header navigation pills, hero with working anchor buttons, live stats from the database, category and search filters, three-column deal cards (price, savings, interested vs confirmed, minimum, spots left, join-window closing), "How CravePool works" steps, restaurant pages with cover, menu search and category filters, guided create/join form with a summary, redesigned pool details with one clear next action, My orders tabs (Active / Upcoming / Completed / Cancelled), restaurant metrics and preparation queue, notification clicks that open the right screen.
Fixes: switching tabs while a pool page is open now leaves it; the Streamlit toolbar no longer covers the header (it is hidden); restaurant notifications open the relevant page.

## Food photos
No photographs are bundled: I could not obtain licensed images in this environment. Put your own licensed photos in `assets/food/` named by slug (e.g. `chicken-biryani.jpg`, `abc-restaurant.jpg`; see `assets/food/README.txt`). They are embedded locally and replace the neutral placeholders automatically (covered by `test_ui_flow.py`).
