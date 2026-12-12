from django.utils import timezone
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .models import DeviceToken


class DeviceTokenAuthentication(BaseAuthentication):
    """Windows agent: 'Authorization: Device <kalit>'. Brauzer tokenidan alohida."""

    keyword = b"device"

    def authenticate(self, request):
        header = get_authorization_header(request).split()
        if not header or header[0].lower() != self.keyword:
            return None
        if len(header) != 2:
            raise AuthenticationFailed("Qurilma tokeni noto‘g‘ri formatda.")
        try:
            device = DeviceToken.objects.select_related("user").get(key=header[1].decode())
        except (DeviceToken.DoesNotExist, UnicodeDecodeError):
            raise AuthenticationFailed("Qurilma tokeni noto‘g‘ri yoki bekor qilingan.")
        if not device.user.is_active:
            raise AuthenticationFailed("Foydalanuvchi faol emas.")
        DeviceToken.objects.filter(pk=device.pk).update(last_used_at=timezone.now())
        return device.user, device

    def authenticate_header(self, request):
        return "Device"
