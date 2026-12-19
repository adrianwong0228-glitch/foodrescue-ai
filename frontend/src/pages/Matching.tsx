import { useState } from "react";
import { get, post, type Donation, type Recommendation, type Allocation, type CompareResult, type ExecuteResult, type Alternative } from "../api";
import { Loading, ErrorBox, Empty, PageHeader, useFetch } from "../components/ui";

const CAT_IMG: Record<string, string> = {
  bakery: "/img/cat-bakery.jpg", produce: "/img/cat-produce.jpg",
  dairy: "/img/cat-dairy.jpg", prepared_meals: "/img/cat-prepared.jpg",
  frozen: "/img/cat-frozen.jpg", packaged: "/img/cat-packaged.jpg",
};

function FactorBar({ factors, gold = false }: { factors: Record<string, number>; gold?: boolean }) {
  const labels: Record<string, string> = {
    quantity: "Quantity", category: "Category", distance: "Distance",
    shelf_life: "Shelf life", capacity: "Capacity",
  };
  return (
    <div className="space-y-1 mt-2">
      {Object.entries(factors).map(([k, v]) => (
        <div key={k} className="flex items-center gap-2 text-xs">
          <span className="w-20 text-charcoal-soft/85">{labels[k] ?? k}</span>
          <div className="flex-1 h-1.5 bg-cream-deep dark:bg-forest-soft/40 rounded-full overflow-hidden">
            <div className={`factor-fill ${gold ? "gold" : ""}`} style={{ width: `${v * 100}%` }} />
          </div>
          <span className="w-8 text-right text-charcoal-soft/70">{Math.round(v * 100)}</span>
        </div>
      ))}
    </div>
  );
}

export default function Matching() {
  const { data: donations, loading, error, reload } = useFetch<Donation[]>(() => get("/donations"));
  const [sel, setSel] = useState<number | null>(null);
  const [recs, setRecs] = useState<Recommendation[] | null>(null);
  const [alternatives, setAlternatives] = useState<Alternative[] | null>(null);
  const [recsLoading, setRecsLoading] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [globalResult, setGlobalResult] = useState<Allocation[] | null>(null);
  const [globalBusy, setGlobalBusy] = useState(false);
  const [compare, setCompare] = useState<CompareResult | null>(null);
  const [compareBusy, setCompareBusy] = useState(false);
  const [execBusy, setExecBusy] = useState(false);
  const [execResult, setExecResult] = useState<ExecuteResult | null>(null);
  const [acceptQty, setAcceptQty] = useState<number>(1);

  const open = donations?.filter((d) => d.remaining_kg > 0) ?? [];

  async function recommend(id: number) {
    setSel(id); setRecsLoading(true); setMsg(null); setRecs(null);
    try {
      const r = await get<{ recommendations: Recommendation[]; alternatives?: Alternative[] }>(`/matching/recommend/${id}`);
      setRecs(r.recommendations);
      setAlternatives(r.alternatives ?? []);
    } catch (e: any) { setMsg(e.message); }
    setRecsLoading(false);
  }

  async function accept(rec: Recommendation, qty: number) {
    if (!sel) return;
    setMsg(null);
    try {
      await post("/matching/accept", {
        donation_id: sel, recipient_id: rec.recipient.id,
        quantity_kg: qty,
      });
      setMsg(`✅ Accepted ${qty} kg for ${rec.recipient.name}.`);
      reload();
    } catch (e: any) { setMsg(`⛔ ${e.message}`); }
  }

  async function flagForReview(rec: Recommendation) {
    if (!sel) return;
    try {
      await post("/matching/review", {
        donation_id: sel, recipient_id: rec.recipient.id,
        reason: "flagged from matching UI",
      });
      setMsg(`🚩 ${rec.recipient.name} flagged for manual review.`);
    } catch (e: any) { setMsg(e.message); }
  }

  async function runGlobal() {
    setMsg(null); setGlobalBusy(true);
    try {
      const r = await post<{ allocations: Allocation[] }>("/matching/global", {});
      setGlobalResult(r.allocations);
      setMsg(`✅ Global assignment complete: ${r.allocations.length} pairs.`);
    } catch (e: any) { setMsg(`⛔ ${e.message}`); }
    setGlobalBusy(false);
  }

  async function runCompare() {
    setMsg(null); setCompareBusy(true); setCompare(null); setExecResult(null);
    try {
      setCompare(await post<CompareResult>("/optimisation/compare", {}));
    } catch (e: any) { setMsg(`⛔ ${e.message}`); }
    setCompareBusy(false);
  }

  async function executePlan() {
    if (!compare) return;
    setMsg(null); setExecBusy(true);
    try {
      const r = await post<ExecuteResult>("/plan/execute", {
        items: compare.optimised.allocations.map((a) => ({
          donation_id: a.donation_id, recipient_id: a.recipient_id,
          quantity_kg: a.quantity_kg,
        })),
      });
      setExecResult(r);
      setMsg(`✅ Plan executed: ${r.executed_count} committed, ${r.skipped_count} skipped by re-validation.`);
      reload();
    } catch (e: any) { setMsg(`⛔ ${e.message}`); }
    setExecBusy(false);
  }

  return (
    <div className="p-8 max-w-6xl">
      <PageHeader title="Intelligent Matching" subtitle="Explainable recommendations with food-safety flags. Nothing unsafe is auto-approved.">
        <button onClick={runGlobal} className="btn text-sm" disabled={globalBusy}>
          {globalBusy ? "Assigning…" : "Run global assignment"}
        </button>
        <button onClick={runCompare} className="btn-secondary text-sm" disabled={compareBusy}>
          {compareBusy ? "Solving…" : "Greedy vs Solver ⚖️"}
        </button>
      </PageHeader>

      {msg && <div className="card p-3 mb-4 text-sm">{msg}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div>
          <h3 className="text-sm font-semibold mb-3 text-charcoal-soft/85">Open donations</h3>
          {loading ? <Loading /> : error ? <ErrorBox message={error} onRetry={reload} />
            : open.length === 0 ? <Empty text="No open donations." /> : (
            <div className="space-y-2 max-h-[70vh] overflow-y-auto pr-1">
              {open.map((d) => (
                <button key={d.id} onClick={() => recommend(d.id)}
                  className={`card p-3 w-full text-left text-sm flex gap-3 items-center transition-colors ${
                    sel === d.id ? "border-forest ring-1 ring-forest" : "hover:border-sage"}`}>
                  <img src={CAT_IMG[d.category]} alt="" className="w-12 h-12 rounded-md object-cover shrink-0" />
                  <div className="min-w-0">
                    <p className="font-semibold text-forest dark:text-cream">{d.title}</p>
                    <p className="text-xs text-charcoal-soft/75 mt-0.5">
                      #{d.id} · {d.remaining_kg} kg{d.needs_cold_chain && " · ❄️"}
                    </p>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-2">
          <h3 className="text-sm font-semibold mb-3 text-charcoal-soft/85">
            Recommendations {sel !== null && <span className="text-forest">for donation #{sel}</span>}
          </h3>
          {recsLoading ? <Loading /> : !recs ? <Empty text="Select a donation to see ranked, explainable recommendations." /> : (
            <div className="space-y-3 max-h-[70vh] overflow-y-auto pr-1">
              {recs.map((rec) => {
                const blocked = rec.manual_review_required || rec.unmatched_reason;
                return (
                  <div key={rec.recipient.id} className={`card p-4 ${blocked ? "opacity-90" : ""}`}>
                    <div className="flex items-start justify-between gap-3 flex-wrap">
                      <div>
                        <p className="font-semibold">{rec.recipient.name}
                          {rec.recipient.cold_chain && " ❄️"}</p>
                        <p className="text-xs text-charcoal-soft/70">{rec.recipient.org_type}
                          {rec.distance_km !== undefined && ` · ${rec.distance_km} km (est.)`}</p>
                      </div>
                      <div className="score-ring shrink-0">
                        <svg width="84" height="84">
                          <circle className="track" cx="42" cy="42" r="36" />
                          {!blocked && (
                            <circle className="fill" cx="42" cy="42" r="36"
                              strokeDasharray={`${2 * Math.PI * 36}`}
                              strokeDashoffset={`${2 * Math.PI * 36 * (1 - rec.score / 100)}`} />
                          )}
                        </svg>
                        <div className="value">
                          <span className={`kpi-value text-2xl ${blocked ? "text-charcoal-soft/60" : "text-forest dark:text-gold"}`}>
                            {rec.unmatched_reason ? "—" : rec.score}
                          </span>
                          <span className="text-[9px] font-bold uppercase tracking-wider text-charcoal-soft/70">score</span>
                        </div>
                      </div>
                    </div>

                    {rec.summary && (
                      <p className="text-sm text-charcoal-soft dark:text-sage/85 mt-2 leading-relaxed">{rec.summary}</p>
                    )}
                    {rec.unmatched_reason && (
                      <p className="text-xs text-amber-600 mt-2">⚠️ {rec.unmatched_reason}</p>
                    )}
                    {rec.factors && (
                      <div className="mt-3">
                        <div className="factor-track"><div className="factor-fill gold" style={{ width: "100%" }} /></div>
                        <FactorBar factors={rec.factors} gold={rec === recs?.[0]} />
                      </div>
                    )}

                    {rec.reasons?.length ? (
                      <ul className="text-xs mt-2 space-y-0.5">
                        {rec.reasons.map((r, i) => <li key={i} className="text-forest dark:text-sage">✓ {r}</li>)}
                      </ul>
                    ) : null}
                    {rec.constraints?.length ? (
                      <ul className="text-xs mt-1 space-y-0.5">
                        {rec.constraints.map((r, i) => <li key={i} className="text-amber-600">△ {r}</li>)}
                      </ul>
                    ) : null}
                    {rec.flags?.length ? (
                      <ul className="text-xs mt-1 space-y-0.5">
                        {rec.flags.map((r, i) => <li key={i} className="text-red-600 font-medium">🚩 {r}</li>)}
                      </ul>
                    ) : null}

                    <div className="flex gap-2 mt-3 items-center flex-wrap">
                      <input
                        type="number" min={0.1} step={0.1}
                        value={acceptQty}
                        onChange={(e) => setAcceptQty(Number(e.target.value))}
                        className="input w-24 text-xs py-1.5"
                        aria-label="Quantity to accept (kg)"
                      />
                      <button className="btn text-xs" disabled={!!blocked || acceptQty <= 0}
                        onClick={() => accept(rec, acceptQty)}>
                        Accept kg
                      </button>
                      <button
                        className="btn-secondary text-xs"
                        disabled={!!blocked}
                        onClick={() => { const q = sel ? (donations?.find(d => d.id === sel)?.remaining_kg ?? 1) : 1; setAcceptQty(Math.min(q, 2000)); }}
                        title="Set quantity to the donation's full remaining amount"
                      >
                        Max
                      </button>
                      <button className="btn-secondary text-xs" onClick={() => flagForReview(rec)}>
                        Flag for manual review
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {alternatives && alternatives.length > 0 && (
            <div className="card p-4 mt-3">
              <p className="text-sm font-bold text-forest dark:text-cream">Other feasible recipients</p>
              <p className="text-xs text-charcoal-soft/75 mb-2">Next-best unflagged recommendations if the top choice declines.</p>
              <div className="flex flex-wrap gap-2">
                {alternatives.map((a) => (
                  <span key={a.recipient.id} className="badge bg-sage/25 text-forest dark:text-sage">
                    {a.recipient.name} · {a.score}/100 · {a.distance_km} km
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {compareBusy && <div className="card p-5 mt-6 text-sm text-charcoal-soft/70">Solving LP with HiGHS…</div>}

      {compare && (
        <div className="card p-5 mt-6">
          <h3 className="font-semibold text-sm mb-1">
            Greedy vs HiGHS Solver — live comparison on identical synthetic data
            {compare.optimised.is_proven_optimal && (
              <span className="badge bg-emerald-100 text-forest ml-2"
                title="The solver proves optimality of this objective function, not maximum possible food rescue">
                objective proven optimal ✅
              </span>
            )}
          </h3>
          <p className="text-[11px] text-charcoal-soft/70 mb-3">
            open surplus: {compare.open_surplus_kg} kg · both engines use identical inputs and hard
            constraints; improvement figures are on synthetic demo data, not real operations · {compare.note}
          </p>
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr><th>Engine</th><th>Rescued kg</th><th>Avg score</th><th>Unmatched kg</th><th>Compute time</th></tr>
              </thead>
              <tbody>
                <tr>
                  <td className="font-medium">{compare.greedy.engine}</td>
                  <td>{compare.greedy.total_assigned_kg}</td>
                  <td>{compare.greedy.avg_score}</td>
                  <td>{compare.greedy.unmatched_kg}</td>
                  <td>{compare.greedy.compute_time_ms} ms</td>
                </tr>
                <tr className="bg-sage/20/50 dark:bg-emerald-900/10">
                  <td className="font-medium">{compare.optimised.engine} {compare.optimised.is_proven_optimal ? "✅" : "⚠️"}</td>
                  <td className="font-semibold text-forest dark:text-sage">{compare.optimised.total_assigned_kg}</td>
                  <td>{compare.optimised.avg_score}</td>
                  <td>{compare.optimised.unmatched_kg}</td>
                  <td>{compare.optimised.compute_time_ms} ms</td>
                </tr>
              </tbody>
            </table>
          </div>
          {compare.optimised.objective_note && (
            <p className="text-[11px] text-charcoal-soft/70 mt-2">objective: {compare.optimised.objective_note}</p>
          )}
          <div className="flex items-center gap-2 mt-3">
            <button
              className="btn text-xs"
              disabled={execBusy || compare.optimised.allocations.length === 0}
              onClick={executePlan}
              title="Commit the solver's allocations with full constraint re-validation (duplicates, storage, demand, safety)"
            >
              {execBusy ? "Executing…" : `▶ Execute optimiser plan (${compare.optimised.allocations.length} pairs, ${compare.optimised.total_assigned_kg} kg)`}
            </button>
            <span className="text-[11px] text-charcoal-soft/70">
              re-validates capacity, demand, stock and food safety at execution time
            </span>
          </div>
          {execResult && (
            <div className="mt-3 text-xs">
              <p className={execResult.skipped_count === 0 ? "text-forest" : "text-amber-600"}>
                ✅ executed {execResult.executed_count} pairs ({execResult.executed_kg} kg,
                 ~{execResult.meals_equivalent_estimate} meals est.) ·
                 ⚠️ skipped {execResult.skipped_count} (re-validated as unsafe/invalid)
                <span className="text-charcoal-soft/70"> — synthetic data, demo factors</span>
              </p>
              {execResult.items.filter((x: any) => x.status === "skipped").map((x: any, i: number) => (
                <p key={i} className="text-charcoal-soft/85">· pair #{x.donation_id}→#{x.recipient_id}: {x.reason}</p>
              ))}
            </div>
          )}
        </div>
      )}

      {globalResult && (
        <div className="card p-5 mt-6">
          <h3 className="font-semibold text-sm mb-3">Latest global assignment result</h3>
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead><tr><th>Donation</th><th>Recipient</th><th>kg</th><th>Score</th><th>Distance (est.)</th><th>Reasons</th></tr></thead>
              <tbody>
                {globalResult.map((a, i) => (
                  <tr key={i}>
                    <td>#{a.donation_id} {a.donation}</td><td>{a.recipient}</td>
                    <td>{a.quantity_kg}</td><td>{a.score}</td><td>{a.distance_km} km</td>
                    <td className="text-xs text-charcoal-soft/85">{a.reasons.join("; ") || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
