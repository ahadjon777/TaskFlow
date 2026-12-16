from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Department, Position, User


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "parent")
    search_fields = ("name",)


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = ("name", "level")
    ordering = ("-level",)


@admin.register(User)
class EmployeeAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Tashkiliy ma’lumot", {"fields": ("full_name", "department", "position", "manager")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Tashkiliy ma’lumot", {"fields": ("full_name", "department", "position", "manager")}),
    )
    list_display = ("username", "full_name", "position", "department", "manager", "is_active")
    list_filter = ("position", "department", "is_active")
    search_fields = ("username", "full_name")
