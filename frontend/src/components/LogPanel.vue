<template>
  <div class="log-panel">

    <!-- Header -->
    <div class="log-header">
      <span class="log-title">Bot Logs</span>
      <div class="log-header-right">
        <span class="log-count" v-if="lines.length">{{ lines.length }}</span>
        <span class="live-dot" :class="{ 'live-dot--on': connected }"></span>
        <button class="clear-btn" @click="clear" title="Clear">&#x2715;</button>
      </div>
    </div>

    <!-- Filter -->
    <div class="log-filter">
      <button
        v-for="lvl in levels"
        :key="lvl"
        class="level-pill"
        :class="[`level-pill--${lvl.toLowerCase()}`, { active: activeLevel === lvl }]"
        @click="activeLevel = activeLevel === lvl ? null : lvl"
      >{{ lvl }}</button>
    </div>

    <!-- Lines -->
    <div ref="scrollEl" class="log-body" @scroll="onScroll">
      <div
        v-for="(line, i) in filtered"
        :key="i"
        class="log-line"
        :class="`log-line--${line.level.toLowerCase()}`"
      >
        <span class="log-ts">{{ formatTs(line.ts) }}</span>
        <span class="log-level">{{ line.level }}</span>
        <span class="log-msg" :title="tooltipText(line)">{{ line.message }}</span>
        <div class="log-tooltip" aria-hidden="true">
          <div class="tooltip-row"><span class="tooltip-label">Time</span><span>{{ line.ts }}</span></div>
          <div class="tooltip-row"><span class="tooltip-label">Level</span><span>{{ line.level }}</span></div>
          <div class="tooltip-row"><span class="tooltip-label">Logger</span><span>{{ line.logger }}</span></div>
          <div class="tooltip-row tooltip-msg"><span class="tooltip-label">Message</span><span>{{ line.message }}</span></div>
        </div>
      </div>
      <div v-if="!filtered.length" class="log-empty">
        {{ connected ? "Waiting for logs…" : "Connecting…" }}
      </div>
    </div>

  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick } from "vue";
import type { LogLine, LogLevel } from "@/composables/useLogSocket";

const props = defineProps<{
  lines:     LogLine[];
  connected: boolean;
}>();

const levels: LogLevel[] = ["INFO", "WARNING", "ERROR"];
const activeLevel = ref<LogLevel | null>(null);
const scrollEl    = ref<HTMLElement | null>(null);
const autoScroll  = ref(true);

const filtered = computed(() =>
  activeLevel.value
    ? props.lines.filter(l => l.level === activeLevel.value)
    : props.lines,
);

function clear() {
  // emit upward so the parent can splice the array
  emit("clear");
}

function formatTs(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString("en-ZA", { hour12: false });
  } catch {
    return iso.slice(11, 19);
  }
}

function tooltipText(line: LogLine): string {
  // Fallback for non-CSS tooltip environments (screen readers, etc.)
  return `${line.ts} | ${line.level} | ${line.logger}\n${line.message}`;
}

// Auto-scroll to bottom when new lines arrive
watch(
  () => props.lines.length,
  async () => {
    if (!autoScroll.value) return;
    await nextTick();
    if (scrollEl.value) {
      scrollEl.value.scrollTop = scrollEl.value.scrollHeight;
    }
  },
);

// Detect if user has manually scrolled up → pause auto-scroll
function onScroll() {
  if (!scrollEl.value) return;
  const { scrollTop, scrollHeight, clientHeight } = scrollEl.value;
  autoScroll.value = scrollHeight - scrollTop - clientHeight < 40;
}

const emit = defineEmits<{ (e: "clear"): void }>();
</script>

<style scoped>
.log-panel {
  background: #000;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
  font-family: "SF Mono", "Menlo", "Monaco", "Courier New", monospace;
}

/* ── Header ─────────────────────────────────────────────────────────── */
.log-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px 10px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
  flex-shrink: 0;
}

.log-title {
  font-family: "SF Pro Text", "Helvetica Neue", sans-serif;
  font-size: 0.6875rem;
  font-weight: 600;
  letter-spacing: 1px;
  text-transform: uppercase;
  color: rgba(255,255,255,0.48);
}

.log-header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.log-count {
  font-size: 0.625rem;
  color: rgba(255,255,255,0.24);
  background: rgba(255,255,255,0.06);
  padding: 2px 6px;
  border-radius: 980px;
}

.live-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: rgba(255,255,255,0.16);
  flex-shrink: 0;
}
.live-dot--on {
  background: #30d158;
  box-shadow: 0 0 0 2px rgba(48,209,88,0.2);
}

.clear-btn {
  background: none;
  border: none;
  color: rgba(255,255,255,0.24);
  font-size: 0.75rem;
  cursor: pointer;
  padding: 0 2px;
  line-height: 1;
  transition: color 0.15s;
}
.clear-btn:hover { color: rgba(255,255,255,0.6); }

/* ── Filter ──────────────────────────────────────────────────────────── */
.log-filter {
  display: flex;
  gap: 6px;
  padding: 8px 16px;
  border-bottom: 1px solid rgba(255,255,255,0.06);
  flex-shrink: 0;
}

.level-pill {
  font-size: 0.5625rem;
  font-weight: 600;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  padding: 2px 8px;
  border-radius: 980px;
  border: 1px solid rgba(255,255,255,0.12);
  background: transparent;
  color: rgba(255,255,255,0.32);
  cursor: pointer;
  transition: all 0.15s;
}
.level-pill:hover { color: rgba(255,255,255,0.6); }
.level-pill.active { border-color: currentColor; }

.level-pill--info.active    { color: #30d158; border-color: #30d158; background: rgba(48,209,88,0.08); }
.level-pill--warning.active { color: #ffd60a; border-color: #ffd60a; background: rgba(255,214,10,0.08); }
.level-pill--error.active   { color: #ff453a; border-color: #ff453a; background: rgba(255,69,58,0.08); }

/* ── Body ────────────────────────────────────────────────────────────── */
.log-body {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
  scroll-behavior: smooth;
}

.log-body::-webkit-scrollbar        { width: 3px; }
.log-body::-webkit-scrollbar-track  { background: transparent; }
.log-body::-webkit-scrollbar-thumb  { background: rgba(255,255,255,0.1); border-radius: 2px; }

.log-line {
  display: grid;
  grid-template-columns: 56px 58px 1fr;
  gap: 8px;
  padding: 2px 16px;
  font-size: 0.6875rem;
  line-height: 1.5;
  border-left: 2px solid transparent;
  transition: background 0.1s;
}
.log-line:hover { background: rgba(255,255,255,0.03); }

/* Level colour coding */
.log-line--info     { border-left-color: transparent; }
.log-line--warning  { border-left-color: #ffd60a; background: rgba(255,214,10,0.03); }
.log-line--error,
.log-line--critical { border-left-color: #ff453a; background: rgba(255,69,58,0.05); }

.log-ts {
  color: rgba(255,255,255,0.24);
  flex-shrink: 0;
  white-space: nowrap;
}

.log-level {
  flex-shrink: 0;
  font-weight: 600;
}
.log-line--info     .log-level { color: #30d158; }
.log-line--warning  .log-level { color: #ffd60a; }
.log-line--error    .log-level,
.log-line--critical .log-level { color: #ff453a; }
.log-line--debug    .log-level { color: rgba(255,255,255,0.32); }

.log-msg {
  color: rgba(255,255,255,0.72);
  word-break: break-all;
  white-space: pre-wrap;
}

.log-empty {
  text-align: center;
  color: rgba(255,255,255,0.16);
  font-size: 0.6875rem;
  padding: 40px 0;
}

/* ── Tooltip ─────────────────────────────────────────────────────────── */
.log-line {
  position: relative;
}

.log-tooltip {
  display: none;
  position: absolute;
  left: 12px;
  bottom: calc(100% + 6px);
  z-index: 100;
  background: #1c1c1e;
  border: 1px solid rgba(255,255,255,0.12);
  border-radius: 8px;
  padding: 10px 14px;
  min-width: 280px;
  max-width: 420px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.6);
  pointer-events: none;
}

/* Arrow */
.log-tooltip::after {
  content: "";
  position: absolute;
  top: 100%;
  left: 20px;
  border: 5px solid transparent;
  border-top-color: rgba(255,255,255,0.12);
}
.log-tooltip::before {
  content: "";
  position: absolute;
  top: 100%;
  left: 21px;
  border: 4px solid transparent;
  border-top-color: #1c1c1e;
  z-index: 1;
}

/* Show on hover */
.log-line:hover .log-tooltip {
  display: block;
}

/* Keep tooltip on screen when near bottom */
.log-body .log-line:nth-last-child(-n+3) .log-tooltip {
  bottom: auto;
  top: calc(100% + 6px);
}
.log-body .log-line:nth-last-child(-n+3) .log-tooltip::after {
  top: auto;
  bottom: 100%;
  border-top-color: transparent;
  border-bottom-color: rgba(255,255,255,0.12);
}
.log-body .log-line:nth-last-child(-n+3) .log-tooltip::before {
  top: auto;
  bottom: 100%;
  border-top-color: transparent;
  border-bottom-color: #1c1c1e;
}

.tooltip-row {
  display: grid;
  grid-template-columns: 52px 1fr;
  gap: 8px;
  font-size: 0.625rem;
  line-height: 1.6;
  color: rgba(255,255,255,0.72);
}

.tooltip-msg {
  margin-top: 6px;
  padding-top: 6px;
  border-top: 1px solid rgba(255,255,255,0.08);
  align-items: start;
}

.tooltip-msg span:last-child {
  word-break: break-all;
  white-space: pre-wrap;
  color: rgba(255,255,255,0.88);
}

.tooltip-label {
  color: rgba(255,255,255,0.32);
  font-weight: 600;
  letter-spacing: 0.3px;
  text-transform: uppercase;
  font-size: 0.5625rem;
  padding-top: 1px;
}
</style>
