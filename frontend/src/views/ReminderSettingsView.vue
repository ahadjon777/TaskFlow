<script setup>
import { onMounted, reactive, ref } from "vue";
import { api } from "../api";
import { SOUND_OPTIONS } from "../labels";

const form = reactive({
  overdue_hours: "",
  deadline_start_hour: 8,
  deadline_end_hour: 20,
  deadline_interval_hours: 2,
  sound_enabled: true,
  sound_default: "Default",
  sound_reminder: "Reminder",
  voice: "none",
});
const error = ref("");
const notice = ref("");
const saving = ref(false);

async function load() {
  try {
    Object.assign(form, await api("/notifications/settings/"));
  } catch (e) {
    error.value = e.message;
  }
}

async function save() {
  error.value = "";
  notice.value = "";
  saving.value = true;
  try {
    const data = await api("/notifications/settings/", {
      method: "PUT",
      body: {
        ...form,
        deadline_start_hour: Number(form.deadline_start_hour),
        deadline_end_hour: Number(form.deadline_end_hour),
        deadline_interval_hours: Number(form.deadline_interval_hours),
      },
    });
    Object.assign(form, data);
    notice.value = "Saqlandi. Yangi vaqtlar keyingi tekshiruvdan boshlab ishlaydi.";
  } catch (e) {
    error.value = e.message;
  } finally {
    saving.value = false;
  }
}

onMounted(load);
</script>

<template>
  <div class="page-head">
    <div>
      <h1>Bildirishnoma sozlamalari</h1>
      <p>Eslatmalar qachon chiqishi va qanday ovoz bilan chalinishi shu yerda belgilanadi.</p>
    </div>
  </div>

  <div v-if="error" class="error">{{ error }}</div>
  <div v-if="notice" class="notice">{{ notice }}</div>

  <form class="card" @submit.prevent="save">
    <h2>Vaqtlar</h2>
    <div class="field">
      <label for="oh">Muddati o‘tganlar uchun eslatma soatlari</label>
      <input id="oh" v-model="form.overdue_hours" required placeholder="9,13,17" />
      <p class="muted small">Vergul bilan soatlarni yozing (0–23). Standart: 9,13,17.</p>
    </div>
    <div class="row">
      <div class="field">
        <label for="ds">Bugun tugaydiganlar: boshlanish soati</label>
        <input id="ds" v-model="form.deadline_start_hour" type="number" min="0" max="23" required />
      </div>
      <div class="field">
        <label for="de">Tugash soati</label>
        <input id="de" v-model="form.deadline_end_hour" type="number" min="0" max="23" required />
      </div>
      <div class="field">
        <label for="di">Oralig‘i (soat)</label>
        <input id="di" v-model="form.deadline_interval_hours" type="number" min="1" max="12" required />
      </div>
    </div>

    <h2>Ovoz</h2>
    <div class="field">
      <label><input v-model="form.sound_enabled" type="checkbox" /> Ovozli bildirishnoma yoqilsin</label>
    </div>
    <div class="row">
      <div class="field">
        <label for="sd">Oddiy xabar ovozi</label>
        <select id="sd" v-model="form.sound_default" :disabled="!form.sound_enabled">
          <option v-for="s in SOUND_OPTIONS" :key="s.value" :value="s.value">{{ s.label }}</option>
        </select>
      </div>
      <div class="field">
        <label for="sr">Eslatma ovozi</label>
        <select id="sr" v-model="form.sound_reminder" :disabled="!form.sound_enabled">
          <option v-for="s in SOUND_OPTIONS" :key="s.value" :value="s.value">{{ s.label }}</option>
        </select>
      </div>
    </div>
    <div class="field">
      <label for="vc">Matnni ovoz bilan o‘qish</label>
      <select id="vc" v-model="form.voice">
        <option value="none">Ovozsiz</option>
        <option value="female">Ayol ovozi</option>
        <option value="male">Erkak ovozi</option>
      </select>
      <p class="muted small">
        Tanlansa, eslatma matni kompyuterdagi ovoz bilan o‘qiladi. Kompyuterda mos ovoz o‘rnatilgan bo‘lishi kerak.
      </p>
    </div>

    <button class="btn" type="submit" :disabled="saving">{{ saving ? "Saqlanmoqda…" : "Saqlash" }}</button>
  </form>
</template>

<style scoped>
.notice {
  border-left: 4px solid var(--done);
  background: rgba(46, 106, 78, 0.08);
  padding: 11px 14px;
  margin-bottom: 18px;
}
</style>
