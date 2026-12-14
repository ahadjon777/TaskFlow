<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { api, downloadFile, uploadFile } from "../api";
import { formatDate, formatDateTime, PRIORITY_LABELS, STATUS_LABELS } from "../labels";
import { session } from "../session";

const props = defineProps({ id: { type: String, required: true } });
const router = useRouter();
const task = ref(null);
const error = ref("");
const busy = ref(false);
const stampKey = ref(0);
const pressing = ref(false);
const comments = ref([]);
const commentForm = reactive({ body: "" });
const commentError = ref("");
const commentSaving = ref(false);
const attachments = ref([]);
const attachError = ref("");
const attachBusy = ref(false);

const STATUS_ACTIONS = [
  { value: "in_progress", label: "Jarayonga olish" },
  { value: "done", label: "Bajarildi" },
  { value: "new", label: "Qayta ochish" },
];

const regno = computed(() => (task.value ? `№ ${String(task.value.id).padStart(4, "0")}` : ""));
const myAssignment = computed(() =>
  task.value?.assignments.find((a) => a.employee_id === session.user?.id) || null);
const canDelegate = computed(() =>
  !!myAssignment.value && !["done", "cancelled"].includes(task.value?.status));

function press() {
  stampKey.value += 1;
  pressing.value = true;
  setTimeout(() => (pressing.value = false), 450);
}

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
    press();
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}

async function cancel() {
  if (!window.confirm("Topshiriqni bekor qilasizmi? Bu amalni qaytarib bo‘lmaydi.")) return;
  busy.value = true;
  try {
    task.value = await api(`/tasks/${props.id}/cancel/`, { method: "POST" });
    press();
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}

async function loadComments() {
  try {
    comments.value = await api(`/tasks/${props.id}/comments/`);
  } catch (e) {
    commentError.value = e.message;
  }
}

async function addComment() {
  const body = commentForm.body.trim();
  if (!body) return;
  commentError.value = "";
  commentSaving.value = true;
  try {
    const created = await api(`/tasks/${props.id}/comments/`, { method: "POST", body: { body } });
    comments.value.push(created);
    commentForm.body = "";
  } catch (e) {
    commentError.value = e.message;
  } finally {
    commentSaving.value = false;
  }
}

async function loadAttachments() {
  try {
    attachments.value = await api(`/tasks/${props.id}/attachments/`);
  } catch (e) {
    attachError.value = e.message;
  }
}

async function onFilePicked(event) {
  const file = event.target.files?.[0];
  event.target.value = "";
  if (!file) return;
  attachError.value = "";
  attachBusy.value = true;
  try {
    await uploadFile(`/tasks/${props.id}/attachments/`, file);
    await loadAttachments();
  } catch (e) {
    attachError.value = e.message;
  } finally {
    attachBusy.value = false;
  }
}

async function downloadAttachment(item) {
  attachError.value = "";
  try {
    await downloadFile(`/attachments/${item.id}/download/`, item.name);
  } catch (e) {
    attachError.value = e.message;
  }
}

async function removeAttachment(item) {
  if (!window.confirm(`«${item.name}» faylini o‘chirasizmi?`)) return;
  attachError.value = "";
  try {
    await api(`/attachments/${item.id}/`, { method: "DELETE" });
    await loadAttachments();
  } catch (e) {
    attachError.value = e.message;
  }
}

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatWhen(value) {
  return formatDateTime(value);
}

function loadAll() {
  load();
  loadComments();
  loadAttachments();
}

onMounted(loadAll);
watch(() => props.id, loadAll);
</script>

<template>
  <div v-if="error && !task" class="error">{{ error }}</div>
  <template v-if="task">
    <div class="actions" style="justify-content: space-between; margin-bottom: 10px">
      <router-link to="/tasks">← Jurnalga qaytish</router-link>
      <div class="actions">
        <button v-if="task.can_edit" class="btn ghost small" @click="router.push(`/tasks/${task.id}/edit`)">
          Tahrirlash
        </button>
        <button v-if="canDelegate" class="btn ghost small" @click="router.push(`/tasks/new?parent=${task.id}`)">
          Qism topshiriq
        </button>
        <button v-if="task.can_cancel" class="btn danger small" :disabled="busy" @click="cancel">
          Bekor qilish
        </button>
      </div>
    </div>

    <div class="page-head" style="align-items: flex-start">
      <div>
        <span class="regno">{{ regno }}</span>
        <h1>{{ task.title }}</h1>
        <p>
          Muddat: <span :class="{ overdue: task.is_overdue }">{{ formatDate(task.due_date) }}</span>
          <span v-if="task.is_overdue" class="overdue"> — muddati o‘tgan</span>
          · Ustuvorlik: {{ PRIORITY_LABELS[task.priority] }}
        </p>
      </div>
      <span
        :key="stampKey"
        class="stamp"
        :class="['status-' + task.status, { 'is-overdue': task.is_overdue && task.status !== 'done', 'is-pressing': pressing }]"
      >{{ STATUS_LABELS[task.status] }}</span>
    </div>

    <div v-if="error" class="error">{{ error }}</div>

    <div class="card">
      <p style="margin-top: 0"><strong>Topshiruvchi:</strong> {{ task.creator_name || "—" }}</p>
      <p v-if="task.description" style="white-space: pre-wrap; margin-bottom: 0">{{ task.description }}</p>
      <p v-else class="muted" style="margin-bottom: 0">Tavsif yozilmagan.</p>
      <p v-if="task.parent_id" class="muted" style="margin-bottom: 0">
        Asosiy topshiriq: <a href="#" @click.prevent="router.push(`/tasks/${task.parent_id}`)">№ {{ String(task.parent_id).padStart(4, "0") }}</a>
      </p>
      <p v-if="task.delegated.length" style="margin-bottom: 0">
        <strong>Qism topshiriqlar:</strong>
        <span v-for="d in task.delegated" :key="d.id" class="pill" style="margin-left: 6px; cursor: pointer"
              @click="router.push(`/tasks/${d.id}`)">{{ d.title }} · {{ STATUS_LABELS[d.status] }}</span>
      </p>
    </div>

    <div class="card">
      <h2>Bajaruvchilar</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Xodim</th><th>Holat</th><th>Ko‘rdi</th><th>Yakunlangan</th><th></th></tr></thead>
          <tbody>
            <tr v-for="a in task.assignments" :key="a.id">
              <td>{{ a.employee_name }}</td>
              <td><span class="pill" :class="'status-' + a.status">{{ a.status_label }}</span></td>
              <td class="muted">{{ a.viewed_at ? formatDateTime(a.viewed_at) : "Hali ko‘rmadi" }}</td>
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
      <p class="muted" style="font-size: 13px; margin: 14px 0 0">
        Barcha bajaruvchilar yakunlagach, topshiriq avtomatik «Bajarildi» muhri bilan yopiladi.
      </p>
    </div>

    <div class="card">
      <h2>Fayllar</h2>
      <p v-if="!attachments.length" class="muted">Biriktirilgan fayl yo‘q.</p>
      <ul v-else class="attach-list">
        <li v-for="item in attachments" :key="item.id">
          <button type="button" class="link-btn" @click="downloadAttachment(item)">{{ item.name }}</button>
          <span class="muted small">{{ formatSize(item.size) }} · {{ item.uploaded_by_name }} · {{ formatWhen(item.created_at) }}</span>
          <button v-if="item.can_delete" type="button" class="btn ghost small" @click="removeAttachment(item)">O‘chirish</button>
        </li>
      </ul>
      <div class="field" style="margin-top: 14px">
        <label for="fileInput">Fayl biriktirish (10 MB gacha)</label>
        <input id="fileInput" type="file" :disabled="attachBusy" @change="onFilePicked" />
        <p v-if="attachBusy" class="muted small">Yuklanmoqda…</p>
        <p v-if="attachError" class="error">{{ attachError }}</p>
      </div>
    </div>

    <div class="card">
      <h2>Izohlar</h2>
      <p v-if="!comments.length" class="muted">Hali izoh yo‘q. Savol yoki yangilikni shu yerga yozing.</p>
      <ul v-else class="comments">
        <li v-for="c in comments" :key="c.id" :class="{ mine: c.is_mine }">
          <div class="comment-head">
            <strong>{{ c.author_name }}</strong>
            <span class="regno" style="margin: 0">{{ formatWhen(c.created_at) }}</span>
          </div>
          <div class="comment-body">{{ c.body }}</div>
        </li>
      </ul>
      <div v-if="commentError" class="error" style="margin-top: 12px">{{ commentError }}</div>
      <form v-if="task.status !== 'cancelled' && task.status !== 'done'" class="comment-form" @submit.prevent="addComment">
        <label for="cb">Yangi izoh</label>
        <textarea id="cb" v-model="commentForm.body" maxlength="2000" placeholder="Holat, savol yoki natija…"></textarea>
        <div class="actions" style="justify-content: flex-end; margin-top: 8px">
          <button class="btn" type="submit" :disabled="commentSaving || !commentForm.body.trim()">
            {{ commentSaving ? "Yuborilmoqda…" : "Izohni yuborish" }}
          </button>
        </div>
      </form>
    </div>

    <div class="card">
      <h2>Yozuvlar tarixi</h2>
      <ol class="history">
        <li v-for="h in task.history" :key="h.id">
          <span class="regno">{{ formatDateTime(h.created_at) }}</span>
          <span>{{ h.actor_name || "Tizim" }}: {{ h.message }}</span>
        </li>
      </ol>
    </div>
  </template>
</template>

<style scoped>
.attach-list { list-style: none; margin: 0; padding: 0; }
.attach-list li { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; padding: 8px 0; border-bottom: 1px dotted var(--rule); }
.link-btn { background: none; border: none; padding: 0; font: inherit; color: var(--accent); cursor: pointer; text-decoration: underline; }
.comments { list-style: none; margin: 0; padding: 0; }
.comments li { padding: 12px 0; border-bottom: 1px dotted var(--rule); }
.comments li:last-child { border-bottom: none; }
.comments li.mine .comment-body { border-left: 3px solid var(--ink); padding-left: 12px; }
.comment-head { display: flex; flex-wrap: wrap; gap: 4px 12px; align-items: baseline; }
.comment-body { white-space: pre-wrap; margin-top: 4px; }
.comment-form { margin-top: 16px; }
.history { list-style: none; margin: 0; padding: 0; }
.history li {
  display: grid;
  grid-template-columns: 170px 1fr;
  gap: 4px 16px;
  padding: 9px 0;
  border-bottom: 1px dotted var(--rule);
}
.history li:last-child { border-bottom: none; }
@media (max-width: 720px) { .history li { grid-template-columns: 1fr; } }
</style>
