from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Department, Position, User


class UserSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    position = serializers.SerializerMethodField()
    position_level = serializers.IntegerField(source="level", read_only=True)
    department = serializers.SerializerMethodField()
    manager_id = serializers.IntegerField(read_only=True, allow_null=True)
    manager_name = serializers.SerializerMethodField()
    has_team = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "display_name", "position", "position_level",
            "department", "manager_id", "manager_name", "is_staff",
            "must_change_password", "has_team",
        ]

    def get_has_team(self, obj):
        return bool(obj.get_subordinate_ids())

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
                  "position", "position_name", "manager", "manager_name", "is_active", "password"]

    def get_position_name(self, obj):
        return obj.position.name if obj.position_id else None

    def get_department_name(self, obj):
        return obj.department.name if obj.department_id else None

    def get_manager_name(self, obj):
        return obj.manager.display_name if obj.manager_id else None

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


class TeamEmployeeSerializer(serializers.ModelSerializer):
    """Rahbar o‘z jamoasiga xodim qo‘shishi va boshqarishi uchun."""
    password = serializers.CharField(write_only=True, required=False,
                                     style={"input_type": "password"})
    display_name = serializers.CharField(read_only=True)
    position = serializers.PrimaryKeyRelatedField(queryset=Position.objects.all())
    position_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "full_name", "display_name", "position", "position_name",
                  "is_active", "password"]

    def get_position_name(self, obj):
        return obj.position.name if obj.position_id else None

    def _check_position(self, value):
        request = self.context["request"]
        if value.level >= request.user.level:
            raise serializers.ValidationError(
                "Faqat o‘zingizdan past lavozimdagi xodimni biriktirishingiz mumkin.")
        return value

    def validate_position(self, value):
        return self._check_position(value)

    def validate(self, attrs):
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError({"password": "Yangi xodim uchun parol kiriting."})
        password = attrs.get("password")
        if password:
            candidate = User(username=attrs.get("username", getattr(self.instance, "username", "")))
            try:
                validate_password(password, user=candidate)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        password = validated_data.pop("password")
        user = User(**validated_data, manager=request.user, department=request.user.department)
        user.set_password(password)
        user.must_change_password = True
        user.save()
        return user

    def update(self, instance, validated_data):
        validated_data.pop("username", None)  # login yaratilgandan keyin o‘zgarmaydi
        password = validated_data.pop("password", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.set_password(password)
            instance.must_change_password = True
        instance.save()
        return instance

