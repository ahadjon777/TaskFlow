import tempfile
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import Department, Position, User
from tasks.models import Task, TaskAssignment, TaskAttachment


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(prefix="taskflow-test-media-"))
class AttachmentAndExportTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        pos = Position.objects.create(name="Xodim", level=10)
        cls.dept = Department.objects.create(name="IT")
        cls.boss = User.objects.create_user("boss", password="pass12345", role="manager", position=pos)
        cls.emp = User.objects.create_user("emp", password="pass12345", position=pos,
                                           department=cls.dept, manager=cls.boss)
        cls.outsider = User.objects.create_user("out", password="pass12345", position=pos)
        cls.task = Task.objects.create(title="Hisobot tayyorlash", creator=cls.boss,
                                       due_date=timezone.localdate())
        TaskAssignment.objects.create(task=cls.task, employee=cls.emp)

    def upload(self, name="hujjat.txt", data=b"salom"):
        return self.client.post(f"/api/tasks/{self.task.pk}/attachments/",
                                {"file": SimpleUploadedFile(name, data)}, format="multipart")

    def test_participant_uploads_and_downloads(self):
        self.client.force_authenticate(self.emp)
        res = self.upload()
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data["name"], "hujjat.txt")
        self.assertTrue(res.data["can_delete"])
        att = TaskAttachment.objects.get(pk=res.data["id"])
        down = self.client.get(f"/api/attachments/{att.pk}/download/")
        self.assertEqual(b"".join(down.streaming_content), b"salom")

    def test_outsider_cannot_see_or_upload(self):
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.upload().status_code, 404)
        self.assertEqual(self.client.get(f"/api/tasks/{self.task.pk}/attachments/").status_code, 404)

    def test_size_limit_and_empty_file(self):
        self.client.force_authenticate(self.emp)
        with mock.patch.object(TaskAttachment, "MAX_SIZE", 3):
            self.assertEqual(self.upload(data=b"toshib ketgan").status_code, 400)
        self.assertEqual(self.upload(data=b"").status_code, 400)

    def test_only_uploader_or_superadmin_deletes(self):
        self.client.force_authenticate(self.emp)
        att_id = self.upload("a.txt").data["id"]
        other = User.objects.create_user("sa2", password="pass12345", role="superadmin")
        self.client.force_authenticate(self.boss)
        self.assertEqual(self.client.delete(f"/api/attachments/{att_id}/").status_code, 403)
        self.client.force_authenticate(other)
        self.assertEqual(self.client.delete(f"/api/attachments/{att_id}/").status_code, 204)

    def test_csv_export_contains_visible_tasks(self):
        self.client.force_authenticate(self.emp)
        res = self.client.get("/api/reports/export/")
        self.assertEqual(res.status_code, 200)
        body = res.content.decode("utf-8-sig")
        self.assertIn("Hisobot tayyorlash", body)
        self.assertIn("Nomi", body)
        self.client.force_authenticate(self.outsider)
        self.assertNotIn("Hisobot tayyorlash", self.client.get("/api/reports/export/").content.decode("utf-8-sig"))


class AssigneeSeenTests(APITestCase):
    def test_list_shows_viewed_flag_and_detail_marks_view(self):
        from accounts.models import User
        from tasks.models import Task, TaskAssignment
        boss = User.objects.create_user(username="boss_seen", password="pass12345", role="manager")
        emp = User.objects.create_user(username="emp_seen", password="pass12345", role="employee")
        task = Task.objects.create(title="T", creator=boss)
        TaskAssignment.objects.create(task=task, employee=emp)
        self.client.force_authenticate(emp)
        self.client.get(f"/api/tasks/{task.pk}/")
        self.client.force_authenticate(boss)
        data = self.client.get("/api/tasks/").json()
        results = data["results"] if isinstance(data, dict) else data
        item = next(t for t in results if t["id"] == task.pk)
        self.assertTrue(item["assignees"][0]["viewed"])
