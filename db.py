# db.py — لایه دیتابیس SQLite
import sqlite3, os, json, datetime

APP_NAME = "PM PADIDEH PAYDAR SANAT SAKHTEMAN"

def db_path():
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "pm_data.db")

def connect():
    con = sqlite3.connect(db_path())
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = connect()
    c = con.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS equip(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE, name TEXT, category TEXT, location TEXT,
        criticality TEXT, status TEXT, model TEXT, serial TEXT,
        install_date TEXT, description TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS plans(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        equip_id INTEGER, title TEXT, freq_days INTEGER DEFAULT 30,
        assignee TEXT, last_done TEXT, tasks TEXT, instructions TEXT, active INTEGER DEFAULT 1)""")
    c.execute("""CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE, equip_id INTEGER, plan_id INTEGER,
        title TEXT, priority TEXT DEFAULT 'متوسط', status TEXT DEFAULT 'باز',
        requester TEXT, assignee TEXT, request_date TEXT, due_date TEXT, done_date TEXT,
        description TEXT, action_taken TEXT, cost INTEGER DEFAULT 0, downtime_hours REAL DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS parts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE, name TEXT, unit TEXT DEFAULT 'عدد',
        stock REAL DEFAULT 0, min_stock REAL DEFAULT 0, price INTEGER DEFAULT 0, location TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS order_parts(
        order_id INTEGER, part_id INTEGER, qty REAL DEFAULT 1,
        PRIMARY KEY(order_id, part_id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, mobile TEXT, role TEXT, username TEXT DEFAULT '', password TEXT DEFAULT '')""")
    c.execute("""CREATE TABLE IF NOT EXISTS settings(
        key TEXT PRIMARY KEY, value TEXT)""")
    # seed
    if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        c.execute("INSERT INTO users(name,mobile,role,username,password) VALUES(?,?,?,?,?)", ("مدیر سیستم", "", "مدیر", "admin", "1234"))
    # مهاجرت ستون‌های سطح دسترسی (برای دیتابیس‌های قدیمی)
    cols = [r[1] for r in c.execute("PRAGMA table_info(users)").fetchall()]
    if "username" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN username TEXT DEFAULT ''")
    if "password" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN password TEXT DEFAULT ''")
    # اگر هیچ کاربری نام‌کاربری ندارد (دیتابیس قدیمی)، مدیر پیش‌فرض بساز
    try:
        n_login = c.execute("SELECT COUNT(*) FROM users WHERE username<>''").fetchone()[0]
        if n_login == 0:
            c.execute("INSERT INTO users(name,mobile,role,username,password) VALUES(?,?,?,?,?)", ("مدیر سیستم", "", "مدیر", "admin", "1234"))
    except Exception:
        pass
    # پیش‌فرض تنظیمات پیامک
    for k, v in [("sms_api", ""), ("sms_sender", ""), ("sms_admin", ""), ("sms_auto", "0")]:
        if c.execute("SELECT COUNT(*) FROM settings WHERE key=?", (k,)).fetchone()[0] == 0:
            c.execute("INSERT INTO settings(key,value) VALUES(?,?)", (k, v))
    con.commit()
    con.close()

def get_setting(key, default=""):
    con = connect()
    r = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    con.close()
    return r["value"] if r else default

def set_setting(key, value):
    con = connect()
    con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, value))
    con.commit()
    con.close()

def backup_json(path):
    con = connect()
    data = {}
    for t in ["equip", "plans", "orders", "parts", "order_parts", "users", "settings"]:
        rows = [dict(r) for r in con.execute(f"SELECT * FROM {t}")]
        data[t] = rows
    con.close()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def restore_json(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    con = connect()
    c = con.cursor()
    for t in ["order_parts", "orders", "plans", "equip", "parts", "users", "settings"]:
        if t in data:
            c.execute(f"DELETE FROM {t}")
            for r in data[t]:
                cols = ",".join(r.keys())
                ph = ",".join(["?"] * len(r))
                c.execute(f"INSERT INTO {t}({cols}) VALUES({ph})", list(r.values()))
    con.commit()
    con.close()

def seed_sample():
    from jalali import today_greg, add_days
    con = connect()
    c = con.cursor()
    if c.execute("SELECT COUNT(*) FROM equip").fetchone()[0] > 0:
        con.close()
        return False
    eqs = [
        ("EQ-101", "دیگ بخار ۲ تنی", "دیگ بخار", "موتورخانه", "A - حیاتی", "سالم", "MODEL-B2", "SN88", "2023-01-10", ""),
        ("EQ-102", "چیلر جذبی", "تهویه", "موتورخانه", "B - مهم", "نیازمند سرویس", "", "", "2022-06-01", ""),
        ("EQ-103", "ژنراتور برق اضطراری", "برق", "انبار", "A - حیاتی", "سالم", "", "", "2023-05-20", ""),
    ]
    for e in eqs:
        c.execute("INSERT INTO equip(code,name,category,location,criticality,status,model,serial,install_date,description) VALUES(?,?,?,?,?,?,?,?,?,?)", e)
    ids = [r["id"] for r in c.execute("SELECT id FROM equip ORDER BY id")]
    t = today_greg()
    old = add_days(t, -35)
    c.execute("INSERT INTO plans(equip_id,title,freq_days,assignee,last_done,tasks,instructions,active) VALUES(?,?,?,?,?,?,?,1)",
              (ids[0], "سرویس ماهانه دیگ بخار", 30, "علی رضایی", old, "کنترل فشار\nتست شیر اطمینان\nبررسی سطح آب", "طبق چک‌لیست استاندارد"))
    c.execute("INSERT INTO plans(equip_id,title,freq_days,assignee,last_done,tasks,instructions,active) VALUES(?,?,?,?,?,?,?,1)",
              (ids[1], "بازدید هفتگی چیلر", 7, "محمد کریمی", t, "کنترل دما\nبررسی پمپ", ""))
    c.execute("INSERT INTO plans(equip_id,title,freq_days,assignee,last_done,tasks,instructions,active) VALUES(?,?,?,?,?,?,?,1)",
              (ids[2], "تست ماهانه ژنراتور", 30, "علی رضایی", t, "استارت آزمایشی ۱۵ دقیقه\nکنترل روغن و سوخت", ""))
    c.execute("INSERT INTO parts(code,name,unit,stock,min_stock,price,location) VALUES(?,?,?,?,?,?,?)",
              ("PT-201", "فیلتر روغن", "عدد", 12, 5, 450000, "انبار"))
    c.execute("INSERT INTO parts(code,name,unit,stock,min_stock,price,location) VALUES(?,?,?,?,?,?,?)",
              ("PT-202", "تسمه پروانه", "عدد", 3, 5, 800000, "انبار"))
    c.execute("INSERT INTO orders(code,equip_id,title,priority,status,assignee,request_date,due_date,description,cost) VALUES(?,?,?,?,?,?,?,?,?,?)",
              ("WO-5001", ids[0], "نشت بخار از شیر اطمینان", "فوری", "باز", "علی رضایی", t, t, "بررسی و تعویض واشر", 1200000))
    con.commit()
    con.close()
    return True
