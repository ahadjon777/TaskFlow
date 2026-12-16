from django.contrib import admin

from .models import Task, TaskAssignment, TaskComment, TaskHistory


class AssignmentInline(admin.TabularInline):
    model = TaskAssignment
    extra = 0


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "priority", "status", "due_date", "creator", "created_at")
    list_filter = ("status", "priority")
    search_fields = ("title", "description")
    inlines = [AssignmentInline]


@admin.register(TaskHistory)
class TaskHistoryAdmin(admin.ModelAdmin):
    list_display = ("task", "actor", "action", "message", "created_at")
    list_filter = ("action",)


@admin.register(TaskComment)
class TaskCommentAdmin(admin.ModelAdmin):
    list_display = ("task", "author", "created_at")
