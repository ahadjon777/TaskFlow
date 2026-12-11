<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";
import { formatDate, formatDateTime, PRIORITY_LABELS, STATUS_LABELS } from "../labels";
import { session } from "../session";

const props = defineProps({ id: { type: String, required: true } });
const router = useRouter();
const task = ref(null);
const error = ref("");
const busy = ref(false);

const STATUS_ACTIONS = [
  { value: "in_progress", label: "Jarayonda" },
  { value: "done", label: "Bajarildi" },
  { value: "new", label: "Qayta ochish" },
];

const myAssignment = computed(() =>
  task.value?.assignments.find((a) => a.employee_id === session.user?.id) || null);
const canDelegate = computed(() =>
  !!myAssignment.value && !["done", "cancelled"].includes(task.value?.status));

async function load() {
  error.value = "";
  try {
    task.value = await api(`/tasks/${props.id}/`);
  } catch (e) {
    error.value = e.message;
  }
}

async function setStatus(assignment, status) {
  busy.value = true;
  error.value = "";
  try {
    task.value = await api(`/tasks/${props.id}/status/`, {
      method: "POST",
      body: { status, employee_id: assignment.employee_id },
    });
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}

async function cancel() {
  if (!window.confirm("Topshiriqni bekor qilasizmi?")) return;
  busy.value = true;
  try {
    task.value = await api(`/tasks/${props.id}/cancel/`, { method: "POST" });
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}

onMounted(load);
watch(() => props.id, load);
</script>

<template>
  <div v-if="error && !task" class="error">{{ error }}</div>
  <template v-if="task">
    <div class="actions" style="justify-content: space-between; align-items: center">
      <a href="#" @click.prevent="router.push('/tasks')">← Topshiriqlar</a>
      <div class="actions">
        <button v-if="canDelegate" class="btn ghost small" @click="router.push(`/tasks/new?parent=${task.id}`)">
          Delegatsiya qilish
        </button>
        <button v-if="task.can_cancel" class="btn danger small" :disabled="busy" @click="cancel">
          Bekor qilish
        </button>
      </div>
    </div>

    <h1 style="margin-top: 12px">{{ task.title }}</h1>
    <div class="actions" style="margin-bottom: 14px">
      <span class="pill" :class="'status-' + task.status">{{ STATUS_LABELS[task.status] }}</span>
      <span class="pill" :class="'prio-' + task.priority">{{ PRIORITY_LABELS[task.priority] }}</span>
      <span class="pill" :class="{ overdue: task.is_overdue }">
        Muddat: {{ formatDate(task.due_date) }}<span v-if="task.is_overdue"> — muddati o‘tgan</span>
      </span>
    </div>

    <div v-if="error" class="error">{{ error }}</div>

    <div class="card">
      <p><strong>Topshiruvchi:</strong> {{ task.creator_name || "—" }}</p>
      <p v-if="task.description" style="white-space: pre-wrap">{{ task.description }}</p>
      <p v-else class="muted">Tavsif yo‘q.</p>
      <p v-if="task.parent_id" class="muted">
        Asosiy topshiriq:
        <a href="#" @click.prevent="router.push(`/tasks/${task.parent_id}`)">#{{ task.parent_id }}</a>
      </p>
      <p v-if="task.delegated.length">
        <strong>Delegatsiyalar:</strong>
        <span v-for="d in task.delegated" :key="d.id" class="pill" style="margin-left: 6px; cursor: pointer"
              @click="router.push(`/tasks/${d.id}`)">{{ d.title }} ({{ STATUS_LABELS[d.status] }})</span>
      </p>
    </div>

    <div class="card">
      <h2>Bajaruvchilar</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Xodim</th><th>Holat</th><th>Yakunlangan</th><th></th></tr></thead>
          <tbody>
            <tr v-for="a in task.assignments" :key="a.id">
              <td>{{ a.employee_name }}</td>
              <td><span class="pill" :class="'status-' + a.status">{{ a.status_label }}</span></td>
              <td class="muted">{{ formatDateTime(a.completed_at) }}</td>
              <td>
                <div v-if="a.can_update && task.status !== 'cancelled'" class="actions">
                  <button
                    v-for="s in STATUS_ACTIONS.filter((x) => x.value !== a.status)"
                    :key="s.value"
                    class="btn small ghost"
                    :disabled="busy"
                    @click="setStatus(a, s.value)"
                  >{{ s.label }}</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="muted" style="font-size: 13px">
        Umumiy topshiriq barcha bajaruvchilar yakunlagach avtomatik «Bajarilgan» bo‘ladi.
      </p>
    </div>

    <div class="card">
      <h2>Tarix</h2>
      <ul style="padding-left: 18px; margin: 0">
        <li v-for="h in task.history" :key="h.id" style="margin-bottom: 6px">
          <span class="muted">{{ formatDateTime(h.created_at) }}</span>
          — {{ h.actor_name || "Tizim" }}: {{ h.message }}
        </li>
      </ul>
    </div>
  </template>
</template>
