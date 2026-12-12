from rest_framework import serializers

from .models import Notification, ReminderSettings


class NotificationSerializer(serializers.ModelSerializer):
    task_id = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = Notification
        fields = ["id", "message", "is_read", "created_at", "task_id", "kind"]


class ReminderSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReminderSettings
        fields = [
            "overdue_hours", "deadline_start_hour", "deadline_end_hour", "deadline_interval_hours",
            "sound_enabled", "sound_default", "sound_reminder", "voice",
        ]

    def validate_overdue_hours(self, value):
        try:
            hours = [int(x) for x in value.split(",") if x.strip()]
        except ValueError:
            raise serializers.ValidationError("Soatlarni vergul bilan yozing, masalan: 9,13,17")
        if not hours or any(h < 0 or h > 23 for h in hours):
            raise serializers.ValidationError("Soatlar 0 dan 23 gacha bo‘lishi kerak.")
        return ",".join(str(h) for h in sorted(set(hours)))

    def validate(self, attrs):
        current = self.instance
        start = attrs.get("deadline_start_hour", current.deadline_start_hour if current else 8)
        end = attrs.get("deadline_end_hour", current.deadline_end_hour if current else 20)
        interval = attrs.get("deadline_interval_hours",
                             current.deadline_interval_hours if current else 2)
        if start > 23 or end > 23 or start > end:
            raise serializers.ValidationError("Boshlanish va tugash soatlari 0–23 oralig‘ida, boshlanish tugashdan oldin bo‘lsin.")
        if not 1 <= interval <= 12:
            raise serializers.ValidationError("Oraliq 1 dan 12 soatgacha bo‘lishi kerak.")
        return attrs
