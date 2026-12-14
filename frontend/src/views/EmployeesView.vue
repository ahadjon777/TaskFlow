<script setup>
import { onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { api, downloadFile, uploadFile } from "../api";
import { ROLE_LABELS } from "../labels";

const router = useRouter();
const employees = ref([]);
const count = ref(0);
const q = ref("");
const error = ref("");
const loading = ref(false);
const importing = ref(false);
const importResult = ref(null);
const importError = ref("");

async function downloadTemplate() {
  importError.value = "";
  try {
    await downloadFile("/admin/employees/template/", "xodimlar-shablon.xlsx");
  } catch (e) {
    importError.value = e.message;
  }
}

async function onImportPicked(event) {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  importing.value = true;
  importError.value = "";
  importResult.value = null;
  try {
    importResult.value = await uploadFile("/admin/employees/import/", file);
    await load();
  } catch (e) {
    importError.value = e.message;
  } finally {
    importing.value = false;
  }
}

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
      <button class="btn ghost" type="button" @click="downloadTemplate">Excel shablon</button>
      <label class="btn ghost" :class="{ disabled: importing }">
        {{ importing ? "Yuklanmoqda…" : "Excel dan yuklash" }}
        <input type="file" accept=".xlsx,.csv" hidden :disabled="importing" @change="onImportPicked" />
      </label>
      <button class="btn" @click="router.push('/xodimlar/new')">Yangi xodim qo‘shish</button>
    </div>
  </div>

  <div class="card">
    <div class="field" style="margin-bottom: 0">
      <label for="q">Qidiruv</label>
      <input id="q" v-model="q" placeholder="Ism yoki login bo‘yicha" />
    </div>
  </div>

  <div v-if="importError" class="error">{{ importError }}</div>
  <div v-if="importResult" class="card">
    <h2>Import natijasi</h2>
    <p>Yaratildi: <strong>{{ importResult.created }}</strong> ta. Xato: <strong>{{ importResult.failed }}</strong> ta.</p>
    <table v-if="importResult.errors.length">
      <thead><tr><th>Qator</th><th>Login</th><th>Xato</th></tr></thead>
      <tbody>
        <tr v-for="e in importResult.errors" :key="e.row">
          <td>{{ e.row }}</td><td>{{ e.username || "—" }}</td><td>{{ e.error }}</td>
        </tr>
      </tbody>
    </table>
    <p class="muted">Xatoli qatorlarni tuzatib, faylni qayta yuklang. Yaratilganlar qayta yaratilmaydi.</p>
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
