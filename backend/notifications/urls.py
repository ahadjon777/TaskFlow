from django.urls import path

from .views import (
    AgentKitView, DesktopAckView, DesktopPendingView, DesktopTestView, DeviceListView,
    DevicePairView, NotificationListView,
    NotificationReadAllView, NotificationReadView, ReminderSettingsView, UnreadCountView,
)

urlpatterns = [
    path("", NotificationListView.as_view(), name="notification-list"),
    path("unread-count/", UnreadCountView.as_view(), name="notification-unread-count"),
    path("read-all/", NotificationReadAllView.as_view(), name="notification-read-all"),
    path("<int:pk>/read/", NotificationReadView.as_view(), name="notification-read"),
    path("desktop/pending/", DesktopPendingView.as_view(), name="notification-desktop-pending"),
    path("desktop/ack/", DesktopAckView.as_view(), name="notification-desktop-ack"),
    path("desktop/pair/", DevicePairView.as_view(), name="notification-desktop-pair"),
    path("settings/", ReminderSettingsView.as_view(), name="notification-settings"),
    path("desktop/kit/", AgentKitView.as_view(), name="notification-desktop-kit"),
    path("desktop/devices/", DeviceListView.as_view(), name="notification-desktop-devices"),
    path("desktop/test/", DesktopTestView.as_view(), name="notification-desktop-test"),
]
