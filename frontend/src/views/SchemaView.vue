<script setup>
import { computed, onMounted, ref } from "vue";
import { api } from "../api";
import OrgNode from "../components/OrgNode.vue";

const employees = ref([]);
const error = ref("");

const roots = computed(() => {
  const byId = new Map();
  for (const e of employees.value) byId.set(e.id, { ...e, children: [] });
  const top = [];
  for (const node of byId.values()) {
    const parent = node.manager_id && byId.get(node.manager_id);
    if (parent) parent.children.push(node);
    else top.push(node);
  }
  const sortRec = (list) => {
    list.sort((a, b) => a.display_name.localeCompare(b.display_name));
    list.forEach((n) => sortRec(n.children));
  };
  sortRec(top);
  return top;
});

onMounted(async () => {
  try {
    const data = await api("/employees/", { query: { page_size: 500 } });
    employees.value = data.results.filter((e) => e.is_active);
  } catch (e) {
    error.value = e.message;
  }
});
</script>

<template>
  <div class="page-head">
    <div>
      <h1>Tashkiliy sxema</h1>
      <p>Kim kimga bo‘ysunishi. Har bir pog‘ona bevosita rahbarni ko‘rsatadi.</p>
    </div>
  </div>
  <div v-if="error" class="error">{{ error }}</div>
  <div class="card">
    <div v-if="!roots.length && !error" class="empty">Sxema bo‘sh. Avval xodimlarni kiriting.</div>
    <ul class="org-root">
      <OrgNode v-for="r in roots" :key="r.id" :node="r" />
    </ul>
  </div>
</template>

<style scoped>
.org-root { list-style: none; margin: 0; padding: 0; }
</style>
