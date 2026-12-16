from django.core.management.base import BaseCommand
from django.utils import timezone

from notifications.models import Notification
from notifications.services import notify
from tasks.models import Status, Task


class Command(BaseCommand):
    help = "Muddati o‘tgan topshiriqlar bajaruvchilariga kuniga bir marta eslatma yuboradi."

    def handle(self, *args, **options):
        today = timezone.localdate()
        overdue = (Task.objects.filter(due_date__lt=today)
                   .exclude(status__in=[Status.DONE, Status.CANCELLED])
                   .prefetch_related("assignments__employee"))
        sent = 0
        for task in overdue:
            message = f"Muddat o‘tdi: {task.title} (muddat {task.due_date:%d.%m.%Y})"
            for assignment in task.assignments.all():
                if assignment.status == Status.DONE:
                    continue
                already = Notification.objects.filter(
                    recipient=assignment.employee, task=task, message=message,
                    created_at__date=today).exists()
                if not already:
                    notify(assignment.employee, task, message)
                    sent += 1
        self.stdout.write(self.style.SUCCESS(f"{sent} ta eslatma yuborildi."))
