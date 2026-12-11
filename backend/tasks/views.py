from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListCreateAPIView, ListAPIView, RetrieveAPIView
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status as http_status

from .models import Priority, Status, Task, TaskAssignment, TaskComment
from .serializers import (
    StatusUpdateSerializer, TaskCommentSerializer, TaskCreateSerializer, TaskDetailSerializer,
    TaskListSerializer, TaskUpdateSerializer,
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
