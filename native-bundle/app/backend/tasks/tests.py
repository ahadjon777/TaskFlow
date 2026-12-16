from datetime import timedelta

from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from accounts.models import Department, Position, User
from notifications.models import Notification

from .models import Status, Task, TaskAssignment


class TaskFlowTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.director_pos = Position.objects.create(name="Direktor", level=100)
        cls.head_pos = Position.objects.create(name="Bo‘lim boshlig‘i", level=50)
        cls.staff_pos = Position.objects.create(name="Mutaxassis", level=10)
        cls.dept = Department.objects.create(name="IT")

        cls.director = User.objects.create_user("director", password="pass12345",
                                                position=cls.director_pos, full_name="Direktor",
                                                role="superadmin")
        cls.head = User.objects.create_user("head", password="pass12345", position=cls.head_pos,
                                            department=cls.dept, manager=cls.director,
                                            full_name="Boshliq", role="manager")
        cls.staff1 = User.objects.create_user("staff1", password="pass12345",
                                              position=cls.staff_pos, department=cls.dept,
                                              manager=cls.head, full_name="Xodim Bir")
        cls.staff2 = User.objects.create_user("staff2", password="pass12345",
                                              position=cls.staff_pos, department=cls.dept,
                                              manager=cls.head, full_name="Xodim Ikki")
        # Boshqa bo‘limda, boshliqqa bo‘ysunmaydigan xodim (chain tashqarisida)
        cls.outsider = User.objects.create_user("outsider", password="pass12345",
                                                position=cls.staff_pos, full_name="Tashqi")

    def login(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")

    def create_task(self, user, assignees, **extra):
        payload = {"title": "Hisobot tayyorlash", "description": "Oylik",
                   "priority": "high", "assignee_ids": [a.pk for a in assignees]}
        payload.update(extra)
        self.login(user)
        return self.client.post("/api/tasks/", payload, format="json")


class AuthTests(TaskFlowTestCase):
    def test_login_returns_token_and_me(self):
        res = self.client.post("/api/auth/login/", {"username": "staff1", "password": "pass12345"},
                               format="json")
        self.assertEqual(res.status_code, 200)
        self.assertIn("token", res.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {res.data['token']}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.data["username"], "staff1")

    def test_wrong_password_rejected(self):
        res = self.client.post("/api/auth/login/", {"username": "staff1", "password": "bad"},
                               format="json")
        self.assertEqual(res.status_code, 400)

    def test_endpoints_require_auth(self):
        self.assertEqual(self.client.get("/api/tasks/").status_code, 401)


class AssignmentRuleTests(TaskFlowTestCase):
    def test_manager_can_assign_to_lower_position(self):
        res = self.create_task(self.head, [self.staff1, self.staff2])
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(len(res.data["assignments"]), 2)

    def test_employee_cannot_assign_to_higher_or_equal(self):
        res = self.create_task(self.staff1, [self.head])
        self.assertEqual(res.status_code, 403)
        res = self.create_task(self.staff1, [self.staff2])
        self.assertEqual(res.status_code, 403)

    def test_flexible_assignment_skips_levels(self):
        # Direktor (100) to'g'ridan-to'g'ri xodim (10) ga topshiriq bera oladi
        res = self.create_task(self.director, [self.staff1])
        self.assertEqual(res.status_code, 201)

    def test_task_requires_assignee(self):
        res = self.create_task(self.head, [])
        self.assertEqual(res.status_code, 400)


class VisibilityTests(TaskFlowTestCase):
    def setUp(self):
        self.task = Task.objects.get(pk=self.create_task(self.head, [self.staff1]).data["id"])

    def test_chain_visibility(self):
        self.login(self.director)  # bilvosita rahbar
        self.assertEqual(self.client.get(f"/api/tasks/{self.task.pk}/").status_code, 200)

        self.login(self.staff1)  # bajaruvchi
        self.assertEqual(self.client.get(f"/api/tasks/{self.task.pk}/").status_code, 200)

        self.login(self.staff2)  # tenged xodim – ko‘ra olmaydi
        self.assertEqual(self.client.get(f"/api/tasks/{self.task.pk}/").status_code, 404)

        self.login(self.outsider)
        self.assertEqual(self.client.get(f"/api/tasks/{self.task.pk}/").status_code, 404)

    def test_list_only_shows_visible(self):
        self.login(self.staff2)
        res = self.client.get("/api/tasks/")
        self.assertEqual(res.data["count"], 0)
        self.login(self.head)
        res = self.client.get("/api/tasks/")
        self.assertEqual(res.data["count"], 1)


class WorkflowTests(TaskFlowTestCase):
    def test_group_task_completes_only_when_all_done(self):
        task_id = self.create_task(self.head, [self.staff1, self.staff2]).data["id"]

        self.login(self.staff1)
        res = self.client.post(f"/api/tasks/{task_id}/status/", {"status": "done"}, format="json")
        self.assertEqual(res.data["status"], Status.IN_PROGRESS)

        self.login(self.staff2)
        res = self.client.post(f"/api/tasks/{task_id}/status/", {"status": "done"}, format="json")
        self.assertEqual(res.data["status"], Status.DONE)
        self.assertIsNotNone(res.data["completed_at"])

    def test_employee_cannot_change_others_assignment(self):
        task_id = self.create_task(self.head, [self.staff1, self.staff2]).data["id"]
        self.login(self.staff1)
        res = self.client.post(f"/api/tasks/{task_id}/status/",
                               {"status": "done", "employee_id": self.staff2.pk}, format="json")
        self.assertEqual(res.status_code, 403)

    def test_manager_can_update_subordinate_assignment(self):
        task_id = self.create_task(self.director, [self.staff1]).data["id"]
        self.login(self.head)
        res = self.client.post(f"/api/tasks/{task_id}/status/",
                               {"status": "in_progress", "employee_id": self.staff1.pk},
                               format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], Status.IN_PROGRESS)

    def test_cancel_by_creator_only(self):
        task_id = self.create_task(self.head, [self.staff1]).data["id"]
        self.login(self.staff1)
        self.assertEqual(self.client.post(f"/api/tasks/{task_id}/cancel/").status_code, 403)
        self.login(self.head)
        res = self.client.post(f"/api/tasks/{task_id}/cancel/")
        self.assertEqual(res.data["status"], Status.CANCELLED)

    def test_cancelled_task_cannot_be_updated(self):
        task_id = self.create_task(self.head, [self.staff1]).data["id"]
        self.login(self.head)
        self.client.post(f"/api/tasks/{task_id}/cancel/")
        self.login(self.staff1)
        res = self.client.post(f"/api/tasks/{task_id}/status/", {"status": "done"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_delegation_to_lower_position(self):
        parent_id = self.create_task(self.director, [self.head]).data["id"]
        self.login(self.head)
        res = self.client.post("/api/tasks/", {
            "title": "Qism", "assignee_ids": [self.staff1.pk], "parent_id": parent_id,
        }, format="json")
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data["parent_id"], parent_id)
        parent = self.client.get(f"/api/tasks/{parent_id}/")
        self.assertEqual(len(parent.data["delegated"]), 1)

    def test_delegation_upward_is_forbidden(self):
        task_id = self.create_task(self.head, [self.staff1]).data["id"]
        self.login(self.staff1)
        res = self.client.post("/api/tasks/", {
            "title": "Noto‘g‘ri", "assignee_ids": [self.head.pk], "parent_id": task_id,
        }, format="json")
        self.assertEqual(res.status_code, 403)

    def test_creation_creates_notifications(self):
        self.create_task(self.head, [self.staff1])
        self.assertTrue(Notification.objects.filter(recipient=self.staff1).exists())


class FilterAndReportTests(TaskFlowTestCase):
    def test_overdue_filter_and_summary(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        self.create_task(self.head, [self.staff1], due_date=yesterday.isoformat())
        self.create_task(self.head, [self.staff2])
        self.login(self.head)

        res = self.client.get("/api/tasks/?overdue=1")
        self.assertEqual(res.data["count"], 1)

        res = self.client.get("/api/reports/summary/")
        self.assertEqual(res.data["total"], 2)
        self.assertEqual(res.data["overdue"], 1)
        self.assertEqual(res.data["by_status"]["new"], 2)

    def test_search_and_mine_filters(self):
        self.create_task(self.head, [self.staff1], title="Serverni yangilash")
        self.create_task(self.head, [self.staff2], title="Boshqa ish")
        self.login(self.staff1)
        self.assertEqual(self.client.get("/api/tasks/?q=server").data["count"], 1)
        self.assertEqual(self.client.get("/api/tasks/?mine=1").data["count"], 1)

    def test_assignable_employees_respects_level(self):
        self.login(self.head)
        res = self.client.get("/api/employees/assignable/")
        names = {e["display_name"] for e in res.data["results"]}
        self.assertEqual(names, {"Xodim Bir", "Xodim Ikki", "Tashqi"})
        self.login(self.staff1)
        self.assertEqual(self.client.get("/api/employees/assignable/").data["count"], 0)
