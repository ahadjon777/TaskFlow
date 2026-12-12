from rest_framework.test import APITestCase

from accounts.models import AdminLog, Position, User


class AdminAuditTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user("sa", password="pass12345", role="superadmin")
        self.pos = Position.objects.create(name="Mutaxassis", level=10)

    def test_create_and_role_change_are_logged(self):
        self.client.force_authenticate(self.admin)
        res = self.client.post("/api/admin/employees/", {
            "username": "yangi", "full_name": "Yangi Xodim", "position": self.pos.pk,
            "password": "Kuchli-parol-9", "role": "employee",
        }, format="json")
        self.assertEqual(res.status_code, 201, res.data)
        emp = User.objects.get(username="yangi")
        self.assertTrue(AdminLog.objects.filter(action="Yaratdi", target__contains="Yangi Xodim").exists())

        self.client.patch(f"/api/admin/employees/{emp.pk}/", {"role": "manager"}, format="json")
        log = AdminLog.objects.filter(action__startswith="O‘zgartirdi").latest("id")
        self.assertIn("role: employee → manager", log.action)
        self.assertEqual(log.actor, self.admin)

    def test_password_change_is_logged_without_value(self):
        self.client.force_authenticate(self.admin)
        emp = User.objects.create_user("e1", password="pass12345", position=self.pos)
        self.client.patch(f"/api/admin/employees/{emp.pk}/", {"password": "Yangi-parol-77"}, format="json")
        log = AdminLog.objects.latest("id")
        self.assertIn("parol o‘zgartirildi", log.action)
        self.assertNotIn("Yangi-parol-77", log.action + log.target)

    def test_only_superadmin_reads_log(self):
        self.client.force_authenticate(User.objects.create_user("m", password="pass12345", role="manager"))
        self.assertEqual(self.client.get("/api/admin/logs/").status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/admin/logs/").status_code, 200)
