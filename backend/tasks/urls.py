from django.urls import path

from .views import (
    ReportSummaryView, TaskCancelView, TaskCommentListCreateView, TaskDetailView,
    TaskListCreateView, TaskStatusView,
)

urlpatterns = [
    path("tasks/", TaskListCreateView.as_view(), name="task-list"),
    path("tasks/<int:pk>/", TaskDetailView.as_view(), name="task-detail"),
    path("tasks/<int:pk>/status/", TaskStatusView.as_view(), name="task-status"),
    path("tasks/<int:pk>/cancel/", TaskCancelView.as_view(), name="task-cancel"),
    path("tasks/<int:pk>/comments/", TaskCommentListCreateView.as_view(), name="task-comments"),
    path("reports/summary/", ReportSummaryView.as_view(), name="report-summary"),
]
