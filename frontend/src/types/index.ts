export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface User {
  id: string;
  email: string;
  role: "user" | "admin";
  status: "active" | "suspended" | "pending_kyc";
}

export interface NAVRecord {
  nav_per_unit: string;
  total_pool_usdt: string;
  total_units: string;
  timestamp: string;
}

export interface Portfolio {
  units: string;
  nav_per_unit: string;
  current_value_usdt: string;
  total_deposited_usdt: string;
  total_withdrawn_usdt: string;
  net_invested_usdt: string;
  net_pnl_usdt: string;
  net_pnl_pct: string;
  accrued_performance_fee_usdt: string;
}

export interface Deposit {
  id: string;
  usdt_amount: string;
  status: "pending" | "confirmed" | "rejected";
  tx_reference?: string;
  units_issued?: string;
  created_at: string;
  confirmed_at?: string;
}

export interface WithdrawalRequest {
  id: string;
  units_requested: string;
  usdt_estimate: string;
  usdt_paid?: string;
  status: "pending" | "approved" | "processing" | "completed" | "rejected";
  created_at: string;
  processed_at?: string;
}

export interface Trade {
  id: string;
  symbol: string;
  side: "LONG" | "SHORT";
  entry_price: string;
  exit_price: string;
  leverage: number;
  pnl_cash_net: string;
  exit_reason: string;
  opened_at: string;
  closed_at: string;
}

export interface OpenPosition {
  symbol:         string;
  side:           "LONG" | "SHORT";
  entry_price:    string;
  leverage:       number;
  margin_usdt:    string;
  notional_usdt:  string;
  opened_at:      string;
  // computed client-side after price fetch
  current_price?: string;
  unrealized_pnl?: string;
  unrealized_pnl_pct?: string;
}

export interface LedgerEntry {
  id: string;
  delta_units: string;
  nav_per_unit: string;
  usdt_amount: string;
  reason: "deposit" | "withdrawal" | "fee_deduction";
  created_at: string;
}

export interface AdminSummary {
  total_pool_usdt: string;
  nav_per_unit: string;
  total_users: number;
  pending_deposits: number;
  pending_withdrawals: number;
}
