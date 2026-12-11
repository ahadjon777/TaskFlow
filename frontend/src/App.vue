<script setup>
import { onMounted, onUnmounted } from "vue";
import { useRouter, useRoute, RouterLink, RouterView } from "vue-router";
import { session, logout, refreshUnread } from "./session";

const router = useRouter();
const route = useRoute();
let timer = null;

async function onLogout() {
  await logout();
  router.push({ name: "login" });
}

onMounted(() => {
  refreshUnread();
  timer = setInterval(refreshUnread, 60000);
});
onUnmounted(() => clearInterval(timer));
</script>

<template>
  <div class="app">
    <header v-if="session.user && route.name !== 'login'" class="topbar">
      <div class="brand">TaskFlow</div>
      <nav>
        <RouterLink to="/">Boshqaruv</RouterLink>
        <RouterLink to="/tasks">Topshiriqlar</RouterLink>
        <RouterLink to="/tasks/new">+ Yangi</RouterLink>
        <RouterLink to="/notifications" class="notif">
          Bildirishnomalar
          <span v-if="session.unread" class="badge-count">{{ session.unread }}</span>
        </RouterLink>
      </nav>
      <div class="me">
        <span>{{ session.user.display_name }}<small v-if="session.user.position"> · {{ session.user.position }}</small></span>
        <button class="btn ghost" @click="onLogout">Chiqish</button>
      </div>
    </header>
    <main class="container">
      <RouterView />
    </main>
  </div>
</template>
