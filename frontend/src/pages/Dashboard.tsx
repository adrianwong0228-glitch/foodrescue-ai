import { get, type ImpactSummary } from "../api";
import { Kpi, Loading, ErrorBox, PageHeader, useFetch } from "../components/ui";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";

export default function Dashboard() {
  const { data, error, loading, reload } = useFetch<ImpactSummary>(() => get("/impact/summary"));

  if (loading) return <div className="p-8"><Loading /></div>;
  if (error) return <div className="p-8"><ErrorBox message={error} onRetry={reload} /></div>;
  if (!data) return null;

  const pipeline = [
    { stage: "Open donations", kg: data.open_surplus_kg },
    { stage: "Recommended", kg: data.assignments_recommended },
    { stage: "Accepted", kg: data.assignments_accepted },
  ];

  return (
    <div className="p-8 max-w-6xl">
      <PageHeader title="Dashboard" subtitle="Live platform overview — all data is synthetic demo data.">
        <button onClick={reload} className="btn-secondary text-sm">↻ Refresh</button>
      </PageHeader>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <Kpi label="Food rescued" value={`${data.rescued_kg} kg`} sub="accepted assignments only" />
        <Kpi label="Meals (est.)" value={data.meals_equivalent_estimate} sub="0.45 kg/meal estimate" tone="blue" />
        <Kpi label="CO₂e avoided (est.)" value={`${data.co2e_kg_avoided_estimate} kg`} sub="2.5 kg/kg estimate" tone="blue" />
        <Kpi label="Flagged for review" value={data.assignments_flagged_review} sub="food-safety hold" tone="red" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h3 className="font-semibold mb-4 text-sm">Rescue pipeline (kg)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={pipeline}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
              <XAxis dataKey="stage" fontSize={12} />
              <YAxis fontSize={12} />
              <Tooltip />
              <Bar dataKey="kg" fill="#059669" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card p-5">
          <h3 className="font-semibold mb-4 text-sm">Network</h3>
          <dl className="text-sm space-y-3">
            {[
              ["Donor organisations", data.donors],
              ["Recipient organisations", data.recipients],
              ["Total donations registered", data.donations_total],
              ["Open surplus right now", `${data.open_surplus_kg} kg`],
              ["Completion rate", `${Math.round(data.completion_rate * 100)}%`],
              ["Match efficiency", `${Math.round(data.match_efficiency * 100)}%`],
            ].map(([k, v]) => (
              <div key={String(k)} className="flex justify-between border-b border-cream-deep dark:border-forest-soft/40 pb-2">
                <dt className="text-charcoal-soft/85">{k}</dt>
                <dd className="font-semibold">{v}</dd>
              </div>
            ))}
          </dl>
          <p className="text-[11px] text-charcoal-soft/70 mt-4">{data.disclaimer}</p>
        </div>
      </div>
    </div>
  );
}
