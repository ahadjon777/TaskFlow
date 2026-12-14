import io

from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook, load_workbook
from rest_framework.test import APITestCase

from .importer import build_template
from .models import Department, Position, User


def xlsx_file(rows):
    wb = Workbook()
    ws = wb.active
    ws.append(["username", "full_name", "password", "department", "position", "manager", "role"])
    for r in rows:
        ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return SimpleUploadedFile("xodimlar.xlsx", buf.getvalue(),
                              content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


class EmployeeImportTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="sa_imp", password="pass12345", role="superadmin")
        self.client.force_authenticate(self.admin)
        self.dept = Department.objects.create(name="IT bo‘limi")
        self.pos = Position.objects.create(name="Dasturchi", level=10)
        self.url = "/api/admin/employees/import/"

    def test_template_downloads(self):
        r = self.client.get("/api/admin/employees/template/")
        self.assertEqual(r.status_code, 200)
        ws = load_workbook(io.BytesIO(r.content)).worksheets[0]
        self.assertEqual(ws.cell(1, 1).value, "username")

    def test_import_creates_valid_and_reports_errors(self):
        f = xlsx_file([
            ["ali.v", "Ali Valiyev", "Parol12345", "IT bo‘limi", "Dasturchi", "", "employee"],
            ["bad.one", "X", "Parol12345", "Yo‘q bo‘lim", "", "", ""],
            ["", "No login", "Parol12345", "", "", "", ""],
            ["weak.pw", "Weak", "1", "", "", "", "employee"],
        ])
        r = self.client.post(self.url, {"file": f}, format="multipart")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["created"], 1)
        self.assertEqual(data["failed"], 3)
        self.assertTrue(User.objects.filter(username="ali.v", department=self.dept,
                                            position=self.pos, must_change_password=True).exists())
        self.assertFalse(User.objects.filter(username="bad.one").exists())
        rows = {e["row"]: e["error"] for e in data["errors"]}
        self.assertIn("bo‘lim topilmadi", rows[3])
        self.assertIn("Login", rows[4])

    def test_csv_import_with_manager(self):
        User.objects.create_user(username="boss.x", password="pass12345", role="manager")
        csv_bytes = "username,full_name,password,manager,role\nhodim.x,Hodim,Parol12345,boss.x,employee\n".encode("utf-8-sig")
        f = SimpleUploadedFile("x.csv", csv_bytes, content_type="text/csv")
        r = self.client.post(self.url, {"file": f}, format="multipart")
        self.assertEqual(r.json()["created"], 1)
        self.assertEqual(User.objects.get(username="hodim.x").manager.username, "boss.x")

    def test_non_superadmin_forbidden(self):
        emp = User.objects.create_user(username="emp_imp", password="pass12345", role="employee")
        self.client.force_authenticate(emp)
        r = self.client.post(self.url, {"file": xlsx_file([])}, format="multipart")
        self.assertEqual(r.status_code, 403)
