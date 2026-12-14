"""Xodimlarni Excel (.xlsx) yoki CSV fayldan ommaviy qo‘shish."""
import csv
import io

from openpyxl import Workbook, load_workbook

from .audit import log_action
from .models import Department, Position, User
from .serializers import EmployeeAdminSerializer

COLUMNS = [
    ("username", "Login (majburiy, lotin)"),
    ("full_name", "To‘liq ism"),
    ("password", "Boshlang‘ich parol (majburiy)"),
    ("department", "Bo‘lim nomi (mavjud bo‘lishi kerak)"),
    ("position", "Lavozim nomi (mavjud bo‘lishi kerak)"),
    ("manager", "Bevosita rahbarning logini"),
    ("role", "Rol: employee / manager / superadmin (bo‘sh bo‘lsa employee)"),
]
MAX_ROWS = 500
MAX_BYTES = 2 * 1024 * 1024


def build_template():
    wb = Workbook()
    ws = wb.active
    ws.title = "Xodimlar"
    ws.append([key for key, _ in COLUMNS])
    ws.append(["ali.valiyev", "Ali Valiyev", "Parol12345", "IT bo‘limi",
               "Dasturchi", "", "employee"])
    ws.append(["aziz.rahbar", "Aziz Rahbarov", "Parol12345", "IT bo‘limi",
               "Bo‘lim boshlig‘i", "", "manager"])
    notes = wb.create_sheet("Izoh")
    notes.append(["Ustun", "Ma’nosi"])
    for key, desc in COLUMNS:
        notes.append([key, desc])
    notes.append([])
    notes.append(["Eslatma", "Rahbar (manager) ustuni xodimdan oldin yaratilgan bo‘lishi kerak."])
    notes.column_dimensions["A"].width = 14
    notes.column_dimensions["B"].width = 70
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def read_rows(upload):
    """Yuklangan fayldan qatorlarni (sarlavha bilan) dict ro‘yxati ko‘rinishida qaytaradi."""
    name = upload.name.lower()
    raw = upload.read()
    if name.endswith(".xlsx"):
        ws = load_workbook(io.BytesIO(raw), read_only=True, data_only=True).worksheets[0]
        iterator = ws.iter_rows(values_only=True)
        header = [str(h or "").strip().lower() for h in next(iterator, [])]
        table = [(i + 2, dict(zip(header, [("" if v is None else str(v).strip()) for v in row])))
                 for i, row in enumerate(iterator)]
    elif name.endswith(".csv"):
        text = raw.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        table = [(i + 2, {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()})
                 for i, row in enumerate(reader)]
    else:
        raise ValueError("Faqat .xlsx yoki .csv fayl qabul qilinadi.")
    return [(n, r) for n, r in table if any(v for v in r.values())]


def import_employees(rows, actor, request):
    created, errors = [], []
    departments = {d.name.lower(): d for d in Department.objects.all()}
    positions = {p.name.lower(): p for p in Position.objects.all()}
    for number, row in rows:
        username = row.get("username", "")
        if not username:
            errors.append({"row": number, "username": "", "error": "Login kiritilmagan"})
            continue
        problems = []
        dept = None
        if row.get("department"):
            dept = departments.get(row["department"].lower())
            if dept is None:
                problems.append(f"bo‘lim topilmadi: {row['department']}")
        pos = None
        if row.get("position"):
            pos = positions.get(row["position"].lower())
            if pos is None:
                problems.append(f"lavozim topilmadi: {row['position']}")
        manager = None
        if row.get("manager"):
            manager = User.objects.filter(username=row["manager"]).first()
            if manager is None:
                problems.append(f"rahbar topilmadi: {row['manager']}")
        if not row.get("password"):
            problems.append("parol kiritilmagan")
        if problems:
            errors.append({"row": number, "username": username, "error": "; ".join(problems)})
            continue
        data = {
            "username": username,
            "full_name": row.get("full_name", ""),
            "password": row["password"],
            "role": (row.get("role") or "employee").lower(),
            "department": dept.pk if dept else None,
            "position": pos.pk if pos else None,
            "manager": manager.pk if manager else None,
            "is_active": True,
        }
        serializer = EmployeeAdminSerializer(data=data, context={"request": request})
        if not serializer.is_valid():
            msg = "; ".join(f"{k}: {' '.join(map(str, v))}" for k, v in serializer.errors.items())
            errors.append({"row": number, "username": username, "error": msg})
            continue
        user = serializer.save()
        log_action(actor, "Excel orqali yaratdi", f"Xodim: {user}")
        created.append({"row": number, "username": user.username})
    return {"created": len(created), "failed": len(errors),
            "created_list": created, "errors": errors}
