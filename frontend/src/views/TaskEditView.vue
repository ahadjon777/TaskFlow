<script setup>
import { onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";
import { PRIORITY_LABELS } from "../labels";

const props = defineProps({ id: { type: String, required: true } });
const router = useRouter();
const form = reactive({ title: "", description: "", priority: "medium", due_date: "" });
const error = ref("");
const saving = ref(false);
const loaded = ref(false);

onMounted(async () => {
  try {
    const t = await api(`/tasks/${props.id}/`);
    if (!t.can_edit) {
      error.value = "Bu topshiriqni tahrirlash huquqingiz yo‘q yoki topshiriq yopilgan.";
    }
    Object.assign(form, {
      title: t.title,
      description: t.description || "",
      priority: t.priority,
      due_date: t.due_date || "",
    });
  } catch (e) {
    error.value = e.message;
  } finally {
    loaded.value = true;
  }
});

async function submit() {
  error.value = "";
  saving.value = true;
  try {
    await api(`/tasks/${props.id}/`, {
      method: "PATCH",
      body: {
        title: form.title.trim(),
        description: form.description,
        priority: form.priority,
        due_date: form.due_date || null,
      },
    });
    router.push(`/tasks/${props.id}`);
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
      <h1>Topshiriqni tahrirlash</h1>
      <p>Muddatni uzaytirsangiz, bajaruvchilarga bildirishnoma yuboriladi va jurnalga yoziladi.</p>
    </div>
  </div>
  <div v-if="error" class="error">{{ error }}</div>
  <div class="card" v-if="loaded && !error">
    <form @submit.prevent="submit">
      <div class="field">
        <label for="t">Nomi *</label>
        <input id="t" v-model="form.title" required maxlength="200" />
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
      <div class="actions">
        <button class="btn" type="submit" :disabled="saving">{{ saving ? "Saqlanmoqda…" : "O‘zgarishlarni saqlash" }}</button>
        <button class="btn ghost" type="button" @click="router.push(`/tasks/${props.id}`)">Bekor qilish</button>
      </div>
    </form>
  </div>
</template>
