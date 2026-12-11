"""Topshiriqlar bo‘yicha biznes qoidalari.

Qoidalar (TZ, 3-band):
* Flexible  – vakolatli xodim o‘zidan quyi lavozimdagi xodimga topshiriq beradi.
* Chain     – ko‘rish huquqi faqat boshqaruv zanjiri (bevosita va bilvosita
              bo‘ysunuvchilar) bilan cheklanadi.
* Individual – guruh topshirig‘ida har bir xodim o‘z ijrosini mustaqil yakunlaydi;
              hammasi bajarilgach umumiy topshiriq avtomatik bajarilgan bo‘ladi.
"""
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from accounts.models import User
from notifications.services import notify

from .models import Status, Task, TaskAssignment, TaskHistory


def log(task, actor, action, message=""):
    TaskHistory.objects.create(task=task, actor=actor, action=action, message=message[:500])


def visible_tasks(user):
    """Foydalanuvchi ko‘ra oladigan topshiriqlar (Chain qoidasi)."""
    qs = Task.objects.all()
    if user.is_superadmin:
        return qs
    subordinate_ids = user.get_subordinate_ids()
    return qs.filter(
        Q(creator=user)
        | Q(assignments__employee=user)
        | Q(assignments__employee_id__in=subordinate_ids)
    ).distinct()


def can_assign_to(creator, assignee):
    """Flexible qoida: faqat o‘zidan past lavozimdagi xodimga topshiriq berish mumkin."""
    if creator.pk == assignee.pk or not assignee.is_active:
        return False
    if creator.is_superadmin:
        return True
    return creator.level > 0 and assignee.level < creator.level


def can_manage_task(user, task):
    """Topshiriqni boshqara oladi: yaratuvchi, admin yoki bajaruvchilarning rahbari."""
    if user.is_superadmin or task.creator_id == user.pk:
        return True
    subordinate_ids = user.get_subordinate_ids()
    return task.assignments.filter(employee_id__in=subordinate_ids).exists()


def can_update_assignment(user, assignment):
    if user.is_superadmin or assignment.employee_id == user.pk:
        return True
    if assignment.task.creator_id == user.pk:
        return True
    return assignment.employee_id in user.get_subordinate_ids()


@transaction.atomic
def create_task(actor, *, title, description="", priority="medium", due_date=None,
                assignee_ids, parent=None):
    if not assignee_ids:
        raise ValidationError({"assignee_ids": "Kamida bitta bajaruvchi tanlang."})

    unique_ids = list(dict.fromkeys(assignee_ids))
    assignees = list(User.objects.filter(pk__in=unique_ids, is_active=True))
    if len(assignees) != len(unique_ids):
        raise ValidationError({"assignee_ids": "Ba’zi xodimlar topilmadi."})

    for assignee in assignees:
        if not can_assign_to(actor, assignee):
            raise PermissionDenied(
                f"{assignee.display_name} ga topshiriq berish huquqingiz yo‘q "
                "(faqat o‘zingizdan past lavozimdagi xodimlarga berish mumkin)."
            )

    if parent is not None:
        if parent.is_closed:
            raise ValidationError({"parent": "Yopilgan topshiriqqa delegatsiya qilib bo‘lmaydi."})

    task = Task.objects.create(
        title=title, description=description, priority=priority, due_date=due_date,
        creator=actor, parent=parent,
    )
    for assignee in assignees:
        TaskAssignment.objects.create(task=task, employee=assignee)

    if parent is not None:
        log(task, actor, "delegated", f"Asosiy topshiriq #{parent.pk} dan delegatsiya qilindi")
    log(task, actor, "created", f"Topshiriq yaratildi ({len(assignees)} ta bajaruvchi)")
    for assignee in assignees:
        notify(assignee, task, f"Sizga yangi topshiriq: {task.title}")
    return task


def recalc_task_status(task):
    """Umumiy holatni bajaruvchilar holatidan hisoblaydi (Individual qoidasi)."""
    if task.status == Status.CANCELLED:
        return task
    statuses = list(task.assignments.values_list("status", flat=True))
    if statuses and all(s == Status.DONE for s in statuses):
        new_status = Status.DONE
    elif any(s in (Status.IN_PROGRESS, Status.DONE) for s in statuses):
        new_status = Status.IN_PROGRESS
    else:
        new_status = Status.NEW

    if new_status != task.status:
        task.status = new_status
        task.completed_at = timezone.now() if new_status == Status.DONE else None
        task.save(update_fields=["status", "completed_at", "updated_at"])
    return task


@transaction.atomic
def set_assignment_status(actor, task, assignment, new_status):
    if task.status == Status.CANCELLED:
        raise ValidationError({"detail": "Bekor qilingan topshiriq holatini o‘zgartirib bo‘lmaydi."})
    if not can_update_assignment(actor, assignment):
        raise PermissionDenied("Bu ijro holatini o‘zgartirish huquqingiz yo‘q.")
    if assignment.status == new_status:
        return task

    assignment.status = new_status
    assignment.completed_at = timezone.now() if new_status == Status.DONE else None
    assignment.save(update_fields=["status", "completed_at", "updated_at"])

    label = Status(new_status).label
    log(task, actor, "status",
        f"{assignment.employee.display_name}: {label}")

    was_done = task.status == Status.DONE
    recalc_task_status(task)

    if task.creator_id and task.creator_id != actor.pk:
        notify(task.creator, task,
               f"{assignment.employee.display_name} «{task.title}» holatini «{label}» qildi")
    if task.status == Status.DONE and not was_done:
        log(task, actor, "completed", "Barcha bajaruvchilar yakunladi")
        if task.creator_id:
            notify(task.creator, task, f"Topshiriq to‘liq bajarildi: {task.title}")
    return task


@transaction.atomic
def cancel_task(actor, task):
    if not (actor.is_superadmin or task.creator_id == actor.pk):
        raise PermissionDenied("Faqat topshiruvchi topshiriqni bekor qila oladi.")
    if task.is_closed:
        raise ValidationError({"detail": "Topshiriq allaqachon yopilgan."})

    task.status = Status.CANCELLED
    task.completed_at = None
    task.save(update_fields=["status", "completed_at", "updated_at"])
    log(task, actor, "cancelled", "Topshiriq bekor qilindi")
    for assignment in task.assignments.select_related("employee"):
        if assignment.employee_id != actor.pk:
            notify(assignment.employee, task, f"Topshiriq bekor qilindi: {task.title}")
    return task


def summary_for(user):
    """Hisobot: holatlar, kechikkanlar, o‘z vaqtida bajarilish va xodimlar kesimi."""
    today = timezone.localdate()
    tasks = visible_tasks(user)

    by_status = {choice: 0 for choice, _ in Status.choices}
    for status_value in tasks.values_list("status", flat=True):
        by_status[status_value] += 1

    overdue = tasks.filter(due_date__lt=today).exclude(
        status__in=[Status.DONE, Status.CANCELLED]).count()

    done_tasks = tasks.filter(status=Status.DONE, due_date__isnull=False).only(
        "due_date", "completed_at")
    done_total = done_tasks.count()
    on_time = sum(1 for t in done_tasks
                  if t.completed_at and timezone.localtime(t.completed_at).date() <= t.due_date)
    on_time_rate = round(on_time * 100 / done_total, 1) if done_total else None

    per_employee = {}
    assignments = TaskAssignment.objects.filter(task__in=tasks).exclude(
        task__status=Status.CANCELLED).select_related("employee")
    for a in assignments:
        row = per_employee.setdefault(a.employee_id, {
            "employee_id": a.employee_id,
            "name": a.employee.display_name,
            "total": 0, "new": 0, "in_progress": 0, "done": 0,
        })
        row["total"] += 1
        row[a.status] = row.get(a.status, 0) + 1

    return {
        "total": tasks.count(),
        "by_status": by_status,
        "overdue": overdue,
        "on_time_rate": on_time_rate,
        "employees": sorted(per_employee.values(), key=lambda r: r["name"]),
    }


@transaction.atomic
def update_task(actor, task, data):
    """Topshiruvchi (yoki admin) topshiriq maydonlarini o‘zgartiradi, o‘zgarishlar tarixga yoziladi."""
    if not (actor.is_superadmin or task.creator_id == actor.pk):
        raise PermissionDenied("Faqat topshiruvchi topshiriqni tahrirlay oladi.")
    if task.is_closed:
        raise ValidationError({"detail": "Yopilgan topshiriqni tahrirlab bo‘lmaydi."})

    labels = {"title": "nomi", "description": "tavsif", "priority": "ustuvorlik", "due_date": "muddat"}
    changed = []
    for field, label in labels.items():
        if field in data and getattr(task, field) != data[field]:
            setattr(task, field, data[field])
            changed.append(label)
    if not changed:
        return task

    task.save()
    log(task, actor, "edited", "O‘zgartirildi: " + ", ".join(changed))
    for assignment in task.assignments.select_related("employee"):
        if assignment.employee_id != actor.pk:
            notify(assignment.employee, task, f"Topshiriq o‘zgartirildi: {task.title}")
    return task


def notify_task_participants(task, actor, message):
    recipients = {a.employee_id for a in task.assignments.all()}
    if task.creator_id:
        recipients.add(task.creator_id)
    recipients.discard(actor.pk)
    for user in User.objects.filter(pk__in=recipients):
        notify(user, task, message)
