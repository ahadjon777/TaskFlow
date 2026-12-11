<script setup>
import { onMounted, reactive, ref } from "vue";
import { api } from "../api";

const editing = ref(null); // { kind: 'pos'|'dept', id, name, level, parent }

const departments = ref([]);
const positions = ref([]);
const error = ref("");
const deptForm = reactive({ name: "", parent: "" });
const posForm = reactive({ name: "", level: 10 });
const savingDept = ref(false);
const savingPos = ref(false);

async function load() {
  try {
    [departments.value, positions.value] = await Promise.all([
      api("/admin/departments/"),
      api("/admin/positions/"),
    ]);
  } catch (e) {
    error.value = e.message;
  }
}

async function addDepartment() {
  error.value = "";
  savingDept.value = true;
  try {
    await api("/admin/departments/", {
      method: "POST",
      body: { name: deptForm.name.trim(), parent: deptForm.parent || null },
    });
    deptForm.name = "";
    deptForm.parent = "";
    await load();
  } catch (e) {
    error.value = e.message;
  } finally {
    savingDept.value = false;
  }
}

async function addPosition() {
  error.value = "";
  savingPos.value = true;
  try {
    await api("/admin/positions/", {
      method: "POST",
      body: { name: posForm.name.trim(), level: Number(posForm.level) },
    });
    posForm.name = "";
    posForm.level = 10;
    await load();
  } catch (e) {
    error.value = e.message;
  } finally {
    savingPos.value = false;
  }
}

function startEdit(kind, item) {
  error.value = "";
  editing.value = kind === "pos"
    ? { kind, id: item.id, name: item.name, level: item.level }
    : { kind, id: item.id, name: item.name, parent: item.parent || "" };
}

async function saveEdit() {
  error.value = "";
  const e = editing.value;
  try {
    if (e.kind === "pos") {
      await api(`/admin/positions/${e.id}/`, { method: "PATCH", body: { name: e.name.trim(), level: Number(e.level) } });
    } else {
      await api(`/admin/departments/${e.id}/`, { method: "PATCH", body: { name: e.name.trim(), parent: e.parent || null } });
    }
    editing.value = null;
    await load();
  } catch (err) {
    error.value = err.message;
  }
}

async function remove(kind, item) {
  if (!window.confirm(`«${item.name}» ni o‘chirasizmi?`)) return;
  error.value = "";
  try {
    await api(`/admin/${kind === "pos" ? "positions" : "departments"}/${item.id}/`, { method: "DELETE" });
    await load();
  } catch (err) {
    error.value = err.message;
  }
}

onMounted(load);
</script>

<template>
  <div class="page-head">
    <div>
      <h1>Tashkiliy tuzilma</h1>
      <p>Avval bo‘lim va lavozimlarni kiriting, keyin xodimlarni biriktiring.</p>
    </div>
  </div>

  <div v-if="error" class="error">{{ error }}</div>

  <div class="grid-2">
    <div class="card">
      <h2>Lavozimlar</h2>
      <p class="muted small-note">
        Daraja qancha katta bo‘lsa, lavozim shuncha yuqori. Rahbar faqat o‘zidan past darajadagi xodimga topshiriq beradi.
      </p>
      <table v-if="positions.length">
        <thead><tr><th>Lavozim</th><th>Daraja</th><th></th></tr></thead>
        <tbody>
          <template v-for="p in positions" :key="p.id">
            <tr v-if="!(editing && editing.kind === 'pos' && editing.id === p.id)">
              <td>{{ p.name }}</td><td>{{ p.level }}</td>
              <td class="actions">
                <button class="btn ghost small" @click="startEdit('pos', p)">Tahrirlash</button>
                <button class="btn danger small" @click="remove('pos', p)">O‘chirish</button>
              </td>
            </tr>
            <tr v-else>
              <td><input v-model="editing.name" aria-label="Lavozim nomi" /></td>
              <td><input v-model="editing.level" type="number" min="0" max="999" aria-label="Daraja" /></td>
              <td class="actions">
                <button class="btn small" @click="saveEdit">Saqlash</button>
                <button class="btn ghost small" @click="editing = null">Bekor</button>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
      <div v-else class="empty">Lavozim yo‘q. Quyida qo‘shing.</div>
      <form class="row" style="margin-top: 16px" @submit.prevent="addPosition">
        <div class="field" style="margin-bottom: 0">
          <label for="pn">Nomi *</label>
          <input id="pn" v-model="posForm.name" required maxlength="150" />
        </div>
        <div class="field" style="margin-bottom: 0; flex: 0 0 110px">
          <label for="pl">Daraja *</label>
          <input id="pl" v-model="posForm.level" type="number" min="0" max="999" required />
        </div>
        <button class="btn" type="submit" :disabled="savingPos">Qo‘shish</button>
      </form>
    </div>

    <div class="card">
      <h2>Bo‘limlar</h2>
      <table v-if="departments.length">
        <thead><tr><th>Bo‘lim</th><th>Ota bo‘lim</th><th></th></tr></thead>
        <tbody>
          <template v-for="d in departments" :key="d.id">
            <tr v-if="!(editing && editing.kind === 'dept' && editing.id === d.id)">
              <td>{{ d.name }}</td>
              <td class="muted">{{ departments.find((x) => x.id === d.parent)?.name || "—" }}</td>
              <td class="actions">
                <button class="btn ghost small" @click="startEdit('dept', d)">Tahrirlash</button>
                <button class="btn danger small" @click="remove('dept', d)">O‘chirish</button>
              </td>
            </tr>
            <tr v-else>
              <td><input v-model="editing.name" aria-label="Bo‘lim nomi" /></td>
              <td>
                <select v-model="editing.parent" aria-label="Ota bo‘lim">
                  <option value="">Yo‘q</option>
                  <option v-for="x in departments.filter((o) => o.id !== d.id)" :key="x.id" :value="x.id">{{ x.name }}</option>
                </select>
              </td>
              <td class="actions">
                <button class="btn small" @click="saveEdit">Saqlash</button>
                <button class="btn ghost small" @click="editing = null">Bekor</button>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
      <div v-else class="empty">Bo‘lim yo‘q. Quyida qo‘shing.</div>
      <form class="row" style="margin-top: 16px" @submit.prevent="addDepartment">
        <div class="field" style="margin-bottom: 0">
          <label for="dn">Nomi *</label>
          <input id="dn" v-model="deptForm.name" required maxlength="150" />
        </div>
        <div class="field" style="margin-bottom: 0">
          <label for="dp">Ota bo‘lim</label>
          <select id="dp" v-model="deptForm.parent">
            <option value="">Yo‘q</option>
            <option v-for="d in departments" :key="d.id" :value="d.id">{{ d.name }}</option>
          </select>
        </div>
        <button class="btn" type="submit" :disabled="savingDept">Qo‘shish</button>
      </form>
    </div>
  </div>
</template>

<style scoped>
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 22px; align-items: start; }
.small-note { font-size: 14px; margin-top: -4px; }
@media (max-width: 820px) { .grid-2 { grid-template-columns: 1fr; } }
</style>
