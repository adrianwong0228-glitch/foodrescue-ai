import { get, type ImpactSummary } from "../api";
import { Kpi, Loading, ErrorBox, PageHeader, useFetch } from "../components/ui";
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from "recharts";

const FACTOR_DISCLOSURE = [
  ["Meals", "DEMO ASSUMPTION: 1 meal ≈ 0.45 kg food — a common food-bank planning convention (Feeding America publishes ~1.2 lb ≈ 0.54 kg/meal). Not an audited or agency-verified figure."],
  ["CO₂e", "DEMO ASSUMPTION: ≈ 2.5 kg CO2e per kg food avoided — order-of-magnitude figure consistent with published food-waste LCA ranges (~1–4+ kg/kg by food type). Not attributed to or verified by any agency."],
  ["Data", "All underlying records are synthetic demo data for the fictional city of Fairview. Any improvement percentages (e.g. solver vs greedy) are measured on synthetic scenarios, not real-world operations."],
];

export default function Impact() {
  const { data, error, loading, reload } = useFetch<ImpactSummary>(() => get("/impact/summary"));

  if (loading) return <div className="p-8"><Loading /></div>;
  if (error) return <div className="p-8"><ErrorBox message={error} onRetry={reload} /></div>;
  if (!data) return null;

  const pipeline = [
    { name: "Accepted", value: data.assignments_accepted, color: "#059669" },
    { name: "Recommended", value: data.assignments_recommended, color: "#0ea5e9" },
    { name: "Flagged review", value: data.assignments_flagged_review, color: "#ef4444" },
  ].filter((x) => x.value > 0);

  return (
    <div className="p-8 max-w-6xl">
      <PageHeader title="Impact Analytics" subtitle="All derived figures are clearly-labelled estimates — see disclosure below." >
        <button onClick={reload} className="btn-secondary text-sm">↻ Refresh</button>
      </PageHeader>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <Kpi label="Food rescued" value={`${data.rescued_kg} kg`} />
        <Kpi label="Meals (est.)" value={data.meals_equivalent_estimate} tone="blue" />
        <Kpi label="CO₂e avoided (est.)" value={`${data.co2e_kg_avoided_estimate} kg`} tone="blue" />
        <Kpi label="Open surplus" value={`${data.open_surplus_kg} kg`} tone="amber" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="card p-5">
          <h3 className="font-semibold text-sm mb-4">Assignment pipeline</h3>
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
          <h3 className="font-semibold text-sm mb-4">Efficiency</h3>
          <div className="space-y-4 text-sm">
            {[
              ["Completion rate", data.completion_rate],
              ["Match efficiency", data.match_efficiency],
            ].map(([label, v]) => (
              <div key={String(label)}>
                <div className="flex justify-between mb-1">
                  <span className="text-charcoal-soft/85">{label}</span>
                  <span className="font-semibold">{Math.round(Number(v) * 100)}%</span>
                </div>
                <div className="h-2 rounded-full bg-cream-deep dark:bg-forest-soft/40 overflow-hidden">
                  <div className="h-full bg-sage rounded-full" style={{ width: `${Number(v) * 100}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="font-semibold text-sm mb-3">Estimation disclosure</h3>
        <dl className="text-sm space-y-2">
          {FACTOR_DISCLOSURE.map(([k, v]) => (
            <div key={k} className="flex gap-3">
              <dt className="w-16 shrink-0 font-semibold">{k}</dt>
              <dd className="text-charcoal-soft/85 dark:text-charcoal-soft/70 leading-relaxed">{v}</dd>
            </div>
          ))}
        </dl>
      </div>
    </div>
  );
}
