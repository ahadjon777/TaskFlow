from rest_framework import serializers

from .models import Priority, Status, Task, TaskAssignment, TaskAttachment, TaskComment, TaskHistory
from .services import can_manage_task, can_update_assignment, visible_tasks


class AssignmentSerializer(serializers.ModelSerializer):
    employee_id = serializers.IntegerField(read_only=True)
    employee_name = serializers.CharField(source="employee.display_name", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    can_update = serializers.SerializerMethodField()

    class Meta:
        model = TaskAssignment
        fields = ["id", "employee_id", "employee_name", "status", "status_label",
                  "completed_at", "viewed_at", "can_update"]

    def get_can_update(self, obj):
        request = self.context.get("request")
        return bool(request) and can_update_assignment(request.user, obj)


class HistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = TaskHistory
        fields = ["id", "action", "message", "actor_name", "created_at"]

    def get_actor_name(self, obj):
        return obj.actor.display_name if obj.actor_id else None


class TaskListSerializer(serializers.ModelSerializer):
    priority_label = serializers.CharField(source="get_priority_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)
    creator_id = serializers.IntegerField(read_only=True, allow_null=True)
    creator_name = serializers.SerializerMethodField()
    assignees = serializers.SerializerMethodField()
    parent_id = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = Task
        fields = ["id", "title", "priority", "priority_label", "status", "status_label",
                  "due_date", "is_overdue", "creator_id", "creator_name", "assignees",
                  "parent_id", "created_at", "completed_at"]

    def get_creator_name(self, obj):
        return obj.creator.display_name if obj.creator_id else None

    def get_assignees(self, obj):
        return [
            {"id": a.employee_id, "name": a.employee.display_name, "status": a.status,
             "viewed": a.viewed_at is not None}
            for a in obj.assignments.all()
        ]


class TaskDetailSerializer(TaskListSerializer):
    assignments = AssignmentSerializer(many=True, read_only=True)
    history = HistorySerializer(many=True, read_only=True)
    delegated = serializers.SerializerMethodField()
    can_manage = serializers.SerializerMethodField()
    can_cancel = serializers.SerializerMethodField()

    class Meta(TaskListSerializer.Meta):
        fields = TaskListSerializer.Meta.fields + [
            "description", "assignments", "history", "delegated",
            "can_manage", "can_cancel", "can_edit",
        ]

    def get_delegated(self, obj):
        return [{"id": t.pk, "title": t.title, "status": t.status}
                for t in obj.delegated_tasks.all()]

    def get_can_manage(self, obj):
        request = self.context["request"]
        return can_manage_task(request.user, obj)

    def get_can_cancel(self, obj):
        user = self.context["request"].user
        return (user.is_superadmin or obj.creator_id == user.pk) and not obj.is_closed

    can_edit = serializers.SerializerMethodField()

    def get_can_edit(self, obj):
        user = self.context["request"].user
        return (user.is_superadmin or obj.creator_id == user.pk) and not obj.is_closed


class TaskCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    priority = serializers.ChoiceField(choices=Priority.choices, default=Priority.MEDIUM)
    due_date = serializers.DateField(required=False, allow_null=True, default=None)
    assignee_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), allow_empty=False)
    parent_id = serializers.IntegerField(required=False, allow_null=True, default=None)

    def validate_parent_id(self, value):
        if value is None:
            return None
        user = self.context["request"].user
        parent = visible_tasks(user).filter(pk=value).first()
        if parent is None:
            raise serializers.ValidationError(
                "Asosiy topshiriq topilmadi yoki ko‘rish huquqingiz yo‘q.")
        return parent


class StatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[
        Status.NEW, Status.IN_PROGRESS, Status.DONE,
    ])
    employee_id = serializers.IntegerField(required=False, allow_null=True, default=None)


class TaskUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    priority = serializers.ChoiceField(choices=Priority.choices, required=False)
    due_date = serializers.DateField(required=False, allow_null=True)


class TaskCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    is_mine = serializers.SerializerMethodField()

    class Meta:
        model = TaskComment
        fields = ["id", "body", "author_name", "is_mine", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_author_name(self, obj):
        return obj.author.display_name if obj.author_id else "O‘chirilgan foydalanuvchi"

    def get_is_mine(self, obj):
        request = self.context.get("request")
        return bool(request and obj.author_id == request.user.pk)


class TaskAttachmentSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="original_name", read_only=True)
    uploaded_by_name = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()

    class Meta:
        model = TaskAttachment
        fields = ["id", "name", "size", "uploaded_by_name", "created_at", "can_delete"]

    def get_uploaded_by_name(self, obj):
        return obj.uploaded_by.display_name if obj.uploaded_by else "—"

    def get_can_delete(self, obj):
        user = self.context["request"].user
        return user.is_superadmin or obj.uploaded_by_id == user.pk
