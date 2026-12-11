from datetime import timedelta

from django.test import override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from accounts.models import Department, Position, User
from tasks.models import TaskComment


class Base(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.director_pos = Position.objects.create(name="Direktor", level=100)
        cls.head_pos = Position.objects.create(name="Boshliq", level=50)
        cls.staff_pos = Position.objects.create(name="Xodim", level=10)
        cls.dept = Department.objects.create(name="IT")
        cls.director = User.objects.create_user("dir", password="pass12345", position=cls.director_pos)
        cls.head = User.objects.create_user("head", password="pass12345", position=cls.head_pos,
                                            department=cls.dept, manager=cls.director)
        cls.staff = User.objects.create_user("staff", password="pass12345", position=cls.staff_pos,
                                             department=cls.dept, manager=cls.head)
        cls.other = User.objects.create_user("other", password="pass12345", position=cls.staff_pos)

    def auth(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")

    def make_task(self, creator, assignees, **extra):
        self.auth(creator)
        payload = {"title": "Vazifa", "assignee_ids": [a.pk for a in assignees], "priority": "medium"}
        payload.update(extra)
        res = self.client.post("/api/tasks/", payload, format="json")
        self.assertEqual(res.status_code, 201, res.data)
        return res.data["id"]


class TaskEditTests(Base):
    def test_creator_can_edit_and_due_date_extended(self):
        tid = self.make_task(self.head, [self.staff], due_date="2026-12-01")
        self.auth(self.head)
        res = self.client.patch(f"/api/tasks/{tid}/", {"due_date": "2026-12-31", "title": "Yangi nom"},
                                format="json")
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["due_date"], "2026-12-31")
        self.assertEqual(res.data["title"], "Yangi nom")
        self.assertTrue(any("muddat" in h["message"] for h in res.data["history"]))
        self.assertTrue(res.data["can_edit"])

    def test_assignee_cannot_edit(self):
        tid = self.make_task(self.head, [self.staff])
        self.auth(self.staff)
        res = self.client.patch(f"/api/tasks/{tid}/", {"title": "Hack"}, format="json")
        self.assertEqual(res.status_code, 403)

    def test_closed_task_cannot_be_edited(self):
        tid = self.make_task(self.head, [self.staff])
        self.auth(self.head)
        self.client.post(f"/api/tasks/{tid}/cancel/")
        res = self.client.patch(f"/api/tasks/{tid}/", {"title": "X"}, format="json")
        self.assertEqual(res.status_code, 400)


class CommentTests(Base):
    def test_participants_can_comment_and_others_notified(self):
        tid = self.make_task(self.head, [self.staff])
        self.auth(self.staff)
        res = self.client.post(f"/api/tasks/{tid}/comments/", {"body": "Tayyor bo‘lmoqda"}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertTrue(res.data["is_mine"])
        self.auth(self.head)
        res = self.client.get(f"/api/tasks/{tid}/comments/")
        self.assertEqual(len(res.data), 1)
        from notifications.models import Notification
        self.assertTrue(Notification.objects.filter(recipient=self.head,
                                                    message__startswith="Yangi izoh").exists())

    def test_outsider_cannot_see_or_write_comments(self):
        tid = self.make_task(self.head, [self.staff])
        self.auth(self.other)
        self.assertEqual(self.client.get(f"/api/tasks/{tid}/comments/").status_code, 404)
        self.assertEqual(self.client.post(f"/api/tasks/{tid}/comments/", {"body": "x"},
                                          format="json").status_code, 404)
        self.assertEqual(TaskComment.objects.count(), 0)


class TeamTests(Base):
    def test_manager_adds_lower_member_to_own_team(self):
        self.auth(self.head)
        res = self.client.post("/api/team/employees/", {
            "username": "yangi", "full_name": "Yangi Jamoa", "position": self.staff_pos.pk,
            "password": "Kuchli-parol-9",
        }, format="json")
        self.assertEqual(res.status_code, 201, res.data)
        created = User.objects.get(username="yangi")
        self.assertEqual(created.manager, self.head)
        self.assertEqual(created.department, self.dept)
        self.assertTrue(created.must_change_password)

    def test_cannot_add_same_or_higher_position(self):
        self.auth(self.head)
        res = self.client.post("/api/team/employees/", {
            "username": "bad", "full_name": "Bad", "position": self.head_pos.pk,
            "password": "Kuchli-parol-9",
        }, format="json")
        self.assertEqual(res.status_code, 400)

    def test_team_list_only_subordinates(self):
        self.auth(self.head)
        ids = {e["id"] for e in self.client.get("/api/team/employees/").data["results"]}
        self.assertEqual(ids, {self.staff.pk})

    def test_cannot_edit_non_subordinate(self):
        self.auth(self.head)
        res = self.client.patch(f"/api/team/employees/{self.other.pk}/", {"full_name": "X"}, format="json")
        self.assertEqual(res.status_code, 404)

    def test_employee_without_team_has_no_team_flag(self):
        self.auth(self.staff)
        self.assertFalse(self.client.get("/api/auth/me/").data["has_team"])
        self.auth(self.head)
        self.assertTrue(self.client.get("/api/auth/me/").data["has_team"])


class AdminStructureTests(Base):
    def test_cannot_delete_department_with_employees(self):
        admin = User.objects.create_user("adm", password="pass12345", is_staff=True)
        self.auth(admin)
        res = self.client.delete(f"/api/admin/departments/{self.dept.pk}/")
        self.assertEqual(res.status_code, 400)
        self.assertTrue(Department.objects.filter(pk=self.dept.pk).exists())

    def test_delete_empty_position_and_rename(self):
        admin = User.objects.create_user("adm2", password="pass12345", is_staff=True)
        self.auth(admin)
        empty = Position.objects.create(name="Bo‘sh", level=5)
        res = self.client.patch(f"/api/admin/positions/{empty.pk}/", {"name": "Yangi nom"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.client.delete(f"/api/admin/positions/{empty.pk}/").status_code, 204)

    def test_cannot_delete_position_in_use(self):
        admin = User.objects.create_user("adm3", password="pass12345", is_staff=True)
        self.auth(admin)
        self.assertEqual(self.client.delete(f"/api/admin/positions/{self.staff_pos.pk}/").status_code, 400)


class SessionAndPasswordTests(Base):
    def test_login_creates_fresh_token_and_flags_must_change(self):
        user = User.objects.get(username="staff")
        user.must_change_password = True
        user.save()
        res = self.client.post("/api/auth/login/", {"username": "staff", "password": "pass12345"},
                               format="json")
        self.assertTrue(res.data["user"]["must_change_password"])
        first = res.data["token"]
        res2 = self.client.post("/api/auth/login/", {"username": "staff", "password": "pass12345"},
                                format="json")
        self.assertNotEqual(first, res2.data["token"])
        self.assertFalse(Token.objects.filter(key=first).exists())

    @override_settings(TOKEN_TTL_HOURS=1)
    def test_expired_token_rejected(self):
        self.auth(self.staff)
        Token.objects.filter(user=self.staff).update(created=timezone.now() - timedelta(hours=2))
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_password_change_clears_flag(self):
        user = User.objects.get(username="staff")
        user.must_change_password = True
        user.save()
        self.auth(user)
        res = self.client.post("/api/auth/password/", {"old_password": "pass12345",
                                                      "new_password": "yangi-parol-77"}, format="json")
        self.assertEqual(res.status_code, 204)
        user.refresh_from_db()
        self.assertFalse(user.must_change_password)
