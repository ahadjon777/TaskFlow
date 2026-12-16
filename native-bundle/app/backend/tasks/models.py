from django.conf import settings
from django.db import models
from django.utils import timezone


class Priority(models.TextChoices):
    LOW = "low", "Past"
    MEDIUM = "medium", "O‘rta"
    HIGH = "high", "Yuqori"
    URGENT = "urgent", "Shoshilinch"


class Status(models.TextChoices):
    NEW = "new", "Yangi"
    IN_PROGRESS = "in_progress", "Jarayonda"
    DONE = "done", "Bajarilgan"
    CANCELLED = "cancelled", "Bekor qilingan"


class Task(models.Model):
    title = models.CharField("Nomi", max_length=200)
    description = models.TextField("Tavsif", blank=True)
    priority = models.CharField("Ustuvorlik", max_length=10,
                                choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField("Holat", max_length=12,
                              choices=Status.choices, default=Status.NEW)
    due_date = models.DateField("Bajarish muddati", null=True, blank=True)
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
        related_name="created_tasks", verbose_name="Topshiruvchi",
    )
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="delegated_tasks", verbose_name="Asosiy topshiriq (delegatsiya)",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Topshiriq"
        verbose_name_plural = "Topshiriqlar"
        indexes = [
            models.Index(fields=["status", "due_date"], name="task_status_due_idx"),
            models.Index(fields=["created_at"], name="task_created_idx"),
        ]

    def __str__(self):
        return self.title

    @property
    def is_closed(self):
        return self.status in (Status.DONE, Status.CANCELLED)

    @property
    def is_overdue(self):
        return bool(self.due_date and not self.is_closed
                    and self.due_date < timezone.localdate())


class TaskAssignment(models.Model):
    """Har bir bajaruvchi uchun alohida ijro yozuvi."""
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="assignments")
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="task_assignments",
    )
    status = models.CharField("Holat", max_length=12,
                              choices=Status.choices, default=Status.NEW)
    completed_at = models.DateTimeField(null=True, blank=True)
    viewed_at = models.DateTimeField("Ko‘rilgan vaqti", null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["task", "employee"], name="unique_task_employee"),
        ]
        verbose_name = "Topshiriq ijrosi"
        verbose_name_plural = "Topshiriq ijrolari"

    def __str__(self):
        return f"{self.task} → {self.employee}"


class TaskHistory(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="history")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+",
    )
    action = models.CharField(max_length=50)
    message = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = "Tarix yozuvi"
        verbose_name_plural = "Tarix"

    def __str__(self):
        return f"{self.task}: {self.message}"


class TaskComment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+",
    )
    body = models.TextField("Izoh", max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = "Izoh"
        verbose_name_plural = "Izohlar"

    def __str__(self):
        return f"{self.task}: {self.body[:40]}"


def attachment_upload_to(instance, filename):
    return f"attachments/{instance.task_id}/{filename}"


class TaskAttachment(models.Model):
    MAX_SIZE = 10 * 1024 * 1024  # 10 MB

    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="attachments")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+",
    )
    file = models.FileField("Fayl", upload_to=attachment_upload_to)
    original_name = models.CharField("Fayl nomi", max_length=255)
    size = models.PositiveIntegerField("Hajmi (bayt)", default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = "Ilova fayl"
        verbose_name_plural = "Ilova fayllar"

    def __str__(self):
        return f"{self.task}: {self.original_name}"
