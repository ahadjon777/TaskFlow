import io
from datetime import timedelta

from django.utils import timezone
from openpyxl import load_workbook
from rest_framework.test import APITestCase

from accounts.models import User
from tasks.models import Task, TaskAssignment


class StatsReportTests(APITestCase):
    def setUp(self):
        self.sa = User.objects.create_user(username="sa_rep", password="pass12345", role="superadmin")
        self.emp = User.objects.create_user(username="emp_rep", full_name="Hodim Rep",
                                            password="pass12345", role="employee")
        today = timezone.localdate()
        t1 = Task.objects.create(title="Ochiq", creator=self.sa, due_date=today - timedelta(days=2))
        TaskAssignment.objects.create(task=t1, employee=self.emp)
        t2 = Task.objects.create(title="Tugagan", creator=self.sa, status="done")
        TaskAssignment.objects.create(task=t2, employee=self.emp, status="done")
        self.client.force_authenticate(self.sa)

    def test_stats_json(self):
        data = self.client.get("/api/reports/stats/").json()
        self.assertEqual(data["totals"]["total"], 2)
        self.assertEqual(data["totals"]["done"], 1)
        self.assertEqual(data["totals"]["overdue"], 1)
        self.assertEqual(data["totals"]["done_rate"], 50.0)
        emp = data["by_employee"][0]
        self.assertEqual((emp["assigned"], emp["done"], emp["overdue"]), (2, 1, 1))

    def test_date_filter_excludes_all(self):
        data = self.client.get("/api/reports/stats/?date_from=2000-01-01&date_to=2000-01-02").json()
        self.assertEqual(data["totals"]["total"], 0)

    def test_bad_date_rejected(self):
        r = self.client.get("/api/reports/stats/?date_from=bad")
        self.assertEqual(r.status_code, 400)

    def test_xlsx_export(self):
        r = self.client.get("/api/reports/stats/export/?file_format=xlsx")
        self.assertEqual(r.status_code, 200)
        wb = load_workbook(io.BytesIO(r.content))
        self.assertEqual(wb.sheetnames, ["Umumiy", "Xodimlar", "Bo‘limlar", "Topshiriqlar"])
        self.assertIn("attachment", r["Content-Disposition"])
        self.assertTrue(r["Content-Disposition"].endswith('.xlsx"'))

    def test_docx_export(self):
        from docx import Document
        r = self.client.get("/api/reports/stats/export/?file_format=docx")
        self.assertEqual(r.status_code, 200)
        text = "\n".join(p.text for p in Document(io.BytesIO(r.content)).paragraphs)
        self.assertIn("TaskFlow hisoboti", text)

    def test_pdf_export(self):
        r = self.client.get("/api/reports/stats/export/?file_format=pdf")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b"%PDF"))
        self.assertEqual(r["Content-Type"], "application/pdf")

    def test_unknown_format_rejected(self):
        r = self.client.get("/api/reports/stats/export/?file_format=exe")
        self.assertEqual(r.status_code, 400)
