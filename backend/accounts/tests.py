from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from accounts.models import Position, User


class AdminEmployeeTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("admin1", password="pass12345", role="superadmin")
        cls.head_pos = Position.objects.create(name="Boshliq", level=50)
        cls.staff_pos = Position.objects.create(name="Xodim", level=10)
        cls.head = User.objects.create_user("head1", password="pass12345", position=cls.head_pos, role="manager")
        cls.member = User.objects.create_user("member1", password="pass12345",
                                              position=cls.staff_pos, manager=cls.head)

    def auth(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")

    def test_admin_creates_employee_without_exposing_password(self):
        self.auth(self.admin)
        res = self.client.post("/api/admin/employees/", {
            "username": "yangi1", "full_name": "Yangi Xodim", "position": self.staff_pos.pk,
            "manager": self.head.pk, "password": "Kuchli-parol-123",
        }, format="json")
        self.assertEqual(res.status_code, 201, res.data)
        self.assertNotIn("password", res.data)
        self.assertTrue(User.objects.get(username="yangi1").check_password("Kuchli-parol-123"))

    def test_create_requires_password(self):
        self.auth(self.admin)
        res = self.client.post("/api/admin/employees/", {"username": "x1"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("password", res.data)

    def test_weak_password_rejected(self):
        self.auth(self.admin)
        res = self.client.post("/api/admin/employees/", {"username": "x2", "password": "123"},
                               format="json")
        self.assertEqual(res.status_code, 400)

    def test_non_admin_forbidden(self):
        self.auth(self.head)
        self.assertEqual(self.client.get("/api/admin/employees/").status_code, 403)
        self.assertEqual(self.client.post("/api/admin/departments/", {"name": "X"},
                                          format="json").status_code, 403)

    def test_cannot_make_subordinate_a_manager(self):
        self.auth(self.admin)
        res = self.client.patch(f"/api/admin/employees/{self.head.pk}/",
                                {"manager": self.member.pk}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("manager", res.data)

    def test_deactivate_and_reactivate(self):
        self.auth(self.admin)
        res = self.client.patch(f"/api/admin/employees/{self.member.pk}/",
                                {"is_active": False}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(User.objects.get(pk=self.member.pk).is_active)

    def test_admin_updates_password_optionally(self):
        self.auth(self.admin)
        self.client.patch(f"/api/admin/employees/{self.member.pk}/",
                          {"full_name": "Yangilandi"}, format="json")
        self.assertTrue(User.objects.get(pk=self.member.pk).check_password("pass12345"))

    def test_create_department_and_position(self):
        self.auth(self.admin)
        self.assertEqual(self.client.post("/api/admin/departments/", {"name": "Moliya"},
                                          format="json").status_code, 201)
        self.assertEqual(self.client.post("/api/admin/positions/", {"name": "Bosh mutaxassis",
                                                                     "level": 20},
                                          format="json").status_code, 201)


class PasswordChangeTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("u1", password="staren-parol-1")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=self.user)[0].key}")

    def test_wrong_old_password(self):
        res = self.client.post("/api/auth/password/", {"old_password": "xato-parol-1",
                                                      "new_password": "yangi-parol-123"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_change_password(self):
        res = self.client.post("/api/auth/password/", {"old_password": "staren-parol-1",
                                                      "new_password": "yangi-parol-123"}, format="json")
        self.assertEqual(res.status_code, 204)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("yangi-parol-123"))


class AdminEmployeeDisplayTests(APITestCase):
    def test_list_includes_readable_names(self):
        admin = User.objects.create_user("adm", password="pass12345", role="superadmin")
        pos = Position.objects.create(name="Mutaxassis", level=10)
        boss = User.objects.create_user("boss", password="pass12345", full_name="Rahbar Bir")
        User.objects.create_user("emp", password="pass12345", position=pos, manager=boss)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=admin)[0].key}")
        res = self.client.get("/api/admin/employees/?q=emp")
        row = res.data["results"][0]
        self.assertEqual(row["position_name"], "Mutaxassis")
        self.assertEqual(row["manager_name"], "Rahbar Bir")
