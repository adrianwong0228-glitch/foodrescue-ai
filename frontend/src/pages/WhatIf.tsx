import { useState } from "react";
import { get, post, type Organization, type WhatIfResult } from "../api";
import { Loading, ErrorBox, Empty, PageHeader, Kpi, useFetch } from "../components/ui";
import { NumInput } from "../components/NumInput";

export default function WhatIf() {
  const { data: recipients } = useFetch<Organization[]>(() => get("/recipients"));
  const [form, setForm] = useState({ deactivate: 0, surplus: 1.0, demand: 1.0, storageCut: 0 });
  const [result, setResult] = useState<WhatIfResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function simulate() {
    setBusy(true); setError(null);
    try {
      setResult(await post<WhatIfResult>("/whatif/simulate", {
        deactivate_recipient_id: form.deactivate || null,
        surplus_multiplier: form.surplus,
        demand_multiplier: form.demand,
        storage_reduction_kg: form.storageCut,
      }));
    } catch (e: any) { setError(e.message); setResult(null); }
    setBusy(false);
  }

  return (
    <div className="p-8 max-w-6xl">
      <PageHeader title="What-If Simulator" subtitle="Every scenario is recomputed live with the real matching engine — nothing is hardcoded. The database is never modified." />

      <div className="card p-5 mb-6 grid grid-cols-1 md:grid-cols-2 gap-4">
        <label className="text-sm space-y-1 block">
          <span className="text-charcoal-soft/85">Recipient unavailable</span>
          <select className="input" value={form.deactivate}
            onChange={(e) => setForm({ ...form, deactivate: Number(e.target.value) })}>
            <option value={0}>— none —</option>
            {recipients?.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
          </select>
        </label>
        <label className="text-sm space-y-1 block">
          <span className="text-charcoal-soft/85">Surplus multiplier ({form.surplus}×)</span>
          <input type="range" min={0.5} max={5} step={0.5} className="w-full accent-forest"
            value={form.surplus} onChange={(e) => setForm({ ...form, surplus: Number(e.target.value) })} />
        </label>
        <label className="text-sm space-y-1 block">
          <span className="text-charcoal-soft/85">Demand multiplier ({form.demand}×)</span>
          <input type="range" min={0.5} max={5} step={0.5} className="w-full accent-forest"
            value={form.demand} onChange={(e) => setForm({ ...form, demand: Number(e.target.value) })} />
        </label>
        <label className="text-sm space-y-1 block">
          <span className="text-charcoal-soft/85">Storage reduction (kg)</span>
          <NumInput className="input" value={form.storageCut} min={0}
            ariaLabel="Storage reduction in kg"
            onCommit={(n) => setForm({ ...form, storageCut: n })} />
        </label>
        <div className="md:col-span-2">
          <button className="btn" disabled={busy} onClick={simulate}>
            {busy ? "Recomputing…" : "Run simulation"}
          </button>
        </div>
      </div>

      {error && <div className="mb-4"><ErrorBox message={error} /></div>}
      {busy && <Loading />}
      {!result && !busy && !error && <Empty text="Adjust the levers and run a simulation to compare against the live baseline." />}

      {result && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
            <Kpi label="Rescued — baseline" value={`${result.baseline.total_assigned_kg} kg`} sub={`avg score ${result.baseline.avg_score}`} tone="blue" />
            <Kpi label="Rescued — simulated" value={`${result.simulated.total_assigned_kg} kg`} sub={`avg score ${result.simulated.avg_score}`} />
            <Kpi label="Change" value={`${result.delta.rescued_kg_change} kg`}
              sub={`${result.delta.rescued_pct_change}% · score ${result.delta.avg_score_change}`}
              tone={result.delta.rescued_kg_change >= 0 ? "emerald" : "red"} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <AllocTable title="Baseline allocations" rows={result.baseline.allocations} />
            <AllocTable title="Simulated allocations" rows={result.simulated.allocations} />
          </div>
          <p className="text-[11px] text-charcoal-soft/70 mt-4">{result.note}.</p>
        </>
      )}
    </div>
  );
}

function AllocTable({ title, rows }: { title: string; rows: WhatIfResult["baseline"]["allocations"] }) {
  return (
    <div className="card p-5">
      <h3 className="font-semibold text-sm mb-3">{title} ({rows.length} pairs)</h3>
      {rows.length === 0 ? <p className="text-sm text-charcoal-soft/70">No allocations.</p> : (
        <div className="overflow-x-auto max-h-72 overflow-y-auto">
          <table className="table-base">
            <thead><tr><th>Donation</th><th>Recipient</th><th>kg</th><th>Score</th></tr></thead>
            <tbody>
              {rows.map((a, i) => (
                <tr key={i}><td>{a.donation}</td><td>{a.recipient}</td><td>{a.quantity_kg}</td><td>{a.score}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
