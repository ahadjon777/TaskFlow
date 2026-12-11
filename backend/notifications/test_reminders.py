from io import StringIO
from datetime import date

from django.core.management import call_command
from django.test import TestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from accounts.models import Position, User
from notifications.models import Notification, ReminderLog
from tasks.models import Task, TaskAssignment, Status


class ReminderScheduleTests(TestCase):
    def setUp(self):
        pos = Position.objects.create(name="Xodim", level=10)
        self.emp = User.objects.create_user("e1", password="pass12345", position=pos)
        self.done_emp = User.objects.create_user("e2", password="pass12345", position=pos)
        today = date(2026, 12, 11)
        self.overdue = Task.objects.create(title="Eski", due_date=date(2026, 12, 1))
        TaskAssignment.objects.create(task=self.overdue, employee=self.emp)
        self.today_task = Task.objects.create(title="Bugungi", due_date=today)
        TaskAssignment.objects.create(task=self.today_task, employee=self.emp)
        TaskAssignment.objects.create(task=self.today_task, employee=self.done_emp,
                                      status=Status.DONE)

    def run_at(self, when):
        out = StringIO()
        call_command("send_reminders", now=when, stdout=out)
        return out.getvalue()

    def reminders(self):
        return Notification.objects.filter(kind=Notification.Kind.REMINDER)

    def test_overdue_at_three_fixed_hours(self):
        self.run_at("2026-12-11 09:05")
        self.assertEqual(self.reminders().filter(recipient=self.emp, task=self.overdue).count(), 1)
        self.run_at("2026-12-11 10:05")  # bu soat eslatma vaqti emas
        self.assertEqual(self.reminders().filter(task=self.overdue).count(), 1)
        self.run_at("2026-12-11 13:00")
        self.run_at("2026-12-11 17:00")
        self.assertEqual(self.reminders().filter(task=self.overdue).count(), 3)

    def test_same_hour_is_not_sent_twice(self):
        self.run_at("2026-12-11 09:00")
        self.run_at("2026-12-11 09:10")
        self.run_at("2026-12-11 09:20")
        self.assertEqual(self.reminders().filter(task=self.overdue).count(), 1)

    def test_deadline_every_two_hours_skips_done_assignments(self):
        self.run_at("2026-12-11 08:00")
        self.run_at("2026-12-11 10:00")
        self.run_at("2026-12-11 11:00")  # toq soat: yuborilmaydi
        self.assertEqual(self.reminders().filter(task=self.today_task, recipient=self.emp).count(), 2)
        self.assertFalse(self.reminders().filter(recipient=self.done_emp).exists())

    def test_night_hours_are_silent(self):
        self.run_at("2026-12-11 02:00")
        self.assertEqual(self.reminders().count(), 0)
        self.assertEqual(ReminderLog.objects.count(), 0)

    def test_invalid_time_format(self):
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            self.run_at("11.12.2026")


class DesktopAgentApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("agent", password="pass12345")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=self.user).key}")
        self.fresh = Notification.objects.create(recipient=self.user, message="Yangi", kind="reminder")
        other = User.objects.create_user("other", password="pass12345")
        Notification.objects.create(recipient=other, message="Boshqaniki")

    def test_pending_returns_only_own_undelivered(self):
        res = self.client.get("/api/notifications/desktop/pending/")
        self.assertEqual([n["message"] for n in res.data], ["Yangi"])
        self.assertEqual(res.data[0]["kind"], "reminder")

    def test_ack_marks_delivered(self):
        res = self.client.post("/api/notifications/desktop/ack/", {"ids": [self.fresh.pk]}, format="json")
        self.assertEqual(res.status_code, 204)
        self.assertEqual(self.client.get("/api/notifications/desktop/pending/").data, [])

    def test_ack_rejects_bad_ids(self):
        res = self.client.post("/api/notifications/desktop/ack/", {"ids": ["x"]}, format="json")
        self.assertEqual(res.status_code, 400)
