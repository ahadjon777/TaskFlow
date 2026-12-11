<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";

const members = ref([]);
const error = ref("");
const loading = ref(true);

async function load() {
  try {
    members.value = await api("/team/members/");
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<template>
  <div class="page-head">
    <div>
      <h1>Mening jamoam</h1>
      <p>Bevosita va bilvosita bo‘ysunuvchilaringiz. Xodim qo‘shish va o‘zgartirish super admin orqali amalga oshiriladi.</p>
    </div>
  </div>

  <div v-if="error" class="error">{{ error }}</div>

  <div class="card table-wrap">
    <div v-if="loading" class="empty">Yuklanmoqda…</div>
    <div v-else-if="!members.length" class="empty">Jamoada hali xodim yo‘q.</div>
    <table v-else>
      <thead><tr><th>Ism</th><th>Login</th><th>Lavozim</th><th>Holat</th></tr></thead>
      <tbody>
        <tr v-for="m in members" :key="m.id">
          <td>{{ m.display_name }}</td>
          <td class="muted">{{ m.username }}</td>
          <td>{{ m.position_name || "—" }}</td>
          <td><span class="pill" :class="m.is_active ? 'status-done' : 'status-cancelled'">{{ m.is_active ? "Faol" : "Nofaol" }}</span></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
