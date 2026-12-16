from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        INFO = "info", "Xabar"
        REMINDER = "reminder", "Eslatma"

    kind = models.CharField("Turi", max_length=10, choices=Kind.choices, default=Kind.INFO)
    desktop_delivered = models.BooleanField(
        "Desktop agentga yetkazilgan", default=False,
        help_text="Windows agent bu bildirishnomani ko‘rsatgach belgilanadi.")
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="notifications", verbose_name="Qabul qiluvchi",
    )
    task = models.ForeignKey(
        "tasks.Task", null=True, blank=True, on_delete=models.CASCADE,
        related_name="notifications", verbose_name="Topshiriq",
    )
    message = models.CharField("Xabar", max_length=300)
    is_read = models.BooleanField("O‘qilgan", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Bildirishnoma"
        verbose_name_plural = "Bildirishnomalar"

    def __str__(self):
        return self.message


class ReminderLog(models.Model):
    """Bir xil eslatma ikki marta yuborilmasligi uchun (xodim, topshiriq, vaqt bo‘lagi)."""
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                  related_name="reminder_logs")
    task = models.ForeignKey("tasks.Task", on_delete=models.CASCADE, related_name="reminder_logs")
    slot = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["recipient", "task", "slot"], name="unique_reminder_slot"),
        ]
        verbose_name = "Eslatma jurnali"


SOUND_CHOICES = [
    ("Default", "Standart xabar ovozi"),
    ("Reminder", "Eslatma ovozi"),
    ("IM", "Tezkor xabar (IM)"),
    ("Mail", "Xat (Mail)"),
    ("SMS", "SMS"),
    ("LoopingAlarm", "Signal (takrorlanadi)"),
    ("LoopingCall", "Qo‘ng‘iroq (takrorlanadi)"),
    ("Silent", "Ovozsiz"),
]


class DeviceToken(models.Model):
    """Windows agent uchun alohida kirish kaliti. Brauzer sessiyasini bekor qilmaydi."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="device_tokens")
    name = models.CharField("Kompyuter nomi", max_length=100, default="Kompyuter")
    key = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Qurilma tokeni"
        verbose_name_plural = "Qurilma tokenlari"

    def __str__(self):
        return f"{self.user} @ {self.name}"


class ReminderSettings(models.Model):
    """Bildirishnoma va eslatmalar sozlamasi. Faqat bitta yozuv (pk=1)."""
    overdue_hours = models.CharField(
        "Muddati o‘tganlar eslatmasi (soatlar)", max_length=40, default="9,13,17",
        help_text="Vergul bilan: masalan 9,13,17")
    deadline_start_hour = models.PositiveSmallIntegerField("Bugun tugaydiganlar: boshlanish soati", default=8)
    deadline_end_hour = models.PositiveSmallIntegerField("Bugun tugaydiganlar: tugash soati", default=20)
    deadline_interval_hours = models.PositiveSmallIntegerField("Bugun tugaydiganlar: oralig‘i (soat)", default=2)
    sound_enabled = models.BooleanField("Ovozli bildirishnoma", default=True)
    sound_default = models.CharField("Oddiy xabar ovozi", max_length=20, choices=SOUND_CHOICES, default="Default")
    sound_reminder = models.CharField("Eslatma ovozi", max_length=20, choices=SOUND_CHOICES, default="Reminder")
    voice = models.CharField(
        "Ovozli o‘qish", max_length=10, default="none",
        choices=[("none", "Ovozsiz"), ("female", "Ayol ovozi"), ("male", "Erkak ovozi")],
        help_text="Eslatma matnini kompyuter ovozi bilan o‘qiydi.")

    class Meta:
        verbose_name = "Bildirishnoma sozlamasi"
        verbose_name_plural = "Bildirishnoma sozlamalari"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def overdue_hour_set(self):
        return {int(x) for x in self.overdue_hours.split(",") if x.strip()}

    def deadline_hour_set(self):
        if self.deadline_interval_hours < 1:
            return set()
        return set(range(self.deadline_start_hour, self.deadline_end_hour + 1,
                         self.deadline_interval_hours))
