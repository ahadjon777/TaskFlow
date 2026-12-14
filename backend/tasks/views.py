import csv
import io

from django.db.models import Q
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.generics import ListCreateAPIView, ListAPIView, RetrieveAPIView
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status as http_status

from .models import Priority, Status, Task, TaskAssignment, TaskAttachment, TaskComment
from .serializers import (
    StatusUpdateSerializer, TaskAttachmentSerializer, TaskCommentSerializer, TaskCreateSerializer,
    TaskDetailSerializer, TaskListSerializer, TaskUpdateSerializer,
)
from .services import (
    cancel_task, create_task, notify_task_participants, set_assignment_status, summary_for,
    update_task, visible_tasks,
)


def _detail_queryset():
    return (Task.objects.select_related("creator", "parent")
            .prefetch_related("assignments__employee", "history__actor", "delegated_tasks"))


def _detail_response(pk, request, code=http_status.HTTP_200_OK):
    task = _detail_queryset().get(pk=pk)
    return Response(TaskDetailSerializer(task, context={"request": request}).data, status=code)


class TaskListCreateView(ListCreateAPIView):
    def get_serializer_class(self):
        return TaskCreateSerializer if self.request.method == "POST" else TaskListSerializer

    def get_queryset(self):
        user = self.request.user
        params = self.request.query_params
        qs = (visible_tasks(user)
              .select_related("creator", "parent")
              .prefetch_related("assignments__employee"))

        if params.get("status") in Status.values:
            qs = qs.filter(status=params["status"])
        if params.get("priority") in Priority.values:
            qs = qs.filter(priority=params["priority"])
        if params.get("assignee", "").isdigit():
            qs = qs.filter(assignments__employee_id=int(params["assignee"]))
        if params.get("mine") in ("1", "true"):
            qs = qs.filter(assignments__employee=user)
        if params.get("overdue") in ("1", "true"):
            qs = qs.filter(due_date__lt=timezone.localdate()).exclude(
                status__in=[Status.DONE, Status.CANCELLED])
        if params.get("q"):
            qs = qs.filter(Q(title__icontains=params["q"]) | Q(description__icontains=params["q"]))
        return qs.distinct()

    def create(self, request, *args, **kwargs):
        serializer = TaskCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        task = create_task(
            request.user,
            title=data["title"],
            description=data["description"],
            priority=data["priority"],
            due_date=data["due_date"],
            assignee_ids=data["assignee_ids"],
            parent=data["parent_id"],
        )
        return _detail_response(task.pk, request, http_status.HTTP_201_CREATED)


class TaskDetailView(RetrieveAPIView):
    serializer_class = TaskDetailSerializer

    def get(self, request, *args, **kwargs):
        # Hodim topshiriqni ochdi: o‘z ijrochilik yozuvida ko‘rilgan vaqtni belgilaymiz
        TaskAssignment.objects.filter(
            task_id=kwargs.get("pk"), employee=request.user, viewed_at__isnull=True,
        ).update(viewed_at=timezone.now())
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return _detail_queryset().filter(pk__in=visible_tasks(self.request.user).values("pk"))

    def patch(self, request, pk):
        task = get_object_or_404(visible_tasks(request.user), pk=pk)
        serializer = TaskUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        update_task(request.user, task, serializer.validated_data)
        return _detail_response(task.pk, request)


class TaskCommentListCreateView(ListAPIView):
    serializer_class = TaskCommentSerializer
    pagination_class = None

    def get_task(self):
        return get_object_or_404(visible_tasks(self.request.user), pk=self.kwargs["pk"])

    def get_queryset(self):
        return TaskComment.objects.filter(task=self.get_task()).select_related("author")

    def get_serializer_context(self):
        return {"request": self.request}

    def post(self, request, pk):
        task = get_object_or_404(visible_tasks(request.user), pk=pk)
        if task.is_closed:
            raise ValidationError({"detail": "Yopilgan topshiriqqa izoh yozib bo‘lmaydi."})
        serializer = TaskCommentSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        comment = serializer.save(task=task, author=request.user)
        notify_task_participants(task, request.user,
                                 f"Yangi izoh: {task.title} ({request.user.display_name})")
        return Response(TaskCommentSerializer(comment, context={"request": request}).data,
                        status=http_status.HTTP_201_CREATED)


class TaskStatusView(APIView):
    def post(self, request, pk):
        task = get_object_or_404(visible_tasks(request.user), pk=pk)
        serializer = StatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        employee_id = serializer.validated_data["employee_id"] or request.user.pk
        assignment = get_object_or_404(TaskAssignment, task=task, employee_id=employee_id)
        set_assignment_status(request.user, task, assignment, serializer.validated_data["status"])
        return _detail_response(task.pk, request)


class TaskCancelView(APIView):
    def post(self, request, pk):
        task = get_object_or_404(visible_tasks(request.user), pk=pk)
        cancel_task(request.user, task)
        return _detail_response(task.pk, request)


class ReportSummaryView(APIView):
    def get(self, request):
        return Response(summary_for(request.user))


class TaskAttachmentListCreateView(APIView):
    """GET: topshiriq fayllari ro‘yxati. POST: yangi fayl (multipart, 'file' maydoni)."""
    parser_classes = [MultiPartParser, FormParser]

    def _task(self, request, pk):
        return get_object_or_404(visible_tasks(request.user), pk=pk)

    def get(self, request, pk):
        task = self._task(request, pk)
        items = TaskAttachment.objects.filter(task=task).select_related("uploaded_by")
        return Response(TaskAttachmentSerializer(items, many=True, context={"request": request}).data)

    def post(self, request, pk):
        task = self._task(request, pk)
        upload = request.FILES.get("file")
        if upload is None:
            raise ValidationError({"file": "Fayl tanlanmagan."})
        if upload.size == 0:
            raise ValidationError({"file": "Fayl bo‘sh."})
        if upload.size > TaskAttachment.MAX_SIZE:
            raise ValidationError({"file": "Fayl hajmi 10 MB dan oshmasligi kerak."})
        attachment = TaskAttachment.objects.create(
            task=task, uploaded_by=request.user, file=upload,
            original_name=upload.name[:255], size=upload.size,
        )
        return Response(TaskAttachmentSerializer(attachment, context={"request": request}).data,
                        status=http_status.HTTP_201_CREATED)


def _attachment_for(request, pk):
    attachment = get_object_or_404(TaskAttachment.objects.select_related("uploaded_by"), pk=pk)
    get_object_or_404(visible_tasks(request.user), pk=attachment.task_id)
    return attachment


class TaskAttachmentDownloadView(APIView):
    def get(self, request, pk):
        attachment = _attachment_for(request, pk)
        return FileResponse(attachment.file.open("rb"), as_attachment=True,
                            filename=attachment.original_name)


class TaskAttachmentDeleteView(APIView):
    def delete(self, request, pk):
        attachment = _attachment_for(request, pk)
        if not (request.user.is_superadmin or attachment.uploaded_by_id == request.user.pk):
            raise PermissionDenied("Faylni faqat yuklagan kishi yoki super admin o‘chira oladi.")
        attachment.file.delete(save=False)
        attachment.delete()
        return Response(status=http_status.HTTP_204_NO_CONTENT)


class ReportExportView(APIView):
    """Ko‘rinadigan topshiriqlar ro‘yxatini CSV (Excel uchun UTF-8 BOM bilan)."""

    def get(self, request):
        tasks = (visible_tasks(request.user)
                 .select_related("creator")
                 .prefetch_related("assignments__employee")
                 .order_by("-created_at", "-id"))
        buffer = io.StringIO()
        buffer.write("\ufeff")
        writer = csv.writer(buffer)
        writer.writerow(["ID", "Nomi", "Holat", "Ustuvorlik", "Yaratuvchi", "Ijrochilar",
                         "Muddat", "Yaratilgan sana"])
        for task in tasks:
            assignees = "; ".join(a.employee.display_name for a in task.assignments.all())
            writer.writerow([
                task.pk, task.title, task.get_status_display(), task.get_priority_display(),
                task.creator.display_name if task.creator else "", assignees,
                task.due_date.isoformat() if task.due_date else "",
                timezone.localtime(task.created_at).strftime("%d.%m.%Y %H:%M"),
            ])
        response = HttpResponse(buffer.getvalue(), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="topshiriqlar.csv"'
        return response


def _report_dates(request):
    from django.utils.dateparse import parse_date
    raw_from = request.query_params.get("date_from", "")
    raw_to = request.query_params.get("date_to", "")
    date_from = parse_date(raw_from) if raw_from else None
    date_to = parse_date(raw_to) if raw_to else None
    if (raw_from and date_from is None) or (raw_to and date_to is None):
        raise ValidationError({"date": "Sana formati noto‘g‘ri (YYYY-MM-DD)."})
    if date_from and date_to and date_from > date_to:
        raise ValidationError({"date": "Boshlanish sanasi tugash sanasidan katta bo‘lmasin."})
    return date_from, date_to


class ReportStatsView(APIView):
    """Statistika: holatlar, xodimlar va bo‘limlar bo‘yicha (faqat ko‘rinadigan topshiriqlar)."""

    def get(self, request):
        from .reports import stats_for
        date_from, date_to = _report_dates(request)
        return Response(stats_for(request.user, date_from, date_to))


class ReportStatsExportView(APIView):
    """Statistika hisobotini Excel (xlsx), Word (docx) yoki PDF formatda yuklab berish."""

    def get(self, request):
        from .reports import EXPORTERS, _filename_base, stats_for
        fmt = request.query_params.get("file_format", "xlsx").lower()
        if fmt not in EXPORTERS:
            raise ValidationError({"file_format": "Format: xlsx, docx yoki pdf bo‘lishi kerak."})
        date_from, date_to = _report_dates(request)
        exporter, content_type = EXPORTERS[fmt]
        content = exporter(stats_for(request.user, date_from, date_to))
        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = (
            f'attachment; filename="{_filename_base(date_from, date_to)}.{fmt}"')
        return response
