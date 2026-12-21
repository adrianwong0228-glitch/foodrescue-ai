// API base URL: override with VITE_API_URL when deploying (see docs/deployment.md)
export const API = (import.meta.env?.VITE_API_URL as string | undefined) ?? "http://127.0.0.1:8000/api";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...init,
    });
  } catch (e) {
    // network-level failure (server down, CORS, etc.) — surface it clearly
    throw new Error(
      `Network error reaching the API (${init?.method ?? "GET"} ${path}). Is the backend running on port 8000?`
    );
  }
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    const msg = typeof detail?.detail === "object"
      ? JSON.stringify(detail.detail)
      : detail?.detail || res.statusText;
    throw new Error(msg);
  }
  return res.json();
}

export const get = <T,>(p: string) => req<T>(p);
export const post = <T,>(p: string, body: unknown) =>
  req<T>(p, { method: "POST", body: JSON.stringify(body) });
export const del = <T,>(p: string) => req<T>(p, { method: "DELETE" });

// ---- types ----

export interface Organization {
  id: number; name: string; role: "donor" | "recipient"; org_type: string;
  lat: number; lng: number; demand_kg_week?: number;
  storage_capacity_kg?: number; storage_used_kg?: number; storage_free_kg?: number;
  cold_chain?: boolean; is_active?: boolean; is_synthetic: boolean;
  needs?: { category: string; demand_kg: number; accepts_cold_chain: boolean }[];
}

export interface Donation {
  id: number; title: string; category: string; quantity_kg: number;
  remaining_kg: number; needs_cold_chain: boolean; expires_at: string;
  status: string; notes: string; is_synthetic: boolean;
  donor: { id: number; name: string; org_type: string; lat: number; lng: number } | null;
}

export interface Recommendation {
  recipient: { id: number; name: string; org_type: string; lat: number; lng: number; cold_chain: boolean };
  score: number; unmatched_reason?: string;
  factors?: Record<string, number>;
  reasons?: string[]; constraints?: string[]; flags?: string[];
  distance_km?: number; manual_review_required?: boolean;
  summary?: string;
}

export interface Alternative {
  recipient: { id: number; name: string; org_type: string; lat: number; lng: number; cold_chain: boolean };
  score: number; distance_km?: number;
}

export interface Assignment {
  id: number; donation_id: number; recipient_id: number; quantity_kg: number;
  match_score: number; score_breakdown: Record<string, number>;
  explanation: string; status: string; flagged_reason: string;
}

export interface ImpactSummary {
  rescued_kg: number; meals_equivalent_estimate: number;
  co2e_kg_avoided_estimate: number; assignments_accepted: number;
  assignments_completed: number; assignments_recommended: number;
  assignments_flagged_review: number; donors: number; recipients: number;
  donations_total: number; open_surplus_kg: number;
  completion_rate: number; match_efficiency: number; disclaimer: string;
}

export interface Prediction {
  ok: boolean; n_records: number; train_records: number; test_records: number;
  split_note: string;
  baseline: { name: string; mae: number; rmse: number; r2: number };
  gradient_boosting: { name: string; mae: number; rmse: number; r2: number };
  forecast_next_4_weeks: { week: string; donor: string; category: string; predicted_kg: number }[];
  history_weekly_totals: { week: string; surplus_kg: number }[];
  recommendations: string[];
}

export interface RouteResult {
  routes: { vehicle: number; load_kg: number; capacity_kg: number; feasible: boolean;
    stops: { donation_id: number; donor: string; recipient: string; kg: number;
      hours_left: number; donor_lat: number; donor_lng: number;
      recipient_lat: number; recipient_lng: number }[];
    distance_km_estimated: number; distance_km_naive: number; est_duration_min: number }[];
  total_distance_km_naive: number; total_distance_km_optimised: number;
  savings_km: number; savings_pct: number; distance_basis: string; urgency_rule: string;
  note?: string;
}

export interface WhatIfResult {
  scenario: Record<string, unknown>;
  baseline: { total_assigned_kg: number; avg_score: number; allocations: Allocation[] };
  simulated: { total_assigned_kg: number; avg_score: number; allocations: Allocation[]; open_surplus_kg: number };
  delta: { rescued_kg_change: number; rescued_pct_change: number; avg_score_change: number };
  note: string;
}

export interface Allocation {
  donation_id: number; donation: string; recipient_id: number; recipient: string;
  quantity_kg: number; score: number; factors: Record<string, number>;
  reasons: string[]; constraints: string[]; flags: string[]; distance_km: number;
}

export interface CompareResult {
  greedy: { total_assigned_kg: number; avg_score: number; allocations: Allocation[];
    unmatched_kg: number; compute_time_ms: number; engine: string };
  optimised: { total_assigned_kg: number; avg_score: number; allocations: Allocation[];
    unmatched_kg: number; compute_time_ms: number; status: string; engine: string;
    objective_note?: string; is_proven_optimal: boolean };
  open_surplus_kg: number;
  note: string;
}

export interface ExecuteResult {
  executed_count: number; skipped_count: number; executed_kg: number;
  meals_equivalent_estimate: number; co2e_kg_avoided_estimate: number;
  items: { donation_id: number; recipient_id: number; quantity_kg: number;
    status: string; reason?: string; assignment_id?: number }[];
  note: string;
}

export interface AssistantAnswer {
  answer: string; sources: string[]; grounded: boolean; disclaimer: string;
  details?: string | null; follow_ups?: string[];
}
