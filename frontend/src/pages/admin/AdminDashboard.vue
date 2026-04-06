<template>
  <div class="admin">

    <!-- ── Page header ──────────────────────────────────────────────── -->
    <header class="admin-header">
      <h1 class="admin-title">Admin</h1>
    </header>

    <!-- ── Pool stats ───────────────────────────────────────────────── -->
    <section v-if="summary" class="stats-grid">
      <StatCard label="Pool Value"    :value="`$${fmt(summary.total_pool_usdt)}`" />
      <StatCard label="NAV / Unit"    :value="`$${fmt(summary.nav_per_unit, 6)}`" accent="blue" />
      <StatCard label="Total Users"   :value="String(summary.total_users)" />
      <StatCard
        label="Pending Deposits"
        :value="String(summary.pending_deposits)"
        :accent="summary.pending_deposits > 0 ? 'red' : undefined"
      />
      <StatCard
        label="Pending Withdrawals"
        :value="String(summary.pending_withdrawals)"
        :accent="summary.pending_withdrawals > 0 ? 'red' : undefined"
      />
    </section>

    <!-- ── Tabs ─────────────────────────────────────────────────────── -->
    <div class="tab-bar">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        class="tab-btn"
        :class="{ 'tab-btn--active': activeTab === tab.id }"
        @click="activeTab = tab.id"
      >
        {{ tab.label }}
        <span v-if="tab.id === 'deposits'    && summary?.pending_deposits    > 0" class="tab-badge">{{ summary.pending_deposits }}</span>
        <span v-if="tab.id === 'withdrawals' && summary?.pending_withdrawals > 0" class="tab-badge">{{ summary.pending_withdrawals }}</span>
      </button>
    </div>

    <!-- ── Deposits tab ──────────────────────────────────────────────── -->
    <div v-if="activeTab === 'deposits'" class="content-card">
      <h2 class="card-title">Pending Deposits</h2>
      <table class="admin-table">
        <thead>
          <tr>
            <th class="col-left">Request ID</th>
            <th class="col-right">Amount (USDT)</th>
            <th class="col-left">Requested</th>
            <th class="col-left">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="d in pendingDeposits" :key="d.id" class="admin-row">
            <td class="td-id">{{ d.id.slice(0, 8) }}…</td>
            <td class="td-amount col-right">${{ Number(d.usdt_amount).toFixed(2) }}</td>
            <td class="td-date">{{ fmtDate(d.created_at) }}</td>
            <td class="td-actions">
              <button class="action-btn action-btn--confirm" @click="confirmDeposit(d.id)">Confirm</button>
              <button class="action-btn action-btn--reject"  @click="rejectDeposit(d.id)">Reject</button>
            </td>
          </tr>
          <tr v-if="!pendingDeposits.length">
            <td colspan="4" class="td-empty">No pending deposits</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- ── Withdrawals tab ───────────────────────────────────────────── -->
    <div v-if="activeTab === 'withdrawals'" class="content-card">
      <h2 class="card-title">Pending Withdrawals</h2>
      <table class="admin-table">
        <thead>
          <tr>
            <th class="col-left">Request ID</th>
            <th class="col-right">Units</th>
            <th class="col-right">Est. USDT</th>
            <th class="col-left">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="w in pendingWithdrawals" :key="w.id" class="admin-row">
            <td class="td-id">{{ w.id.slice(0, 8) }}…</td>
            <td class="td-mono col-right">{{ Number(w.units_requested).toFixed(4) }}</td>
            <td class="td-amount td-positive col-right">${{ Number(w.usdt_estimate).toFixed(2) }}</td>
            <td class="td-actions">
              <button class="action-btn action-btn--confirm" @click="approveWithdrawal(w.id)">Approve</button>
              <button class="action-btn action-btn--reject"  @click="rejectWithdrawal(w.id)">Reject</button>
            </td>
          </tr>
          <tr v-if="!pendingWithdrawals.length">
            <td colspan="4" class="td-empty">No pending withdrawals</td>
          </tr>
        </tbody>
      </table>
    </div>

  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue";
import api from "@/api/client";
import StatCard from "@/components/StatCard.vue";
import type { AdminSummary, Deposit, WithdrawalRequest } from "@/types";

const summary            = ref<AdminSummary | null>(null);
const pendingDeposits    = ref<Deposit[]>([]);
const pendingWithdrawals = ref<WithdrawalRequest[]>([]);
const activeTab          = ref("deposits");

const tabs = [
  { id: "deposits",    label: "Deposits" },
  { id: "withdrawals", label: "Withdrawals" },
];

const fmt     = (v: string, dp = 2) => Number(v).toFixed(dp);
const fmtDate = (s: string) => new Date(s).toLocaleDateString();

async function load() {
  const [sumRes, depRes, wrRes] = await Promise.all([
    api.get("/admin/summary"),
    api.get("/admin/deposits?status=pending"),
    api.get("/admin/withdrawals?status=pending"),
  ]);
  summary.value            = sumRes.data;
  pendingDeposits.value    = depRes.data;
  pendingWithdrawals.value = wrRes.data;
}

async function confirmDeposit(id: string) {
  const ref = prompt("Enter transaction reference:");
  if (!ref) return;
  await api.post(`/admin/deposits/${id}/confirm`, { tx_reference: ref });
  await load();
}

async function rejectDeposit(id: string) {
  await api.post(`/admin/deposits/${id}/reject`);
  await load();
}

async function approveWithdrawal(id: string) {
  await api.post(`/admin/withdrawals/${id}/approve`);
  await load();
}

async function rejectWithdrawal(id: string) {
  await api.post(`/admin/withdrawals/${id}/reject`);
  await load();
}

onMounted(load);
</script>

<style scoped>
.admin {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

/* ── Header ───────────────────────────────────────────────────────── */
.admin-header {
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
  padding-bottom: 24px;
}

.admin-title {
  font-family: "SF Pro Display", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 2.5rem;
  font-weight: 600;
  line-height: 1.10;
  color: var(--apple-text-dark);
  margin: 0;
}

/* ── Stats ────────────────────────────────────────────────────────── */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

@media (min-width: 640px) {
  .stats-grid { grid-template-columns: repeat(3, 1fr); }
}

@media (min-width: 900px) {
  .stats-grid { grid-template-columns: repeat(5, 1fr); }
}

/* ── Tabs ─────────────────────────────────────────────────────────── */
.tab-bar {
  display: flex;
  gap: 4px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
  padding-bottom: 0;
}

.tab-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 16px;
  border: none;
  background: none;
  font-family: "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 0.875rem;
  font-weight: 400;
  letter-spacing: -0.224px;
  color: var(--apple-text-secondary);
  cursor: pointer;
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
  transition: color 0.15s, border-color 0.15s;
}

.tab-btn:hover { color: var(--apple-text-dark); }

.tab-btn--active {
  color: var(--apple-text-dark);
  border-bottom-color: var(--apple-blue);
  font-weight: 600;
}

.tab-badge {
  background: var(--apple-blue);
  color: #fff;
  font-size: 0.6875rem;
  font-weight: 600;
  border-radius: 980px;
  padding: 1px 6px;
  min-width: 18px;
  text-align: center;
}

/* ── Content card ─────────────────────────────────────────────────── */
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

/* ── Table ────────────────────────────────────────────────────────── */
.admin-table {
  width: 100%;
  border-collapse: collapse;
  font-family: "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
}

.admin-table thead tr {
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
}

.admin-table th {
  font-size: 0.75rem;
  font-weight: 600;
  letter-spacing: -0.12px;
  color: var(--apple-text-secondary);
  padding: 0 8px 12px;
  white-space: nowrap;
}

.col-left  { text-align: left; }
.col-right { text-align: right; }

.admin-row {
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
}
.admin-row:last-child { border-bottom: none; }

.admin-table td {
  padding: 14px 8px;
  font-size: 0.875rem;
  letter-spacing: -0.224px;
  color: var(--apple-text-dark);
}

.td-id {
  font-family: "SF Mono", "Menlo", "Monaco", monospace;
  font-size: 0.8125rem;
  color: var(--apple-text-secondary);
  letter-spacing: 0;
}

.td-amount {
  font-family: "SF Mono", "Menlo", "Monaco", monospace;
  font-size: 0.875rem;
  font-weight: 600;
  letter-spacing: 0;
}

.td-mono {
  font-family: "SF Mono", "Menlo", "Monaco", monospace;
  font-size: 0.8125rem;
  letter-spacing: 0;
}

.td-date {
  color: var(--apple-text-secondary);
  font-size: 0.8125rem;
}

.td-positive { color: #1a8917; }

.td-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.td-empty {
  text-align: center;
  padding: 40px 8px;
  color: var(--apple-text-secondary);
  font-size: 0.875rem;
}

/* ── Action buttons ───────────────────────────────────────────────── */
.action-btn {
  padding: 6px 14px;
  border-radius: 8px;
  border: none;
  font-family: "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 0.8125rem;
  font-weight: 400;
  cursor: pointer;
  transition: background 0.15s;
}

.action-btn--confirm {
  background: var(--apple-blue);
  color: #fff;
}
.action-btn--confirm:hover { background: #0077ed; }

.action-btn--reject {
  background: rgba(217, 48, 37, 0.1);
  color: #d93025;
}
.action-btn--reject:hover { background: rgba(217, 48, 37, 0.18); }
</style>
