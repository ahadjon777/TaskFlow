from django.urls import path

from .views import (
    AdminDepartmentDetailView, AdminDepartmentListCreateView, AdminEmployeeDetailView,
    AdminEmployeeImportView, AdminEmployeeListCreateView, AdminEmployeeTemplateView, AdminPositionDetailView, AdminPositionListCreateView,
    AssignableEmployeeListView, DepartmentListView, EmployeeListView, LoginView, LogoutView,
    AdminLogListView, MeView, PasswordChangeView, PositionListView, TeamMemberListView,
)

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("employees/", EmployeeListView.as_view(), name="employees"),
    path("employees/assignable/", AssignableEmployeeListView.as_view(), name="assignable"),
    path("departments/", DepartmentListView.as_view(), name="departments"),
    path("positions/", PositionListView.as_view(), name="positions"),
    path("auth/password/", PasswordChangeView.as_view(), name="password-change"),
    path("admin/employees/", AdminEmployeeListCreateView.as_view(), name="admin-employees"),
    path("admin/employees/template/", AdminEmployeeTemplateView.as_view(), name="admin-employees-template"),
    path("admin/employees/import/", AdminEmployeeImportView.as_view(), name="admin-employees-import"),
    path("admin/employees/<int:pk>/", AdminEmployeeDetailView.as_view(), name="admin-employee-detail"),
    path("admin/departments/", AdminDepartmentListCreateView.as_view(), name="admin-departments"),
    path("admin/positions/", AdminPositionListCreateView.as_view(), name="admin-positions"),
    path("admin/positions/<int:pk>/", AdminPositionDetailView.as_view(), name="admin-position-detail"),
    path("admin/departments/<int:pk>/", AdminDepartmentDetailView.as_view(), name="admin-department-detail"),
    path("admin/logs/", AdminLogListView.as_view(), name="admin-logs"),
    path("team/members/", TeamMemberListView.as_view(), name="team-members"),
]
