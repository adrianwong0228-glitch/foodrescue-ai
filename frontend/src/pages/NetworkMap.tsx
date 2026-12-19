import { useEffect, useMemo, useState } from "react";
import { MapContainer, TileLayer, CircleMarker, Polyline, Tooltip, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { AlertTriangle } from "lucide-react";
import { get } from "../api";
import { ErrorBox, PageHeader, useFetch } from "../components/ui";

interface NetworkData {
  markers: any[];
  routes: any[];
  map_attribution: string;
  distance_note: string;
  disclaimer: string;
}

// fit bounds to all markers on first load
function FitBounds({ points }: { points: [number, number][] }) {
  const map = useMap();
  useEffect(() => {
    if (points.length > 1) {
      map.fitBounds(points, { padding: [40, 40] });
    } else if (points.length === 1) {
      map.setView(points[0], 14);
    }
  }, [points, map]);
  return null;
}

export default function NetworkMap() {
  const { data, error, loading, reload } = useFetch<NetworkData>(() => get("/map/network"));
  const [tileError, setTileError] = useState(false);
  const [showRoutes, setShowRoutes] = useState(true);

  const donors = useMemo(() => data?.markers.filter((m) => m.kind === "donor") ?? [], [data]);
  const recipients = useMemo(() => data?.markers.filter((m) => m.kind === "recipient") ?? [], [data]);
  const points = useMemo<[number, number][]>(
    () => (data ? data.markers.map((m) => [m.lat, m.lng] as [number, number]) : []),
    [data]);

  return (
    <div className="p-8 max-w-6xl">
      <PageHeader
        title="Food Rescue Network Map"
        subtitle="Donor surplus, recipient capacity and estimated collection routes — all locations are synthetic demo data."
      >
        <label className="flex items-center gap-2 text-sm font-medium">
          <input type="checkbox" checked={showRoutes} onChange={(e) => setShowRoutes(e.target.checked)} />
          Show estimated routes
        </label>
        <button onClick={reload} className="btn-secondary text-sm">↻ Refresh</button>
      </PageHeader>

      {loading && (
        <div className="card overflow-hidden">
          <div className="skeleton h-[480px] rounded-none" />
          <p className="text-xs text-charcoal-soft/70 p-4">Loading network data…</p>
        </div>
      )}
      {error && <ErrorBox message={error} onRetry={reload} />}

      {data && (
        <>
          {tileError && (
            <div className="card p-4 mb-4 flex items-center gap-3 text-sm text-red-700 dark:text-red-300 bg-red-50 dark:bg-red-950/30 border-red-300 dark:border-red-800">
              <AlertTriangle size={18} />
              Map tiles failed to load. The network data below is still available — check your connection or firewall for tile.openstreetmap.org access.
            </div>
          )}

          {/* legend */}
          <div className="card p-4 mb-4 flex flex-wrap gap-x-8 gap-y-2 text-xs items-center">
            <span className="flex items-center gap-2">
              <span className="w-3 h-3 rounded-full bg-forest inline-block" /> Donor (size = open kg)
            </span>
            <span className="flex items-center gap-2">
              <span className="w-3 h-3 rounded-full bg-gold inline-block" /> Recipient
            </span>
            <span className="flex items-center gap-2">
              <span className="w-3 h-3 rounded-full bg-red-600 inline-block" /> Urgent (&lt; 6 h)
            </span>
            <span className="flex items-center gap-2">
              <span className="w-6 h-0.5 bg-forest inline-block" /> Estimated route (allocated)
            </span>
            <span className="flex items-center gap-2">
              <span className="w-6 border-t-2 border-dashed border-charcoal-soft/70 inline-block" /> Straight-line estimate — NOT road distance
            </span>
          </div>

          <div className="card overflow-hidden">
            <MapContainer
              center={[3.145, 101.64]}
              zoom={13}
              scrollWheelZoom
              style={{ height: 480, width: "100%" }}
            >
              <TileLayer
                attribution={data.map_attribution}
                url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
                eventHandlers={{ tileerror: () => setTileError(true) }}
              />
              <FitBounds points={points} />

              {donors.map((m) => {
                const size = 10 + Math.min(m.total_open_kg / 4, 18);
                const urgent = m.urgent_count > 0;
                return (
                  <CircleMarker
                    key={m.id}
                    center={[m.lat, m.lng]}
                    radius={size}
                    pathOptions={{
                      color: urgent ? "#dc2626" : "#163d2c",
                      fillColor: urgent ? "#f97316" : "#163d2c",
                      fillOpacity: 0.85, weight: 2,
                    }}
                  >
                    <Tooltip direction="top">
                      <div className="text-xs">
                        <p className="font-bold">{m.name}</p>
                        <p className="text-charcoal-soft">Donor · {m.org_type}</p>
                        <p className="mt-1 font-semibold">{m.total_open_kg} kg open</p>
                        {m.open_donations.length === 0 && <p>No open donations</p>}
                        {m.open_donations.map((d: any) => (
                          <p key={d.donation_id} className={d.hours_left < 6 ? "text-red-600 font-semibold" : ""}>
                            {d.title} · {d.remaining_kg} kg · {d.hours_left < 1 ? "<1 h" : `${Math.round(d.hours_left)} h`} left{d.needs_cold_chain ? " ❄️" : ""}
                          </p>
                        ))}
                        {urgent && <p className="text-red-600 font-semibold mt-1">⚠️ {m.urgent_count} donation(s) expiring soon</p>}
                      </div>
                    </Tooltip>
                  </CircleMarker>
                );
              })}

              {recipients.map((m) => (
                <CircleMarker
                  key={m.id}
                  center={[m.lat, m.lng]}
                  radius={11}
                  pathOptions={{
                    color: m.is_active ? "#e0aa60" : "#9ca3af",
                    fillColor: "#e0aa60", fillOpacity: 0.9, weight: 2,
                  }}
                >
                  <Tooltip direction="top">
                    <div className="text-xs">
                      <p className="font-bold">{m.name}</p>
                      <p className="text-charcoal-soft">Recipient · {m.org_type}</p>
                      <p>Weekly demand: {m.weekly_demand_kg} kg</p>
                      <p>Storage free: {m.storage_free_kg} kg</p>
                      <p>Cold chain: {m.cold_chain ? "yes ❄️" : "no"}</p>
                      {!m.is_active && <p className="text-red-600 font-semibold">Currently inactive</p>}
                    </div>
                  </Tooltip>
                </CircleMarker>
              ))}

              {showRoutes && data.routes.map((r) => (
                <Polyline
                  key={r.assignment_id}
                  positions={[[r.donor.lat, r.donor.lng], [r.recipient.lat, r.recipient.lng]]}
                  pathOptions={{ color: "#163d2c", weight: 2, opacity: 0.6, dashArray: "4 6" }}
                >
                  <Tooltip sticky>
                    <div className="text-xs">
                      <p className="font-bold">{r.donor.name} → {r.recipient.name}</p>
                      <p>{r.quantity_kg} kg · {r.status}</p>
                      <p className="text-charcoal-soft">straight-line estimate</p>
                    </div>
                  </Tooltip>
                </Polyline>
              ))}
            </MapContainer>
          </div>

          <p className="text-[11px] text-charcoal-soft/70 mt-3">
            {data.distance_note} {data.disclaimer} Map data © OpenStreetMap contributors.
          </p>

          {/* summary cards */}
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mt-6">
            {[
              ["Donor locations", donors.length],
              ["Recipient locations", recipients.length],
              ["Estimated routes", data.routes.length],
            ].map(([label, v]) => (
              <div key={String(label)} className="card p-4">
                <p className="kpi-value text-2xl text-forest dark:text-sage">{v}</p>
                <p className="text-xs text-charcoal-soft/75 mt-1">{label}</p>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
