<template>
  <div class="stat-card" :class="`stat-card--${theme}`">
    <p class="stat-label">{{ label }}</p>
    <p class="stat-value" :class="valueClass">{{ value }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{
  label: string;
  value: string;
  accent?: "blue" | "green" | "red";
  theme?: "light" | "dark";
}>();

const valueClass = computed(() => {
  if (props.accent === "green") return "stat-value--green";
  if (props.accent === "red")   return "stat-value--red";
  if (props.accent === "blue")  return "stat-value--blue";
  return "";
});
</script>

<style scoped>
.stat-card {
  border-radius: 8px;
  padding: 24px 20px;
}

/* Light variant (default) */
.stat-card--light,
.stat-card:not([class*="stat-card--"]) {
  background: #fff;
  box-shadow: var(--apple-shadow);
}

/* Dark variant */
.stat-card--dark {
  background: var(--apple-surface-1);
}

.stat-label {
  font-size: 0.75rem;
  font-weight: 400;
  line-height: 1.33;
  letter-spacing: -0.12px;
  color: var(--apple-text-secondary);
  margin: 0 0 8px;
}

.stat-card--dark .stat-label {
  color: rgba(255, 255, 255, 0.48);
}

.stat-value {
  font-family: "SF Pro Display", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 1.10rem;
  font-weight: 600;
  line-height: 1.14;
  letter-spacing: 0.196px;
  color: var(--apple-text-dark);
  margin: 0;
}

.stat-card--dark .stat-value {
  color: #fff;
}

.stat-value--blue  { color: var(--apple-blue); }
.stat-value--green { color: #1a8917; }
.stat-value--red   { color: #d93025; }

.stat-card--dark .stat-value--green { color: #30d158; }
.stat-card--dark .stat-value--red   { color: #ff453a; }
</style>
