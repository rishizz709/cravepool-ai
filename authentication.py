import hashlib, os, re, hmac
from database import q, x
def _h(pw, salt): return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 200_000).hex()
def register(name, phone, email, campus, pw, role="student", rid=None):
    email = email.strip().lower()
    if not (name.strip() and re.fullmatch(r"\d{10}", phone) and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) and len(pw) >= 6):
        return False, "Enter a name, 10-digit phone, valid email and a password of 6+ characters."
    if q("SELECT 1 FROM users WHERE email=?", (email,)): return False, "This email is already registered."
    s = os.urandom(16)
    x("INSERT INTO users(role,name,phone,email,campus,pw_hash,salt,restaurant_id) VALUES(?,?,?,?,?,?,?,?)",
      (role, name.strip(), phone, email, campus, _h(pw, s), s.hex(), rid))
    return True, "Registered. You can log in now."
def login(email, pw):
    u = q("SELECT * FROM users WHERE email=?", (email.strip().lower(),))
    if u and hmac.compare_digest(_h(pw, bytes.fromhex(u[0]["salt"])), u[0]["pw_hash"]):
        u = u[0]; return {"uid": u["id"], "role": u["role"], "name": u["name"], "campus": u["campus"], "rid": u["restaurant_id"]}
    return None
