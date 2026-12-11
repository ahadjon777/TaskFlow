from django.contrib.auth.models import AbstractUser
from django.db import models


class Department(models.Model):
    name = models.CharField("Bo‘lim nomi", max_length=150, unique=True)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="children", verbose_name="Ota bo‘lim",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Bo‘lim"
        verbose_name_plural = "Bo‘limlar"

    def __str__(self):
        return self.name


class Position(models.Model):
    name = models.CharField("Lavozim nomi", max_length=150, unique=True)
    level = models.PositiveSmallIntegerField(
        "Daraja",
        default=10,
        help_text="Qanchalik katta bo‘lsa, lavozim shunchalik yuqori. "
                  "Rahbar faqat o‘zidan past darajadagi xodimga topshiriq beradi.",
    )

    class Meta:
        ordering = ["-level", "name"]
        verbose_name = "Lavozim"
        verbose_name_plural = "Lavozimlar"

    def __str__(self):
        return f"{self.name} (daraja {self.level})"


class User(AbstractUser):
    full_name = models.CharField("To‘liq ism", max_length=200, blank=True)
    department = models.ForeignKey(
        Department, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="employees", verbose_name="Bo‘lim",
    )
    position = models.ForeignKey(
        Position, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="employees", verbose_name="Lavozim",
    )
    manager = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="subordinates", verbose_name="Bevosita rahbar",
    )
    must_change_password = models.BooleanField(
        "Parolni o‘zgartirishi shart", default=False,
        help_text="Yangi hisob yaratilganda belgilanadi; birinchi kirishda parol almashtiriladi.",
    )

    class Meta:
        ordering = ["full_name", "username"]
        verbose_name = "Xodim"
        verbose_name_plural = "Xodimlar"

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        return self.full_name or self.get_full_name() or self.username

    @property
    def level(self):
        return self.position.level if self.position_id else 0

    def get_subordinate_ids(self):
        """Barcha bevosita va bilvosita bo‘ysunuvchilar ID lari (boshqaruv zanjiri)."""
        found = set()
        frontier = [self.pk]
        while frontier:
            children = User.objects.filter(manager_id__in=frontier).values_list("pk", flat=True)
            frontier = [pk for pk in children if pk not in found and pk != self.pk]
            found.update(frontier)
        return found
