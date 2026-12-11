<script setup>
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "../api";
import { PRIORITY_LABELS } from "../labels";
import { session } from "../session";

const router = useRouter();
const route = useRoute();

const parentId = computed(() => (route.query.parent ? Number(route.query.parent) : null));
const employees = ref([]);
const form = ref({ title: "", description: "", priority: "medium", due_date: "", assignee_ids: [] });
const error = ref("");
const saving = ref(false);
const loadingEmployees = ref(true);

onMounted(async () => {
  try {
    const data = await api("/employees/assignable/", { query: { page_size: 200 } });
    employees.value = data.results;
  } catch (e) {
    error.value = e.message;
  } finally {
    loadingEmployees.value = false;
  }
});

async function submit() {
  error.value = "";
  if (!form.value.assignee_ids.length) {
    error.value = "Kamida bitta bajaruvchi tanlang.";
    return;
  }
  saving.value = true;
  try {
    const body = {
      title: form.value.title,
      description: form.value.description,
      priority: form.value.priority,
      due_date: form.value.due_date || null,
      assignee_ids: form.value.assignee_ids,
      parent_id: parentId.value,
    };
    const task = await api("/tasks/", { method: "POST", body });
    router.push(`/tasks/${task.id}`);
  } catch (e) {
    error.value = e.message;
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <div class="page-head">
    <div>
      <h1>{{ parentId ? "Qism topshiriq" : "Yangi topshiriq" }}</h1>
      <p v-if="parentId">Asosiy topshiriq № {{ String(parentId).padStart(4, "0") }} dan delegatsiya qilinmoqda.</p>
      <p v-else>Nomi va bajaruvchilarni kiriting. Bajaruvchilar sizdan past lavozimdagi xodimlar.</p>
    </div>
  </div>
  <div v-if="error" class="error">{{ error }}</div>

  <div class="card">
    <form @submit.prevent="submit">
      <div class="field">
        <label for="t">Nomi *</label>
        <input id="t" v-model="form.title" maxlength="200" required />
      </div>
      <div class="field">
        <label for="d">Tavsif</label>
        <textarea id="d" v-model="form.description"></textarea>
      </div>
      <div class="row">
        <div class="field">
          <label for="p">Ustuvorlik</label>
          <select id="p" v-model="form.priority">
            <option v-for="(label, key) in PRIORITY_LABELS" :key="key" :value="key">{{ label }}</option>
          </select>
        </div>
        <div class="field">
          <label for="due">Bajarish muddati</label>
          <input id="due" type="date" v-model="form.due_date" />
        </div>
      </div>
      <div class="field">
        <label>Bajaruvchilar *</label>
        <div v-if="loadingEmployees" class="muted">Yuklanmoqda...</div>
        <div v-else-if="!employees.length" class="muted">
          Sizga topshiriq berish mumkin bo‘lgan xodim yo‘q.
        </div>
        <div v-else class="checks">
          <label v-for="e in employees" :key="e.id">
            <input type="checkbox" :value="e.id" v-model="form.assignee_ids" />
            {{ e.display_name }}
            <span class="muted">— {{ e.position }}<span v-if="e.department">, {{ e.department }}</span></span>
          </label>
        </div>
      </div>
      <div class="actions">
        <button class="btn" type="submit" :disabled="saving">{{ saving ? "Yozilmoqda…" : "Topshiriqni yozish" }}</button>
        <button class="btn ghost" type="button" @click="router.back()">Bekor qilish</button>
      </div>
    </form>
  </div>
  </template>
