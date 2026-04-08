<template>
  <div class="dashboard">

    <!-- ── Left panel ─────────────────────────────────────────────────── -->
    <aside class="left-panel">

      <!-- Live NAV -->
      <div class="nav-card">
        <div class="nav-card-label">Net Asset Value</div>
        <div class="nav-card-value">
          ${{ liveNav?.nav_per_unit ?? nav?.nav_per_unit ?? "—" }}
        </div>
        <div class="nav-card-meta">
          <span class="live-dot" :class="{ 'live-dot--on': wsConnected }"></span>
          <span class="live-status">{{ wsConnected ? "Live" : "Connecting…" }}</span>
        </div>
      </div>

      <!-- All-time performance stats -->
       <div class="right-cards">
      <div class="section-label">All Time</div>
      <div class="stats-grid" v-if="fundStats">
        <StatCard
          label="Total PnL"
          :value="`${fundStats.total_pnl_usdt >= 0 ? '+' : ''}$${fmtNum(Math.abs(fundStats.total_pnl_usdt))}`"
          :accent="fundStats.total_pnl_usdt >= 0 ? 'green' : 'red'"
        />
        <StatCard label="Win Rate" :value="`${fmtNum(fundStats.win_rate)}%`" accent="blue" />
        <StatCard label="Trades" :value="String(fundStats.total_trades)" />
        <StatCard
          label="Avg / Trade"
          :value="`${fundStats.avg_trade_usdt >= 0 ? '+' : ''}$${fmtNum(Math.abs(fundStats.avg_trade_usdt))}`"
          :accent="fundStats.avg_trade_usdt >= 0 ? 'green' : 'red'"
        />
      </div>
      <div class="stats-grid" v-else>
        <StatCard v-for="i in 4" :key="i" label="—" value="—" />
      </div>
      </div>

      <!-- Today's stats -->
       <div class="right-cards">

      <div class="section-label">Today</div>
      <div class="stats-grid" v-if="fundStats">
        <StatCard
          label="Today PnL"
          :value="`${fundStats.today_pnl_usdt >= 0 ? '+' : ''}$${fmtNum(Math.abs(fundStats.today_pnl_usdt))}`"
          :accent="fundStats.today_pnl_usdt >= 0 ? 'green' : 'red'"
        />
        <StatCard label="Today Trades" :value="String(fundStats.today_trades)" />
        <StatCard
          label="Best Trade"
          :value="`+$${fmtNum(fundStats.best_trade_usdt)}`"
          accent="green"
        />
        <StatCard
          label="Worst Trade"
          :value="`-$${fmtNum(Math.abs(fundStats.worst_trade_usdt))}`"
          accent="red"
        />
      </div>
      <div class="stats-grid" v-else>
        <StatCard v-for="i in 4" :key="i" label="—" value="—" />
      </div>
      </div>

      <!-- Unrealized PnL from open positions -->
      <div class="unrealized-card" v-if="openPositions.length">
        <div class="section-label" style="margin-bottom:10px">Unrealized</div>
        <div class="portfolio-row">
          <span class="portfolio-label">Open Positions</span>
          <span class="portfolio-value">{{ openPositions.length }}</span>
        </div>
        <div class="portfolio-row">
          <span class="portfolio-label">Unrealized PnL</span>
          <span class="portfolio-value" :class="totalUnrealizedPnl >= 0 ? 'td-positive' : 'td-negative'">
            {{ totalUnrealizedPnl >= 0 ? '+' : '' }}${{ fmtNum(Math.abs(totalUnrealizedPnl)) }}
          </span>
        </div>
        <div class="portfolio-row">
          <span class="portfolio-label">Margin at Risk</span>
          <span class="portfolio-value">${{ fmtNum(totalMargin) }}</span>
        </div>
      </div>

      <!-- My portfolio — only when logged in and invested -->
      <div class="portfolio-card" v-if="portfolio && Number(portfolio.units) > 0">
        <div class="portfolio-title">My Portfolio</div>
        <div class="portfolio-row">
          <span class="portfolio-label">Value</span>
          <span class="portfolio-value">${{ fmt(portfolio.current_value_usdt) }}</span>
        </div>
        <div class="portfolio-row">
          <span class="portfolio-label">Invested</span>
          <span class="portfolio-value">${{ fmt(portfolio.total_deposited_usdt) }}</span>
        </div>
        <div class="portfolio-row">
          <span class="portfolio-label">Net PnL</span>
          <span class="portfolio-value" :class="Number(portfolio.net_pnl_usdt) >= 0 ? 'td-positive' : 'td-negative'">
            {{ Number(portfolio.net_pnl_usdt) >= 0 ? '+' : '' }}${{ fmt(portfolio.net_pnl_usdt) }}
          </span>
        </div>
        <div class="portfolio-row">
          <span class="portfolio-label">Units</span>
          <span class="portfolio-value">{{ fmt(portfolio.units, 4) }}</span>
        </div>
      </div>

    </aside>

    <!-- ── Centre panel ───────────────────────────────────────────────── -->
    <div class="centre-panel">

      <!-- Open positions -->
      <div class="content-card open-positions">
        <div class="card-header">
          <h2 class="card-title">Open Positions</h2>
          <span class="position-count" v-if="openPositions.length">{{ openPositions.length }} live</span>
          <span class="refresh-pulse" :class="{ 'refresh-pulse--on': refreshing }"></span>
          <div class="header-filters">
            <select class="filter-select" v-model="posFilter.side">
              <option value="">All sides</option>
              <option value="LONG">Long</option>
              <option value="SHORT">Short</option>
            </select>
            <input
              class="filter-input"
              v-model="posFilter.symbol"
              placeholder="Symbol…"
            />
          </div>
        </div>
        <div class="open-positions-table-wrap">
          <table class="open-table" v-if="filteredPositions.length">
            <thead>
              <tr>
                <th class="col-left">Symbol</th>
                <th class="col-left">Side</th>
                <th class="col-right">Entry</th>
                <th class="col-right">Mark</th>
                <th class="col-right">Lev</th>
                <th class="col-right">PnL (USDT)</th>
                <th class="col-right">PnL %</th>
                <th class="col-left">Age</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="p in filteredPositions" :key="p.symbol + p.opened_at" class="open-row">
                <td class="td-symbol">{{ p.symbol.split("/")[0] }}</td>
                <td>
                  <span class="side-badge" :class="p.side === 'LONG' ? 'side-badge--long' : 'side-badge--short'">
                    {{ p.side }}
                  </span>
                </td>
                <td class="td-mono col-right">${{ fmt(p.entry_price, 4) }}</td>
                <td class="td-mono col-right">
                  {{ p.current_price ? `$${fmt(p.current_price, 4)}` : "—" }}
                </td>
                <td class="td-secondary col-right">{{ p.leverage }}×</td>
                <td class="td-mono col-right" :class="pnlClass(p.unrealized_pnl)">
                  {{ p.unrealized_pnl ? `${Number(p.unrealized_pnl) >= 0 ? '+' : ''}$${fmt(p.unrealized_pnl)}` : "—" }}
                </td>
                <td class="td-mono col-right" :class="pnlClass(p.unrealized_pnl_pct)">
                  {{ p.unrealized_pnl_pct ? `${Number(p.unrealized_pnl_pct) >= 0 ? '+' : ''}${fmt(p.unrealized_pnl_pct)}%` : "—" }}
                </td>
                <td class="td-secondary td-date">{{ fmtAge(p.opened_at) }}</td>
              </tr>
            </tbody>
          </table>
          <div v-else-if="!openPositions.length" class="no-positions">
            <span class="no-positions-icon">◎</span>
            No open positions
          </div>
          <div v-else class="no-positions">
            <span class="no-positions-icon">◎</span>
            No positions match filter
          </div>
        </div>
      </div>

      <!-- Recent trades -->
      <div class="content-card trades-card">
        <div class="card-header">
          <h2 class="card-title">Recent Trades</h2>
          <span class="refresh-pulse" :class="{ 'refresh-pulse--on': refreshing }"></span>
          <div class="header-filters">
            <select class="filter-select" v-model="tradeFilter.side">
              <option value="">All sides</option>
              <option value="LONG">Long</option>
              <option value="SHORT">Short</option>
            </select>
            <select class="filter-select" v-model="tradeFilter.result">
              <option value="">All results</option>
              <option value="win">Wins</option>
              <option value="loss">Losses</option>
            </select>
            <input
              class="filter-input"
              v-model="tradeFilter.symbol"
              placeholder="Symbol…"
            />
          </div>
        </div>
        <TradeTable :trades="filteredTrades" />
      </div>

    </div>

    <!-- ── Right panel — live logs ────────────────────────────────────── -->
    <div class="log-column">
      <LogPanel
        :lines="logLines"
        :connected="logConnected"
        @clear="logLines.splice(0)"
      />
    </div>

  </div>

  <!-- ── Mobile tab layout ──────────────────────────────────────────────── -->
  <div class="mobile-dashboard">

    <!-- Tab strip -->
    <div class="mobile-tabs" role="tablist">
      <button
        v-for="tab in mobileTabs"
        :key="tab.id"
        class="mobile-tab"
        :class="{ 'mobile-tab--active': activeTab === tab.id }"
        role="tab"
        :aria-selected="activeTab === tab.id"
        @click="activeTab = tab.id"
      >
        {{ tab.label }}
        <span v-if="tab.id === 'positions' && openPositions.length" class="mobile-tab-badge">
          {{ openPositions.length }}
        </span>
      </button>
    </div>

    <!-- Stats tab -->
    <div v-if="activeTab === 'stats'" class="mobile-panel">
      <div class="mobile-nav-card">
        <div class="nav-card-label">Net Asset Value</div>
        <div class="nav-card-value">${{ liveNav?.nav_per_unit ?? nav?.nav_per_unit ?? "—" }}</div>
        <div class="nav-card-meta">
          <span class="live-dot" :class="{ 'live-dot--on': wsConnected }"></span>
          <span class="live-status">{{ wsConnected ? "Live" : "Connecting…" }}</span>
        </div>
      </div>

      <div class="mobile-section-label">All Time</div>
      <div class="stats-grid" v-if="fundStats">
        <StatCard label="Total PnL" :value="`${fundStats.total_pnl_usdt >= 0 ? '+' : ''}$${fmtNum(Math.abs(fundStats.total_pnl_usdt))}`" :accent="fundStats.total_pnl_usdt >= 0 ? 'green' : 'red'" />
        <StatCard label="Win Rate"  :value="`${fmtNum(fundStats.win_rate)}%`" accent="blue" />
        <StatCard label="Trades"    :value="String(fundStats.total_trades)" />
        <StatCard label="Avg/Trade" :value="`${fundStats.avg_trade_usdt >= 0 ? '+' : ''}$${fmtNum(Math.abs(fundStats.avg_trade_usdt))}`" :accent="fundStats.avg_trade_usdt >= 0 ? 'green' : 'red'" />
      </div>

      <div class="mobile-section-label">Today</div>
      <div class="stats-grid" v-if="fundStats">
        <StatCard label="Today PnL"    :value="`${fundStats.today_pnl_usdt >= 0 ? '+' : ''}$${fmtNum(Math.abs(fundStats.today_pnl_usdt))}`" :accent="fundStats.today_pnl_usdt >= 0 ? 'green' : 'red'" />
        <StatCard label="Trades"       :value="String(fundStats.today_trades)" />
        <StatCard label="Best Trade"   :value="`+$${fmtNum(fundStats.best_trade_usdt)}`" accent="green" />
        <StatCard label="Worst Trade"  :value="`-$${fmtNum(Math.abs(fundStats.worst_trade_usdt))}`" accent="red" />
      </div>

      <div class="mobile-unrealized" v-if="openPositions.length">
        <div class="mobile-section-label">Unrealized</div>
        <div class="portfolio-row">
          <span class="portfolio-label">Open Positions</span>
          <span class="portfolio-value">{{ openPositions.length }}</span>
        </div>
        <div class="portfolio-row">
          <span class="portfolio-label">Unrealized PnL</span>
          <span class="portfolio-value" :class="totalUnrealizedPnl >= 0 ? 'td-positive' : 'td-negative'">
            {{ totalUnrealizedPnl >= 0 ? '+' : '' }}${{ fmtNum(Math.abs(totalUnrealizedPnl)) }}
          </span>
        </div>
        <div class="portfolio-row">
          <span class="portfolio-label">Margin at Risk</span>
          <span class="portfolio-value">${{ fmtNum(totalMargin) }}</span>
        </div>
      </div>

      <div class="portfolio-card" v-if="portfolio && Number(portfolio.units) > 0">
        <div class="portfolio-title">My Portfolio</div>
        <div class="portfolio-row">
          <span class="portfolio-label">Value</span>
          <span class="portfolio-value">${{ fmt(portfolio.current_value_usdt) }}</span>
        </div>
        <div class="portfolio-row">
          <span class="portfolio-label">Invested</span>
          <span class="portfolio-value">${{ fmt(portfolio.total_deposited_usdt) }}</span>
        </div>
        <div class="portfolio-row">
          <span class="portfolio-label">Net PnL</span>
          <span class="portfolio-value" :class="Number(portfolio.net_pnl_usdt) >= 0 ? 'td-positive' : 'td-negative'">
            {{ Number(portfolio.net_pnl_usdt) >= 0 ? '+' : '' }}${{ fmt(portfolio.net_pnl_usdt) }}
          </span>
        </div>
        <div class="portfolio-row">
          <span class="portfolio-label">Units</span>
          <span class="portfolio-value">{{ fmt(portfolio.units, 4) }}</span>
        </div>
      </div>
    </div>

    <!-- Positions tab -->
    <div v-if="activeTab === 'positions'" class="mobile-panel">
      <div class="mobile-filters">
        <select class="filter-select" v-model="posFilter.side">
          <option value="">All sides</option>
          <option value="LONG">Long</option>
          <option value="SHORT">Short</option>
        </select>
        <input class="filter-input filter-input--grow" v-model="posFilter.symbol" placeholder="Search symbol…" />
      </div>
      <div v-if="filteredPositions.length" class="mobile-card-list">
        <div v-for="p in filteredPositions" :key="p.symbol + p.opened_at" class="position-card">
          <div class="position-card-header">
            <span class="td-symbol">{{ p.symbol.split("/")[0] }}</span>
            <span class="side-badge" :class="p.side === 'LONG' ? 'side-badge--long' : 'side-badge--short'">{{ p.side }}</span>
            <span class="td-secondary" style="margin-left:auto">{{ fmtAge(p.opened_at) }}</span>
          </div>
          <div class="position-card-body">
            <div class="pos-row">
              <span class="pos-label">Entry</span>
              <span class="td-mono">${{ fmt(p.entry_price, 4) }}</span>
            </div>
            <div class="pos-row">
              <span class="pos-label">Mark</span>
              <span class="td-mono">{{ p.current_price ? `$${fmt(p.current_price, 4)}` : "—" }}</span>
            </div>
            <div class="pos-row">
              <span class="pos-label">Leverage</span>
              <span class="td-secondary">{{ p.leverage }}×</span>
            </div>
            <div class="pos-row">
              <span class="pos-label">PnL</span>
              <span class="td-mono" :class="pnlClass(p.unrealized_pnl)">
                {{ p.unrealized_pnl ? `${Number(p.unrealized_pnl) >= 0 ? '+' : ''}$${fmt(p.unrealized_pnl)}` : "—" }}
                <span class="pos-pct" v-if="p.unrealized_pnl_pct">({{ Number(p.unrealized_pnl_pct) >= 0 ? '+' : '' }}{{ fmt(p.unrealized_pnl_pct) }}%)</span>
              </span>
            </div>
          </div>
        </div>
      </div>
      <div v-else class="no-positions">
        <span class="no-positions-icon">◎</span>
        {{ openPositions.length ? 'No positions match filter' : 'No open positions' }}
      </div>
    </div>

    <!-- Trades tab -->
    <div v-if="activeTab === 'trades'" class="mobile-panel">
      <div class="mobile-filters">
        <select class="filter-select" v-model="tradeFilter.side">
          <option value="">All sides</option>
          <option value="LONG">Long</option>
          <option value="SHORT">Short</option>
        </select>
        <select class="filter-select" v-model="tradeFilter.result">
          <option value="">All</option>
          <option value="win">Wins</option>
          <option value="loss">Losses</option>
        </select>
        <input class="filter-input filter-input--grow" v-model="tradeFilter.symbol" placeholder="Symbol…" />
      </div>
      <div class="mobile-card-list">
        <div v-for="t in filteredTrades" :key="t.id" class="trade-card">
          <div class="position-card-header">
            <span class="td-symbol">{{ t.symbol.split("/")[0] || "—" }}</span>
            <span class="side-badge" :class="t.side === 'LONG' ? 'side-badge--long' : 'side-badge--short'">{{ t.side }}</span>
            <span class="td-mono" style="margin-left:auto" :class="Number(t.pnl_cash_net) >= 0 ? 'td-positive' : 'td-negative'">
              {{ Number(t.pnl_cash_net) >= 0 ? '+' : '' }}${{ fmt(t.pnl_cash_net) }}
            </span>
          </div>
          <div class="position-card-body">
            <div class="pos-row">
              <span class="pos-label">Entry → Exit</span>
              <span class="td-mono">${{ Number(t.entry_price).toFixed(4) }} → ${{ Number(t.exit_price).toFixed(4) }}</span>
            </div>
            <div class="pos-row">
              <span class="pos-label">Reason</span>
              <span class="td-secondary">{{ t.exit_reason }}</span>
            </div>
            <div class="pos-row">
              <span class="pos-label">Closed</span>
              <span class="td-date">{{ new Date(t.closed_at).toLocaleString() }}</span>
            </div>
          </div>
        </div>
        <div v-if="!filteredTrades.length" class="no-positions">
          <span class="no-positions-icon">◎</span>
          No trades match filter
        </div>
      </div>
    </div>

    <!-- Logs tab -->
    <div v-if="activeTab === 'logs'" class="mobile-panel mobile-panel--logs">
      <LogPanel :lines="logLines" :connected="logConnected" @clear="logLines.splice(0)" />
    </div>

  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from "vue";
import api from "@/api/client";
import { useNAVSocket } from "@/composables/useNAVSocket";
import { useLogSocket } from "@/composables/useLogSocket";
import StatCard   from "@/components/StatCard.vue";
import TradeTable from "@/components/TradeTable.vue";
import LogPanel   from "@/components/LogPanel.vue";
import type { Portfolio, Trade, NAVRecord, OpenPosition } from "@/types";

// ── Data ───────────────────────────────────────────────────────────────────
const portfolio     = ref<Portfolio | null>(null);
const nav           = ref<NAVRecord | null>(null);
const trades        = ref<Trade[]>([]);
const openPositions = ref<OpenPosition[]>([]);
const refreshing    = ref(false);
const fundStats     = ref<{
  total_trades:     number;
  win_rate:         number;
  total_pnl_usdt:   number;
  today_pnl_usdt:   number;
  today_trades:     number;
  avg_trade_usdt:   number;
  best_trade_usdt:  number;
  worst_trade_usdt: number;
  nav_per_unit:     string;
  total_pool_usdt:  string;
} | null>(null);

// ── Mobile tabs ────────────────────────────────────────────────────────────
const activeTab = ref<"stats" | "positions" | "trades" | "logs">("stats");
const mobileTabs = [
  { id: "stats",     label: "Stats"     },
  { id: "positions", label: "Positions" },
  { id: "trades",    label: "Trades"    },
  { id: "logs",      label: "Logs"      },
] as const;

// ── Filters ────────────────────────────────────────────────────────────────
const posFilter   = ref({ side: "", symbol: "" });
const tradeFilter = ref({ side: "", result: "", symbol: "" });

const filteredPositions = computed(() => {
  return openPositions.value.filter((p: OpenPosition) => {
    if (posFilter.value.side && p.side !== posFilter.value.side) return false;
    if (posFilter.value.symbol && !p.symbol.toLowerCase().includes(posFilter.value.symbol.toLowerCase())) return false;
    return true;
  });
});

const filteredTrades = computed(() => {
  return trades.value.filter((t: Trade) => {
    if (tradeFilter.value.side && t.side !== tradeFilter.value.side) return false;
    if (tradeFilter.value.result === "win"  && Number(t.pnl_cash_net) <= 0) return false;
    if (tradeFilter.value.result === "loss" && Number(t.pnl_cash_net) >= 0) return false;
    if (tradeFilter.value.symbol && !t.symbol.toLowerCase().includes(tradeFilter.value.symbol.toLowerCase())) return false;
    return true;
  });
});

// ── Derived totals from open positions ─────────────────────────────────────
const totalUnrealizedPnl = computed(() =>
  openPositions.value.reduce((sum: number, p: OpenPosition) => sum + (p.unrealized_pnl ? Number(p.unrealized_pnl) : 0), 0)
);
const totalMargin = computed(() =>
  openPositions.value.reduce((sum: number, p: OpenPosition) => sum + Number(p.margin_usdt), 0)
);

// ── Formatters ─────────────────────────────────────────────────────────────
const fmt    = (v: string | undefined, dp = 2) => v ? Number(v).toFixed(dp) : "0";
const fmtNum = (v: number, dp = 2) => v.toFixed(dp);
const fmtAge = (iso: string) => {
  const mins = Math.round((Date.now() - new Date(iso).getTime()) / 60_000);
  if (mins < 60) return `${mins}m ago`;
  return `${Math.round(mins / 60)}h ago`;
};
const pnlClass = (v: string | undefined) =>
  !v ? "" : Number(v) >= 0 ? "td-positive" : "td-negative";

// ── Binance price fetch ────────────────────────────────────────────────────
const BINANCE_TICKER = "https://fapi.binance.com/fapi/v1/ticker/price";

async function fetchBinancePrices(symbolSet: string[]): Promise<Record<string, string>> {
  if (!symbolSet.length) return {};
  try {
    if (symbolSet.length === 1) {
      const r = await fetch(`${BINANCE_TICKER}?symbol=${symbolSet[0]}`);
      if (!r.ok) return {};
      const d = await r.json();
      return { [d.symbol]: d.price };
    }
    const r = await fetch(BINANCE_TICKER);
    if (!r.ok) return {};
    const all: { symbol: string; price: string }[] = await r.json();
    const map: Record<string, string> = {};
    for (const item of all) {
      if (symbolSet.includes(item.symbol)) map[item.symbol] = item.price;
    }
    return map;
  } catch {
    return {};
  }
}

// ── PnL calculation ────────────────────────────────────────────────────────
function applyPrices(positions: OpenPosition[], priceMap: Record<string, string>): OpenPosition[] {
  return positions.map(p => {
    const binanceSymbol = p.symbol.replace("/", "").split(":")[0];
    const currentPrice  = priceMap[binanceSymbol];
    if (!currentPrice) return p;

    const entry   = Number(p.entry_price);
    const current = Number(currentPrice);
    const margin  = Number(p.margin_usdt);
    const lev     = p.leverage;

    const changePct = p.side === "LONG"
      ? (current - entry) / entry
      : (entry - current) / entry;
    const pnlUsdt = margin * lev * changePct;
    const pnlPct  = changePct * lev * 100;

    return {
      ...p,
      current_price:      currentPrice,
      unrealized_pnl:     pnlUsdt.toFixed(4),
      unrealized_pnl_pct: pnlPct.toFixed(2),
    };
  });
}

// ── Fetch helpers ──────────────────────────────────────────────────────────
async function fetchFundStats() {
  try { fundStats.value = (await api.get("/public/stats")).data; } catch { /* silent */ }
}

async function fetchPortfolio() {
  try { portfolio.value = (await api.get("/portfolio")).data; } catch { /* silent */ }
}

async function fetchTrades() {
  try { trades.value = (await api.get("/trades?limit=100")).data; } catch { /* silent */ }
}

async function fetchOpenPositionsWithPrices() {
  try {
    const positions: OpenPosition[] = (await api.get("/public/open-trades")).data;
    if (!positions.length) { openPositions.value = []; return; }
    const symbols  = [...new Set(positions.map(p => p.symbol.replace("/", "").split(":")[0]))];
    const priceMap = await fetchBinancePrices(symbols);
    openPositions.value = applyPrices(positions, priceMap);
  } catch { /* silent */ }
}

async function refreshAll() {
  refreshing.value = true;
  await Promise.all([fetchFundStats(), fetchPortfolio(), fetchTrades(), fetchOpenPositionsWithPrices()]);
  refreshing.value = false;
}

// Price + stats refresh every 5s
async function refreshPricesOnly() {
  await fetchFundStats();
  if (!openPositions.value.length) return;
  const symbols  = [...new Set(openPositions.value.map(p => p.symbol.replace("/", "").split(":")[0]))];
  const priceMap = await fetchBinancePrices(symbols);
  if (Object.keys(priceMap).length) {
    openPositions.value = applyPrices(openPositions.value, priceMap);
  }
}

// ── WebSocket ──────────────────────────────────────────────────────────────
const { nav: liveNav, connected: wsConnected } = useNAVSocket(refreshAll);
const { lines: logLines, connected: logConnected } = useLogSocket();

// ── Timers ─────────────────────────────────────────────────────────────────
let heartbeat:   ReturnType<typeof setInterval> | null = null;
let priceTicker: ReturnType<typeof setInterval> | null = null;

onMounted(async () => {
  const [portRes, navRes, statsRes] = await Promise.all([
    api.get("/portfolio"),
    api.get("/nav/current"),
    api.get("/public/stats"),
  ]);
  portfolio.value = portRes.data;
  nav.value       = navRes.data;
  fundStats.value = statsRes.data;
  await Promise.all([fetchTrades(), fetchOpenPositionsWithPrices()]);

  heartbeat   = setInterval(refreshAll,        30_000);
  priceTicker = setInterval(refreshPricesOnly,  5_000);
});

onUnmounted(() => {
  if (heartbeat)   clearInterval(heartbeat);
  if (priceTicker) clearInterval(priceTicker);
});
</script>

<style scoped>
.dashboard {
  display: grid;
  grid-template-columns: 260px 1fr 320px;
  gap: 20px;
  height: calc(100vh - 112px);
  align-items: start;
}

/* ── Left panel ───────────────────────────────────────────────────────── */
.left-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  position: sticky;
  top: calc(48px + 32px);
  max-height: calc(100vh - 112px - 32px);
  overflow-y: auto;
  padding-right: 2px;
}

.left-panel::-webkit-scrollbar        { width: 3px; }
.left-panel::-webkit-scrollbar-track  { background: transparent; }
.left-panel::-webkit-scrollbar-thumb  { background: rgba(0,0,0,0.1); border-radius: 2px; }

.nav-card {
  background: var(--apple-black);
  border-radius: 8px;
  padding: 24px 20px;
  text-align: center;
  flex-shrink: 0;
}

.nav-card-label {
  font-size: 0.6875rem;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.48);
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-bottom: 8px;
}

.nav-card-value {
  font-family: "SF Pro Display", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 2rem;
  font-weight: 600;
  line-height: 1.07;
  letter-spacing: -0.28px;
  color: #fff;
  margin-bottom: 10px;
}

.nav-card-meta {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.live-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.24);
  flex-shrink: 0;
}
.live-dot--on {
  background: #30d158;
  box-shadow: 0 0 0 3px rgba(48, 209, 88, 0.2);
}

.live-status {
  font-size: 0.6875rem;
  color: rgba(255, 255, 255, 0.48);
  letter-spacing: -0.12px;
}

.section-label {
  font-size: 0.625rem;
  font-weight: 700;
  letter-spacing: 1px;
  text-transform: uppercase;
  color: var(--apple-text-secondary);
  margin-bottom: -4px;
}

.stats-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 2px;
}

/* ── Unrealized card ──────────────────────────────────────────────────── */
.unrealized-card {
  background: rgba(2, 168, 223, 0.452);
  border: 1px solid rgba(0,113,227,0.12);
  border-radius: 8px;
  padding: 12px 16px;
}

.right-cards {
  background: rgba(236, 242, 248, 0.5);
  border: 1px solid rgba(0,113,227,0.12);
  border-radius: 8px;
  padding: 12px 16px;
}

/* ── My portfolio mini-card ───────────────────────────────────────────── */
.portfolio-card {
  background: var(--apple-black);
  border-radius: 8px;
  padding: 14px 18px;
}
.portfolio-title {
  font-size: 0.6875rem;
  font-weight: 600;
  color: rgba(255,255,255,0.48);
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-bottom: 10px;
}
.portfolio-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding: 4px 0;
  border-bottom: 1px solid rgba(255,255,255,0.06);
}
.portfolio-row:last-child { border-bottom: none; }
.portfolio-label { font-size: 0.8125rem; color: rgba(255,255,255,0.48); }
.portfolio-value { font-size: 0.8125rem; font-weight: 600; color: #fff; font-family: "SF Mono", "Menlo", monospace; }

/* ── Centre panel ─────────────────────────────────────────────────────── */
.centre-panel {
  display: flex;
  flex-direction: column;
  gap: 20px;
  min-height: 0;
  overflow-y: hidden;
  height: 100%;
  padding-right: 4px;
  padding-bottom: 4px;
}

.content-card {
  background: #fff;
  border-radius: 8px;
  box-shadow: var(--apple-shadow);
  flex-shrink: 0;
}

.trades-card {
  flex: 1;
  overflow: auto;
  padding: 8px;
}

.open-positions {
  flex: 1;
  max-height: 55vh;
  overflow: auto;
  padding: 8px;
}

.trades-card::-webkit-scrollbar,
.open-positions::-webkit-scrollbar        { width: 4px; }
.trades-card::-webkit-scrollbar-track,
.open-positions::-webkit-scrollbar-track  { background: transparent; }
.trades-card::-webkit-scrollbar-thumb,
.open-positions::-webkit-scrollbar-thumb  { background: rgba(0,0,0,0.12); border-radius: 2px; }

/* ── Card header ──────────────────────────────────────────────────────── */
.card-header {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 4px;
}

.card-title {
  font-family: "SF Pro Display", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 1.0625rem;
  font-weight: 700;
  line-height: 1.19;
  letter-spacing: 0.231px;
  color: var(--apple-text-dark);
  margin: 0;
}

.position-count {
  font-size: 0.6875rem;
  font-weight: 600;
  color: #0071e3;
  background: rgba(0, 113, 227, 0.08);
  padding: 2px 8px;
  border-radius: 980px;
  letter-spacing: 0.3px;
}

.header-filters {
  display: flex;
  gap: 6px;
  margin-left: auto;
}

.filter-select,
.filter-input {
  font-family: "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 0.75rem;
  color: var(--apple-text-body);
  background: rgba(0,0,0,0.04);
  border: 1px solid rgba(0,0,0,0.1);
  border-radius: 6px;
  padding: 3px 8px;
  outline: none;
  transition: border-color 0.15s;
}
.filter-select:focus,
.filter-input:focus    { border-color: #0071e3; }
.filter-input          { width: 90px; }

/* Refresh pulse indicator */
.refresh-pulse {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: transparent;
  transition: background 0.2s;
  flex-shrink: 0;
}
.refresh-pulse--on {
  background: #0071e3;
  box-shadow: 0 0 0 3px rgba(0,113,227,0.15);
}

/* ── Sticky header inside scroll container ────────────────────────────── */
.open-positions .card-header,
.trades-card .card-header {
  position: sticky;
  top: 0;
  z-index: 2;
  background: #fff;
  margin: 0;
  padding: 12px 16px 10px;
  border-radius: 8px 8px 0 0;
}

/* ── Open positions table ─────────────────────────────────────────────── */
.open-positions-table-wrap {
  padding: 0 8px;
}

.open-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  font-family: "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
}

.open-table th {
  position: sticky;
  top: 48px;
  z-index: 1;
  background: #fff;
  font-size: 0.75rem;
  font-weight: 600;
  letter-spacing: -0.12px;
  color: var(--apple-text-secondary);
  padding: 0 8px 10px;
  white-space: nowrap;
  border-bottom: 1px solid rgba(0,0,0,0.08);
}

.col-left  { text-align: left; }
.col-right { text-align: right; }

.open-row {
  border-bottom: 1px solid rgba(0,0,0,0.05);
  transition: background 0.12s;
}
.open-row:last-child  { border-bottom: none; }
.open-row:hover       { background: rgba(0,0,0,0.025); }

.open-table td { padding: 10px 8px; font-size: 0.875rem; }

.td-symbol {
  font-family: "SF Pro Display", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-weight: 600;
  font-size: 0.875rem;
  color: var(--apple-text-dark);
}

.td-mono {
  font-family: "SF Mono", "Menlo", "Monaco", monospace;
  color: var(--apple-text-dark);
  font-size: 0.8125rem;
  letter-spacing: 0;
}

.td-secondary { color: var(--apple-text-body); font-size: 0.8125rem; }
.td-date      { color: var(--apple-text-secondary); font-size: 0.75rem; }

.side-badge {
  display: inline-block;
  font-size: 0.6875rem;
  font-weight: 600;
  letter-spacing: 0.4px;
  padding: 2px 8px;
  border-radius: 4px;
}
.side-badge--long  { background: rgba(26,137,23,0.1);  color: #1a8917; }
.side-badge--short { background: rgba(217,48,37,0.1);  color: #d93025; }

.td-positive { color: #1a8917; font-weight: 600; }
.td-negative { color: #d93025; font-weight: 600; }

.no-positions {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 32px 0;
  color: var(--apple-text-secondary);
  font-size: 0.875rem;
}
.no-positions-icon {
  font-size: 1.5rem;
  opacity: 0.3;
}

/* ── Log column ───────────────────────────────────────────────────────── */
.log-column {
  height: 100%;
  min-height: 0;
  position: sticky;
  top: calc(48px + 32px);
}

/* ── Responsive ───────────────────────────────────────────────────────── */
/* Mobile layout hidden by default (desktop) */
.mobile-dashboard { display: none; }

@media (max-width: 1200px) and (min-width: 769px) {
  .dashboard {
    grid-template-columns: 240px 1fr;
    height: auto;
  }
  .log-column { display: none; }
}

@media (max-width: 768px) {
  /* Hide the three-column desktop layout */
  .dashboard { display: none !important; }

  /* Show the mobile layout */
  .mobile-dashboard {
    display: flex;
    flex-direction: column;
    min-height: 0;
  }
}

/* ── Mobile tab strip ─────────────────────────────────────────────────── */
.mobile-tabs {
  display: flex;
  align-items: center;
  background: rgba(249, 249, 249, 0.92);
  backdrop-filter: saturate(180%) blur(20px);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
  position: sticky;
  top: 48px; /* clears the apple-nav */
  z-index: 50;
  padding: 8px 12px;
  margin: 0 -12px 14px;
  border-bottom: 0.5px solid rgba(0, 0, 0, 0.1);
  gap: 2px;
}

.mobile-tab {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  font-family: "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 0.8125rem;
  font-weight: 500;
  letter-spacing: -0.1px;
  color: var(--apple-text-secondary);
  background: none;
  border: none;
  border-radius: 8px;
  padding: 6px 4px;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
  position: relative;
  white-space: nowrap;
}

.mobile-tab--active {
  background: #fff;
  color: var(--apple-text-dark);
  box-shadow: 0 1px 3px rgba(0,0,0,0.12), 0 0.5px 1px rgba(0,0,0,0.08);
}

.mobile-tab-badge {
  font-size: 0.625rem;
  font-weight: 700;
  background: var(--apple-blue);
  color: #fff;
  border-radius: 980px;
  padding: 0 5px;
  min-width: 16px;
  height: 16px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

/* ── Mobile panels ────────────────────────────────────────────────────── */
.mobile-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.mobile-panel--logs {
  height: calc(100vh - 180px);
}

.mobile-nav-card {
  background: var(--apple-black);
  border-radius: 12px;
  padding: 20px;
  text-align: center;
}

.mobile-section-label {
  font-size: 0.625rem;
  font-weight: 700;
  letter-spacing: 1px;
  text-transform: uppercase;
  color: white;
  margin-bottom: -4px;
}

.mobile-unrealized {
  background: rgba(0, 0, 0);
  border: 1px solid rgba(0,113,227,0.12);
  border-radius: 10px;
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.mobile-filters {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.filter-input--grow { flex: 1; min-width: 100px; }

/* ── Position / trade cards (mobile) ─────────────────────────────────── */
.mobile-card-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.position-card,
.trade-card {
  background: #fff;
  border-radius: 10px;
  box-shadow: var(--apple-shadow);
  overflow: hidden;
}

.position-card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 14px 8px;
  border-bottom: 1px solid rgba(0,0,0,0.05);
}

.position-card-body {
  padding: 8px 14px 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.pos-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding: 3px 0;
}

.pos-label {
  font-size: 0.75rem;
  color: var(--apple-text-secondary);
}

.pos-pct {
  font-size: 0.75rem;
  margin-left: 4px;
  opacity: 0.75;
}
</style>
