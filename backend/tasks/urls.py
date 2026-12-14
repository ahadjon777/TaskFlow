from django.urls import path

from .views import (
    ReportExportView, ReportStatsExportView, ReportStatsView, ReportSummaryView, TaskAttachmentDeleteView, TaskAttachmentDownloadView,
    TaskAttachmentListCreateView, TaskCancelView, TaskCommentListCreateView, TaskDetailView,
    TaskListCreateView, TaskStatusView,
)

urlpatterns = [
    path("tasks/", TaskListCreateView.as_view(), name="task-list"),
    path("tasks/<int:pk>/", TaskDetailView.as_view(), name="task-detail"),
    path("tasks/<int:pk>/status/", TaskStatusView.as_view(), name="task-status"),
    path("tasks/<int:pk>/cancel/", TaskCancelView.as_view(), name="task-cancel"),
    path("tasks/<int:pk>/comments/", TaskCommentListCreateView.as_view(), name="task-comments"),
    path("tasks/<int:pk>/attachments/", TaskAttachmentListCreateView.as_view(), name="task-attachments"),
    path("attachments/<int:pk>/", TaskAttachmentDeleteView.as_view(), name="attachment-delete"),
    path("attachments/<int:pk>/download/", TaskAttachmentDownloadView.as_view(), name="attachment-download"),
    path("reports/summary/", ReportSummaryView.as_view(), name="report-summary"),
    path("reports/export/", ReportExportView.as_view(), name="report-export"),
    path("reports/stats/", ReportStatsView.as_view(), name="report-stats"),
    path("reports/stats/export/", ReportStatsExportView.as_view(), name="report-stats-export"),
]
