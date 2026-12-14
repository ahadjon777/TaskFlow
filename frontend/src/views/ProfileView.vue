<script setup>
import { onMounted, reactive, ref } from "vue";
import { useRoute } from "vue-router";
import { api, downloadFile } from "../api";
import { formatDateTime } from "../labels";
import { session } from "../session";

const route = useRoute();
const required = ref(false);
onMounted(() => {
  required.value = Boolean(session.user?.must_change_password) || route.query.required === "1";
  loadDevices();
});

const form = reactive({ old_password: "", new_password: "", confirm: "" });
const kitError = ref("");
const devices = ref([]);
const testMessage = ref("");

async function loadDevices() {
  try {
    devices.value = await api("/notifications/desktop/devices/");
  } catch {
    devices.value = [];
  }
}

async function sendTest() {
  testMessage.value = "";
  try {
    const data = await api("/notifications/desktop/test/", { method: "POST" });
    testMessage.value = data.detail;
  } catch (e) {
    testMessage.value = e.message;
  }
}

async function downloadAgent() {
  kitError.value = "";
  try {
    await downloadFile("/notifications/desktop/kit/", "TaskFlow-agent.zip");
  } catch (e) {
    kitError.value = e.message;
  }
}
const error = ref("");
const success = ref("");
const saving = ref(false);

async function submit() {
  error.value = "";
  success.value = "";
  if (form.new_password !== form.confirm) {
    error.value = "Yangi parol va tasdiqlash bir xil emas.";
    return;
  }
  saving.value = true;
  try {
    await api("/auth/password/", {
      method: "POST",
      body: { old_password: form.old_password, new_password: form.new_password },
    });
    success.value = "Parol yangilandi.";
    if (session.user) session.user.must_change_password = false;
    required.value = false;
    Object.assign(form, { old_password: "", new_password: "", confirm: "" });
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
      <h1>Profil</h1>
      <p>{{ session.user?.display_name }} · {{ session.user?.position || "Lavozim belgilanmagan" }}</p>
    </div>
  </div>

  <div v-if="required" class="error">
    Bu sizning birinchi kirishingiz yoki parol administrator tomonidan berilgan. Davom etishdan oldin yangi parol o‘rnating.
  </div>
  <div class="card" style="max-width: 480px">
    <h2>Parolni o‘zgartirish</h2>
    <div v-if="error" class="error">{{ error }}</div>
    <div v-if="success" class="card" style="border-color: var(--done); color: var(--done); padding: 12px 14px">{{ success }}</div>
    <form @submit.prevent="submit">
      <div class="field">
        <label for="op">Joriy parol</label>
        <input id="op" type="password" v-model="form.old_password" required autocomplete="current-password" />
      </div>
      <div class="field">
        <label for="np">Yangi parol</label>
        <input id="np" type="password" v-model="form.new_password" required minlength="8" autocomplete="new-password" />
      </div>
      <div class="field">
        <label for="cp">Yangi parolni tasdiqlang</label>
        <input id="cp" type="password" v-model="form.confirm" required minlength="8" autocomplete="new-password" />
      </div>
      <button class="btn" type="submit" :disabled="saving">{{ saving ? "Saqlanmoqda…" : "Parolni yangilash" }}</button>
    </form>
  </div>

  <div class="card">
    <h2>Bildirishnoma agenti</h2>
    <p>
      Eslatmalar Windows ekranida chiqishi uchun agentni <strong>o‘z kompyuteringizga</strong> o‘rnating.
      Agent sizning loginingiz bilan ishlaydi va kompyuter yonganda o‘zi ochiladi.
    </p>
    <button class="btn" type="button" @click="downloadAgent">Agentni yuklab olish (ZIP)</button>
    <h3 style="margin-top: 18px">Agent holati</h3>
    <p v-if="!devices.length" class="muted">Agent hali ulanmagan.</p>
    <ul v-else class="kit-devices">
      <li v-for="d in devices" :key="d.id">
        <span class="pill" :class="d.online ? 'status-done' : 'status-cancelled'">{{ d.online ? "Ulangan" : "Uzilgan" }}</span>
        {{ d.name }}: oxirgi aloqa {{ formatDateTime(d.last_used_at) }}
      </li>
    </ul>
    <button class="btn ghost small" type="button" @click="sendTest">Sinov eslatmasi yuborish</button>
    <p v-if="testMessage" class="muted">{{ testMessage }}</p>
    <p v-if="kitError" class="error">{{ kitError }}</p>
    <ol class="kit-steps">
      <li>ZIP faylni oching va papkasini kompyuterda saqlang.</li>
      <li>Python 3.13 o‘rnating (python.org), «Add python.exe to PATH» belgisini qo‘ying.</li>
      <li><code>config.json</code> da <strong>password</strong> maydoniga parolingizni yozing.</li>
      <li>Papkada PowerShell ochib: <code>powershell -ExecutionPolicy Bypass -File install-agent.ps1</code></li>
      <li><code>agent.log</code> da «Qurilma ro‘yxatdan o‘tdi» yozuvi chiqsa, tayyor. Batafsil qo‘llanma ZIP ichidagi README.txt da.</li>
    </ol>
  </div>
</template>
