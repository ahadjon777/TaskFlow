from django.urls import path

from .views import (
    AdminDepartmentListCreateView, AdminEmployeeDetailView, AdminEmployeeListCreateView,
    AdminPositionListCreateView, AssignableEmployeeListView, DepartmentListView,
    EmployeeListView, LoginView, LogoutView, MeView, PasswordChangeView, PositionListView,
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
    path("admin/employees/<int:pk>/", AdminEmployeeDetailView.as_view(), name="admin-employee-detail"),
    path("admin/departments/", AdminDepartmentListCreateView.as_view(), name="admin-departments"),
    path("admin/positions/", AdminPositionListCreateView.as_view(), name="admin-positions"),
]
