# main.py — PM PADIDEH PAYDAR SANAT SAKHTEMAN | نسخه ویندوز (Tkinter + SQLite)
# اجرا در ویندوز: python main.py  (یا فایل exe ساخته‌شده با build_exe.bat)
import os, sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import db as DB
import jalali as J
import excel_export as XL
import sms as SMS
import checklist as CL

APP = "PM PADIDEH PAYDAR SANAT SAKHTEMAN"
APP_FA = "نرم‌افزار PM پدیده پایدار صنعت ساختمان"
LOGO = os.path.join(BASE, "assets", "logo.jpg")

FONT = ("Tahoma", 10)
FONT_B = ("Tahoma", 10, "bold")
TITLE_FONT = ("Tahoma", 13, "bold")

def fa_num(x):
    try:
        return J.fa_digits(str(x))
    except Exception:
        return str(x)

def equip_map():
    con = DB.connect()
    rows = con.execute("SELECT id, code, name FROM equip").fetchall()
    con.close()
    return {r["id"]: f'{r["name"]} ({r["code"]})' for r in rows}

def next_due(last_done, freq):
    if not last_done:
        return J.today_greg()
    return J.add_days(last_done, int(freq or 30))

# ---------- سطح دسترسی ----------
PERMS = {
    "مدیر": {"equip": True, "plan": True, "order": True, "part": True, "user": True, "settings": True, "delete": True},
    "تکنسین": {"equip": False, "plan": True, "order": True, "part": False, "user": False, "settings": False, "delete": False},
    "اپراتور": {"equip": False, "plan": False, "order": True, "part": False, "user": False, "settings": False, "delete": False},
    "انباردار": {"equip": False, "plan": False, "order": False, "part": True, "user": False, "settings": False, "delete": False},
}

class LoginDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("ورود — PM PADIDEH PAYDAR")
        self.resizable(False, False)
        self.result = None
        frm = ttk.Frame(self, padding=18)
        frm.pack()
        ttk.Label(frm, text="ورود به سیستم", font=("Tahoma", 12, "bold")).grid(row=0, column=0, columnspan=2, pady=8)
        ttk.Label(frm, text="نام کاربری", font=FONT).grid(row=1, column=1, padx=6, pady=5, sticky="e")
        ttk.Label(frm, text="رمز عبور", font=FONT).grid(row=2, column=1, padx=6, pady=5, sticky="e")
        self.e_u = ttk.Entry(frm, width=24, font=FONT, justify="left")
        self.e_p = ttk.Entry(frm, width=24, font=FONT, show="*", justify="left")
        self.e_u.grid(row=1, column=0, padx=6, pady=5)
        self.e_p.grid(row=2, column=0, padx=6, pady=5)
        self.e_u.insert(0, "admin")
        self.e_p.insert(0, "1234")
        ttk.Label(frm, text="پیش‌فرض: admin / 1234", font=("Tahoma", 8), foreground="gray").grid(row=3, column=0, columnspan=2)
        ttk.Button(frm, text="ورود ✅", command=self.ok).grid(row=4, column=0, columnspan=2, pady=10)
        self.bind("<Return>", lambda e: self.ok())
        self.grab_set()
        self.transient(parent)
    def ok(self):
        u, p = self.e_u.get().strip(), self.e_p.get().strip()
        con = DB.connect()
        r = con.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p)).fetchone()
        con.close()
        if r:
            self.result = dict(r)
            self.destroy()
        else:
            messagebox.showerror("ورود", "نام کاربری یا رمز اشتباه است")

# ---------------- dialogs ----------------
class Dialog(tk.Toplevel):
    def __init__(self, parent, title, fields, values=None):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.result = None
        self.entries = {}
        frm = ttk.Frame(self, padding=14)
        frm.pack(fill="both", expand=True)
        values = values or {}
        for i, (key, label, kind, options) in enumerate(fields):
            ttk.Label(frm, text=label, font=FONT).grid(row=i, column=1, sticky="e", padx=6, pady=5)
            if kind == "combo":
                w = ttk.Combobox(frm, values=options or [], width=32, font=FONT, justify="right")
                w.set(values.get(key, (options[0] if options else "")))
            elif kind == "text":
                w = tk.Text(frm, width=34, height=4, font=FONT)
                w.insert("1.0", values.get(key, ""))
            elif kind == "jal":
                w = ttk.Entry(frm, width=35, font=FONT, justify="right")
                g = values.get(key, "")
                w.insert(0, J.greg_to_jal_str(g) if g and "-" in str(g) else (g or J.jal_today_latin()))
                # دکمه امروز کنارش
                b = ttk.Button(frm, text="امروز", width=7, command=lambda e=w: (e.delete(0, "end"), e.insert(0, J.jal_today_latin())))
                b.grid(row=i, column=0, padx=(0, 2))
                # نکته: ستون‌بندی
                w.grid(row=i, column=1, padx=6, pady=5, sticky="ew")
                self.entries[key] = (w, kind)
                # راهنما
                continue
            else:
                w = ttk.Entry(frm, width=35, font=FONT, justify="right")
                w.insert(0, str(values.get(key, "")))
            w.grid(row=i, column=1, padx=6, pady=5, sticky="ew")
            self.entries[key] = (w, kind)
        btns = ttk.Frame(frm)
        btns.grid(row=len(fields), column=0, columnspan=2, pady=10)
        ttk.Button(btns, text="ذخیره ✅", command=self.ok).pack(side="right", padx=5)
        ttk.Button(btns, text="انصراف", command=self.destroy).pack(side="right")
        self.grab_set()
        self.transient(parent)
        self.wait_visibility()
    def ok(self):
        out = {}
        for k, (w, kind) in self.entries.items():
            if kind == "text":
                out[k] = w.get("1.0", "end").strip()
            else:
                out[k] = w.get().strip()
                if kind == "jal":
                    g = J.norm_date(out[k])
                    if out[k] and not g:
                        messagebox.showwarning("تاریخ", f"تاریخ «{out[k]}» معتبر نیست. قالب شمسی: 1403/12/20")
                        return
                    out[k] = g
        self.result = out
        self.destroy()

# ---------------- main app ----------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        DB.init_db()
        # ورود کاربر
        self.withdraw()
        dlg = LoginDialog(self)
        self.wait_window(dlg)
        if not dlg.result:
            self.destroy()
            return
        self.current_user = dlg.result
        self.deiconify()
        self.title(f"{APP} | {APP_FA}")
        self.geometry("1180x720")
        try:
            self.state("zoomed")
        except Exception:
            pass
        self._build_header()
        self._build_tabs()
        self.refresh_all()

    def _build_header(self):
        h = ttk.Frame(self, padding=8)
        h.pack(fill="x")
        # لوگو
        try:
            from tkinter import PhotoImage
            # نمایش لوگو با PIL اگر موجود باشد
            try:
                from PIL import Image, ImageTk
                im = Image.open(LOGO)
                im.thumbnail((56, 56))
                self._logo = ImageTk.PhotoImage(im)
                tk.Label(h, image=self._logo).pack(side="right", padx=8)
            except Exception:
                pass
        except Exception:
            pass
        tk.Label(h, text=APP, font=("Tahoma", 12, "bold"), fg="#0f172a").pack(side="right")
        tk.Label(h, text="  |  " + APP_FA, font=FONT, fg="#475569").pack(side="right")
        self.lbl_date = tk.Label(h, text="", font=FONT_B, fg="#0d6efd", bg="#eef2ff", padx=10, pady=4)
        self.lbl_date.pack(side="left", padx=6)
        tk.Button(h, text="خروجی کامل اکسل 📗", bg="#16a34a", fg="white", font=FONT_B, command=self.export_full).pack(side="left", padx=4)
        tk.Button(h, text="+ دستورکار سریع", bg="#0d6efd", fg="white", font=FONT_B, command=self.quick_order).pack(side="left", padx=4)
        self.lbl_user = tk.Label(h, text="", font=FONT, fg="#0f172a", bg="#fef3c7", padx=8, pady=4)
        self.lbl_user.pack(side="left", padx=6)
        tk.Button(h, text="خروج/تعویض کاربر", font=FONT, command=self.switch_user).pack(side="left", padx=4)
        self.lbl_date.config(text="امروز: " + J.jal_today_fa())
        self.lbl_user.config(text=f"👤 {self.current_user.get('name','')} ({self.current_user.get('role','')})")

    def can(self, what):
        role = (self.current_user or {}).get("role", "مدیر")
        return PERMS.get(role, PERMS["مدیر"]).get(what, True)

    def need(self, what):
        if not self.can(what):
            messagebox.showwarning("دسترسی", f"نقش «{self.current_user.get('role')}» اجازه این کار را ندارد")
            return False
        return True

    def switch_user(self):
        dlg = LoginDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            self.current_user = dlg.result
            self.lbl_user.config(text=f"👤 {self.current_user.get('name','')} ({self.current_user.get('role','')})")
            messagebox.showinfo("کاربر", f"وارد شدید: {self.current_user.get('name')}")

    def _build_tabs(self):
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=4)
        self.tab_dash = ttk.Frame(self.nb, padding=10)
        self.tab_eq = ttk.Frame(self.nb, padding=10)
        self.tab_plan = ttk.Frame(self.nb, padding=10)
        self.tab_ord = ttk.Frame(self.nb, padding=10)
        self.tab_part = ttk.Frame(self.nb, padding=10)
        self.tab_due = ttk.Frame(self.nb, padding=10)
        self.tab_rep = ttk.Frame(self.nb, padding=10)
        self.tab_user = ttk.Frame(self.nb, padding=10)
        self.tab_set = ttk.Frame(self.nb, padding=10)
        for t, txt in [(self.tab_dash, "📊 داشبورد"), (self.tab_eq, "🏭 تجهیزات"),
                       (self.tab_plan, "🔁 برنامه‌های PM"), (self.tab_ord, "🧾 دستورکارها"),
                       (self.tab_part, "🔩 قطعات یدکی"), (self.tab_due, "⏰ سررسیدها"),
                       (self.tab_rep, "📈 گزارش‌ها"), (self.tab_user, "👥 کاربران"),
                       (self.tab_set, "⚙️ تنظیمات")]:
            self.nb.add(t, text=txt)
        self._build_dash()
        self._build_eq()
        self._build_plan()
        self._build_ord()
        self._build_part()
        self._build_due()
        self._build_rep()
        self._build_user()
        self._build_set()

    # ---------- helpers ----------
    def tree(self, parent, cols):
        f = ttk.Frame(parent)
        f.pack(fill="both", expand=True)
        tv = ttk.Treeview(f, columns=cols, show="headings", height=14)
        for c in cols:
            tv.heading(c, text=c)
            tv.column(c, width=130, anchor="center")
        vs = ttk.Scrollbar(f, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=vs.set)
        tv.pack(side="right", fill="both", expand=True)
        vs.pack(side="left", fill="y")
        return tv

    # ---------- dashboard ----------
    def _build_dash(self):
        self.kpi_var = tk.StringVar()
        tk.Label(self.tab_dash, textvariable=self.kpi_var, font=("Tahoma", 11, "bold"), fg="#0f172a", justify="right").pack(anchor="e", pady=4)
        self.dash_lists = tk.Text(self.tab_dash, height=22, font=FONT)
        self.dash_lists.pack(fill="both", expand=True)

    def refresh_dash(self):
        con = DB.connect()
        n_eq = con.execute("SELECT COUNT(*) c FROM equip").fetchone()["c"]
        n_open = con.execute("SELECT COUNT(*) c FROM orders WHERE status!='بسته' AND status!='انجام شد'").fetchone()["c"]
        n_parts_low = len([r for r in con.execute("SELECT stock,min_stock FROM parts") if (r["stock"] or 0) <= (r["min_stock"] or 0)])
        plans = con.execute("SELECT * FROM plans WHERE active=1").fetchall()
        over = week = 0
        over_t, week_t = [], []
        mp = equip_map()
        for p in plans:
            d = next_due(p["last_done"], p["freq_days"])
            n = J.days_left(d)
            label = f'{p["title"]} | {mp.get(p["equip_id"], "")} | سررسید: {J.greg_to_jal_str(d)}'
            if n < 0:
                over += 1
                over_t.append(f"🔴 {label} ({fa_num(-n)} روز گذشته)")
            elif n <= 7:
                week += 1
                week_t.append(f"🟠 {label} ({fa_num(n)} روز مانده)")
        last = con.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 8").fetchall()
        con.close()
        rate = 0
        if plans:
            rate = int(100 * (len(plans) - over) / max(1, len(plans)))
        self.kpi_var.set(f"تجهیزات: {fa_num(n_eq)}   |   دستورکار باز: {fa_num(n_open)}   |   عقب‌افتاده: {fa_num(over)}   |   سررسید ۷ روز: {fa_num(week)}   |   نرخ انجام PM: {fa_num(rate)}٪   |   قطعات کم‌موجودی: {fa_num(n_parts_low)}")
        t = "— عقب‌افتاده‌ها —\n" + ("\n".join(over_t) if over_t else "✅ مورد عقب‌افتاده نیست") + "\n\n— سررسید هفته آینده —\n" + ("\n".join(week_t) if week_t else "—") + "\n\n— آخرین دستورکارها —\n"
        for o in last:
            t += f'• {o["code"]} | {o["title"]} | {o["status"]} | {J.greg_to_jal_str(o["due_date"])}\n'
        self.dash_lists.delete("1.0", "end")
        self.dash_lists.insert("1.0", t)

    # ---------- equip ----------
    def _build_eq(self):
        tb = ttk.Frame(self.tab_eq)
        tb.pack(fill="x")
        self.eq_q = ttk.Entry(tb, width=30, font=FONT, justify="right")
        self.eq_q.pack(side="right", padx=4)
        self.eq_q.insert(0, "جستجو...")
        self.eq_q.bind("<KeyRelease>", lambda e: self.refresh_eq())
        ttk.Button(tb, text="➕ تجهیز جدید", command=self.add_eq).pack(side="right", padx=4)
        ttk.Button(tb, text="✏️ ویرایش", command=self.edit_eq).pack(side="right", padx=4)
        ttk.Button(tb, text="🗑️ حذف", command=self.del_eq).pack(side="right", padx=4)
        ttk.Button(tb, text="📗 اکسل (شمسی)", command=self.export_eq).pack(side="left", padx=4)
        self.tv_eq = self.tree(self.tab_eq, ["کد", "نام", "دسته", "محل", "حیاتی", "وضعیت", "نصب (شمسی)", "id"])
        self.tv_eq.column("id", width=0, stretch=False)

    def refresh_eq(self):
        q = self.eq_q.get().strip()
        if q == "جستجو...":
            q = ""
        con = DB.connect()
        rows = con.execute("SELECT * FROM equip ORDER BY id DESC").fetchall()
        con.close()
        self.tv_eq.delete(*self.tv_eq.get_children())
        for r in rows:
            if q and q not in (str(r["name"]) + str(r["code"])):
                continue
            self.tv_eq.insert("", "end", values=[r["code"], r["name"], r["category"], r["location"], r["criticality"], r["status"], J.greg_to_jal_str(r["install_date"]), r["id"]])

    def add_eq(self):
        if not self.need("equip"):
            return
        f = [("code", "کد تجهیز", "entry", None), ("name", "نام تجهیز", "entry", None),
             ("category", "دسته", "combo", ["تاسیسات", "برق", "مکانیک", "تهویه", "آسانسور", "دیگ بخار"]),
             ("location", "محل", "combo", ["موتورخانه", "سالن تولید", "انبار", "ساختمان اداری"]),
             ("criticality", "حساسیت", "combo", ["A - حیاتی", "B - مهم", "C - عادی"]),
             ("status", "وضعیت", "combo", ["سالم", "نیازمند سرویس", "خراب", "اسقاط"]),
             ("model", "مدل", "entry", None), ("serial", "سریال", "entry", None),
             ("install_date", "تاریخ نصب (شمسی)", "jal", None), ("description", "توضیح", "text", None)]
        d = Dialog(self, "تجهیز جدید", f)
        self.wait_window(d)
        if d.result:
            con = DB.connect()
            try:
                con.execute("INSERT INTO equip(code,name,category,location,criticality,status,model,serial,install_date,description) VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (d.result["code"], d.result["name"], d.result["category"], d.result["location"], d.result["criticality"], d.result["status"], d.result["model"], d.result["serial"], d.result["install_date"], d.result["description"]))
                con.commit()
            except Exception as e:
                messagebox.showerror("خطا", str(e))
            con.close()
            self.refresh_all()

    def _sel_eq(self):
        s = self.tv_eq.selection()
        if not s:
            messagebox.showinfo("انتخاب", "یک ردیف انتخاب کنید")
            return None
        return self.tv_eq.item(s[0])["values"]

    def edit_eq(self):
        v = self._sel_eq()
        if not v:
            return
        con = DB.connect()
        r = dict(con.execute("SELECT * FROM equip WHERE id=?", (v[-1],)).fetchone())
        con.close()
        f = [("code", "کد تجهیز", "entry", None), ("name", "نام تجهیز", "entry", None),
             ("category", "دسته", "entry", None), ("location", "محل", "entry", None),
             ("criticality", "حساسیت", "entry", None), ("status", "وضعیت", "combo", ["سالم", "نیازمند سرویس", "خراب", "اسقاط"]),
             ("model", "مدل", "entry", None), ("serial", "سریال", "entry", None),
             ("install_date", "تاریخ نصب (شمسی)", "jal", None), ("description", "توضیح", "text", None)]
        d = Dialog(self, "ویرایش تجهیز", f, r)
        self.wait_window(d)
        if d.result:
            con = DB.connect()
            con.execute("UPDATE equip SET code=?,name=?,category=?,location=?,criticality=?,status=?,model=?,serial=?,install_date=?,description=? WHERE id=?",
                        (d.result["code"], d.result["name"], d.result["category"], d.result["location"], d.result["criticality"], d.result["status"], d.result["model"], d.result["serial"], d.result["install_date"], d.result["description"], v[-1]))
            con.commit()
            con.close()
            self.refresh_all()

    def del_eq(self):
        if not self.need("delete"):
            return
        v = self._sel_eq()
        if not v:
            return
        if messagebox.askyesno("حذف", f"تجهیز {v[1]} حذف شود؟"):
            con = DB.connect()
            con.execute("DELETE FROM equip WHERE id=?", (v[-1],))
            con.commit()
            con.close()
            self.refresh_all()

    def export_eq(self):
        p = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")], initialfile="equip-jalali.xlsx")
        if not p:
            return
        con = DB.connect()
        rows = con.execute("SELECT * FROM equip").fetchall()
        con.close()
        XL.export_table_xlsx(p, "تجهیزات", ["کد", "نام", "دسته", "محل", "حیاتی", "وضعیت", "تاریخ نصب (شمسی)"],
                             [[r["code"], r["name"], r["category"], r["location"], r["criticality"], r["status"], J.greg_to_jal_str(r["install_date"])] for r in rows], LOGO)
        messagebox.showinfo("اکسل", "فایل اکسل با تاریخ شمسی ساخته شد ✅\n" + p)

    # ---------- plans ----------
    def _build_plan(self):
        tb = ttk.Frame(self.tab_plan)
        tb.pack(fill="x")
        ttk.Button(tb, text="➕ برنامه PM", command=self.add_plan).pack(side="right", padx=4)
        ttk.Button(tb, text="✅ ثبت انجام", command=self.done_plan).pack(side="right", padx=4)
        ttk.Button(tb, text="🖨️ چاپ چک‌لیست", command=self.print_checklist).pack(side="right", padx=4)
        ttk.Button(tb, text="📗 اکسل چک‌لیست", command=self.export_checklist).pack(side="right", padx=4)
        ttk.Button(tb, text="🗑️ حذف", command=self.del_plan).pack(side="right", padx=4)
        ttk.Button(tb, text="⚙️ ساخت خودکار سررسیدها", command=self.auto_orders).pack(side="right", padx=4)
        ttk.Button(tb, text="📗 اکسل (شمسی)", command=self.export_plan).pack(side="left", padx=4)
        self.tv_plan = self.tree(self.tab_plan, ["تجهیز", "عنوان", "دوره", "مسئول", "آخرین (شمسی)", "بعدی (شمسی)", "وضعیت", "id"])

    def refresh_plan(self):
        con = DB.connect()
        rows = con.execute("SELECT * FROM plans ORDER BY id DESC").fetchall()
        con.close()
        mp = equip_map()
        self.tv_plan.delete(*self.tv_plan.get_children())
        for r in rows:
            nxt = next_due(r["last_done"], r["freq_days"])
            n = J.days_left(nxt)
            st = "عقب‌افتاده 🔴" if n < 0 else ("نزدیک 🟠" if n <= 7 else "سالم 🟢")
            self.tv_plan.insert("", "end", values=[mp.get(r["equip_id"], ""), r["title"], fa_num(r["freq_days"]), r["assignee"], J.greg_to_jal_str(r["last_done"]), J.greg_to_jal_str(nxt), st, r["id"]])

    def add_plan(self):
        if not self.need("plan"):
            return
        con = DB.connect()
        eqs = con.execute("SELECT id, code, name FROM equip").fetchall()
        con.close()
        if not eqs:
            messagebox.showinfo("تجهیز", "اول تجهیز ثبت کنید")
            return
        # انتخاب تجهیز
        sel = tk.Toplevel(self)
        sel.title("انتخاب تجهیز")
        lb = tk.Listbox(sel, width=50, font=FONT, justify="right")
        mp = {}
        for e in eqs:
            s = f'{e["name"]} ({e["code"]})'
            lb.insert("end", s)
            mp[s] = e["id"]
        lb.pack(padx=10, pady=10)
        def go():
            if not lb.curselection():
                return
            eid = mp[lb.get(lb.curselection()[0])]
            sel.destroy()
            f = [("title", "عنوان سرویس", "entry", None), ("freq_days", "دوره (روز)", "entry", None),
                 ("assignee", "مسئول", "entry", None), ("last_done", "آخرین انجام (شمسی)", "jal", None),
                 ("tasks", "وظایف (هر خط یکی)", "text", None), ("instructions", "دستورالعمل", "text", None)]
            d = Dialog(self, "برنامه PM جدید", f, {"freq_days": "30", "last_done": J.today_greg()})
            self.wait_window(d)
            if d.result:
                con2 = DB.connect()
                con2.execute("INSERT INTO plans(equip_id,title,freq_days,assignee,last_done,tasks,instructions,active) VALUES(?,?,?,?,?,?,?,1)",
                             (eid, d.result["title"], int(d.result["freq_days"] or 30), d.result["assignee"], d.result["last_done"], d.result["tasks"], d.result["instructions"]))
                con2.commit()
                con2.close()
                self.refresh_all()
        ttk.Button(sel, text="ادامه", command=go).pack(pady=6)
    def _sel_plan(self):
        s = self.tv_plan.selection()
        if not s:
            messagebox.showinfo("انتخاب", "یک ردیف انتخاب کنید")
            return None
        return self.tv_plan.item(s[0])["values"]
    def done_plan(self):
        v = self._sel_plan()
        if not v:
            return
        con = DB.connect()
        con.execute("UPDATE plans SET last_done=? WHERE id=?", (J.today_greg(), v[-1]))
        # ساخت دستورکار انجام‌شده هم ثبت شود؟
        con.commit()
        con.close()
        messagebox.showinfo("PM", "انجام امروز (شمسی: " + J.jal_today_fa() + ") ثبت شد ✅")
        self.refresh_all()
    def _plan_row(self, pid):
        con = DB.connect()
        r = con.execute("SELECT * FROM plans WHERE id=?", (pid,)).fetchone()
        con.close()
        return dict(r) if r else None

    def print_checklist(self):
        v = self._sel_plan()
        if not v:
            return
        plan = self._plan_row(v[-1])
        if not plan:
            return
        mp = equip_map()
        path = filedialog.asksaveasfilename(defaultextension=".html", filetypes=[("HTML", "*.html")], initialfile=f"checklist-{plan['id']}.html")
        if not path:
            path = os.path.join(BASE, f"checklist-{plan['id']}.html")
        CL.build_checklist_html(path, LOGO, plan, mp.get(plan['equip_id'], ''), J.greg_to_jal_str(plan.get('last_done')), J.greg_to_jal_str(next_due(plan.get('last_done'), plan.get('freq_days'))), J.jal_today_fa())
        CL.open_html(path)
        messagebox.showinfo("چک‌لیست", f"چک‌لیست با لوگو ساخته شد ✅\n{path}\nدکمه چاپ داخل صفحه را بزنید")

    def export_checklist(self):
        v = self._sel_plan()
        if not v:
            return
        plan = self._plan_row(v[-1])
        if not plan:
            return
        p = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")], initialfile=f"checklist-{plan['id']}-jalali.xlsx")
        if not p:
            return
        mp = equip_map()
        tasks = [t.strip() for t in (plan.get('tasks') or '').splitlines() if t.strip()] or ["بازدید کلی"]
        rows = [[i, t, "☐ سالم / ☐ نیاز به اقدام", ""] for i, t in enumerate(tasks, 1)]
        info = [["تجهیز", mp.get(plan['equip_id'], '')], ["عنوان", plan.get('title', '')], ["آخرین انجام (شمسی)", J.greg_to_jal_str(plan.get('last_done'))], ["سررسید (شمسی)", J.greg_to_jal_str(next_due(plan.get('last_done'), plan.get('freq_days')))], ["مسئول", plan.get('assignee', '')], ["دستورالعمل", plan.get('instructions', '')]]
        XL.export_table_xlsx(p, "چک‌لیست PM", ["ردیف", "شرح فعالیت", "نتیجه", "توضیح"], rows, LOGO)
        messagebox.showinfo("اکسل", "چک‌لیست ساخته شد ✅\n" + p)

    def del_plan(self):
        if not self.need("delete"):
            return
        v = self._sel_plan()
        if not v:
            return
        if messagebox.askyesno("حذف", "حذف شود؟"):
            con = DB.connect()
            con.execute("DELETE FROM plans WHERE id=?", (v[-1],))
            con.commit()
            con.close()
            self.refresh_all()
    def auto_orders(self):
        con = DB.connect()
        plans = con.execute("SELECT * FROM plans WHERE active=1").fetchall()
        mp = {r["id"]: dict(r) for r in con.execute("SELECT * FROM equip")}
        made = 0
        import random
        for p in plans:
            nxt = next_due(p["last_done"], p["freq_days"])
            if J.days_left(nxt) <= 7:
                code = f"WO-{5000 + int(date.today().strftime('%j')) + made + int(p['id'])}"
                try:
                    con.execute("INSERT INTO orders(code,equip_id,plan_id,title,priority,status,assignee,request_date,due_date,description) VALUES(?,?,?,?,?,?,?,?,?,?)",
                                (code, p["equip_id"], p["id"], "سرویس دوره‌ای: " + p["title"], "متوسط", "باز", p["assignee"], J.today_greg(), nxt, p["tasks"] or ""))
                    made += 1
                except Exception:
                    pass
        con.commit()
        con.close()
        messagebox.showinfo("خودکار", f"{fa_num(made)} دستورکار از سررسیدها ساخته شد ✅")
        self.refresh_all()
    def export_plan(self):
        p = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")], initialfile="plans-jalali.xlsx")
        if not p:
            return
        vals = [self.tv_plan.item(i)["values"][:-1] for i in self.tv_plan.get_children()]
        XL.export_table_xlsx(p, "برنامه‌های PM", ["تجهیز", "عنوان", "دوره", "مسئول", "آخرین (شمسی)", "بعدی (شمسی)", "وضعیت"], vals, LOGO)
        messagebox.showinfo("اکسل", "ساخته شد ✅\n" + p)

    # ---------- orders ----------
    def _build_ord(self):
        tb = ttk.Frame(self.tab_ord)
        tb.pack(fill="x")
        self.ord_q = ttk.Combobox(tb, values=["همه", "باز", "در حال انجام", "انجام شد", "بسته"], width=14, font=FONT, justify="right")
        self.ord_q.set("همه")
        self.ord_q.pack(side="right", padx=4)
        self.ord_q.bind("<<ComboboxSelected>>", lambda e: self.refresh_ord())
        ttk.Button(tb, text="➕ دستورکار", command=self.add_order).pack(side="right", padx=4)
        ttk.Button(tb, text="✏️ ویرایش / بستن", command=self.edit_order).pack(side="right", padx=4)
        ttk.Button(tb, text="🗑️ حذف", command=self.del_order).pack(side="right", padx=4)
        ttk.Button(tb, text="📗 اکسل (شمسی)", command=self.export_ord).pack(side="left", padx=4)
        self.tv_ord = self.tree(self.tab_ord, ["کد", "تجهیز", "عنوان", "اولویت", "وضعیت", "تکنسین", "سررسید (شمسی)", "هزینه", "id"])

    def refresh_ord(self):
        f = self.ord_q.get()
        con = DB.connect()
        rows = con.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        con.close()
        mp = equip_map()
        self.tv_ord.delete(*self.tv_ord.get_children())
        for r in rows:
            if f != "همه" and r["status"] != f:
                continue
            self.tv_ord.insert("", "end", values=[r["code"], mp.get(r["equip_id"], ""), r["title"], r["priority"], r["status"], r["assignee"], J.greg_to_jal_str(r["due_date"]), fa_num(r["cost"] or 0), r["id"]])

    def add_order(self):
        if not self.need("order"):
            return
        con = DB.connect()
        eqs = con.execute("SELECT id, code, name FROM equip").fetchall()
        con.close()
        if not eqs:
            messagebox.showinfo("تجهیز", "اول تجهیز ثبت کنید")
            return
        mp = {f'{e["name"]} ({e["code"]})': e["id"] for e in eqs}
        f = [("equip", "تجهیز", "combo", list(mp.keys())), ("title", "عنوان خرابی / سرویس", "entry", None),
             ("priority", "اولویت", "combo", ["کم", "متوسط", "زیاد", "فوری"]),
             ("assignee", "تکنسین", "entry", None), ("due_date", "سررسید (شمسی)", "jal", None),
             ("description", "شرح", "text", None), ("cost", "هزینه (تومان)", "entry", None)]
        d = Dialog(self, "دستورکار جدید", f, {"due_date": J.today_greg(), "priority": "متوسط", "cost": "0"})
        self.wait_window(d)
        if d.result:
            import time
            code = f"WO-{int(time.time()) % 100000 + 5000}"
            con2 = DB.connect()
            con2.execute("INSERT INTO orders(code,equip_id,title,priority,status,assignee,request_date,due_date,description,cost) VALUES(?,?,?,?,?,?,?,?,?,?)",
                         (code, mp.get(d.result["equip"]), d.result["title"], d.result["priority"], "باز", d.result["assignee"], J.today_greg(), d.result["due_date"], d.result["description"], int(str(d.result["cost"] or 0).replace(",", "") or 0)))
            con2.commit()
            con2.close()
            self.refresh_all()

    def quick_order(self):
        self.nb.select(self.tab_ord)
        self.add_order()

    def edit_order(self):
        s = self.tv_ord.selection()
        if not s:
            messagebox.showinfo("انتخاب", "یک ردیف انتخاب کنید")
            return
        oid = self.tv_ord.item(s[0])["values"][-1]
        con = DB.connect()
        r = dict(con.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone())
        con.close()
        f = [("title", "عنوان", "entry", None), ("priority", "اولویت", "combo", ["کم", "متوسط", "زیاد", "فوری"]),
             ("status", "وضعیت", "combo", ["باز", "در حال انجام", "انجام شد", "بسته"]),
             ("assignee", "تکنسین", "entry", None), ("due_date", "سررسید (شمسی)", "jal", None),
             ("done_date", "تاریخ انجام (شمسی)", "jal", None), ("action_taken", "اقدام انجام‌شده", "text", None),
             ("cost", "هزینه", "entry", None)]
        d = Dialog(self, "ویرایش دستورکار " + r["code"], f, r)
        self.wait_window(d)
        if d.result:
            if d.result["status"] in ("انجام شد", "بسته") and not d.result.get("done_date"):
                d.result["done_date"] = J.today_greg()
            con2 = DB.connect()
            con2.execute("UPDATE orders SET title=?,priority=?,status=?,assignee=?,due_date=?,done_date=?,action_taken=?,cost=? WHERE id=?",
                         (d.result["title"], d.result["priority"], d.result["status"], d.result["assignee"], d.result["due_date"], d.result.get("done_date", ""), d.result["action_taken"], int(str(d.result["cost"] or 0).replace(",", "") or 0), oid))
            con2.commit()
            con2.close()
            self.refresh_all()

    def del_order(self):
        s = self.tv_ord.selection()
        if not s:
            return
        oid = self.tv_ord.item(s[0])["values"][-1]
        if messagebox.askyesno("حذف", "حذف شود؟"):
            con = DB.connect()
            con.execute("DELETE FROM orders WHERE id=?", (oid,))
            con.commit()
            con.close()
            self.refresh_all()

    def export_ord(self):
        p = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")], initialfile="orders-jalali.xlsx")
        if not p:
            return
        vals = [self.tv_ord.item(i)["values"][:-1] for i in self.tv_ord.get_children()]
        XL.export_table_xlsx(p, "دستورکارها", ["کد", "تجهیز", "عنوان", "اولویت", "وضعیت", "تکنسین", "سررسید (شمسی)", "هزینه"], vals, LOGO)
        messagebox.showinfo("اکسل", "ساخته شد ✅\n" + p)

    # ---------- parts ----------
    def _build_part(self):
        tb = ttk.Frame(self.tab_part)
        tb.pack(fill="x")
        ttk.Button(tb, text="➕ قطعه", command=self.add_part).pack(side="right", padx=4)
        ttk.Button(tb, text="✏️ ویرایش", command=self.edit_part).pack(side="right", padx=4)
        ttk.Button(tb, text="📦 ورود/خروج", command=self.adj_part).pack(side="right", padx=4)
        ttk.Button(tb, text="📗 اکسل (شمسی)", command=self.export_part).pack(side="left", padx=4)
        self.lbl_low = tk.Label(self.tab_part, text="", font=FONT_B, fg="#dc2626")
        self.lbl_low.pack(anchor="e")
        self.tv_part = self.tree(self.tab_part, ["کد", "نام", "واحد", "موجودی", "حد", "قیمت", "وضعیت", "id"])

    def refresh_part(self):
        con = DB.connect()
        rows = con.execute("SELECT * FROM parts ORDER BY id DESC").fetchall()
        con.close()
        low = [r for r in rows if (r["stock"] or 0) <= (r["min_stock"] or 0)]
        self.lbl_low.config(text=f"⚠️ {fa_num(len(low))} قلم زیر حد سفارش" if low else "✅ موجودی همه قطعات کافی است")
        self.tv_part.delete(*self.tv_part.get_children())
        for r in rows:
            st = "نیاز به سفارش 🔴" if (r["stock"] or 0) <= (r["min_stock"] or 0) else "موجود 🟢"
            self.tv_part.insert("", "end", values=[r["code"], r["name"], r["unit"], fa_num(r["stock"]), fa_num(r["min_stock"]), fa_num(r["price"]), st, r["id"]])

    def add_part(self):
        if not self.need("part"):
            return
        f = [("code", "کد", "entry", None), ("name", "نام قطعه", "entry", None), ("unit", "واحد", "combo", ["عدد", "متر", "لیتر", "کیلو", "حلقه", "بسته"]),
             ("stock", "موجودی", "entry", None), ("min_stock", "حد سفارش", "entry", None), ("price", "قیمت", "entry", None), ("location", "قفسه/انبار", "entry", None)]
        d = Dialog(self, "قطعه جدید", f, {"unit": "عدد", "stock": "0", "min_stock": "0", "price": "0"})
        self.wait_window(d)
        if d.result:
            con = DB.connect()
            try:
                con.execute("INSERT INTO parts(code,name,unit,stock,min_stock,price,location) VALUES(?,?,?,?,?,?,?)",
                            (d.result["code"], d.result["name"], d.result["unit"], float(d.result["stock"] or 0), float(d.result["min_stock"] or 0), int(str(d.result["price"] or 0).replace(",", "") or 0), d.result["location"]))
                con.commit()
            except Exception as e:
                messagebox.showerror("خطا", str(e))
            con.close()
            self.refresh_all()

    def edit_part(self):
        s = self.tv_part.selection()
        if not s:
            return
        pid = self.tv_part.item(s[0])["values"][-1]
        con = DB.connect()
        r = dict(con.execute("SELECT * FROM parts WHERE id=?", (pid,)).fetchone())
        con.close()
        f = [("code", "کد", "entry", None), ("name", "نام", "entry", None), ("unit", "واحد", "entry", None),
             ("stock", "موجودی", "entry", None), ("min_stock", "حد سفارش", "entry", None), ("price", "قیمت", "entry", None), ("location", "قفسه", "entry", None)]
        d = Dialog(self, "ویرایش قطعه", f, r)
        self.wait_window(d)
        if d.result:
            con2 = DB.connect()
            con2.execute("UPDATE parts SET code=?,name=?,unit=?,stock=?,min_stock=?,price=?,location=? WHERE id=?",
                         (d.result["code"], d.result["name"], d.result["unit"], float(d.result["stock"] or 0), float(d.result["min_stock"] or 0), int(str(d.result["price"] or 0).replace(",", "") or 0), d.result["location"], pid))
            con2.commit()
            con2.close()
            self.refresh_all()

    def adj_part(self):
        s = self.tv_part.selection()
        if not s:
            return
        pid = self.tv_part.item(s[0])["values"][-1]
        f = [("qty", "مقدار (+ ورود / − خروج)", "entry", None)]
        d = Dialog(self, "ورود/خروج انبار", f, {"qty": "1"})
        self.wait_window(d)
        if d.result:
            try:
                q = float(d.result["qty"] or 0)
            except Exception:
                q = 0
            con = DB.connect()
            con.execute("UPDATE parts SET stock=stock+? WHERE id=?", (q, pid))
            con.commit()
            con.close()
            self.refresh_all()

    def export_part(self):
        p = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")], initialfile="parts.xlsx")
        if not p:
            return
        vals = [self.tv_part.item(i)["values"][:-1] for i in self.tv_part.get_children()]
        XL.export_table_xlsx(p, "قطعات یدکی", ["کد", "نام", "واحد", "موجودی", "حد", "قیمت", "وضعیت"], vals, LOGO)
        messagebox.showinfo("اکسل", "ساخته شد ✅\n" + p)

    # ---------- due ----------
    def _build_due(self):
        self.tv_due = self.tree(self.tab_due, ["تجهیز", "برنامه", "سررسید (شمسی)", "مانده", "مسئول"])
    def refresh_due(self):
        con = DB.connect()
        plans = con.execute("SELECT * FROM plans WHERE active=1").fetchall()
        con.close()
        mp = equip_map()
        rows = []
        for p in plans:
            nxt = next_due(p["last_done"], p["freq_days"])
            rows.append((nxt, mp.get(p["equip_id"], ""), p["title"], J.days_left(nxt), p["assignee"]))
        rows.sort()
        self.tv_due.delete(*self.tv_due.get_children())
        for nxt, eq, ti, n, a in rows:
            s = f"{fa_num(-n)} روز گذشته 🔴" if n < 0 else ("امروز 🔴" if n == 0 else (f"{fa_num(n)} روز مانده 🟠" if n <= 7 else f"{fa_num(n)} روز مانده 🟢"))
            self.tv_due.insert("", "end", values=[eq, ti, J.greg_to_jal_str(nxt), s, a])

    # ---------- reports ----------
    def _build_rep(self):
        tb = ttk.Frame(self.tab_rep)
        tb.pack(fill="x")
        ttk.Button(tb, text="📗 خروجی کامل اکسل (شمسی)", command=self.export_full).pack(side="right", padx=4)
        ttk.Button(tb, text="📗 اکسل دستورکارها", command=self.export_ord).pack(side="right", padx=4)
        self.txt_rep = tk.Text(self.tab_rep, font=FONT, height=22)
        self.txt_rep.pack(fill="both", expand=True)
    def refresh_rep(self):
        con = DB.connect()
        n_eq = con.execute("SELECT COUNT(*) c FROM equip").fetchone()["c"]
        n_ord = con.execute("SELECT COUNT(*) c FROM orders").fetchone()["c"]
        tot = con.execute("SELECT SUM(cost) s FROM orders").fetchone()["s"] or 0
        by_st = con.execute("SELECT status, COUNT(*) c FROM orders GROUP BY status").fetchall()
        con.close()
        t = f"{APP}\n{APP_FA}\nتاریخ گزارش: {J.jal_today_fa()}\n\nتجهیزات: {fa_num(n_eq)} | دستورکارها: {fa_num(n_ord)} | جمع هزینه: {fa_num(f'{tot:,}')} تومان\n\n— بر اساس وضعیت —\n"
        for r in by_st:
            t += f'• {r["status"]}: {fa_num(r["c"])}\n'
        self.txt_rep.delete("1.0", "end")
        self.txt_rep.insert("1.0", t)

    # ---------- users ----------
    def _build_user(self):
        tb = ttk.Frame(self.tab_user)
        tb.pack(fill="x")
        ttk.Button(tb, text="➕ کاربر", command=self.add_user).pack(side="right", padx=4)
        ttk.Button(tb, text="✏️ ویرایش", command=self.edit_user).pack(side="right", padx=4)
        ttk.Button(tb, text="🗑️ حذف", command=self.del_user).pack(side="right", padx=4)
        ttk.Label(tb, text="مدیر: همه | تکنسین: PM+دستورکار | اپراتور: دستورکار | انباردار: قطعات", font=("Tahoma", 8), foreground="gray").pack(side="left")
        self.tv_user = self.tree(self.tab_user, ["نام", "موبایل", "نقش", "نام کاربری", "id"])
    def refresh_user(self):
        con = DB.connect()
        rows = con.execute("SELECT * FROM users").fetchall()
        con.close()
        self.tv_user.delete(*self.tv_user.get_children())
        for r in rows:
            try:
                u = r["username"]
            except Exception:
                u = ""
            self.tv_user.insert("", "end", values=[r["name"], r["mobile"], r["role"], u, r["id"]])
    def add_user(self):
        if not self.need("user"):
            return
        f = [("name", "نام", "entry", None), ("mobile", "موبایل", "entry", None), ("role", "نقش", "combo", ["مدیر", "تکنسین", "اپراتور", "انباردار"]), ("username", "نام کاربری", "entry", None), ("password", "رمز عبور", "entry", None)]
        d = Dialog(self, "کاربر جدید", f, {"username": "", "password": "1234"})
        self.wait_window(d)
        if d.result:
            con = DB.connect()
            try:
                con.execute("INSERT INTO users(name,mobile,role,username,password) VALUES(?,?,?,?,?)", (d.result["name"], d.result["mobile"], d.result["role"], d.result["username"], d.result["password"]))
                con.commit()
            except Exception as e:
                messagebox.showerror("خطا", str(e))
            con.close()
            self.refresh_all()
    def edit_user(self):
        if not self.need("user"):
            return
        s = self.tv_user.selection()
        if not s:
            return
        pid = self.tv_user.item(s[0])["values"][-1]
        con = DB.connect()
        r = dict(con.execute("SELECT * FROM users WHERE id=?", (pid,)).fetchone())
        con.close()
        f = [("name", "نام", "entry", None), ("mobile", "موبایل", "entry", None), ("role", "نقش", "combo", ["مدیر", "تکنسین", "اپراتور", "انباردار"]), ("username", "نام کاربری", "entry", None), ("password", "رمز عبور", "entry", None)]
        d = Dialog(self, "ویرایش کاربر", f, r)
        self.wait_window(d)
        if d.result:
            con2 = DB.connect()
            con2.execute("UPDATE users SET name=?,mobile=?,role=?,username=?,password=? WHERE id=?", (d.result["name"], d.result["mobile"], d.result["role"], d.result["username"], d.result["password"], pid))
            con2.commit()
            con2.close()
            self.refresh_all()
    def del_user(self):
        if not self.need("user"):
            return
        s = self.tv_user.selection()
        if not s:
            return
        pid = self.tv_user.item(s[0])["values"][-1]
        con = DB.connect()
        con.execute("DELETE FROM users WHERE id=?", (pid,))
        con.commit()
        con.close()
        self.refresh_all()

    # ---------- settings ----------
    def _build_set(self):
        b = ttk.Frame(self.tab_set)
        b.pack(fill="x")
        ttk.Button(b, text="💾 پشتیبان JSON", command=self.backup).pack(side="right", padx=4)
        ttk.Button(b, text="📥 بازیابی JSON", command=self.restore).pack(side="right", padx=4)
        ttk.Button(b, text="🎁 داده نمونه", command=self.sample).pack(side="right", padx=4)
        ttk.Button(b, text="📗 خروجی کامل اکسل", command=self.export_full).pack(side="right", padx=4)
        # پیامک
        smsf = ttk.LabelFrame(self.tab_set, text="📲 یادآوری پیامکی (کاوه‌نگار)", padding=10)
        smsf.pack(fill="x", pady=8)
        self.e_sms_api = ttk.Entry(smsf, width=34, font=FONT, justify="left")
        self.e_sms_sender = ttk.Entry(smsf, width=18, font=FONT, justify="left")
        self.e_sms_admin = ttk.Entry(smsf, width=18, font=FONT, justify="left")
        self.e_sms_api.grid(row=0, column=0, padx=4)
        self.e_sms_sender.grid(row=0, column=2, padx=4)
        self.e_sms_admin.grid(row=0, column=4, padx=4)
        ttk.Label(smsf, text="کلید API", font=FONT).grid(row=0, column=1)
        ttk.Label(smsf, text="فرستنده", font=FONT).grid(row=0, column=3)
        ttk.Label(smsf, text="موبایل مدیر", font=FONT).grid(row=0, column=5)
        ttk.Button(smsf, text="💾 ذخیره", command=self.save_sms).grid(row=1, column=4, pady=6)
        ttk.Button(smsf, text="📤 تست پیامک", command=self.test_sms).grid(row=1, column=2, pady=6)
        ttk.Button(smsf, text="⏰ ارسال یادآوری سررسیدها", command=self.send_reminders).grid(row=1, column=0, pady=6)
        self.lbl_sms = ttk.Label(smsf, text="", font=FONT, foreground="green")
        self.lbl_sms.grid(row=2, column=0, columnspan=6)
        self.txt_set = tk.Text(self.tab_set, font=FONT, height=10)
        self.txt_set.pack(fill="both", expand=True, pady=8)
    def refresh_set(self):
        self.e_sms_api.delete(0, "end"); self.e_sms_api.insert(0, DB.get_setting("sms_api", ""))
        self.e_sms_sender.delete(0, "end"); self.e_sms_sender.insert(0, DB.get_setting("sms_sender", ""))
        self.e_sms_admin.delete(0, "end"); self.e_sms_admin.insert(0, DB.get_setting("sms_admin", ""))
        self.txt_set.delete("1.0", "end")
        self.txt_set.insert("1.0", f"{APP}\n{APP_FA}\n\nمسیر دیتابیس: {DB.db_path()}\nتاریخ امروز شمسی: {J.jal_today_fa()}\nکاربر فعلی: {self.current_user.get('name','')} ({self.current_user.get('role','')})\n\nسطح دسترسی:\n- مدیر: همه کارها + حذف + کاربران + تنظیمات\n- تکنسین: برنامه PM + دستورکار (بدون حذف)\n- اپراتور: فقط دستورکارها\n- انباردار: فقط قطعات\n\nراهنما:\n- همه تاریخ‌ها شمسی وارد و شمسی در اکسل خارج می‌شوند.\n- چک‌لیست PM را از تب برنامه‌ها چاپ کنید (HTML با لوگو، دکمه چاپ دارد).\n- برای پیامک، کلید کاوه‌نگار را وارد و ذخیره کنید.\n")
    def save_sms(self):
        if not self.need("settings"):
            return
        DB.set_setting("sms_api", self.e_sms_api.get().strip())
        DB.set_setting("sms_sender", self.e_sms_sender.get().strip())
        DB.set_setting("sms_admin", self.e_sms_admin.get().strip())
        self.lbl_sms.config(text="ذخیره شد ✅")
    def _collect_alerts(self):
        con = DB.connect()
        plans = con.execute("SELECT * FROM plans WHERE active=1").fetchall()
        parts = con.execute("SELECT * FROM parts").fetchall()
        con.close()
        mp = equip_map()
        over = []
        for p in plans:
            nxt = next_due(p['last_done'], p['freq_days'])
            n = J.days_left(nxt)
            if n <= 7:
                over.append(f"{p['title']} | {mp.get(p['equip_id'],'')} | سررسید {J.greg_to_jal_str(nxt)}")
        low = [f"{r['name']} ({r['code']}) موجودی {r['stock']}" for r in parts if (r['stock'] or 0) <= (r['min_stock'] or 0)]
        return over, low
    def test_sms(self):
        self.save_sms() if self.can("settings") else None
        api, snd, adm = self.e_sms_api.get().strip(), self.e_sms_sender.get().strip(), self.e_sms_admin.get().strip()
        if not api or not adm:
            messagebox.showwarning("پیامک", "کلید API و موبایل مدیر لازم است")
            return
        ok, txt = SMS.send_kavenegar(api, snd, adm, f"{APP_FA}\nتست اتصال ✅\n{ J.jal_today_fa()}")
        self.lbl_sms.config(text=("ارسال شد ✅ " if ok else "خطا: ") + txt[:200])
        messagebox.showinfo("پیامک", ("ارسال شد ✅" if ok else "خطا ❌") + "\n" + txt[:300])
    def send_reminders(self):
        api, snd, adm = self.e_sms_api.get().strip(), self.e_sms_sender.get().strip(), self.e_sms_admin.get().strip()
        if not api or not adm:
            messagebox.showwarning("پیامک", "اول تنظیمات پیامک را کامل کنید")
            return
        over, low = self._collect_alerts()
        if not over and not low:
            messagebox.showinfo("یادآوری", "مورد عقب‌افتاده‌ای نیست ✅")
            return
        msg = ""
        if over:
            msg += SMS.build_overdue_sms(APP_FA, over, J.jal_today_fa())
        if low:
            msg += ("\n" if msg else "") + SMS.build_lowstock_sms(APP_FA, low, J.jal_today_fa())
        ok, txt = SMS.send_kavenegar(api, snd, adm, msg)
        self.lbl_sms.config(text=("یادآوری ارسال شد ✅" if ok else "خطا: " + txt[:200]))
        messagebox.showinfo("یادآوری", ("ارسال شد ✅" if ok else "خطا ❌") + "\n" + msg[:500])
    def backup(self):
        p = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")], initialfile="pm-backup.json")
        if p:
            DB.backup_json(p)
            messagebox.showinfo("پشتیبان", "ذخیره شد ✅")
    def restore(self):
        p = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if p and messagebox.askyesno("بازیابی", "جایگزین شود؟"):
            DB.restore_json(p)
            self.refresh_all()
    def sample(self):
        if DB.seed_sample():
            messagebox.showinfo("نمونه", "داده نمونه اضافه شد ✅")
        else:
            messagebox.showinfo("نمونه", "داده از قبل وجود دارد")
        self.refresh_all()

    def export_full(self):
        p = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")], initialfile="PM-Full-Jalali.xlsx")
        if not p:
            return
        con = DB.connect()
        eq = [dict(r) for r in con.execute("SELECT * FROM equip")]
        plans = con.execute("SELECT * FROM plans").fetchall()
        ords = con.execute("SELECT * FROM orders").fetchall()
        parts = con.execute("SELECT * FROM parts").fetchall()
        con.close()
        mp = equip_map()
        plans_fmt = [[mp.get(r["equip_id"], ""), r["title"], fa_num(r["freq_days"]), r["assignee"], J.greg_to_jal_str(r["last_done"]), J.greg_to_jal_str(next_due(r["last_done"], r["freq_days"])), "فعال" if r["active"] else "غیرفعال"] for r in plans]
        orders_fmt = [[r["code"], mp.get(r["equip_id"], ""), r["title"], r["priority"], r["status"], r["assignee"], J.greg_to_jal_str(r["request_date"]), J.greg_to_jal_str(r["due_date"]), fa_num(r["cost"] or 0)] for r in ords]
        parts_fmt = [[r["code"], r["name"], r["unit"], fa_num(r["stock"]), fa_num(r["min_stock"]), fa_num(r["price"]), ("نیاز به سفارش" if (r["stock"] or 0) <= (r["min_stock"] or 0) else "موجود")] for r in parts]
        ok = XL.export_full(p, {"equip": eq, "plans_fmt": plans_fmt, "orders_fmt": orders_fmt, "parts_fmt": parts_fmt}, LOGO)
        messagebox.showinfo("اکسل", ("ساخته شد ✅\n" + p) if ok else "openpyxl نصب نیست؛ CSV ساخته شد")

    def refresh_all(self):
        self.refresh_dash()
        self.refresh_eq()
        self.refresh_plan()
        self.refresh_ord()
        self.refresh_part()
        self.refresh_due()
        self.refresh_rep()
        self.refresh_user()
        self.refresh_set()

if __name__ == "__main__":
    App().mainloop()
