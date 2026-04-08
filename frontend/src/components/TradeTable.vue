<template>
  <div class="table-wrap">
    <table class="trade-table">
      <thead>
        <tr>
          <th class="col-left">Symbol</th>
          <th class="col-left">Side</th>
          <th class="col-right">Entry</th>
          <th class="col-right">Exit</th>
          <th class="col-right">Lev</th>
          <th class="col-right">Net PnL</th>
          <th class="col-left">Reason</th>
          <th class="col-left">Closed</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="t in trades" :key="t.id" class="trade-row">
          <td class="td-symbol">{{ t.symbol.split("/")[0] }}</td>
          <td>
            <span class="side-badge" :class="t.side === 'LONG' ? 'side-badge--long' : 'side-badge--short'">
              {{ t.side }}
            </span>
          </td>
          <td class="td-mono col-right">{{ fmt(t.entry_price) }}</td>
          <td class="td-mono col-right">{{ fmt(t.exit_price) }}</td>
          <td class="td-secondary col-right">{{ t.leverage }}×</td>
          <td class="td-mono col-right" :class="Number(t.pnl_cash_net) >= 0 ? 'td-positive' : 'td-negative'">
            {{ Number(t.pnl_cash_net) >= 0 ? "+" : "" }}${{ fmt(t.pnl_cash_net) }}
          </td>
          <td class="td-secondary td-reason">{{ t.exit_reason }}</td>
          <td class="td-secondary td-date">{{ fmtDate(t.closed_at) }}</td>
        </tr>
        <tr v-if="!trades.length">
          <td colspan="8" class="td-empty">No trades yet</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup lang="ts">
import type { Trade } from "@/types";

defineProps<{ trades: Trade[] }>();

const fmt     = (v: string) => Number(v).toFixed(4);
const fmtDate = (s: string) => new Date(s).toLocaleString();
</script>

<style scoped>
.table-wrap {
  /* overflow handled by parent scroll container */
}

.trade-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  font-family: "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
}

.trade-table th {
  position: sticky;
  top: 44px;          /* clears the sticky .card-header above (~44px) */
  z-index: 1;
  background: #fff;
  font-size: 0.75rem;
  font-weight: 600;
  letter-spacing: -0.12px;
  color: var(--apple-text-secondary);
  padding: 0 8px 12px;
  white-space: nowrap;
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
}

.col-left  { text-align: left; }
.col-right { text-align: right; }

.trade-row {
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  transition: background 0.12s;
}
.trade-row:last-child { border-bottom: none; }
.trade-row:hover { background: rgba(0, 0, 0, 0.025); }

.trade-table td {
  padding: 12px 8px;
  font-size: 0.875rem;
  letter-spacing: -0.224px;
}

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

.td-secondary {
  color: var(--apple-text-body);
  font-size: 0.8125rem;
}

.td-reason,
.td-date {
  color: var(--apple-text-secondary);
  font-size: 0.75rem;
}

.td-positive { color: #1a8917; font-weight: 600; }
.td-negative { color: #d93025; font-weight: 600; }

.td-empty {
  text-align: center;
  padding: 48px 8px;
  color: var(--apple-text-secondary);
  font-size: 0.875rem;
}

/* Side badges */
.side-badge {
  display: inline-block;
  font-size: 0.6875rem;
  font-weight: 600;
  letter-spacing: 0.4px;
  padding: 2px 8px;
  border-radius: 4px;
}

.side-badge--long {
  background: rgba(26, 137, 23, 0.1);
  color: #1a8917;
}

.side-badge--short {
  background: rgba(217, 48, 37, 0.1);
  color: #d93025;
}
</style>
