<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";
import { formatDate, STATUS_LABELS } from "../labels";
import { session } from "../session";

const router = useRouter();
const summary = ref(null);
const overdue = ref([]);
const error = ref("");

onMounted(async () => {
  try {
    const [s, o] = await Promise.all([
      api("/reports/summary/"),
      api("/tasks/", { query: { overdue: true, page_size: 5 } }),
    ]);
    summary.value = s;
    overdue.value = o.results;
  } catch (e) {
    error.value = e.message;
  }
});

function regno(id) {
  return `№ ${String(id).padStart(4, "0")}`;
}
</script>

<template>
  <div class="page-head">
    <div>
      <h1>Bugungi holat</h1>
      <p>Salom, {{ session.user?.display_name }}. Quyida jurnalning umumiy holati.</p>
    </div>
  </div>

  <div v-if="error" class="error">{{ error }}</div>

  <template v-if="summary">
    <div class="grid">
      <div class="stat stat--total"><div class="value">{{ summary.total }}</div><div class="label">Jami topshiriq</div></div>
      <div class="stat stat--progress"><div class="value">{{ summary.by_status.in_progress }}</div><div class="label">Jarayonda</div></div>
      <div class="stat stat--new"><div class="value">{{ summary.by_status.new }}</div><div class="label">Yangi</div></div>
      <div class="stat stat--done"><div class="value">{{ summary.by_status.done }}</div><div class="label">Bajarilgan</div></div>
      <div class="stat stat--overdue"><div class="value">{{ summary.overdue }}</div><div class="label">Muddati o‘tgan</div></div>
      <div class="stat stat--ontime">
        <div class="value">{{ summary.on_time_rate === null ? "—" : summary.on_time_rate + "%" }}</div>
        <div class="label">Muddatida bajarilgan</div>
      </div>
    </div>

    <div class="card">
      <h2>Muddati o‘tgan topshiriqlar</h2>
      <div v-if="!overdue.length" class="empty">Muddati o‘tgan topshiriq yo‘q. Ajoyib.</div>
      <div v-else class="table-wrap">
        <table>
          <tbody>
            <tr v-for="t in overdue" :key="t.id" class="clickable" @click="router.push(`/tasks/${t.id}`)">
              <td>
                <span class="regno">{{ regno(t.id) }}</span>
                {{ t.title }}
              </td>
              <td class="overdue">{{ formatDate(t.due_date) }}</td>
              <td><span class="pill" :class="'status-' + t.status">{{ STATUS_LABELS[t.status] }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h2>Xodimlar kesimi</h2>
      <div v-if="!summary.employees.length" class="empty">Hali topshiriq berilmagan.</div>
      <div v-else class="table-wrap">
        <table>
          <thead>
            <tr><th>Xodim</th><th>Jami</th><th>Yangi</th><th>Jarayonda</th><th>Bajarilgan</th></tr>
          </thead>
          <tbody>
            <tr v-for="e in summary.employees" :key="e.employee_id">
              <td>{{ e.name }}</td><td>{{ e.total }}</td><td>{{ e.new }}</td>
              <td>{{ e.in_progress }}</td><td>{{ e.done }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </template>
</template>
