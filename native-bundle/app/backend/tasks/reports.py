"""Statistika va hisobot (Excel, Word, PDF) uchun yagona ma’lumot manbai."""
import io
from collections import defaultdict
from datetime import date
from pathlib import Path

from django.utils import timezone

from .models import Priority, Status, TaskAssignment
from .services import visible_tasks

FONT_DIR = Path(__file__).resolve().parent / "fonts"
CLOSED = (Status.DONE, Status.CANCELLED)
MAX_TASK_ROWS = 2000


def _pct(part, whole):
    return round(part * 100 / whole, 1) if whole else 0.0


def stats_for(user, date_from=None, date_to=None):
    tasks = visible_tasks(user)
    if date_from:
        tasks = tasks.filter(created_at__date__gte=date_from)
    if date_to:
        tasks = tasks.filter(created_at__date__lte=date_to)
    tasks = tasks.select_related("creator").prefetch_related("assignments__employee__department")
    today = timezone.localdate()
    task_list = list(tasks.order_by("-created_at", "-id"))

    status_count = defaultdict(int)
    priority_count = defaultdict(int)
    overdue_total = 0
    for t in task_list:
        status_count[t.status] += 1
        priority_count[t.priority] += 1
        if t.is_overdue:
            overdue_total += 1

    total = len(task_list)
    done = status_count[Status.DONE]
    statuses = [{"key": s.value, "label": s.label, "count": status_count[s.value]} for s in Status]
    priorities = [{"key": p.value, "label": p.label, "count": priority_count[p.value]}
                  for p in Priority]

    emp = {}
    dept = {}
    for t in task_list:
        for a in t.assignments.all():
            name = a.employee.display_name
            row = emp.setdefault(a.employee_id, {
                "name": name, "department": a.employee.department.name if a.employee.department_id else "—",
                "assigned": 0, "done": 0, "in_progress": 0, "overdue": 0,
                "viewed": 0, "not_viewed": 0})
            row["assigned"] += 1
            if a.status == Status.DONE:
                row["done"] += 1
            elif a.status == Status.IN_PROGRESS:
                row["in_progress"] += 1
            if a.viewed_at:
                row["viewed"] += 1
            else:
                row["not_viewed"] += 1
            if t.due_date and t.due_date < today and a.status not in CLOSED:
                row["overdue"] += 1
            d = dept.setdefault(row["department"], {"name": row["department"], "assigned": 0, "done": 0})
            d["assigned"] += 1
            if a.status == Status.DONE:
                d["done"] += 1

    by_employee = sorted(emp.values(), key=lambda r: (-r["assigned"], r["name"]))
    for r in by_employee:
        r["done_rate"] = _pct(r["done"], r["assigned"])
    by_department = sorted(dept.values(), key=lambda r: (-r["assigned"], r["name"]))
    for r in by_department:
        r["done_rate"] = _pct(r["done"], r["assigned"])

    task_rows = [{
        "id": t.pk, "title": t.title,
        "status": t.get_status_display(), "priority": t.get_priority_display(),
        "creator": t.creator.display_name if t.creator else "—",
        "assignees": ", ".join(a.employee.display_name for a in t.assignments.all()) or "—",
        "due_date": t.due_date.strftime("%d.%m.%Y") if t.due_date else "—",
        "overdue": t.is_overdue,
    } for t in task_list[:MAX_TASK_ROWS]]

    return {
        "generated_at": timezone.localtime().strftime("%d.%m.%Y %H:%M"),
        "date_from": date_from.strftime("%d.%m.%Y") if date_from else "boshidan",
        "date_to": date_to.strftime("%d.%m.%Y") if date_to else "hozirgacha",
        "totals": {
            "total": total,
            "done": done,
            "in_progress": status_count[Status.IN_PROGRESS],
            "new": status_count[Status.NEW],
            "cancelled": status_count[Status.CANCELLED],
            "overdue": overdue_total,
            "done_rate": _pct(done, total),
        },
        "statuses": statuses,
        "priorities": priorities,
        "by_employee": by_employee,
        "by_department": by_department,
        "tasks": task_rows,
        "tasks_truncated": total > MAX_TASK_ROWS,
    }


def _filename_base(date_from, date_to):
    start = date_from.isoformat() if date_from else "boshi"
    end = date_to.isoformat() if date_to else date.today().isoformat()
    return f"hisobot_{start}_{end}"


def export_xlsx(data):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    header_fill = PatternFill("solid", fgColor="2B2A6F")
    header_font = Font(bold=True, color="FFFFFF")

    def table(ws, headers, rows, widths):
        ws.append(headers)
        for cell in ws[ws.max_row]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        for r in rows:
            ws.append(r)
        for i, w in enumerate(widths):
            ws.column_dimensions[chr(65 + i)].width = w
        ws.freeze_panes = "A2"

    wb = Workbook()
    ws = wb.active
    ws.title = "Umumiy"
    ws.append(["TaskFlow hisoboti"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([f"Davr: {data['date_from']} — {data['date_to']}"])
    ws.append([f"Tayyorlangan: {data['generated_at']}"])
    ws.append([])
    t = data["totals"]
    table(ws, ["Ko‘rsatkich", "Qiymat"], [
        ["Jami topshiriq", t["total"]],
        ["Yangi", t["new"]],
        ["Jarayonda", t["in_progress"]],
        ["Bajarilgan", t["done"]],
        ["Bekor qilingan", t["cancelled"]],
        ["Muddati o‘tgan", t["overdue"]],
        ["Bajarilish foizi (%)", t["done_rate"]],
    ], [34, 16])
    ws.append([])
    ws.append(["Ustuvorlik", "Soni"])
    for p in data["priorities"]:
        ws.append([p["label"], p["count"]])

    ws2 = wb.create_sheet("Xodimlar")
    table(ws2, ["Xodim", "Bo‘lim", "Berilgan", "Bajarilgan", "Jarayonda", "Muddati o‘tgan",
                "Ko‘rgan", "Ko‘rmagan", "Bajarilish (%)"],
          [[r["name"], r["department"], r["assigned"], r["done"], r["in_progress"], r["overdue"],
            r["viewed"], r["not_viewed"], r["done_rate"]] for r in data["by_employee"]],
          [28, 22, 12, 12, 12, 16, 12, 12, 16])

    ws3 = wb.create_sheet("Bo‘limlar")
    table(ws3, ["Bo‘lim", "Berilgan", "Bajarilgan", "Bajarilish (%)"],
          [[r["name"], r["assigned"], r["done"], r["done_rate"]] for r in data["by_department"]],
          [30, 12, 12, 16])

    ws4 = wb.create_sheet("Topshiriqlar")
    table(ws4, ["ID", "Nomi", "Holat", "Ustuvorlik", "Yaratuvchi", "Ijrochilar", "Muddat",
                "Muddati o‘tgan"],
          [[r["id"], r["title"], r["status"], r["priority"], r["creator"], r["assignees"],
            r["due_date"], "ha" if r["overdue"] else ""] for r in data["tasks"]],
          [8, 40, 16, 14, 22, 40, 14, 16])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_docx(data):
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    doc.styles["Normal"].font.size = Pt(10)
    doc.add_heading("TaskFlow hisoboti", level=0)
    doc.add_paragraph(f"Davr: {data['date_from']} — {data['date_to']}")
    doc.add_paragraph(f"Tayyorlangan: {data['generated_at']}")

    doc.add_heading("Umumiy ko‘rsatkichlar", level=1)
    t = data["totals"]
    _docx_table(doc, ["Ko‘rsatkich", "Qiymat"], [
        ["Jami topshiriq", t["total"]], ["Yangi", t["new"]], ["Jarayonda", t["in_progress"]],
        ["Bajarilgan", t["done"]], ["Bekor qilingan", t["cancelled"]],
        ["Muddati o‘tgan", t["overdue"]], ["Bajarilish foizi (%)", t["done_rate"]],
    ])

    doc.add_heading("Xodimlar bo‘yicha", level=1)
    _docx_table(doc, ["Xodim", "Bo‘lim", "Berilgan", "Bajarilgan", "Muddati o‘tgan",
                      "Ko‘rgan / ko‘rmagan", "Bajarilish %"],
                [[r["name"], r["department"], r["assigned"], r["done"], r["overdue"],
                  f"{r['viewed']} / {r['not_viewed']}", r["done_rate"]] for r in data["by_employee"]])

    doc.add_heading("Bo‘limlar bo‘yicha", level=1)
    _docx_table(doc, ["Bo‘lim", "Berilgan", "Bajarilgan", "Bajarilish %"],
                [[r["name"], r["assigned"], r["done"], r["done_rate"]] for r in data["by_department"]])

    doc.add_heading("Topshiriqlar ro‘yxati", level=1)
    if data["tasks_truncated"]:
        doc.add_paragraph(f"Eslatma: birinchi {MAX_TASK_ROWS} ta topshiriq ko‘rsatilgan.")
    _docx_table(doc, ["ID", "Nomi", "Holat", "Ijrochilar", "Muddat"],
                [[r["id"], r["title"], r["status"], r["assignees"], r["due_date"]] for r in data["tasks"]])

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _docx_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 1"
    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = str(h)
    for r in rows:
        cells = table.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = str(v)


def export_pdf(data):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    pdfmetrics.registerFont(TTFont("DejaVu", str(FONT_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
    base = getSampleStyleSheet()
    title = ParagraphStyle("t", parent=base["Title"], fontName="DejaVu-Bold", fontSize=18)
    h2 = ParagraphStyle("h", parent=base["Heading2"], fontName="DejaVu-Bold", fontSize=12,
                        spaceBefore=10, spaceAfter=6)
    body = ParagraphStyle("b", parent=base["Normal"], fontName="DejaVu", fontSize=9, leading=12)

    def table(headers, rows, widths):
        cell = ParagraphStyle("c", parent=body, fontSize=8, leading=10)
        head = ParagraphStyle("hc", parent=cell, fontName="DejaVu-Bold", textColor=colors.white)
        data_rows = [[Paragraph(str(h), head) for h in headers]]
        data_rows += [[Paragraph(str(v), cell) for v in r] for r in rows]
        t = Table(data_rows, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B2A6F")),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#B8B6D9")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F2FB")]),
        ]))
        return t

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=14 * mm, rightMargin=14 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title="TaskFlow hisoboti")
    width = landscape(A4)[0] - 28 * mm
    t = data["totals"]
    story = [
        Paragraph("TaskFlow hisoboti", title),
        Paragraph(f"Davr: {data['date_from']} — {data['date_to']}", body),
        Paragraph(f"Tayyorlangan: {data['generated_at']}", body),
        Paragraph("Umumiy ko‘rsatkichlar", h2),
        table(["Ko‘rsatkich", "Qiymat"], [
            ["Jami topshiriq", t["total"]], ["Yangi", t["new"]], ["Jarayonda", t["in_progress"]],
            ["Bajarilgan", t["done"]], ["Bekor qilingan", t["cancelled"]],
            ["Muddati o‘tgan", t["overdue"]], ["Bajarilish foizi (%)", t["done_rate"]],
        ], [width * 0.3, width * 0.2]),
        Paragraph("Xodimlar bo‘yicha", h2),
        table(["Xodim", "Bo‘lim", "Berilgan", "Bajarilgan", "Muddati o‘tgan", "Ko‘rgan",
               "Ko‘rmagan", "Bajarilish %"],
              [[r["name"], r["department"], r["assigned"], r["done"], r["overdue"], r["viewed"],
                r["not_viewed"], r["done_rate"]] for r in data["by_employee"]],
              [width * f for f in (0.22, 0.16, 0.09, 0.1, 0.12, 0.1, 0.1, 0.11)]),
        Paragraph("Bo‘limlar bo‘yicha", h2),
        table(["Bo‘lim", "Berilgan", "Bajarilgan", "Bajarilish %"],
              [[r["name"], r["assigned"], r["done"], r["done_rate"]] for r in data["by_department"]],
              [width * 0.4, width * 0.2, width * 0.2, width * 0.2]),
        Paragraph("Topshiriqlar ro‘yxati", h2),
    ]
    if data["tasks_truncated"]:
        story.append(Paragraph(f"Eslatma: birinchi {MAX_TASK_ROWS} ta topshiriq ko‘rsatilgan.", body))
    story.append(table(["ID", "Nomi", "Holat", "Ustuvorlik", "Yaratuvchi", "Ijrochilar", "Muddat"],
                       [[r["id"], r["title"], r["status"], r["priority"], r["creator"],
                         r["assignees"], r["due_date"]] for r in data["tasks"]],
                       [width * f for f in (0.05, 0.22, 0.1, 0.1, 0.14, 0.25, 0.14)]))
    story.append(Spacer(1, 4))
    doc.build(story)
    return buf.getvalue()


EXPORTERS = {
    "xlsx": (export_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "docx": (export_docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    "pdf": (export_pdf, "application/pdf"),
}
