from django.urls import path

from .views import (
    AssignableEmployeeListView, DepartmentListView, EmployeeListView, LoginView,
    LogoutView, MeView, PositionListView,
)

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("employees/", EmployeeListView.as_view(), name="employees"),
    path("employees/assignable/", AssignableEmployeeListView.as_view(), name="assignable"),
    path("departments/", DepartmentListView.as_view(), name="departments"),
    path("positions/", PositionListView.as_view(), name="positions"),
]
