<template>
  <div class="dashboard">

    <!-- ── Hero: Live NAV — dark section ─────────────────────────────── -->
    <section class="nav-hero">
      <div class="nav-hero-label">Net Asset Value</div>
      <div class="nav-hero-value">
        ${{ liveNav?.nav_per_unit ?? nav?.nav_per_unit ?? "—" }}
      </div>
      <div class="nav-hero-meta">
        <span class="live-dot" :class="{ 'live-dot--on': wsConnected }"></span>
        <span class="live-status">{{ wsConnected ? "Live" : "Connecting…" }}</span>
      </div>
    </section>

    <!-- ── Portfolio stats — light section ───────────────────────────── -->
    <section class="stats-section">
      <div v-if="portfolio" class="stats-grid">
        <StatCard
          label="Portfolio Value"
          :value="`$${fmt(portfolio.current_value_usdt)}`"
        />
        <StatCard
          label="Total Invested"
          :value="`$${fmt(portfolio.total_deposited_usdt)}`"
        />
        <StatCard
          label="Net PnL"
          :value="`${Number(portfolio.net_pnl_usdt) >= 0 ? '+' : ''}$${fmt(portfolio.net_pnl_usdt)} (${portfolio.net_pnl_pct}%)`"
          :accent="Number(portfolio.net_pnl_usdt) >= 0 ? 'green' : 'red'"
        />
        <StatCard
          label="Units Held"
          :value="fmt(portfolio.units, 4)"
          accent="blue"
        />
      </div>
      <div v-else class="stats-grid">
        <StatCard v-for="i in 4" :key="i" label="—" value="—" />
      </div>
    </section>

    <!-- ── NAV History chart ──────────────────────────────────────────── -->
    <section class="card-section">
      <div class="content-card">
        <h2 class="card-title">NAV History</h2>
        <Line v-if="chartData" :data="chartData" :options="chartOptions" class="chart" />
        <div v-else class="card-placeholder">Loading chart…</div>
      </div>
    </section>

    <!-- ── Recent trades ─────────────────────────────────────────────── -->
    <section class="card-section">
      <div class="content-card">
        <h2 class="card-title">Recent Trades</h2>
        <TradeTable :trades="trades" />
      </div>
    </section>

  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { Line } from "vue-chartjs";
import {
  Chart as ChartJS, CategoryScale, LinearScale,
  PointElement, LineElement, Tooltip, Filler,
} from "chart.js";
import api from "@/api/client";
import { useNAVSocket } from "@/composables/useNAVSocket";
import StatCard   from "@/components/StatCard.vue";
import TradeTable from "@/components/TradeTable.vue";
import type { Portfolio, Trade, NAVRecord } from "@/types";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Filler);

const { nav: liveNav, connected: wsConnected } = useNAVSocket();

const portfolio  = ref<Portfolio | null>(null);
const nav        = ref<NAVRecord | null>(null);
const trades     = ref<Trade[]>([]);
const navHistory = ref<NAVRecord[]>([]);

const fmt = (v: string, dp = 2) => Number(v).toFixed(dp);

const chartData = computed(() => {
  if (!navHistory.value.length) return null;
  return {
    labels: navHistory.value.map(r => new Date(r.timestamp).toLocaleDateString()),
    datasets: [{
      label: "NAV per unit",
      data: navHistory.value.map(r => Number(r.nav_per_unit)),
      borderColor: "#0071e3",
      backgroundColor: "rgba(0, 113, 227, 0.06)",
      fill: true,
      tension: 0.4,
      pointRadius: 0,
      borderWidth: 1.5,
    }],
  };
});

const chartOptions = {
  responsive: true,
  plugins: { legend: { display: false } },
  scales: {
    x: {
      grid: { color: "rgba(0,0,0,0.05)" },
      ticks: {
        color: "rgba(0,0,0,0.48)",
        font: { family: "'SF Pro Text', Helvetica, Arial, sans-serif", size: 11 },
      },
    },
    y: {
      grid: { color: "rgba(0,0,0,0.05)" },
      ticks: {
        color: "rgba(0,0,0,0.48)",
        font: { family: "'SF Pro Text', Helvetica, Arial, sans-serif", size: 11 },
      },
    },
  },
};

onMounted(async () => {
  const [portRes, navRes, tradeRes, histRes] = await Promise.all([
    api.get("/portfolio"),
    api.get("/nav/current"),
    api.get("/trades?limit=20"),
    api.get("/nav/history"),
  ]);
  portfolio.value  = portRes.data;
  nav.value        = navRes.data;
  trades.value     = tradeRes.data;
  navHistory.value = histRes.data;
});
</script>

<style scoped>
.dashboard {
  /* negative margin to escape App.vue's page-content padding on hero */
  margin: -48px -24px 0;
}

/* ── NAV Hero ─────────────────────────────────────────────────────── */
.nav-hero {
  background: var(--apple-black);
  text-align: center;
  padding: 80px 24px 72px;
}

.nav-hero-label {
  font-family: "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 0.875rem;
  font-weight: 400;
  letter-spacing: -0.224px;
  color: rgba(255, 255, 255, 0.48);
  margin-bottom: 12px;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.nav-hero-value {
  font-family: "SF Pro Display", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: clamp(2.5rem, 8vw, 4.5rem);
  font-weight: 600;
  line-height: 1.07;
  letter-spacing: -0.28px;
  color: #fff;
  margin-bottom: 20px;
}

.nav-hero-meta {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.24);
}
.live-dot--on {
  background: #30d158;
  box-shadow: 0 0 0 3px rgba(48, 209, 88, 0.2);
}

.live-status {
  font-size: 0.75rem;
  letter-spacing: -0.12px;
  color: rgba(255, 255, 255, 0.48);
}

/* ── Stats ────────────────────────────────────────────────────────── */
.stats-section {
  background: var(--apple-light);
  padding: 48px 24px;
  max-width: 980px;
  margin: 0 auto;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

@media (min-width: 640px) {
  .stats-grid { grid-template-columns: repeat(4, 1fr); }
}

/* ── Content cards ────────────────────────────────────────────────── */
.card-section {
  background: var(--apple-light);
  padding: 0 24px 48px;
  max-width: 980px;
  margin: 0 auto;
}

.content-card {
  background: #fff;
  border-radius: 8px;
  padding: 32px 28px;
  box-shadow: var(--apple-shadow);
}

.card-title {
  font-family: "SF Pro Display", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 1.3125rem;
  font-weight: 700;
  line-height: 1.19;
  letter-spacing: 0.231px;
  color: var(--apple-text-dark);
  margin: 0 0 24px;
}

.chart {
  max-height: 240px;
}

.card-placeholder {
  height: 180px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--apple-text-secondary);
  font-size: 0.875rem;
  letter-spacing: -0.224px;
}
</style>
