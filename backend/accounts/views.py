from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from django.db.models import Q
from rest_framework.exceptions import ValidationError
from rest_framework.generics import (
    ListAPIView, ListCreateAPIView, RetrieveAPIView, RetrieveUpdateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny

from .permissions import IsSuperAdmin
from rest_framework.response import Response
from rest_framework.views import APIView

from .audit import AuditMixin
from .importer import MAX_BYTES, MAX_ROWS, build_template, import_employees, read_rows
from .models import AdminLog, Department, Position, User
from django.http import HttpResponse
from .serializers import (
    DepartmentSerializer, EmployeeAdminSerializer, EmployeeSerializer, PasswordChangeSerializer,
    AdminLogSerializer, PositionSerializer, TeamMemberSerializer, UserSerializer,
)


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        username = (request.data.get("username") or "").strip()
        password = request.data.get("password") or ""
        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            return Response({"detail": "Login yoki parol noto‘g‘ri."},
                            status=status.HTTP_400_BAD_REQUEST)
        # Har bir kirishda yangi token: eski sessiya bekor qilinadi, muddat yangilanadi
        Token.objects.filter(user=user).delete()
        token = Token.objects.create(user=user)
        return Response({"token": token.key, "user": UserSerializer(user).data})


class LogoutView(APIView):
    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(RetrieveAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class EmployeeListView(ListAPIView):
    serializer_class = EmployeeSerializer

    def get_queryset(self):
        return (User.objects.filter(is_active=True)
                .select_related("position", "department").order_by("full_name", "username"))


class AssignableEmployeeListView(ListAPIView):
    """Joriy foydalanuvchi topshiriq bera oladigan xodimlar (o‘zidan past darajadagilar)."""
    serializer_class = EmployeeSerializer

    def get_queryset(self):
        user = self.request.user
        qs = (User.objects.filter(is_active=True).exclude(pk=user.pk)
              .select_related("position", "department").order_by("full_name", "username"))
        if user.is_superadmin:
            return qs
        if not user.position_id:
            return qs.none()
        return qs.filter(position__level__lt=user.level)


class DepartmentListView(ListAPIView):
    serializer_class = DepartmentSerializer
    queryset = Department.objects.all()
    pagination_class = None


class PositionListView(ListAPIView):
    serializer_class = PositionSerializer
    queryset = Position.objects.all()
    pagination_class = None


# ---------- Administrator: xodimlar va tuzilma boshqaruvi ----------

class AdminEmployeeListCreateView(AuditMixin, ListCreateAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = EmployeeAdminSerializer
    audit_label = "Xodim"

    def get_queryset(self):
        qs = User.objects.select_related("position", "department", "manager").order_by(
            "full_name", "username")
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(username__icontains=q))
        return qs


class AdminEmployeeDetailView(AuditMixin, RetrieveUpdateAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = EmployeeAdminSerializer
    queryset = User.objects.select_related("position", "department", "manager")
    audit_label = "Xodim"


class AdminDepartmentListCreateView(AuditMixin, ListCreateAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.all()
    pagination_class = None
    audit_label = "Bo‘lim"


class AdminPositionListCreateView(AuditMixin, ListCreateAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = PositionSerializer
    queryset = Position.objects.all()
    pagination_class = None
    audit_label = "Lavozim"


class PasswordChangeView(APIView):
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.must_change_password = False
        request.user.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminDepartmentDetailView(AuditMixin, RetrieveUpdateDestroyAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.all()
    audit_label = "Bo‘lim"

    def perform_destroy(self, instance):
        if instance.employees.exists() or instance.children.exists():
            raise ValidationError(
                "Bu bo‘limda xodim yoki ichki bo‘lim bor. Avval ularni boshqa joyga o‘tkazing.")
        super().perform_destroy(instance)


class AdminPositionDetailView(AuditMixin, RetrieveUpdateDestroyAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = PositionSerializer
    queryset = Position.objects.all()
    audit_label = "Lavozim"

    def perform_destroy(self, instance):
        if instance.employees.exists():
            raise ValidationError(
                "Bu lavozimda xodim bor. Avval xodimlarning lavozimini o‘zgartiring.")
        super().perform_destroy(instance)


class TeamMemberListView(ListAPIView):
    """Rahbar o‘z jamoasini (bevosita va bilvosita) faqat ko‘radi."""
    serializer_class = TeamMemberSerializer
    pagination_class = None

    def get_queryset(self):
        ids = self.request.user.get_subordinate_ids()
        return User.objects.filter(pk__in=ids).order_by("full_name", "username")


class AdminLogListView(ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminLogSerializer
    queryset = AdminLog.objects.select_related("actor").all()


class AdminEmployeeTemplateView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        response = HttpResponse(
            build_template(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = 'attachment; filename="xodimlar-shablon.xlsx"'
        return response


class AdminEmployeeImportView(APIView):
    permission_classes = [IsSuperAdmin]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            raise ValidationError({"file": "Fayl tanlanmagan."})
        if upload.size > MAX_BYTES:
            raise ValidationError({"file": "Fayl 2 MB dan katta bo‘lmasligi kerak."})
        try:
            rows = read_rows(upload)
        except ValueError as exc:
            raise ValidationError({"file": str(exc)})
        except Exception:
            raise ValidationError({"file": "Faylni o‘qib bo‘lmadi. Shablondan foydalaning."})
        if len(rows) > MAX_ROWS:
            raise ValidationError({"file": f"Bir martada ko‘pi bilan {MAX_ROWS} ta qator."})
        result = import_employees(rows, request.user, request)
        return Response(result, status=status.HTTP_200_OK)
