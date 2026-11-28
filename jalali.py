# jalali.py — موتور纯 شمسی آفلاین (پورتی از نسخه اصلی v7، بدون نیاز به اینترنت)
# تمام تاریخ‌های داخلی دیتابیس میلادی ISO نگه داشته می‌شوند، نمایش و ورودی شمسی است.

def _div(a, b):
    # مثل ~~(a/b) در جاوااسکریپت: برش به سمت صفر، نه floor
    if b == 0:
        return 0
    q = abs(int(a)) // abs(int(b))
    if (a < 0) ^ (b < 0):
        q = -q
    return q

def _mod(a, b):
    return a - _div(a, b) * b

_BREAKS = [-61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181, 1210, 1635, 2060, 2097, 2192, 2262, 2324, 2394, 2456, 3178]

def jal_cal(jy):
    bl = len(_BREAKS)
    gy = jy + 621
    leap_j = -14
    jp = _BREAKS[0]
    jm = 0
    jump = 0
    leap = 0
    n = 0
    i = 0
    if jy < jp or jy >= _BREAKS[bl - 1]:
        raise ValueError("Invalid Jalaali year")
    for i in range(1, bl):
        jm = _BREAKS[i]
        jump = jm - jp
        if jy < jm:
            break
        leap_j = leap_j + _div(jump, 33) * 8 + _div(_mod(jump, 33), 4)
        jp = jm
    leap_j = leap_j + _div(jy - jp, 33) * 8 + _div(_mod(jy - jp, 33) + 3, 4)
    if _mod(jump, 33) == 4 and jump - i == 4:
        leap_j += 1
    leap_g = _div(gy, 4) - _div((_div(gy, 100) + 1) * 3, 4) - 150
    march = 20 + leap_j - leap_g
    if jump - i < 6:
        n = jy - jp + _div(_mod(jump + 4, 33) * 5, 33)
    else:
        n = jy - jp + _div(_mod(jump + 4, 33) * 5 + 6, 33)
    leap = _mod(_mod(n + 1, 33) - 1, 4)
    if leap == -1:
        leap = 4
    return {"leap": leap, "gy": gy, "march": march}

def g2d(gy, gm, gd):
    d = _div((gy + _div(gm - 8, 6) + 100100) * 1461, 4) + _div(153 * _mod(gm + 9, 12) + 2, 5) + gd - 34840408
    d = d - _div(_div(gy + 100100 + _div(gm - 8, 6), 100) * 3, 4) + 752
    return d

def d2g(jdn):
    # نسخه صحیح (باگ نسخه اصلی: gd یک روز عقب بود) — gd = mod(i,153)//5 + 1
    j = 4 * jdn + 139361631
    j = j + _div(_div(4 * jdn + 183187720, 146097) * 3, 4) * 4 - 3908
    i = _div(_mod(j, 1461), 4) * 5 + 308
    gd = _div(_mod(i, 153), 5) + 1
    gm = _mod(_div(i, 153), 12) + 1
    gy = _div(j, 1461) - 100100 + _div(8 - gm, 6)
    return (gy, gm, gd)

def j2d(jy, jm, jd):
    r = jal_cal(jy)
    return g2d(r["gy"], 3, r["march"]) + (jm - 1) * 31 - _div(jm, 7) * (jm - 7) + jd - 1

def d2j(jdn):
    gy, gm, gd = d2g(jdn)
    jy = gy - 621
    r = jal_cal(jy)
    jdn1f = g2d(gy, 3, r["march"])
    jd = jm = 1
    k = jdn - jdn1f
    if k >= 0:
        if k <= 185:
            jm = 1 + _div(k, 31)
            jd = _mod(k, 31) + 1
            return (jy, jm, jd)
        else:
            k -= 186
    else:
        jy -= 1
        k += 179
        if r["leap"] == 1:
            k += 1
    jm = 7 + _div(k, 30)
    jd = _mod(k, 30) + 1
    return (jy, jm, jd)

def to_jalaali(gy, gm, gd):
    return d2j(g2d(gy, gm, gd))

def to_gregorian(jy, jm, jd):
    return d2g(j2d(jy, jm, jd))

def pad2(n):
    return f"{int(n):02d}"

FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
def fa_digits(s):
    return str(s).translate(str.maketrans("0123456789", FA_DIGITS))

def en_digits(s):
    if s is None:
        return ""
    s = str(s)
    for i, ch in enumerate(FA_DIGITS):
        s = s.replace(ch, str(i))
    s = s.replace("٠", "0").replace("١", "1").replace("٢", "2").replace("٣", "3").replace("٤", "4")
    s = s.replace("٥", "5").replace("٦", "6").replace("٧", "7").replace("٨", "8").replace("٩", "9")
    return s

import datetime as _dt

def today_greg():
    d = _dt.date.today()
    return f"{d.year}-{pad2(d.month)}-{pad2(d.day)}"

def greg_to_jal_str(g, latin=False):
    """2025-03-10 -> 1403/12/20 (latin) یا ۱۴۰۳/۱۲/۲۰"""
    if not g:
        return ""
    try:
        s = en_digits(str(g).strip()).replace("/", "-")
        y, m, d = [int(x) for x in s[:10].split("-")]
        jy, jm, jd = to_jalaali(y, m, d)
        out = f"{jy}/{pad2(jm)}/{pad2(jd)}"
        return out if latin else fa_digits(out)
    except Exception:
        return str(g)

def jal_to_greg_str(js):
    """1403/12/20 -> 2025-03-10"""
    try:
        js = en_digits(js)
        import re
        m = re.match(r"^\s*(\d{4})[\/\-](\d{1,2})[\/\-](\d{1,2})", js)
        if not m:
            return ""
        gy, gm, gd = to_gregorian(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        return f"{gy}-{pad2(gm)}-{pad2(gd)}"
    except Exception:
        return ""

def norm_date(x):
    """ورودی کاربر (شمسی یا میلادی) را به میلادی ISO تبدیل می‌کند."""
    if not x:
        return ""
    x = en_digits(str(x).strip())
    import re
    if re.match(r"^\d{4}[\/\-]\d{1,2}[\/\-]\d{1,2}", x):
        y = int(x[:4])
        if 1300 <= y <= 1600:
            g = jal_to_greg_str(x)
            if g:
                return g
        return x.replace("/", "-")[:10]
    return x[:10]

def jal_today_latin():
    d = _dt.date.today()
    jy, jm, jd = to_jalaali(d.year, d.month, d.day)
    return f"{jy}/{pad2(jm)}/{pad2(jd)}"

def jal_today_fa():
    return fa_digits(jal_today_latin())

def days_left(greg_iso):
    if not greg_iso:
        return 9999
    try:
        y, m, d = [int(x) for x in str(greg_iso)[:10].split("-")]
        target = _dt.date(y, m, d)
        return (target - _dt.date.today()).days
    except Exception:
        return 9999

def add_days(greg_iso, n):
    try:
        y, m, d = [int(x) for x in str(greg_iso)[:10].split("-")]
        t = _dt.date(y, m, d) + _dt.timedelta(days=int(n))
        return f"{t.year}-{pad2(t.month)}-{pad2(t.day)}"
    except Exception:
        return today_greg()

def is_valid_jal(s):
    try:
        g = jal_to_greg_str(s)
        return bool(g)
    except Exception:
        return False
