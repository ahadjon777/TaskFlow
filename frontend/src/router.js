import { createRouter, createWebHistory } from "vue-router";
import { hasToken, loadMe, session } from "./session";
import { setToken } from "./api";
import LoginView from "./views/LoginView.vue";
import DashboardView from "./views/DashboardView.vue";
import TasksView from "./views/TasksView.vue";
import TaskFormView from "./views/TaskFormView.vue";
import TaskDetailView from "./views/TaskDetailView.vue";
import NotificationsView from "./views/NotificationsView.vue";
import EmployeesView from "./views/EmployeesView.vue";
import EmployeeFormView from "./views/EmployeeFormView.vue";
import StructureView from "./views/StructureView.vue";
import ProfileView from "./views/ProfileView.vue";
import TaskEditView from "./views/TaskEditView.vue";
import TeamView from "./views/TeamView.vue";
import SchemaView from "./views/SchemaView.vue";
import ReminderSettingsView from "./views/ReminderSettingsView.vue";
import AdminLogView from "./views/AdminLogView.vue";
import StatsView from "./views/StatsView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", name: "login", component: LoginView, meta: { public: true } },
    { path: "/", name: "dashboard", component: DashboardView },
    { path: "/tasks", name: "tasks", component: TasksView },
    { path: "/tasks/new", name: "task-new", component: TaskFormView },
    { path: "/tasks/:id", name: "task-detail", component: TaskDetailView, props: true },
    { path: "/tasks/:id/edit", name: "task-edit", component: TaskEditView, props: true },
    { path: "/notifications", name: "notifications", component: NotificationsView },
    { path: "/profil", name: "profile", component: ProfileView },
    { path: "/xodimlar", name: "employees", component: EmployeesView, meta: { staff: true } },
    { path: "/xodimlar/new", name: "employee-new", component: EmployeeFormView, meta: { staff: true } },
    { path: "/xodimlar/:id", name: "employee-edit", component: EmployeeFormView, props: true, meta: { staff: true } },
    { path: "/tuzilma", name: "structure", component: StructureView, meta: { staff: true } },
    { path: "/jamoa", name: "team", component: TeamView, meta: { team: true } },
    { path: "/sxema", name: "schema", component: SchemaView },
    { path: "/sozlamalar", name: "settings", component: ReminderSettingsView, meta: { staff: true } },
    { path: "/statistika", name: "stats", component: StatsView },
    { path: "/admin-jurnal", name: "admin-log", component: AdminLogView, meta: { staff: true } },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});

router.beforeEach(async (to) => {
  if (to.meta.public) {
    if (hasToken() && !session.user) {
      try {
        await loadMe();
        return "/";
      } catch {
        setToken(null);
      }
    }
    return true;
  }
  if (!hasToken()) return { name: "login" };
  if (!session.user) {
    try {
      await loadMe();
    } catch {
      setToken(null);
      return { name: "login" };
    }
  }
  if (session.user.must_change_password && to.name !== "profile") {
    return { name: "profile", query: { required: "1" } };
  }
  if (to.meta.staff && !session.user.is_superadmin) return { path: "/" };
  if (to.meta.team && !session.user.is_manager) return { path: "/" };
  return true;
});

export default router;
