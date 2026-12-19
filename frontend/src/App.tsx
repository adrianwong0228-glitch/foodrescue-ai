import { useEffect, useState } from "react";
import { Routes, Route, NavLink, Navigate, useLocation } from "react-router-dom";
import {
  LayoutDashboard, Carrot, Building2, TrendingUp, Handshake, Truck,
  FlaskConical, Globe2, MessageSquareText, Map as MapIcon,
} from "lucide-react";
import { post } from "./api";
import Landing from "./pages/Landing";
import Dashboard from "./pages/Dashboard";
import Surplus from "./pages/Surplus";
import Recipients from "./pages/Recipients";
import Predictions from "./pages/Predictions";
import Matching from "./pages/Matching";
import Routing from "./pages/Routing";
import WhatIf from "./pages/WhatIf";
import Impact from "./pages/Impact";
import Assistant from "./pages/Assistant";
import NetworkMap from "./pages/NetworkMap";

const NAV = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/surplus", label: "Surplus Food", icon: Carrot },
  { to: "/recipients", label: "Recipients", icon: Building2 },
  { to: "/predictions", label: "AI Predictions", icon: TrendingUp },
  { to: "/matching", label: "Matching", icon: Handshake },
  { to: "/routing", label: "Routes", icon: Truck },
  { to: "/map", label: "Network Map", icon: MapIcon },
  { to: "/whatif", label: "What-If", icon: FlaskConical },
  { to: "/impact", label: "Impact", icon: Globe2 },
  { to: "/assistant", label: "AI Assistant", icon: MessageSquareText },
];

export default function App() {
  const [dark, setDark] = useState(() => localStorage.getItem("fr-theme") === "dark");
  const [resetState, setResetState] = useState<"idle" | "busy" | "done" | "error">("idle");
  const location = useLocation();

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("fr-theme", dark ? "dark" : "light");
  }, [dark]);

  async function resetDemo() {
    setResetState("busy");
    try {
      await post("/demo/reset", {});
      setResetState("done");
      setTimeout(() => window.location.reload(), 600);
    } catch {
      setResetState("error");
      setTimeout(() => setResetState("idle"), 2500);
    }
  }

  return (
    <div className="min-h-screen flex">
      {/* Landing renders standalone (top nav, no sidebar) */}
      {location.pathname === "/" ? (
        <main className="flex-1 min-w-0 page-enter">
          <Routes>
            <Route path="/" element={<Landing />} />
          </Routes>
        </main>
      ) : (
        <>
          <aside className="w-60 shrink-0 bg-forest text-cream flex flex-col max-md:hidden sticky top-0 h-screen">
            <div className="px-6 pt-7 pb-6">
              <p className="font-display text-xl font-bold text-white leading-tight">
                FoodRescue<span className="text-gold"> AI</span>
              </p>
              <p className="text-[10px] mt-1 text-sage/70 uppercase tracking-[0.14em]">
                Synthetic demo data
              </p>
            </div>
            <nav className="flex-1 px-3 space-y-0.5">
              {NAV.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-2.5 rounded-lg text-[13px] font-semibold transition-colors ${
                      isActive
                        ? "bg-cream text-forest"
                        : "text-sage/85 hover:text-white hover:bg-forest-soft/60"
                    }`
                  }
                >
                  <Icon size={17} strokeWidth={2.1} />
                  {label}
                </NavLink>
              ))}
            </nav>
            <div className="px-3 pb-4 space-y-2">
              <button
                onClick={resetDemo}
                disabled={resetState === "busy"}
                className="w-full text-left px-3 py-2 rounded-lg text-[13px] font-semibold text-sage/80 hover:text-white hover:bg-forest-soft/60 transition-colors disabled:opacity-50"
                title="Reset to the seeded Fairview demo dataset"
              >
                {resetState === "busy" ? "Resetting…" :
                 resetState === "done" ? "Reset done ✓" :
                 resetState === "error" ? "Reset failed" : "Reset demo data"}
              </button>
              <button
                onClick={() => setDark(!dark)}
                className="w-full text-left px-3 py-2 rounded-lg text-[13px] font-semibold text-sage/80 hover:text-white hover:bg-forest-soft/60 transition-colors"
              >
                {dark ? "Light mode" : "Dark mode"}
              </button>
              <p className="px-3 pt-2 text-[10px] text-sage/50 leading-relaxed">
                Arbiter Hacks V1 · Rethinking Waste
              </p>
            </div>
          </aside>

          <main key={location.pathname} className="flex-1 min-w-0 page-enter">
            <Routes>
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/surplus" element={<Surplus />} />
              <Route path="/recipients" element={<Recipients />} />
              <Route path="/predictions" element={<Predictions />} />
              <Route path="/matching" element={<Matching />} />
              <Route path="/routing" element={<Routing />} />
              <Route path="/map" element={<NetworkMap />} />
              <Route path="/whatif" element={<WhatIf />} />
              <Route path="/impact" element={<Impact />} />
              <Route path="/assistant" element={<Assistant />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
        </>
      )}
    </div>
  );
}
