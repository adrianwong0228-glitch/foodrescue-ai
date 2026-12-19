import { get, type Organization } from "../api";
import { Loading, ErrorBox, PageHeader, useFetch } from "../components/ui";

export default function Recipients() {
  const { data, error, loading, reload } = useFetch<Organization[]>(() => get("/recipients"));

  return (
    <div className="p-8 max-w-6xl">
      <PageHeader title="Recipient Management" subtitle="Charities, shelters and food banks registered on the platform." />
      {loading ? <Loading /> : error ? <ErrorBox message={error} onRetry={reload} /> : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {data?.map((r) => {
            const free = (r.storage_capacity_kg ?? 0) - (r.storage_used_kg ?? 0);
            const pct = r.storage_capacity_kg
              ? Math.round(((r.storage_used_kg ?? 0) / r.storage_capacity_kg) * 100) : 0;
            return (
              <div key={r.id} className="card p-5">
                <div className="flex items-start justify-between mb-2">
                  <h3 className="font-semibold">{r.name}</h3>
                  <span className="badge bg-cream-deep text-charcoal-soft dark:bg-forest-soft/40 dark:text-charcoal-soft/60">
                    {r.org_type}
                  </span>
                </div>
                <p className="text-xs text-charcoal-soft/70 mb-3">{r.is_synthetic ? "synthetic demo org" : "user-registered"}</p>
                <div className="text-sm space-y-1.5">
                  <p className="flex justify-between"><span className="text-charcoal-soft/85">Weekly demand</span><span className="font-medium">{r.demand_kg_week} kg</span></p>
                  <p className="flex justify-between"><span className="text-charcoal-soft/85">Storage free</span><span className="font-medium">{free} kg</span></p>
                  <p className="flex justify-between"><span className="text-charcoal-soft/85">Cold chain</span><span className="font-medium">{r.cold_chain ? "❄️ yes" : "no"}</span></p>
                  <p className="flex justify-between"><span className="text-charcoal-soft/85">Status</span>
                    <span className={`font-medium ${r.is_active ? "text-forest" : "text-red-500"}`}>
                      {r.is_active ? "active" : "inactive"}</span></p>
                </div>
                <div className="mt-3">
                  <div className="h-2 rounded-full bg-cream-deep dark:bg-forest-soft/40 overflow-hidden">
                    <div className="h-full bg-sage" style={{ width: `${Math.min(pct, 100)}%` }} />
                  </div>
                  <p className="text-[11px] text-charcoal-soft/70 mt-1">storage {pct}% used</p>
                </div>
                {r.needs && r.needs.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1">
                    {r.needs.map((n, i) => (
                      <span key={i} className="badge bg-sky-100 text-sky-700 dark:bg-sky-900/40 dark:text-sky-300">
                        {n.category}: {n.demand_kg} kg
                      </span>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
