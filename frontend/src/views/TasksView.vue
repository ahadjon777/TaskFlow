<script setup>
import { downloadFile } from "../api";

async function exportCsv() {
  try {
    await downloadFile("/reports/export/", "topshiriqlar.csv");
  } catch (e) {
    window.alert(e.message);
  }
}

import { onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";
import { formatDate, PRIORITY_LABELS, STATUS_LABELS } from "../labels";

const router = useRouter();
const PAGE_SIZE = 20;
const tasks = ref([]);
const count = ref(0);
const page = ref(1);
const loading = ref(false);
const error = ref("");
const filters = reactive({ status: "", priority: "", q: "", overdue: false, mine: false });

async function load() {
  loading.value = true;
  error.value = "";
  try {
    const data = await api("/tasks/", { query: { ...filters, page: page.value } });
    tasks.value = data.results;
    count.value = data.count;
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
}

watch(filters, () => {
  page.value = 1;
  load();
});

function goPage(delta) {
  page.value += delta;
  load();
}

onMounted(load);
</script>

<template>
  <div class="page-head">
    <div>
      <h1>Topshiriqlar</h1>
      <p>Barcha yozuvlar registratsiya raqami bo‘yicha. Qatorni bosing, batafsil ochiladi.</p>
    </div>
    <button class="btn ghost small" type="button" @click="exportCsv">Excel (CSV) yuklab olish</button>
  </div>
  <div class="card">
    <div class="row">
      <div>
        <label for="q">Qidiruv</label>
        <input id="q" v-model="filters.q" placeholder="Nomi yoki tavsifi bo‘yicha" />
      </div>
      <div>
        <label for="st">Holat</label>
        <select id="st" v-model="filters.status">
          <option value="">Barchasi</option>
          <option v-for="(label, key) in STATUS_LABELS" :key="key" :value="key">{{ label }}</option>
        </select>
      </div>
      <div>
        <label for="pr">Ustuvorlik</label>
        <select id="pr" v-model="filters.priority">
          <option value="">Barchasi</option>
          <option v-for="(label, key) in PRIORITY_LABELS" :key="key" :value="key">{{ label }}</option>
        </select>
      </div>
      <div class="checks">
        <label><input type="checkbox" v-model="filters.overdue" /> Faqat muddati o‘tganlar</label>
        <label><input type="checkbox" v-model="filters.mine" /> Faqat menga berilgan</label>
      </div>
    </div>
  </div>

  <div v-if="error" class="error">{{ error }}</div>
  <div class="card table-wrap">
    <div v-if="loading" class="empty">Yuklanmoqda...</div>
    <div v-else-if="!tasks.length" class="empty">Mos topshiriq yo‘q. Filtrlarni tozalang yoki yangi topshiriq yarating.</div>
    <table v-else>
      <thead>
        <tr>
          <th>Topshiriq</th><th>Bajaruvchilar</th><th>Ustuvorlik</th><th>Muddat</th><th>Holat</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="t in tasks" :key="t.id" class="clickable" @click="router.push(`/tasks/${t.id}`)">
          <td>
            <span class="regno">№ {{ String(t.id).padStart(4, "0") }}</span>
            {{ t.title }}
            <span v-if="t.parent_id" class="pill" style="margin-left: 6px">qism</span>
          </td>
          <td>
            <template v-for="(a, i) in t.assignees" :key="a.id">
              <span>{{ a.name }}</span>
              <span class="seen" :class="a.viewed ? 'seen-yes' : 'seen-no'">
                {{ a.viewed ? "ko‘rdi" : "ko‘rmadi" }}</span>
              <span v-if="i < t.assignees.length - 1">, </span>
            </template>
            <span v-if="!t.assignees.length">—</span>
          </td>
          <td><span class="pill" :class="'prio-' + t.priority">{{ t.priority_label }}</span></td>
          <td :class="{ overdue: t.is_overdue }">
            {{ formatDate(t.due_date) }}<span v-if="t.is_overdue"> · muddati o‘tgan</span>
          </td>
          <td><span class="pill" :class="'status-' + t.status">{{ t.status_label }}</span></td>
        </tr>
      </tbody>
    </table>
    <div class="pager" v-if="count > PAGE_SIZE">
      <button class="btn ghost small" :disabled="page <= 1" @click="goPage(-1)">Oldingi</button>
      <span>{{ page }} / {{ Math.ceil(count / PAGE_SIZE) }} sahifa · jami {{ count }}</span>
      <button class="btn ghost small" :disabled="page * PAGE_SIZE >= count" @click="goPage(1)">Keyingi</button>
    </div>
  </div>
</template>

<style scoped>
.seen {
  display: inline-block;
  margin-left: 4px;
  padding: 1px 7px;
  border-radius: 999px;
  font-size: 12px;
}
.seen-yes { background: #dcfce7; color: #166534; }
.seen-no { background: #fee2e2; color: #991b1b; }
</style>
