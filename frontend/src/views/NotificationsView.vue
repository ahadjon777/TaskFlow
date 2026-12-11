<script setup>
import { onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";
import { formatDateTime } from "../labels";
import { refreshUnread } from "../session";

const router = useRouter();
const items = ref([]);
const unreadOnly = ref(false);
const error = ref("");

async function load() {
  error.value = "";
  try {
    const data = await api("/notifications/", { query: { unread: unreadOnly.value } });
    items.value = data.results;
  } catch (e) {
    error.value = e.message;
  }
}

async function open(item) {
  if (!item.is_read) {
    await api(`/notifications/${item.id}/read/`, { method: "POST" });
    item.is_read = true;
    refreshUnread();
  }
  if (item.task_id) router.push(`/tasks/${item.task_id}`);
}

async function readAll() {
  await api("/notifications/read-all/", { method: "POST" });
  refreshUnread();
  load();
}

watch(unreadOnly, load);
onMounted(load);
</script>

<template>
  <div class="actions" style="justify-content: space-between; align-items: center">
    <h1>Bildirishnomalar</h1>
    <div class="actions">
      <label class="checks" style="margin: 0"><input type="checkbox" v-model="unreadOnly" /> Faqat o‘qilmaganlar</label>
      <button class="btn ghost small" @click="readAll">Hammasini o‘qildi deb belgilash</button>
    </div>
  </div>
  <div v-if="error" class="error">{{ error }}</div>
  <div class="card">
    <div v-if="!items.length" class="empty">Bildirishnoma yo‘q.</div>
    <div
      v-for="n in items"
      :key="n.id"
      class="notif-item"
      :style="{ padding: '10px 6px', borderBottom: '1px solid var(--border)', cursor: 'pointer', opacity: n.is_read ? 0.6 : 1 }"
      @click="open(n)"
    >
      <div>
        <strong v-if="!n.is_read">● </strong>{{ n.message }}
      </div>
      <div class="muted" style="font-size: 13px">{{ formatDateTime(n.created_at) }}</div>
    </div>
  </div>
</template>
