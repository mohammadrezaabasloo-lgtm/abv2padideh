# checklist.py — چاپ چک‌لیست PM با لوگو (خروجی HTML قابل چاپ + اکسل)
import os, base64, webbrowser

APP = "PM PADIDEH PAYDAR SANAT SAKHTEMAN"
APP_FA = "نرم‌افزار PM پدیده پایدار صنعت ساختمان"

def _logo_b64(logo_path):
    try:
        if logo_path and os.path.exists(logo_path):
            with open(logo_path, "rb") as f:
                return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
    except Exception:
        pass
    return ""

def build_checklist_html(path, logo_path, plan, equip_name, jal_last, jal_next, jal_today):
    tasks = [t.strip() for t in (plan.get("tasks") or "").splitlines() if t.strip()]
    if not tasks:
        tasks = ["بازدید کلی", "کنترل عملکرد", "ثبت نتیجه"]
    rows = ""
    for i, t in enumerate(tasks, 1):
        rows += f"<tr><td>{i}</td><td style='text-align:right'>{t}</td><td>☐ سالم &nbsp; ☐ نیاز به اقدام</td><td></td></tr>"
    logo = _logo_b64(logo_path)
    html = f"""<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<title>چک‌لیست PM - {plan.get('title','')}</title>
<style>*{{box-sizing:border-box}}body{{font-family:Tahoma;font-size:13px;color:#111;margin:0;background:#fff}}
.page{{max-width:750px;margin:20px auto;padding:24px;border:1px solid #ddd;border-radius:12px}}
.head{{display:flex;align-items:center;gap:14px;border-bottom:3px solid #0f172a;padding-bottom:12px;margin-bottom:14px}}
.head img{{width:70px;height:70px;object-fit:contain;border-radius:10px}}
h1{{font-size:17px;margin:0}}h2{{font-size:14px;margin:14px 0 8px}}
table{{width:100%;border-collapse:collapse}}td,th{{border:1px solid #999;padding:8px;font-size:12.5px;text-align:center}}
.info td{{text-align:right}}.sign{{display:flex;gap:20px;margin-top:18px}}.sign div{{flex:1;border:1px dashed #999;border-radius:8px;padding:30px 10px 10px;text-align:center}}
@media print{{.page{{border:0;margin:0;max-width:none}}.no-print{{display:none}}}}</style></head><body>
<div class="page">
<div class="head">{('<img src="'+logo+'">') if logo else ''}<div><h1>{APP}</h1><div>{APP_FA} | چک‌لیست سرویس دوره‌ای (PM)</div></div></div>
<table class="info">
<tr><td><b>تجهیز:</b> {equip_name}</td><td><b>عنوان سرویس:</b> {plan.get('title','')}</td></tr>
<tr><td><b>دوره:</b> {plan.get('freq_days','')} روز | <b>مسئول:</b> {plan.get('assignee','')}</td><td><b>آخرین انجام:</b> {jal_last} | <b>سررسید:</b> {jal_next}</td></tr>
<tr><td colspan="2"><b>دستورالعمل:</b> {(plan.get('instructions') or '—')}</td></tr>
<tr><td colspan="2"><b>تاریخ چاپ:</b> {jal_today}</td></tr>
</table>
<h2>شرح عملیات (تک‌تک بررسی و علامت بزنید)</h2>
<table><tr><th style="width:40px">ردیف</th><th>شرح فعالیت</th><th style="width:190px">نتیجه</th><th style="width:120px">توضیح</th></tr>{rows}</table>
<h2>نتیجه نهایی</h2>
<table><tr><td>☐ بدون ایراد — تحویل بهره‌بردار</td><td>☐ نیاز به دستورکار جدید</td><td>☐ نیاز به توقف تجهیز</td></tr></table>
<div class="sign"><div>امضای تکنسین + تاریخ</div><div>امضای سرپرست + تاریخ</div></div>
<div class="no-print" style="margin-top:14px;text-align:center"><button onclick="window.print()" style="font-family:Tahoma;padding:10px 26px;font-size:14px;cursor:pointer">🖨️ چاپ</button></div>
</div></body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path

def open_html(path):
    try:
        webbrowser.open("file://" + os.path.abspath(path))
        return True
    except Exception:
        return False
