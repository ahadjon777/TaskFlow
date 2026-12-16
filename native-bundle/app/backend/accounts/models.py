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


class Role(models.TextChoices):
    SUPERADMIN = "superadmin", "Super admin"
    MANAGER = "manager", "Rahbar"
    EMPLOYEE = "employee", "Xodim"


class User(AbstractUser):
    role = models.CharField("Rol", max_length=12, choices=Role.choices, default=Role.EMPLOYEE,
                            help_text="Hisob va tuzilmani faqat super admin boshqaradi.")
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

    def save(self, *args, **kwargs):
        # Superuser avtomatik super admin bo‘ladi; super admin Django paneliga ham kira oladi
        if self.is_superuser:
            self.role = Role.SUPERADMIN
        if self.role == Role.SUPERADMIN:
            self.is_staff = True
            self.is_superuser = True
        else:
            self.is_staff = False
            self.is_superuser = False
        super().save(*args, **kwargs)

    @property
    def is_superadmin(self):
        return self.role == Role.SUPERADMIN

    @property
    def is_manager(self):
        return self.role == Role.MANAGER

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


class AdminLog(models.Model):
    """Super admin harakatlari jurnali: kim, nima qildi, qachon."""
    actor = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="+",
                              verbose_name="Bajaruvchi")
    action = models.CharField("Harakat", max_length=200)
    target = models.CharField("Obyekt", max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Admin jurnali"
        verbose_name_plural = "Admin jurnali"

    def __str__(self):
        return f"{self.actor}: {self.action} — {self.target}"
