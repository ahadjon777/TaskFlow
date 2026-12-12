<script setup>
import { onMounted, onUnmounted, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";
import { api } from "../api";
import { formatDateTime } from "../labels";
import { refreshUnread, session } from "../session";

const router = useRouter();
const root = ref(null);
const open = ref(false);
const items = ref([]);
const loading = ref(false);

async function load() {
  loading.value = true;
  try {
    const data = await api("/notifications/", { query: { page_size: 8 } });
    items.value = data.results;
  } catch {
    items.value = [];
  } finally {
    loading.value = false;
  }
}

async function toggle() {
  open.value = !open.value;
  if (open.value) await load();
}

async function openItem(item) {
  open.value = false;
  if (!item.is_read) {
    try {
      await api(`/notifications/${item.id}/read/`, { method: "POST" });
    } catch {
      /* o‘qilgan belgisi qo‘yilmasa ham o‘tamiz */
    }
  }
  refreshUnread();
  router.push(item.task_id ? `/tasks/${item.task_id}` : "/notifications");
}

async function readAll() {
  try {
    await api("/notifications/read-all/", { method: "POST" });
    await load();
    refreshUnread();
  } catch {
    /* tarmoq xatosi – ro‘yxat o‘zgarmaydi */
  }
}

function onDocumentClick(event) {
  if (open.value && root.value && !root.value.contains(event.target)) open.value = false;
}

onMounted(() => document.addEventListener("click", onDocumentClick));
onUnmounted(() => document.removeEventListener("click", onDocumentClick));
</script>

<template>
  <div ref="root" class="notif-menu">
    <button class="notif-btn" type="button" :aria-expanded="open" aria-haspopup="true" @click="toggle">
      Bildirishnomalar
      <span v-if="session.unread" class="badge-count">{{ session.unread }}</span>
    </button>
    <div v-if="open" class="notif-panel" role="menu">
      <div class="notif-head">
        <strong>So‘nggi bildirishnomalar</strong>
        <button class="btn ghost small" type="button" :disabled="!session.unread" @click="readAll">
          Hammasini o‘qilgan deb belgilash
        </button>
      </div>
      <p v-if="loading" class="muted">Yuklanmoqda…</p>
      <p v-else-if="!items.length" class="muted">Hozircha bildirishnoma yo‘q.</p>
      <ul v-else class="notif-list">
        <li v-for="item in items" :key="item.id" :class="{ unread: !item.is_read }">
          <button type="button" class="notif-item" @click="openItem(item)">
            <span class="notif-msg">{{ item.message }}</span>
            <small class="muted">{{ formatDateTime(item.created_at) }}</small>
          </button>
        </li>
      </ul>
      <RouterLink class="notif-all" to="/notifications" @click="open = false">Barchasini ko‘rish</RouterLink>
    </div>
  </div>
</template>

<style scoped>
.notif-menu { position: relative; display: inline-flex; }
.notif-btn {
  font: inherit;
  background: none;
  border: none;
  color: inherit;
  cursor: pointer;
  padding: 0;
}
.notif-panel {
  position: absolute;
  top: calc(100% + 10px);
  right: 0;
  z-index: 30;
  width: min(380px, 92vw);
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--rule);
  border-radius: var(--radius);
  box-shadow: 0 14px 40px rgba(28, 26, 56, 0.18);
  padding: 14px;
}
.notif-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}
.notif-list { list-style: none; margin: 0; padding: 0; max-height: 360px; overflow: auto; }
.notif-list li { border-bottom: 1px dotted var(--rule); }
.notif-list li:last-child { border-bottom: none; }
.notif-list li.unread .notif-msg { font-weight: 600; }
.notif-item {
  width: 100%;
  display: grid;
  gap: 2px;
  text-align: left;
  background: none;
  border: none;
  padding: 10px 4px;
  font: inherit;
  color: inherit;
  cursor: pointer;
}
.notif-item:hover { background: var(--paper); }
.notif-all { display: block; margin-top: 10px; text-align: center; }
</style>
