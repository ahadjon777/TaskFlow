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
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Department, Position, User
from .serializers import (
    DepartmentSerializer, EmployeeAdminSerializer, EmployeeSerializer, PasswordChangeSerializer,
    PositionSerializer, TeamEmployeeSerializer, UserSerializer,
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
        if user.is_staff:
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

class AdminEmployeeListCreateView(ListCreateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = EmployeeAdminSerializer

    def get_queryset(self):
        qs = User.objects.select_related("position", "department", "manager").order_by(
            "full_name", "username")
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(username__icontains=q))
        return qs


class AdminEmployeeDetailView(RetrieveUpdateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = EmployeeAdminSerializer
    queryset = User.objects.select_related("position", "department", "manager")


class AdminDepartmentListCreateView(ListCreateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.all()
    pagination_class = None


class AdminPositionListCreateView(ListCreateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = PositionSerializer
    queryset = Position.objects.all()
    pagination_class = None


class PasswordChangeView(APIView):
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.must_change_password = False
        request.user.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminDepartmentDetailView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.all()

    def perform_destroy(self, instance):
        if instance.employees.exists() or instance.children.exists():
            raise ValidationError(
                "Bu bo‘limda xodim yoki ichki bo‘lim bor. Avval ularni boshqa joyga o‘tkazing.")
        instance.delete()


class AdminPositionDetailView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = PositionSerializer
    queryset = Position.objects.all()

    def perform_destroy(self, instance):
        if instance.employees.exists():
            raise ValidationError(
                "Bu lavozimda xodim bor. Avval xodimlarning lavozimini o‘zgartiring.")
        instance.delete()


class TeamEmployeeListCreateView(ListCreateAPIView):
    """Rahbar o‘z jamoasini (bevosita va bilvosita bo‘ysunuvchilar) ko‘radi va xodim qo‘shadi."""
    serializer_class = TeamEmployeeSerializer

    def get_queryset(self):
        ids = self.request.user.get_subordinate_ids()
        return (User.objects.filter(pk__in=ids)
                .select_related("position").order_by("full_name", "username"))

    def create(self, request, *args, **kwargs):
        if not request.user.position_id:
            raise ValidationError("Sizga lavozim belgilanmagan, jamoa yarata olmaysiz.")
        return super().create(request, *args, **kwargs)


class TeamEmployeeDetailView(RetrieveUpdateAPIView):
    serializer_class = TeamEmployeeSerializer

    def get_queryset(self):
        ids = self.request.user.get_subordinate_ids()
        return User.objects.filter(pk__in=ids).select_related("position")
