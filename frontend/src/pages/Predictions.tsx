import { get, type Prediction } from "../api";
import { Loading, ErrorBox, PageHeader, Kpi, useFetch } from "../components/ui";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";

export default function Predictions() {
  const { data, error, loading, reload } = useFetch<Prediction>(() => get("/predict"));

  if (loading) return <div className="p-8"><Loading /></div>;
  if (error) return <div className="p-8"><ErrorBox message={error} onRetry={reload} /></div>;
  if (!data?.ok) return <div className="p-8"><ErrorBox message="Prediction unavailable — not enough history." onRetry={reload} /></div>;

  const hist = data.history_weekly_totals.map((h) => ({ week: h.week.slice(5), surplus_kg: h.surplus_kg }));
  const fc = data.forecast_next_4_weeks;
  const fc_weeks = [...new Set(fc.map((f) => f.week))].map((w) => ({
    week: w.slice(5),
    predicted: Math.round(fc.filter((f) => f.week === w).reduce((s, f) => s + f.predicted_kg, 0) * 10) / 10,
  }));
  const chart = [...hist.map((h) => ({ ...h, type: "history" })),
                 ...fc_weeks.map((f) => ({ ...f, surplus_kg: f.predicted, type: "forecast" }))];

  return (
    <div className="p-8 max-w-6xl">
      <PageHeader title="AI Surplus Predictions" subtitle={data.split_note}>
        <button onClick={reload} className="btn-secondary text-sm">↻ Retrain</button>
      </PageHeader>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <Kpi label="Training records" value={data.train_records} sub="first 75% of weeks" />
        <Kpi label="Test records" value={data.test_records} sub="held-out final weeks" tone="amber" />
        <Kpi label="GB MAE" value={`${data.gradient_boosting.mae} kg`} sub={`RMSE ${data.gradient_boosting.rmse} · R² ${data.gradient_boosting.r2}`} />
        <Kpi label="Baseline MAE" value={`${data.baseline.mae} kg`} sub={`RMSE ${data.baseline.rmse} · R² ${data.baseline.r2}`} tone="blue" />
      </div>

      <div className="card p-5 mb-6">
        <h3 className="font-semibold text-sm mb-4">Weekly surplus: history (12 wks) vs forecast (next 4 wks)</h3>
        <ResponsiveContainer width="100%" height={280}>
          <AreaChart data={chart}>
            <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
            <XAxis dataKey="week" fontSize={11} />
            <YAxis fontSize={11} />
            <Tooltip formatter={(v) => [`${v} kg`, "surplus"] as [string, string]} />
            <Area dataKey="surplus_kg" stroke="#059669" fill="#059669" fillOpacity={0.15} strokeWidth={2} />
          </AreaChart>
        </ResponsiveContainer>
        <p className="text-[11px] text-charcoal-soft/70 mt-2">Forecast values are model estimates, not observations.</p>
      </div>

      <div className="card p-5 mb-6">
        <h3 className="font-semibold text-sm mb-3">Per-donor / category forecast (next 4 weeks)</h3>
        <div className="overflow-x-auto">
          <table className="table-base">
            <thead><tr><th>Week</th><th>Donor</th><th>Category</th><th>Predicted surplus</th></tr></thead>
            <tbody>
              {fc.slice(0, 12).map((f, i) => (
                <tr key={i}>
                  <td>{f.week.slice(5)}</td><td>{f.donor}</td>
                  <td>{f.category.replace("_", " ")}</td><td>{f.predicted_kg} kg</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-[11px] text-charcoal-soft/70 mt-2">Showing first 12 of {fc.length} forecast rows.</p>
      </div>

      <div className="card p-5">
        <h3 className="font-semibold text-sm mb-3">Recommendations (generated from model output)</h3>
        <ul className="text-sm space-y-2">
          {data.recommendations.map((r, i) => (
            <li key={i} className="flex gap-2"><span className="text-forest">▸</span>{r}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
