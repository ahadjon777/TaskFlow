from datetime import datetime

from django.test import TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from accounts.models import User
from notifications.management.commands.send_reminders import due_slots
from notifications.models import DeviceToken, ReminderSettings


class DeviceAgentTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("agent_user", password="pass12345")

    def test_pair_returns_device_token_and_keeps_browser_session(self):
        browser_token = Token.objects.create(user=self.user)
        res = self.client.post("/api/notifications/desktop/pair/", {
            "username": "agent_user", "password": "pass12345", "device": "PC-1",
        }, format="json")
        self.assertEqual(res.status_code, 201)
        key = res.data["device_token"]
        # Agent kirgani brauzer tokenini o‘chirmasligi kerak
        self.assertTrue(Token.objects.filter(pk=browser_token.pk).exists())

        self.client.credentials(HTTP_AUTHORIZATION=f"Device {key}")
        self.assertEqual(self.client.get("/api/notifications/desktop/pending/").status_code, 200)
        self.assertIsNotNone(DeviceToken.objects.get(key=key).last_used_at)

    def test_pair_again_replaces_same_device_name(self):
        for _ in range(2):
            self.client.post("/api/notifications/desktop/pair/", {
                "username": "agent_user", "password": "pass12345", "device": "PC-1"}, format="json")
        self.assertEqual(DeviceToken.objects.filter(user=self.user, name="PC-1").count(), 1)

    def test_pair_wrong_password(self):
        res = self.client.post("/api/notifications/desktop/pair/", {
            "username": "agent_user", "password": "xato"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_bad_device_token_is_rejected(self):
        self.client.credentials(HTTP_AUTHORIZATION="Device nomalum")
        self.assertEqual(self.client.get("/api/notifications/desktop/pending/").status_code, 401)


class ReminderSettingsApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user("sa", password="pass12345", role="superadmin")
        self.emp = User.objects.create_user("emp", password="pass12345")

    def test_everyone_reads_settings(self):
        self.client.force_authenticate(self.emp)
        res = self.client.get("/api/notifications/settings/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["overdue_hours"], "9,13,17")

    def test_only_superadmin_writes_settings(self):
        self.client.force_authenticate(self.emp)
        res = self.client.put("/api/notifications/settings/", {"overdue_hours": "10"}, format="json")
        self.assertEqual(res.status_code, 403)

    def test_superadmin_changes_times_and_sound(self):
        self.client.force_authenticate(self.admin)
        res = self.client.put("/api/notifications/settings/", {
            "overdue_hours": "10, 15", "deadline_start_hour": 9, "deadline_end_hour": 18,
            "deadline_interval_hours": 3, "sound_enabled": True,
            "sound_default": "IM", "sound_reminder": "LoopingAlarm",
        }, format="json")
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["overdue_hours"], "10,15")
        settings_obj = ReminderSettings.get_solo()
        self.assertEqual(settings_obj.deadline_hour_set(), {9, 12, 15, 18})

    def test_invalid_values_rejected(self):
        self.client.force_authenticate(self.admin)
        bad = [{"overdue_hours": "25"}, {"overdue_hours": "abc"},
               {"deadline_start_hour": 20, "deadline_end_hour": 8},
               {"deadline_interval_hours": 0}, {"sound_reminder": "Yoq"}]
        for payload in bad:
            res = self.client.put("/api/notifications/settings/", payload, format="json")
            self.assertEqual(res.status_code, 400, payload)


class SettingsDrivenScheduleTests(TestCase):
    def test_due_slots_follow_settings(self):
        config = ReminderSettings.get_solo()
        config.overdue_hours = "10"
        config.save()
        now = timezone.make_aware(datetime(2026, 12, 12, 10, 5), timezone.get_current_timezone())
        kinds = [kind for kind, _ in due_slots(now)]
        self.assertEqual(kinds, ["overdue", "deadline"])
        nine = timezone.make_aware(datetime(2026, 12, 12, 9, 5), timezone.get_current_timezone())
        self.assertEqual(due_slots(nine), [])  # 9:00 standart sozlamada eslatma soati emas

    def test_sound_disabled_flag_persists(self):
        config = ReminderSettings.get_solo()
        config.sound_enabled = False
        config.save()
        self.assertFalse(ReminderSettings.get_solo().sound_enabled)
