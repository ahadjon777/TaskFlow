import { reactive } from "vue";
import { api, getToken, setToken } from "./api";

export const session = reactive({ user: null, unread: null });

export async function loadMe() {
  session.user = await api("/auth/me/");
  return session.user;
}

let audioCtx = null;

// Yangi bildirishnoma kelganda qisqa ovoz (fayl talab qilmaydi)
function playChime() {
  try {
    audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
    const now = audioCtx.currentTime;
    [660, 880].forEach((freq, i) => {
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = "sine";
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(0.0001, now + i * 0.22);
      gain.gain.exponentialRampToValueAtTime(0.25, now + i * 0.22 + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + i * 0.22 + 0.4);
      osc.connect(gain).connect(audioCtx.destination);
      osc.start(now + i * 0.22);
      osc.stop(now + i * 0.22 + 0.42);
    });
  } catch {
    /* ovoz ruxsat etilmagan bo‘lsa, jim o‘tamiz */
  }
}

export async function refreshUnread() {
  if (!session.user) return;
  try {
    const data = await api("/notifications/unread-count/");
    const previous = session.unread;
    session.unread = data.unread_count;
    if (previous !== null && data.unread_count > previous) playChime();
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
  session.unread = null;
}

export function hasToken() {
  return Boolean(getToken());
}
