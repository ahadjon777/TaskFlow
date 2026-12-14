<script setup>
import { onMounted, onUnmounted } from "vue";
import { useRouter, useRoute, RouterLink, RouterView } from "vue-router";
import NotificationMenu from "./components/NotificationMenu.vue";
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
        <NotificationMenu />
        <RouterLink to="/sxema">Sxema</RouterLink>
        <RouterLink v-if="session.user.is_manager" to="/jamoa">Jamoam</RouterLink>
        <RouterLink v-if="session.user.is_manager || session.user.is_superadmin" to="/statistika">Statistika</RouterLink>
        <template v-if="session.user.is_superadmin">
          <RouterLink to="/xodimlar">Xodimlar</RouterLink>
          <RouterLink to="/tuzilma">Tuzilma</RouterLink>
          <RouterLink to="/sozlamalar">Sozlamalar</RouterLink>
          <RouterLink to="/admin-jurnal">Admin jurnali</RouterLink>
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
