<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { api } from "../api";
import { session } from "../session";

const members = ref([]);
const positions = ref([]);
const error = ref("");
const notice = ref("");
const saving = ref(false);
const form = reactive({ username: "", full_name: "", position: "", password: "" });

const myLevel = computed(() => session.user?.position_level ?? 0);
const allowedPositions = computed(() => positions.value.filter((p) => p.level < myLevel.value));

async function load() {
  try {
    const [m, p] = await Promise.all([
      api("/team/employees/", { query: { page_size: 200 } }),
      api("/positions/"),
    ]);
    members.value = m.results;
    positions.value = p;
  } catch (e) {
    error.value = e.message;
  }
}

async function add() {
  error.value = "";
  notice.value = "";
  saving.value = true;
  try {
    await api("/team/employees/", {
      method: "POST",
      body: { ...form, position: Number(form.position), username: form.username.trim() },
    });
    notice.value = `${form.full_name} jamoaga qo‘shildi. Birinchi kirishda parol almashtiriladi.`;
    Object.assign(form, { username: "", full_name: "", position: "", password: "" });
    await load();
  } catch (e) {
    error.value = e.message;
  } finally {
    saving.value = false;
  }
}

async function toggleActive(member) {
  error.value = "";
  try {
    await api(`/team/employees/${member.id}/`, {
      method: "PATCH",
      body: { is_active: !member.is_active },
    });
    await load();
  } catch (e) {
    error.value = e.message;
  }
}

onMounted(load);
</script>

<template>
  <div class="page-head">
    <div>
      <h1>Mening jamoam</h1>
      <p>Bevosita va bilvosita bo‘ysunuvchilaringiz. Yangi xodim sizning bo‘limingizga biriktiriladi.</p>
    </div>
  </div>

  <div v-if="error" class="error">{{ error }}</div>
  <div v-if="notice" class="notice">{{ notice }}</div>

  <div class="card table-wrap">
    <div v-if="!members.length" class="empty">Jamoada hali xodim yo‘q. Quyidagi forma orqali qo‘shing.</div>
    <table v-else>
      <thead><tr><th>Ism</th><th>Login</th><th>Lavozim</th><th>Holat</th><th></th></tr></thead>
      <tbody>
        <tr v-for="m in members" :key="m.id">
          <td>{{ m.display_name }}</td>
          <td class="muted">{{ m.username }}</td>
          <td>{{ m.position_name || "—" }}</td>
          <td><span class="pill" :class="m.is_active ? 'status-done' : 'status-cancelled'">{{ m.is_active ? "Faol" : "Nofaol" }}</span></td>
          <td><button class="btn ghost small" @click="toggleActive(m)">{{ m.is_active ? "Nofaollashtirish" : "Faollashtirish" }}</button></td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="card">
    <h2>Jamoaga yangi xodim</h2>
    <p v-if="!allowedPositions.length" class="muted">Sizdan past lavozimlar yo‘q. Lavozimlarni administrator qo‘shadi.</p>
    <form v-else @submit.prevent="add">
      <div class="row">
        <div class="field">
          <label for="tf">To‘liq ism *</label>
          <input id="tf" v-model="form.full_name" required maxlength="200" />
        </div>
        <div class="field">
          <label for="tu">Login *</label>
          <input id="tu" v-model="form.username" required maxlength="150" autocomplete="off" />
        </div>
      </div>
      <div class="row">
        <div class="field">
          <label for="tp">Lavozim *</label>
          <select id="tp" v-model="form.position" required>
            <option value="" disabled>Tanlang</option>
            <option v-for="p in allowedPositions" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </div>
        <div class="field">
          <label for="tpw">Boshlang‘ich parol *</label>
          <input id="tpw" type="password" v-model="form.password" required minlength="8" autocomplete="new-password" />
        </div>
      </div>
      <button class="btn" type="submit" :disabled="saving">{{ saving ? "Qo‘shilmoqda…" : "Xodimni qo‘shish" }}</button>
    </form>
  </div>
</template>

<style scoped>
.notice {
  border-left: 4px solid var(--done);
  background: rgba(46, 106, 78, 0.08);
  padding: 11px 14px;
  margin-bottom: 18px;
}
</style>
