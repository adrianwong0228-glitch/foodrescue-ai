import { Link } from "react-router-dom";

export default function Landing() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-6 text-center">
      <p className="badge bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300 mb-4">
        Arbiter Hacks V1 — Rethinking Waste Track
      </p>
      <h1 className="text-5xl font-bold tracking-tight mb-4 max-w-3xl">
        Rescue surplus food.{" "}
        <span className="text-emerald-600">Predict it. Match it. Move it.</span>
      </h1>
      <p className="text-neutral-500 dark:text-neutral-400 max-w-2xl mb-8 leading-relaxed">
        FoodRescue AI predicts restaurant and supermarket food surplus, matches it
        with charities and shelters using a explainable scoring engine, optimises
        collection routes, and simulates disruptions before they happen.
        All demo data is synthetic (fictional city of Fairview).
      </p>
      <div className="flex gap-3 mb-14">
        <Link to="/dashboard" className="btn">Open the dashboard →</Link>
        <Link to="/assistant" className="btn-secondary">Ask the AI assistant</Link>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-4xl text-left">
        {[
          ["🔮 Predictive", "Gradient-boosted surplus forecasts, honestly evaluated against a baseline on a chronological split."],
          ["🤝 Explainable matching", "Every recommendation shows its score breakdown, reasons, constraints and safety flags."],
          ["🚚 Route & simulate", "Capacity-aware vehicle routing plus a what-if simulator that recomputes everything live."],
        ].map(([t, d]) => (
          <div key={t} className="card p-5">
            <h3 className="font-semibold mb-1">{t}</h3>
            <p className="text-sm text-neutral-500 dark:text-neutral-400 leading-relaxed">{d}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
