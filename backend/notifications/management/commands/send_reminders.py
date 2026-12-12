from datetime import datetime

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from notifications.models import Notification, ReminderLog, ReminderSettings
from notifications.services import notify
from tasks.models import Status, Task


def due_slots(now, config=None):
    """Berilgan vaqt uchun yuboriladigan eslatma turlari va ularning bir martalik kalitlari.

    Soatlar super admin sozlamalaridan olinadi (ReminderSettings)."""
    config = config or ReminderSettings.get_solo()
    slots = []
    day = now.strftime("%Y%m%d")
    if now.hour in config.overdue_hour_set():
        slots.append(("overdue", f"ov-{day}-{now.hour:02d}"))
    if now.hour in config.deadline_hour_set():
        slots.append(("deadline", f"dl-{day}-{now.hour:02d}"))
    return slots


class Command(BaseCommand):
    help = "Muddati o‘tgan va bugun tugaydigan topshiriqlar bo‘yicha ovozli eslatmalar yuboradi."

    def add_arguments(self, parser):
        parser.add_argument("--now", help="Test uchun vaqt: 'YYYY-MM-DD HH:MM' (Toshkent vaqti)")

    def handle(self, *args, **options):
        if options["now"]:
            try:
                naive = datetime.strptime(options["now"], "%Y-%m-%d %H:%M")
            except ValueError as exc:
                raise CommandError("Vaqt formati: 'YYYY-MM-DD HH:MM'") from exc
            now = timezone.make_aware(naive, timezone.get_current_timezone())
        else:
            now = timezone.localtime()

        today = timezone.localdate(now)
        slots = due_slots(timezone.localtime(now))
        if not slots:
            self.stdout.write("Hozir eslatma vaqti emas.")
            return

        open_tasks = (Task.objects.exclude(status__in=[Status.DONE, Status.CANCELLED])
                      .filter(due_date__isnull=False)
                      .prefetch_related("assignments__employee"))
        sent = 0
        for kind, slot in slots:
            tasks = open_tasks.filter(due_date__lt=today) if kind == "overdue" \
                else open_tasks.filter(due_date=today)
            for task in tasks:
                for assignment in task.assignments.all():
                    if assignment.status == Status.DONE:
                        continue
                    _, created = ReminderLog.objects.get_or_create(
                        recipient=assignment.employee, task=task, slot=slot)
                    if not created:
                        continue
                    if kind == "overdue":
                        message = f"Muddat o‘tdi: «{task.title}» (muddat {task.due_date:%d.%m.%Y})"
                    else:
                        message = f"Bugun muddat: «{task.title}». Tugatishni unutmang."
                    notify(assignment.employee, task, message, kind=Notification.Kind.REMINDER)
                    sent += 1
        self.stdout.write(self.style.SUCCESS(f"{sent} ta eslatma yuborildi."))
