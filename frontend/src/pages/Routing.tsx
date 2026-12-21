import { useState } from "react";
import { post, type RouteResult } from "../api";
import { Loading, ErrorBox, Empty, PageHeader, Kpi } from "../components/ui";
import { NumInput } from "../components/NumInput";

export default function Routing() {
  const [capacity, setCapacity] = useState(60);
  const [result, setResult] = useState<RouteResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run() {
    setBusy(true); setError(null);
    try { setResult(await post<RouteResult>("/routing/optimize", { vehicle_capacity_kg: capacity })); }
    catch (e: any) { setError(e.message); }
    setBusy(false);
  }

  return (
    <div className="p-8 max-w-6xl">
      <PageHeader title="Route Optimisation" subtitle="Capacity-aware vehicle routing with urgency-first ordering.">
        <div className="flex items-center gap-2">
          <label className="text-xs text-charcoal-soft/85">Vehicle capacity (kg)</label>
          <NumInput className="input w-24" value={capacity} min={1} max={5000}
            ariaLabel="Vehicle capacity in kg"
            onCommit={setCapacity} />
          <button className="btn text-sm" disabled={busy} onClick={run}>
            {busy ? "Optimising…" : "Optimise routes"}
          </button>
        </div>
      </PageHeader>

      {error && <div className="mb-4"><ErrorBox message={error} /></div>}

      {!result && !busy && !error && (
        <Empty text="Click “Optimise routes” to build vehicle routes over accepted assignments. Make sure the matching step has accepted assignments first." />
      )}
      {busy && <Loading />}

      {result && result.routes.length === 0 && (
        <Empty text={result.note ?? "No accepted assignments to route yet."} />
      )}

      {result && result.routes.length > 0 && (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
            <Kpi label="Distance (naive)" value={`${result.total_distance_km_naive} km`} sub="insertion order" tone="amber" />
            <Kpi label="Distance (optimised)" value={`${result.total_distance_km_optimised} km`} sub="nearest-neighbour + 2-opt" />
            <Kpi label="Distance saved" value={`${result.savings_km} km`} sub={`${result.savings_pct}% reduction`} />
            <Kpi label="Vehicles used" value={result.routes.length} sub={`${capacity} kg capacity each`} tone="blue" />
          </div>

          <div className="space-y-4">
            {result.routes.map((r) => (
              <div key={r.vehicle} className="card p-5">
                <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
                  <h3 className="font-semibold">Vehicle {r.vehicle} — {r.load_kg} / {r.capacity_kg} kg
                    {!r.feasible && <span className="badge bg-red-100 text-red-700 ml-2">over capacity</span>}
                  </h3>
                  <p className="text-xs text-charcoal-soft/70">
                    {r.distance_km_estimated} km (est.) vs {r.distance_km_naive} km naive · ~{r.est_duration_min} min
                  </p>
                </div>
                <ol className="text-sm space-y-1">
                  {r.stops.map((s, i) => (
                    <li key={i} className="flex gap-2 items-baseline">
                      <span className="w-6 h-6 shrink-0 rounded-full bg-emerald-100 dark:bg-forest-soft/40 text-forest dark:text-emerald-300 text-xs font-bold flex items-center justify-center">{i + 1}</span>
                      <span>
                        <strong>{s.donor}</strong> → <strong>{s.recipient}</strong>
                        <span className="text-charcoal-soft/70"> · {s.kg} kg · expires in {Math.round(s.hours_left)} h</span>
                      </span>
                    </li>
                  ))}
                </ol>
              </div>
            ))}
          </div>

          <p className="text-[11px] text-charcoal-soft/70 mt-4">{result.distance_basis}. {result.urgency_rule}.</p>
        </>
      )}
    </div>
  );
}
