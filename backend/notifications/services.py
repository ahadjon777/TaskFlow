from .models import Notification


def notify(user, task, message, kind=Notification.Kind.INFO):
    if user is None:
        return None
    return Notification.objects.create(recipient=user, task=task, message=message[:300], kind=kind)
