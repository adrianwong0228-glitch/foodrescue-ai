import { useState } from "react";
import { del, get, post, type Donation } from "../api";
import { NumInput } from "../components/NumInput";
import { Loading, ErrorBox, Empty, PageHeader, useFetch } from "../components/ui";

const CATEGORIES = ["produce", "bakery", "dairy", "prepared_meals", "packaged", "frozen"];

const STATUS_TONE: Record<string, string> = {
  available: "bg-emerald-100 text-forest",
  partially_matched: "bg-amber-100 text-amber-700",
  fully_matched: "bg-sky-100 text-sky-700",
  flagged: "bg-red-100 text-red-700",
};

export default function Surplus() {
  const { data, error, loading, reload } = useFetch<Donation[]>(() => get("/donations"));
  const { data: donors } = useFetch<{ id: number; name: string; role: string }[]>(() => get("/organizations"));
  const [form, setForm] = useState({ title: "", category: "produce", quantity_kg: 5, expires_in_hours: 24, needs_cold_chain: false, donor_id: null as number | null });
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  async function submit() {
    setBusy(true); setFormError(null); setSuccess(null);
    try {
      const r = await post<{ id: number }>("/donations", form);
      setForm({ ...form, title: "" });
      setSuccess(`✅ Registered donation #${r.id}. Run matching to find recipients.`);
      reload();
    } catch (e: any) { setFormError(`⛔ ${e.message}`); }
    setBusy(false);
  }

  async function remove(id: number) {
    setBusy(true); setFormError(null); setSuccess(null);
    try { await del(`/donations/${id}`); setSuccess(`🗑️ Donation #${id} deleted.`); reload(); }
    catch (e: any) { setFormError(`⛔ ${e.message}`); }
    setBusy(false);
  }

  return (
    <div className="p-8 max-w-6xl">
      <PageHeader title="Surplus Food Management" subtitle="Register surplus and track its journey through the rescue pipeline." />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card p-5 space-y-3">
          <h3 className="font-semibold text-sm">Register new surplus</h3>
          <select className="input" value={form.donor_id ?? ""}
            onChange={(e) => setForm({ ...form, donor_id: e.target.value ? Number(e.target.value) : null })}>
            <option value="">Donor: first available (demo)</option>
            {donors?.filter((o) => o.role === "donor").map((o) => (
              <option key={o.id} value={o.id}>{o.name}</option>
            ))}
          </select>
          <input className="input" placeholder="Title, e.g. Vegetable crates"
            value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <select className="input" value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c.replace("_", " ")}</option>)}
          </select>
          <div className="flex gap-2">
            <label className="text-xs text-charcoal-soft/85 w-24 self-center">Quantity (kg)</label>
            <NumInput className="input" value={form.quantity_kg} min={0.1} max={2000} step={0.1}
              ariaLabel="Quantity in kg"
              onCommit={(n) => setForm({ ...form, quantity_kg: n })} />
          </div>
          <div className="flex gap-2">
            <label className="text-xs text-charcoal-soft/85 w-24 self-center">Expires in (h)</label>
            <NumInput className="input" value={form.expires_in_hours} min={0.5} max={336} step={0.5}
              ariaLabel="Expires in hours"
              onCommit={(n) => setForm({ ...form, expires_in_hours: n })} />
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.needs_cold_chain}
              onChange={(e) => setForm({ ...form, needs_cold_chain: e.target.checked })} />
            Needs cold chain ❄️
          </label>
          {formError && <p className="text-xs text-red-600">{formError}</p>}
          {success && <p className="text-xs text-forest">{success}</p>}
          <button className="btn w-full justify-center" disabled={busy || !form.title} onClick={submit}>
            {busy ? "Saving…" : "Register surplus"}
          </button>
        </div>

        <div className="lg:col-span-2">
          {loading ? <Loading /> : error ? <ErrorBox message={error} onRetry={reload} />
            : !data?.length ? <Empty text="No donations registered yet." /> : (
            <div className="card overflow-x-auto">
              <table className="table-base">
                <thead>
                  <tr><th>Item</th><th>Donor</th><th>Category</th><th>Remaining</th><th>Expires</th><th>Status</th><th /></tr>
                </thead>
                <tbody>
                  {data.map((d) => {
                    // backend returns ISO with Z (or without, in older rows) — normalise
                    const iso = d.expires_at.endsWith("Z") ? d.expires_at : d.expires_at + "Z";
                    const hrs = ((new Date(iso).getTime() - Date.now()) / 3600000);
                    return (
                      <tr key={d.id} className="hover:bg-cream dark:hover:bg-forest-soft/40/50">
                        <td className="font-medium">{d.title}</td>
                        <td className="text-charcoal-soft/85">{d.donor?.name ?? "—"}</td>
                        <td>{d.category.replace("_", " ")}{d.needs_cold_chain && " ❄️"}</td>
                        <td>{d.remaining_kg} / {d.quantity_kg} kg</td>
                        <td>
                          <span className={hrs < 2 ? "text-red-600 font-semibold" : hrs < 6 ? "text-amber-600" : "text-charcoal-soft/85"}>
                            {hrs > 0 ? `${Math.round(hrs)} h left` : "expired"}
                          </span>
                        </td>
                        <td><span className={`badge ${STATUS_TONE[d.status] ?? "bg-cream-deep text-charcoal-soft"}`}>{d.status}</span></td>
                        <td>
                          <button className="text-xs text-red-500 hover:underline disabled:opacity-40"
                            disabled={busy} onClick={() => remove(d.id)}>delete</button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
