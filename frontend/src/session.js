import { reactive } from "vue";
import { api, getToken, setToken } from "./api";

export const session = reactive({ user: null, unread: 0 });

export async function loadMe() {
  session.user = await api("/auth/me/");
  return session.user;
}

export async function refreshUnread() {
  if (!session.user) return;
  try {
    const data = await api("/notifications/unread-count/");
    session.unread = data.unread_count;
  } catch {
    /* tarmoq xatosi – badge yangilanmaydi */
  }
}

export async function logout() {
  try {
    await api("/auth/logout/", { method: "POST" });
  } catch {
    /* token allaqachon eskirgan bo‘lishi mumkin */
  }
  setToken(null);
  session.user = null;
  session.unread = 0;
}

export function hasToken() {
  return Boolean(getToken());
}
