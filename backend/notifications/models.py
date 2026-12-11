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
