from rest_framework import serializers

from .models import Department, Position, User


class UserSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    position = serializers.SerializerMethodField()
    position_level = serializers.IntegerField(source="level", read_only=True)
    department = serializers.SerializerMethodField()
    manager_id = serializers.IntegerField(read_only=True, allow_null=True)
    manager_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "display_name", "position", "position_level",
            "department", "manager_id", "manager_name", "is_staff",
        ]

    def get_position(self, obj):
        return obj.position.name if obj.position_id else None

    def get_department(self, obj):
        return obj.department.name if obj.department_id else None

    def get_manager_name(self, obj):
        return obj.manager.display_name if obj.manager_id else None


class EmployeeSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    position = serializers.SerializerMethodField()
    department = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "display_name", "position", "department"]

    def get_position(self, obj):
        return obj.position.name if obj.position_id else None

    def get_department(self, obj):
        return obj.department.name if obj.department_id else None


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "parent"]


class PositionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Position
        fields = ["id", "name", "level"]
