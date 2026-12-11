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
        <RouterLink to="/">Bugungi holat</RouterLink>
        <RouterLink to="/tasks">Jurnal</RouterLink>
        <RouterLink to="/tasks/new">Yangi topshiriq</RouterLink>
        <RouterLink to="/notifications" class="notif">
          Bildirishnomalar
          <span v-if="session.unread" class="badge-count">{{ session.unread }}</span>
        </RouterLink>
        <RouterLink to="/sxema">Sxema</RouterLink>
        <RouterLink v-if="session.user.is_manager" to="/jamoa">Jamoam</RouterLink>
        <template v-if="session.user.is_superadmin">
          <RouterLink to="/xodimlar">Xodimlar</RouterLink>
          <RouterLink to="/tuzilma">Tuzilma</RouterLink>
        </template>
      </nav>
      <div class="me">
        <span>
          {{ session.user.display_name }}
          <small v-if="session.user.position">{{ session.user.position }}</small>
        </span>
        <RouterLink to="/profil" class="small-link">Profil</RouterLink>
        <button class="btn ghost small" @click="onLogout">Chiqish</button>
      </div>
    </header>
    <main class="container">
      <RouterView />
    </main>
  </div>
</template>
