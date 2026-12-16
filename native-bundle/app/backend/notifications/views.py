import secrets
from datetime import timedelta

from django.contrib.auth import authenticate
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.audit import log_action

from .kit import build_kit
from .services import notify
from .models import DeviceToken, Notification, ReminderSettings
from .serializers import NotificationSerializer, ReminderSettingsSerializer


class NotificationListView(ListAPIView):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        qs = Notification.objects.filter(recipient=self.request.user)
        if self.request.query_params.get("unread") in ("1", "true"):
            qs = qs.filter(is_read=False)
        return qs


class NotificationReadView(APIView):
    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
        if not notification.is_read:
            notification.is_read = True
            notification.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notification).data)


class NotificationReadAllView(APIView):
    def post(self, request):
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        return Response(status=status.HTTP_204_NO_CONTENT)


class DesktopPendingView(ListAPIView):
    """Windows agent uchun: oxirgi 24 soatda hali ko‘rsatilmagan bildirishnomalar."""
    serializer_class = NotificationSerializer
    pagination_class = None

    def get_queryset(self):
        since = timezone.now() - timedelta(hours=24)
        return (Notification.objects
                .filter(recipient=self.request.user, desktop_delivered=False, created_at__gte=since)
                .order_by("created_at", "id")[:50])


class DesktopAckView(APIView):
    def post(self, request):
        ids = request.data.get("ids", [])
        if not isinstance(ids, list) or not all(isinstance(i, int) for i in ids):
            raise ValidationError({"ids": "Butun sonlar ro‘yxati kerak."})
        Notification.objects.filter(recipient=request.user, pk__in=ids).update(desktop_delivered=True)
        return Response(status=status.HTTP_204_NO_CONTENT)


class UnreadCountView(APIView):
    def get(self, request):
        count = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return Response({"unread_count": count})


class DevicePairView(APIView):
    """Agent bir marta login/parol bilan kiradi va o‘zi uchun qurilma tokenini oladi."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        username = (request.data.get("username") or "").strip()
        password = request.data.get("password") or ""
        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            return Response({"detail": "Login yoki parol noto‘g‘ri."},
                            status=status.HTTP_400_BAD_REQUEST)
        name = (request.data.get("device") or "Kompyuter").strip()[:100]
        DeviceToken.objects.filter(user=user, name=name).delete()
        device = DeviceToken.objects.create(user=user, name=name, key=secrets.token_hex(32))
        return Response({"device_token": device.key, "display_name": user.display_name},
                        status=status.HTTP_201_CREATED)


class ReminderSettingsView(APIView):
    """O‘qish: hamma foydalanuvchi (agent ham). Yozish: faqat super admin."""

    def get(self, request):
        return Response(ReminderSettingsSerializer(ReminderSettings.get_solo()).data)

    def put(self, request):
        if not request.user.is_superadmin:
            raise PermissionDenied("Bildirishnoma sozlamalarini faqat super admin o‘zgartiradi.")
        settings_obj = ReminderSettings.get_solo()
        serializer = ReminderSettingsSerializer(settings_obj, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_action(request.user, "Bildirishnoma sozlamalarini o‘zgartirdi", "Bildirishnoma sozlamalari")
        return Response(serializer.data)


class AgentKitView(APIView):
    """Foydalanuvchi o‘zi uchun Windows agent to‘plamini yuklab oladi (parolsiz)."""

    def get(self, request):
        server_url = request.build_absolute_uri("/").rstrip("/")
        data = build_kit(request.user, server_url)
        response = HttpResponse(data, content_type="application/zip")
        response["Content-Disposition"] = 'attachment; filename="TaskFlow-agent.zip"'
        return response


class DeviceListView(APIView):
    """Foydalanuvchining agent kompyuterlari va ularning oxirgi aloqasi."""

    def get(self, request):
        now = timezone.now()
        devices = DeviceToken.objects.filter(user=request.user).order_by("-last_used_at", "-id")
        data = [{
            "id": d.pk,
            "name": d.name,
            "last_used_at": d.last_used_at,
            "online": bool(d.last_used_at and now - d.last_used_at < timedelta(minutes=3)),
        } for d in devices]
        return Response(data)


class DesktopTestView(APIView):
    """Sinov eslatmasi: agent 1 daqiqa ichida ekranda (va ovozda) ko‘rsatishi kerak."""

    def post(self, request):
        notify(request.user, None,
               "Sinov eslatmasi: agar bu xabar ekranda va ovozda chiqsa, agent ishlayapti.",
               kind=Notification.Kind.REMINDER)
        return Response({"detail": "Sinov eslatmasi yuborildi. 1 daqiqa ichida chiqishi kerak."},
                        status=status.HTTP_201_CREATED)
