<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { api, setToken } from "../api";
import { session } from "../session";

const router = useRouter();
const username = ref("");
const password = ref("");
const error = ref("");
const loading = ref(false);

async function submit() {
  error.value = "";
  loading.value = true;
  try {
    const data = await api("/auth/login/", {
      method: "POST",
      body: { username: username.value, password: password.value },
    });
    setToken(data.token);
    session.user = data.user;
    router.push("/");
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="card login-box">
    <h1>TaskFlow</h1>
    <p class="lede">Topshiriqlar jurnaliga kirish. Login va parolingizni kiriting.</p>
    <div v-if="error" class="error">{{ error }}</div>
    <form @submit.prevent="submit">
      <div class="field">
        <label for="u">Login</label>
        <input id="u" v-model="username" autocomplete="username" required />
      </div>
      <div class="field">
        <label for="p">Parol</label>
        <input id="p" v-model="password" type="password" autocomplete="current-password" required />
      </div>
      <button class="btn" type="submit" :disabled="loading">
        {{ loading ? "Tekshirilmoqda…" : "Kirish" }}
      </button>
    </form>
  </div>
</template>
