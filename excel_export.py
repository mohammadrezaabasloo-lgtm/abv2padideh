# excel_export.py — خروجی اکسل با تاریخ شمسی + لوگو
import os

APP_NAME = "PM PADIDEH PAYDAR SANAT SAKHTEMAN"

def _has_openpyxl():
    try:
        import openpyxl
        return True
    except Exception:
        return False

def export_table_xlsx(path, title, headers, rows, logo_path=None):
    """headers: list[str], rows: list[list] — همه تاریخ‌ها از قبل شمسی شده باشند."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = title[:30]
    ws.sheet_view.rightToLeft = True
    # عنوان برنامه
    ws.merge_cells("A1:{}1".format(get_column_letter(len(headers))))
    c = ws["A1"]
    c.value = APP_NAME + "  |  " + title
    c.font = Font(name="Tahoma", size=13, bold=True, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor="0F172A")
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30
    # لوگو
    if logo_path and os.path.exists(logo_path):
        try:
            from openpyxl.drawing.image import Image as XLImage
            img = XLImage(logo_path)
            img.width = 60
            img.height = 60
            ws.add_image(img, "A1")
            ws.row_dimensions[1].height = 48
        except Exception:
            pass
    # سطر تاریخ گزارش (شمسی)
    from jalali import jal_today_fa
    ws.merge_cells("A2:{}2".format(get_column_letter(len(headers))))
    c2 = ws["A2"]
    c2.value = "تاریخ گزارش: " + jal_today_fa()
    c2.font = Font(name="Tahoma", size=10, color="334155")
    c2.alignment = Alignment(horizontal="center")
    # هدر
    fill = PatternFill("solid", fgColor="0D6EFD")
    thin = Side(style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for j, h in enumerate(headers, 1):
        cell = ws.cell(row=3, column=j, value=h)
        cell.font = Font(name="Tahoma", size=11, bold=True, color="FFFFFF")
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    ws.row_dimensions[3].height = 24
    # داده
    for i, r in enumerate(rows, 4):
        for j, v in enumerate(r, 1):
            cell = ws.cell(row=i, column=j, value=v)
            cell.font = Font(name="Tahoma", size=10)
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border
        if i % 2 == 0:
            for j in range(1, len(headers) + 1):
                ws.cell(row=i, column=j).fill = PatternFill("solid", fgColor="F1F5F9")
    # عرض ستون + فیلتر + فریز
    for j in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(j)].width = 22
    ws.auto_filter.ref = "A3:{}{}".format(get_column_letter(len(headers)), 3 + len(rows))
    ws.freeze_panes = "A4"
    ws.sheet_properties.pageSetUpPr = openpyxl.worksheet.properties.PageSetupProperties(fitToPage=True)
    wb.save(path)

def export_full(path, db_rows, logo_path=None):
    """db_rows: dict با کلیدهای equip/plans/orders/parts"""
    if not _has_openpyxl():
        # fallback CSV
        import csv
        with open(path.replace(".xlsx", "_equip.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["code", "name", "jalali_install"])
            for r in db_rows.get("equip", []):
                w.writerow([r[0], r[1], r[2]])
        return False
    import openpyxl
    from jalali import greg_to_jal_str
    wb = openpyxl.Workbook()
    # حذف شیت پیش‌فرض و ساخت چند شیت
    wb.remove(wb.active)
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    def add_sheet(name, headers, rows):
        ws = wb.create_sheet(name[:30])
        ws.sheet_view.rightToLeft = True
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
        c = ws.cell(row=1, column=1, value=APP_NAME + " | " + name)
        c.font = Font(name="Tahoma", size=12, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0F172A")
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 28
        fill = PatternFill("solid", fgColor="0D6EFD")
        thin = Side(style="thin", color="CBD5E1")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        for j, h in enumerate(headers, 1):
            cell = ws.cell(row=2, column=j, value=h)
            cell.font = Font(name="Tahoma", size=11, bold=True, color="FFFFFF")
            cell.fill = fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border
        for i, r in enumerate(rows, 3):
            for j, v in enumerate(r, 1):
                cell = ws.cell(row=i, column=j, value=v)
                cell.font = Font(name="Tahoma", size=10)
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = border
        from openpyxl.utils import get_column_letter
        for j in range(1, len(headers) + 1):
            ws.column_dimensions[get_column_letter(j)].width = 22
        ws.freeze_panes = "A3"
    # تجهیزات (تاریخ نصب شمسی)
    add_sheet("تجهیزات", ["کد", "نام", "دسته", "محل", "حیاتی‌بودن", "وضعیت", "تاریخ نصب (شمسی)"],
              [[e["code"], e["name"], e["category"], e["location"], e["criticality"], e["status"], greg_to_jal_str(e["install_date"])] for e in db_rows.get("equip", [])])
    add_sheet("برنامه PM", ["تجهیز", "عنوان", "دوره (روز)", "مسئول", "آخرین انجام (شمسی)", "سررسید بعدی (شمسی)", "فعال"],
              db_rows.get("plans_fmt", []))
    add_sheet("دستورکارها", ["کد", "تجهیز", "عنوان", "اولویت", "وضعیت", "تکنسین", "تاریخ درخواست (شمسی)", "تاریخ سررسید (شمسی)", "هزینه"],
              db_rows.get("orders_fmt", []))
    add_sheet("قطعات", ["کد", "نام", "واحد", "موجودی", "حد سفارش", "قیمت", "وضعیت"],
              db_rows.get("parts_fmt", []))
    if logo_path and os.path.exists(logo_path):
        try:
            from openpyxl.drawing.image import Image as XLImage
            for ws in wb.worksheets:
                img = XLImage(logo_path)
                img.width = 50
                img.height = 50
                ws.add_image(img, "A1")
        except Exception:
            pass
    wb.save(path)
    return True
