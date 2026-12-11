<script setup>
defineProps({ node: { type: Object, required: true }, depth: { type: Number, default: 0 } });
</script>

<template>
  <li class="org-node">
    <div class="org-line">
      <span class="org-name">{{ node.display_name }}</span>
      <span v-if="node.position" class="muted"> — {{ node.position }}</span>
      <span v-if="node.department" class="muted org-dept">{{ node.department }}</span>
    </div>
    <ul v-if="node.children.length" class="org-children">
      <OrgNode v-for="child in node.children" :key="child.id" :node="child" :depth="depth + 1" />
    </ul>
  </li>
</template>

<style scoped>
.org-children { list-style: none; margin: 6px 0 6px 22px; padding: 0 0 0 18px; border-left: 1px solid var(--rule-strong); }
.org-node { margin: 0; padding: 4px 0; }
.org-line { display: flex; flex-wrap: wrap; gap: 4px 8px; align-items: baseline; }
.org-name { font-family: var(--font-display); font-size: 17px; font-weight: 500; }
.org-dept { font-size: 13px; font-style: italic; }
</style>
