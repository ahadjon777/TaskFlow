import { createRouter, createWebHistory } from "vue-router";
import { hasToken, loadMe, session } from "./session";
import { setToken } from "./api";
import LoginView from "./views/LoginView.vue";
import DashboardView from "./views/DashboardView.vue";
import TasksView from "./views/TasksView.vue";
import TaskFormView from "./views/TaskFormView.vue";
import TaskDetailView from "./views/TaskDetailView.vue";
import NotificationsView from "./views/NotificationsView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", name: "login", component: LoginView, meta: { public: true } },
    { path: "/", name: "dashboard", component: DashboardView },
    { path: "/tasks", name: "tasks", component: TasksView },
    { path: "/tasks/new", name: "task-new", component: TaskFormView },
    { path: "/tasks/:id", name: "task-detail", component: TaskDetailView, props: true },
    { path: "/notifications", name: "notifications", component: NotificationsView },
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
  return true;
});

export default router;
