"""Synthetic demo data. Run `python sample_data.py` to (re)initialise the database."""
import os, database as db, authentication as au
def seed():
    if os.path.exists(db.DB): os.remove(db.DB)
    db.init()
    R = [("ABC Restaurant", "Hyderabadi · Biryani", "🍛", [("Chicken Biryani", 150, 110, 2, 30, 0, "Biryani", "Hyderabadi dum biryani with raita"), ("Veg Biryani", 120, 90, 15, 30, 1, "Biryani", "Basmati rice with seasonal vegetables"),
          ("Paneer Biryani", 140, 105, 15, 25, 1, "Biryani", "Marinated paneer, slow-cooked"), ("Chicken Fried Rice", 110, 85, 15, 25, 0, "Rice", "Wok-tossed with spring onion")]),
         ("Dosa Corner", "South Indian", "🥞", [("Masala Dosa", 80, 60, 15, 30, 1, "Dosa", "Crisp dosa, potato masala, chutneys"), ("Idli Vada Combo", 70, 52, 15, 30, 1, "Breakfast", "Two idli, one vada, sambar"),
          ("Veg Meals", 100, 78, 12, 25, 1, "Meals", "Rice, sambar, two curries, curd")]),
         ("Roll Junction", "Rolls · Street food", "🌯", [("Chicken Kathi Roll", 110, 80, 12, 20, 0, "Rolls", "Egg-wrapped paratha roll"), ("Paneer Tikka Roll", 100, 75, 12, 20, 1, "Rolls", "Tandoori paneer, mint chutney"),
          ("Veg Club Sandwich", 90, 68, 12, 20, 1, "Sandwiches", "Toasted, three layers")])]
    for n, c, e, items in R:
        rid = db.x("INSERT INTO restaurants(name,cuisine,emoji) VALUES(?,?,?)", (n, c, e))
        for it in items: db.x("INSERT INTO menu_items(restaurant_id,name,price,pool_price,min_qty,max_cap,veg,category,description) VALUES(?,?,?,?,?,?,?,?,?)", (rid, *it))
        au.register(f"Owner of {n}", "9000000000", f"{n.split()[0].lower()}@demo.in", "Partner", "demo123", "restaurant", rid)
    au.register("Aarav Sharma", "9876500001", "studentA@demo.edu", "Demo University", "demo123")
    au.register("Diya Reddy", "9876500002", "studentB@demo.edu", "Demo University", "demo123")
    au.register("Demo Admin", "0000000000", "admin@demo.in", "-", "demo123", "admin")
if __name__ == "__main__": seed(); print("Demo database created.")
