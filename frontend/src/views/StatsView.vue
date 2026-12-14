<script setup>
import { onMounted, ref, watch } from "vue";
import { api, downloadFile } from "../api";

const dateFrom = ref("");
const dateTo = ref("");
const data = ref(null);
const error = ref("");
const loading = ref(false);
const exporting = ref("");

function query(extra = {}) {
  const params = new URLSearchParams();
  if (dateFrom.value) params.set("date_from", dateFrom.value);
  if (dateTo.value) params.set("date_to", dateTo.value);
  Object.entries(extra).forEach(([k, v]) => params.set(k, v));
  const s = params.toString();
  return s ? `?${s}` : "";
}

async function load() {
  loading.value = true;
  error.value = "";
  try {
    data.value = await api("/reports/stats/", { query: Object.fromEntries(new URLSearchParams(query())) });
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
}

async function exportAs(fmt) {
  exporting.value = fmt;
  error.value = "";
  try {
    const base = `hisobot_${dateFrom.value || "boshi"}_${dateTo.value || "bugun"}`;
    await downloadFile(`/reports/stats/export/${query({ file_format: fmt })}`, `${base}.${fmt}`);
  } catch (e) {
    error.value = e.message;
  } finally {
    exporting.value = "";
  }
}

function resetDates() {
  dateFrom.value = "";
  dateTo.value = "";
}

let timer = null;
watch([dateFrom, dateTo], () => {
  clearTimeout(timer);
  timer = setTimeout(load, 250);
});
onMounted(load);
</script>

<template>
  <div class="page-head">
    <div>
      <h1>Statistika</h1>
      <p>Topshiriqlar holati, xodimlar va bo‘limlar bo‘yicha ko‘rsatkichlar. Faqat sizga ko‘rinadigan topshiriqlar hisobga olinadi.</p>
    </div>
    <div class="actions">
      <button class="btn ghost" type="button" :disabled="!!exporting" @click="exportAs('xlsx')">
        {{ exporting === 'xlsx' ? 'Tayyorlanmoqda…' : 'Excel (xlsx)' }}
      </button>
      <button class="btn ghost" type="button" :disabled="!!exporting" @click="exportAs('docx')">
        {{ exporting === 'docx' ? 'Tayyorlanmoqda…' : 'Word (docx)' }}
      </button>
      <button class="btn" type="button" :disabled="!!exporting" @click="exportAs('pdf')">
        {{ exporting === 'pdf' ? 'Tayyorlanmoqda…' : 'PDF' }}
      </button>
    </div>
  </div>

  <div class="card">
    <div class="filters" style="display: flex; gap: 12px; flex-wrap: wrap; align-items: end">
      <div class="field" style="margin-bottom: 0">
        <label for="df">Boshlanish sanasi</label>
        <input id="df" v-model="dateFrom" type="date" />
      </div>
      <div class="field" style="margin-bottom: 0">
        <label for="dt">Tugash sanasi</label>
        <input id="dt" v-model="dateTo" type="date" />
      </div>
      <button class="btn ghost" type="button" @click="resetDates">Barcha davr</button>
    </div>
  </div>

  <div v-if="error" class="error">{{ error }}</div>
  <div v-if="loading && !data" class="empty">Yuklanmoqda…</div>

  <template v-if="data">
    <p class="muted">Davr: {{ data.date_from }} — {{ data.date_to }} · Yangilangan: {{ data.generated_at }}</p>

    <div class="stats-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 16px">
      <div class="card"><div class="muted">Jami topshiriq</div><div class="value">{{ data.totals.total }}</div></div>
      <div class="card"><div class="muted">Bajarilgan</div><div class="value">{{ data.totals.done }}</div></div>
      <div class="card"><div class="muted">Jarayonda</div><div class="value">{{ data.totals.in_progress }}</div></div>
      <div class="card"><div class="muted">Muddati o‘tgan</div><div class="value overdue">{{ data.totals.overdue }}</div></div>
      <div class="card"><div class="muted">Bajarilish foizi</div><div class="value">{{ data.totals.done_rate }}%</div></div>
    </div>

    <div class="card">
      <h2>Holatlar bo‘yicha</h2>
      <div v-for="s in data.statuses" :key="s.key" style="display: flex; gap: 10px; align-items: center; margin: 6px 0">
        <div style="width: 140px">{{ s.label }}</div>
        <div style="flex: 1; background: #eceaf6; border-radius: 6px; height: 14px; overflow: hidden">
          <div :style="{ width: (data.totals.total ? (s.count * 100 / data.totals.total) : 0) + '%', height: '100%', background: 'var(--accent, #2B2A6F)' }"></div>
        </div>
        <div style="width: 40px; text-align: right">{{ s.count }}</div>
      </div>
    </div>

    <div class="card table-wrap">
      <h2>Xodimlar bo‘yicha</h2>
      <p v-if="!data.by_employee.length" class="empty">Ma’lumot yo‘q.</p>
      <table v-else>
        <thead>
          <tr>
            <th>Xodim</th><th>Bo‘lim</th><th>Berilgan</th><th>Bajarilgan</th>
            <th>Muddati o‘tgan</th><th>Ko‘rgan</th><th>Ko‘rmagan</th><th>Bajarilish</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in data.by_employee" :key="r.name">
            <td>{{ r.name }}</td><td class="muted">{{ r.department }}</td>
            <td>{{ r.assigned }}</td><td>{{ r.done }}</td>
            <td :class="{ overdue: r.overdue }">{{ r.overdue }}</td>
            <td>{{ r.viewed }}</td><td>{{ r.not_viewed }}</td><td>{{ r.done_rate }}%</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="card table-wrap">
      <h2>Bo‘limlar bo‘yicha</h2>
      <p v-if="!data.by_department.length" class="empty">Ma’lumot yo‘q.</p>
      <table v-else>
        <thead><tr><th>Bo‘lim</th><th>Berilgan</th><th>Bajarilgan</th><th>Bajarilish</th></tr></thead>
        <tbody>
          <tr v-for="r in data.by_department" :key="r.name">
            <td>{{ r.name }}</td><td>{{ r.assigned }}</td><td>{{ r.done }}</td><td>{{ r.done_rate }}%</td>
          </tr>
        </tbody>
      </table>
    </div>
  </template>
</template>
