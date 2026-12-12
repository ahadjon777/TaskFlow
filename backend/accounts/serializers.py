from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import AdminLog, Department, Position, User


class UserSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    position = serializers.SerializerMethodField()
    position_level = serializers.IntegerField(source="level", read_only=True)
    department = serializers.SerializerMethodField()
    manager_id = serializers.IntegerField(read_only=True, allow_null=True)
    manager_name = serializers.SerializerMethodField()
    role = serializers.CharField(read_only=True)
    role_label = serializers.CharField(source="get_role_display", read_only=True)
    is_superadmin = serializers.BooleanField(read_only=True)
    is_manager = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "username", "display_name", "position", "position_level",
            "department", "manager_id", "manager_name", "role", "role_label",
            "is_superadmin", "is_manager", "must_change_password",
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
    manager_id = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = User
        fields = ["id", "display_name", "position", "department", "manager_id", "is_active"]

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


class EmployeeAdminSerializer(serializers.ModelSerializer):
    """Administrator uchun xodim yaratish va tahrirlash."""
    password = serializers.CharField(write_only=True, required=False, allow_blank=False,
                                     style={"input_type": "password"})
    display_name = serializers.CharField(read_only=True)
    department = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.all(), allow_null=True, required=False)
    position = serializers.PrimaryKeyRelatedField(
        queryset=Position.objects.all(), allow_null=True, required=False)
    manager = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), allow_null=True, required=False)

    position_name = serializers.SerializerMethodField()
    department_name = serializers.SerializerMethodField()
    manager_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "full_name", "display_name", "department", "department_name",
                  "position", "position_name", "manager", "manager_name", "role", "is_active",
                  "password"]

    def get_position_name(self, obj):
        return obj.position.name if obj.position_id else None

    def get_department_name(self, obj):
        return obj.department.name if obj.department_id else None

    def get_manager_name(self, obj):
        return obj.manager.display_name if obj.manager_id else None

    def validate_role(self, value):
        request = self.context.get("request")
        if self.instance is not None and request and self.instance.pk == request.user.pk \
                and value != "superadmin":
            raise serializers.ValidationError("O‘zingizning super admin rolingizni olib tashlay olmaysiz.")
        return value

    def validate_is_active(self, value):
        request = self.context.get("request")
        if self.instance is not None and request and self.instance.pk == request.user.pk and not value:
            raise serializers.ValidationError("O‘zingizni nofaol qilib bo‘lmaydi.")
        return value

    def validate_manager(self, value):
        if value is None or self.instance is None:
            return value
        if value.pk == self.instance.pk:
            raise serializers.ValidationError("Xodim o‘zining rahbari bo‘la olmaydi.")
        if value.pk in self.instance.get_subordinate_ids():
            raise serializers.ValidationError(
                "Bu xodim tanlangan xodimning bo‘ysunuvchisi, uni rahbar qilib bo‘lmaydi.")
        return value

    def validate(self, attrs):
        password = attrs.get("password")
        if self.instance is None and not password:
            raise serializers.ValidationError({"password": "Yangi xodim uchun parol kiriting."})
        if password:
            candidate = User(username=attrs.get("username", getattr(self.instance, "username", "")))
            try:
                validate_password(password, user=candidate)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.must_change_password = True
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.set_password(password)
            instance.must_change_password = True
        instance.save()
        return instance


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(style={"input_type": "password"})
    new_password = serializers.CharField(style={"input_type": "password"})

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["old_password"]):
            raise serializers.ValidationError({"old_password": "Joriy parol noto‘g‘ri."})
        try:
            validate_password(attrs["new_password"], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)})
        return attrs


class TeamMemberSerializer(serializers.ModelSerializer):
    """Rahbar faqat ko‘radi: jamoa a’zolari (o‘zgartirish super admin orqali)."""
    display_name = serializers.CharField(read_only=True)
    position_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "display_name", "position_name", "is_active"]

    def get_position_name(self, obj):
        return obj.position.name if obj.position_id else None



class AdminLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = AdminLog
        fields = ["id", "actor_name", "action", "target", "created_at"]

    def get_actor_name(self, obj):
        return obj.actor.display_name if obj.actor else "—"
