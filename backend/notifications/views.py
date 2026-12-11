from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .serializers import NotificationSerializer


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
