<script setup>
import { onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";
import { ROLE_LABELS } from "../labels";

const router = useRouter();
const employees = ref([]);
const count = ref(0);
const q = ref("");
const error = ref("");
const loading = ref(false);

async function load() {
  loading.value = true;
  error.value = "";
  try {
    const data = await api("/admin/employees/", { query: { q: q.value, page_size: 100 } });
    employees.value = data.results;
    count.value = data.count;
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
}

let timer = null;
watch(q, () => {
  clearTimeout(timer);
  timer = setTimeout(load, 250);
});
onMounted(load);
</script>

<template>
  <div class="page-head">
    <div>
      <h1>Xodimlar</h1>
      <p>Hisob yaratish, lavozim, bo‘lim va rahbarni belgilash. Jami {{ count }} ta xodim.</p>
    </div>
    <div class="actions">
      <button class="btn" @click="router.push('/xodimlar/new')">Yangi xodim qo‘shish</button>
    </div>
  </div>

  <div class="card">
    <div class="field" style="margin-bottom: 0">
      <label for="q">Qidiruv</label>
      <input id="q" v-model="q" placeholder="Ism yoki login bo‘yicha" />
    </div>
  </div>

  <div v-if="error" class="error">{{ error }}</div>
  <div class="card table-wrap">
    <div v-if="loading" class="empty">Yuklanmoqda…</div>
    <div v-else-if="!employees.length" class="empty">
      Xodim topilmadi. «Yangi xodim qo‘shish» orqali birinchi xodimni kiriting.
    </div>
    <table v-else>
      <thead>
        <tr><th>Ism</th><th>Login</th><th>Rol</th><th>Lavozim</th><th>Bo‘lim</th><th>Bevosita rahbar</th><th>Holat</th></tr>
      </thead>
      <tbody>
        <tr v-for="e in employees" :key="e.id" class="clickable" @click="router.push(`/xodimlar/${e.id}`)">
          <td>{{ e.display_name }}</td>
          <td class="muted">{{ e.username }}</td>
          <td><span class="pill">{{ ROLE_LABELS[e.role] || e.role }}</span></td>
          <td>{{ e.position_name || "—" }}</td>
          <td>{{ e.department_name || "—" }}</td>
          <td>{{ e.manager_name || "—" }}</td>
          <td>
            <span class="pill" :class="e.is_active ? 'status-done' : 'status-cancelled'">
              {{ e.is_active ? "Faol" : "Nofaol" }}
            </span>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
