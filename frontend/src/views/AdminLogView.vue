<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
import { formatDateTime } from "../labels";

const items = ref([]);
const total = ref(0);
const error = ref("");
const loading = ref(false);

async function load() {
  loading.value = true;
  error.value = "";
  try {
    const data = await api("/admin/logs/", { query: { page_size: 100 } });
    items.value = data.results;
    total.value = data.count;
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<template>
  <div class="page-head">
    <div>
      <h1>Admin jurnali</h1>
      <p>Kim, qachon, nimani o‘zgartirgani. Jami yozuvlar: {{ total }}. So‘nggi 100 tasi ko‘rsatiladi.</p>
    </div>
  </div>
  <div v-if="error" class="error">{{ error }}</div>
  <div class="card table-wrap">
    <div v-if="loading" class="empty">Yuklanmoqda…</div>
    <div v-else-if="!items.length" class="empty">Hozircha yozuv yo‘q.</div>
    <table v-else>
      <thead><tr><th>Vaqt</th><th>Kim</th><th>Harakat</th><th>Obyekt</th></tr></thead>
      <tbody>
        <tr v-for="item in items" :key="item.id">
          <td class="muted">{{ formatDateTime(item.created_at) }}</td>
          <td>{{ item.actor_name }}</td>
          <td>{{ item.action }}</td>
          <td>{{ item.target }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
