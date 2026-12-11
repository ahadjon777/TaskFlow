from django.urls import path

from .views import (
    DesktopAckView, DesktopPendingView, NotificationListView, NotificationReadAllView,
    NotificationReadView, UnreadCountView,
)

urlpatterns = [
    path("", NotificationListView.as_view(), name="notification-list"),
    path("unread-count/", UnreadCountView.as_view(), name="notification-unread-count"),
    path("read-all/", NotificationReadAllView.as_view(), name="notification-read-all"),
    path("<int:pk>/read/", NotificationReadView.as_view(), name="notification-read"),
    path("desktop/pending/", DesktopPendingView.as_view(), name="notification-desktop-pending"),
    path("desktop/ack/", DesktopAckView.as_view(), name="notification-desktop-ack"),
]
