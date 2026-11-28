# sms.py — یادآوری پیامکی (کاوه‌نگار Kavenegar) بدون نیاز به کتابخانه اضافه
import urllib.parse, urllib.request, json

def send_kavenegar(api_key, sender, receptor, message, timeout=15):
    """ارسال پیامک تکی. برمی‌گرداند (ok, text)"""
    if not api_key or not receptor:
        return False, "کلید API یا شماره گیرنده خالی است"
    try:
        url = f"https://api.kavenegar.com/v1/{api_key.strip()}/sms/send.json"
        data = urllib.parse.urlencode({
            "receptor": receptor, "sender": sender or "", "message": message
        }).encode("utf-8")
        req = urllib.request.Request(url, data=data)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "ignore")
            try:
                j = json.loads(body)
                ok = str(j.get("return", {}).get("status")) == "200"
                return ok, body[:500]
            except Exception:
                return True, body[:500]
    except Exception as e:
        return False, str(e)

def build_overdue_sms(app_fa, overdue_list, jal_today):
    lines = [f"{app_fa}", f"تاریخ: {jal_today}", f"{len(overdue_list)} سرویس عقب‌افتاده:"]
    for t in overdue_list[:5]:
        lines.append(f"- {t}")
    if len(overdue_list) > 5:
        lines.append(f"... و {len(overdue_list)-5} مورد دیگر")
    return "\n".join(lines)

def build_lowstock_sms(app_fa, low_list, jal_today):
    lines = [f"{app_fa}", f"تاریخ: {jal_today}", f"{len(low_list)} قلم زیر حد سفارش:"]
    for t in low_list[:5]:
        lines.append(f"- {t}")
    return "\n".join(lines)
