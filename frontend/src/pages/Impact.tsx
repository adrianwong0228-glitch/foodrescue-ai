import { get, type ImpactSummary } from "../api";
import { Kpi, Loading, ErrorBox, PageHeader, useFetch } from "../components/ui";
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid } from "recharts";

const FACTOR_DISCLOSURE = [
  ["Meals", "DEMO ASSUMPTION: 1 meal ≈ 0.45 kg food — a common food-bank planning convention (Feeding America publishes ~1.2 lb ≈ 0.54 kg/meal). Not an audited or agency-verified figure."],
  ["CO₂e", "DEMO ASSUMPTION: ≈ 2.5 kg CO2e per kg food avoided — order-of-magnitude figure consistent with published food-waste LCA ranges (~1–4+ kg/kg by food type). Not attributed to or verified by any agency."],
  ["Data", "All underlying records are synthetic demo data for the fictional city of Fairview. Any improvement percentages (e.g. solver vs greedy) are measured on synthetic scenarios, not real-world operations."],
];

// v1.4 advanced analytics payload
interface Analytics {
  allocated_kg: number; delivered_kg: number; note_delivered: string;
  total_surplus_kg: number; unallocated_surplus_kg: number; allocation_rate_pct: number;
  recipient_coverage_pct: number; recipients_with_allocations: number;
  total_weekly_demand_kg: number; unmet_demand_kg: number;
  avg_match_quality: number;
  category_breakdown: { category: string; allocated_kg: number; unallocated_kg: number }[];
  per_recipient: { recipient_id: number; name: string; allocated_kg: number;
    weekly_demand_kg: number; unmet_demand_kg: number; coverage_pct: number;
    storage_free_kg: number }[];
  disclaimer: string;
}

export default function Impact() {
  const summary = useFetch<ImpactSummary>(() => get("/impact/summary"));
  const adv = useFetch<Analytics>(() => get("/impact/analytics"));

  if (summary.loading || adv.loading) return <div className="p-8"><Loading /></div>;
  if (summary.error) return <div className="p-8"><ErrorBox message={summary.error} onRetry={summary.reload} /></div>;
  if (adv.error) return <div className="p-8"><ErrorBox message={adv.error} onRetry={adv.reload} /></div>;
  if (!summary.data || !adv.data) return null;
  const data = summary.data;
  const a = adv.data;

  const pipeline = [
    { name: "Accepted", value: data.assignments_accepted, color: "#163d2c" },
    { name: "Recommended", value: data.assignments_recommended, color: "#a3c585" },
    { name: "Flagged review", value: data.assignments_flagged_review, color: "#e0aa60" },
  ].filter((x) => x.value > 0);

  const catChart = a.category_breakdown
    .filter((c) => c.allocated_kg > 0 || c.unallocated_kg > 0)
    .map((c) => ({ ...c, label: c.category.replace("_", " ") }));

  return (
    <div className="p-8 max-w-6xl">
      <PageHeader title="Impact Analytics" subtitle="Allocated ≠ delivered. All derived figures are clearly-labelled estimates — see disclosure below.">
        <button onClick={() => { summary.reload(); adv.reload(); }} className="btn-secondary text-sm">↻ Refresh</button>
      </PageHeader>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <Kpi label="Allocated food" value={`${a.allocated_kg} kg`} sub="accepted assignments — not yet necessarily delivered" />
        <Kpi label="Delivered (confirmed)" value={`${a.delivered_kg} kg`} sub="assignments marked completed" tone="blue" />
        <Kpi label="Allocation rate" value={`${a.allocation_rate_pct}%`} sub={`of ${a.total_surplus_kg} kg total surplus`} tone="gold" />
        <Kpi label="Recipient coverage" value={`${a.recipient_coverage_pct}%`} sub={`${a.recipients_with_allocations} of ${data.recipients} organisations served`} />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <Kpi label="Unallocated surplus" value={`${a.unallocated_surplus_kg} kg`} sub="still open for matching" tone="red" />
        <Kpi label="Unmet weekly demand" value={`${a.unmet_demand_kg} kg`} sub={`of ${a.total_weekly_demand_kg} kg registered`} tone="red" />
        <Kpi label="Meals (est.)" value={data.meals_equivalent_estimate} sub="0.45 kg/meal demo assumption" tone="blue" />
        <Kpi label="CO₂e avoided (est.)" value={`${data.co2e_kg_avoided_estimate} kg`} sub="2.5 kg/kg demo assumption" tone="blue" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="card p-5">
          <h3 className="font-display font-bold text-forest dark:text-cream mb-4">Assignment pipeline</h3>
          {pipeline.length === 0 ? <p className="text-sm text-charcoal-soft/70">No assignments yet.</p> : (
            <ResponsiveContainer width="100%" height={240}>
              <PieChart>
                <Pie data={pipeline} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={3}>
                  {pipeline.map((e) => <Cell key={e.name} fill={e.color} />)}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="card p-5">
          <h3 className="font-display font-bold text-forest dark:text-cream mb-4">Allocation quality</h3>
          <div className="space-y-4 text-sm">
            {[
              ["Avg match quality", a.avg_match_quality],
              ["Completion rate", data.completion_rate * 100],
              ["Match efficiency", data.match_efficiency * 100],
            ].map(([label, v]) => (
              <div key={String(label)}>
                <div className="flex justify-between mb-1">
                  <span className="text-charcoal-soft">{label}</span>
                  <span className="font-semibold">{Math.round(Number(v) * 10) / 10}%</span>
                </div>
                <div className="factor-track">
                  <div className="factor-fill" style={{ width: `${Math.min(Number(v), 100)}%` }} />
                </div>
              </div>
            ))}
            <p className="text-[11px] text-charcoal-soft/70">Match quality is the mean five-factor score across accepted assignments.</p>
          </div>
        </div>
      </div>

      <div className="card p-5 mb-6">
        <h3 className="font-display font-bold text-forest dark:text-cream mb-1">Food category breakdown</h3>
        <p className="text-xs text-charcoal-soft/75 mb-4">Allocated vs unallocated kilograms per category</p>
        {catChart.length === 0 ? <p className="text-sm text-charcoal-soft/70">No allocation data yet.</p> : (
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={catChart}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
              <XAxis dataKey="label" fontSize={11} />
              <YAxis fontSize={11} />
              <Tooltip />
              <Legend />
              <Bar dataKey="allocated_kg" name="Allocated kg" fill="#163d2c" radius={[4, 4, 0, 0]} />
              <Bar dataKey="unallocated_kg" name="Unallocated kg" fill="#a3c585" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className="card p-5 mb-6">
        <h3 className="font-display font-bold text-forest dark:text-cream mb-1">Allocation distribution across recipients</h3>
        <p className="text-xs text-charcoal-soft/75 mb-4">Coverage against each organisation's registered weekly demand</p>
        <div className="overflow-x-auto">
          <table className="table-base">
            <thead>
              <tr><th>Recipient</th><th>Allocated</th><th>Weekly demand</th><th>Coverage</th><th>Unmet</th><th>Storage free</th></tr>
            </thead>
            <tbody>
              {a.per_recipient.map((r) => (
                <tr key={r.recipient_id}>
                  <td className="font-medium">{r.name}</td>
                  <td>{r.allocated_kg} kg</td>
                  <td>{r.weekly_demand_kg} kg</td>
                  <td>
                    <div className="flex items-center gap-2">
                      <div className="factor-track w-24"><div className={`factor-fill ${r.coverage_pct >= 50 ? "gold" : ""}`} style={{ width: `${Math.min(r.coverage_pct, 100)}%` }} /></div>
                      <span className="text-xs">{r.coverage_pct}%</span>
                    </div>
                  </td>
                  <td>{r.unmet_demand_kg} kg</td>
                  <td>{r.storage_free_kg} kg</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="font-display font-bold text-forest dark:text-cream mb-3">Estimation disclosure</h3>
        <dl className="text-sm space-y-2">
          {FACTOR_DISCLOSURE.map(([k, v]) => (
            <div key={k} className="flex gap-3">
              <dt className="w-16 shrink-0 font-semibold">{k}</dt>
              <dd className="text-charcoal-soft/85 dark:text-sage/75 leading-relaxed">{v}</dd>
            </div>
          ))}
        </dl>
        <p className="text-[11px] text-charcoal-soft/70 mt-3">{a.disclaimer}</p>
      </div>
    </div>
  );
}
