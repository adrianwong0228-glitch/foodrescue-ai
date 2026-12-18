import { useEffect, useState } from "react";
import { Routes, Route, NavLink, Navigate } from "react-router-dom";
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

const NAV = [
  { to: "/dashboard", label: "Dashboard", icon: "📊" },
  { to: "/surplus", label: "Surplus Food", icon: "🥗" },
  { to: "/recipients", label: "Recipients", icon: "🏠" },
  { to: "/predictions", label: "AI Predictions", icon: "🔮" },
  { to: "/matching", label: "Matching", icon: "🤝" },
  { to: "/routing", label: "Routes", icon: "🚚" },
  { to: "/whatif", label: "What-If", icon: "🧪" },
  { to: "/impact", label: "Impact", icon: "🌍" },
  { to: "/assistant", label: "AI Assistant", icon: "💬" },
];

export default function App() {
  const [dark, setDark] = useState(
    () => localStorage.getItem("fr-theme") === "dark"
  );
  const [resetState, setResetState] = useState<"idle" | "busy" | "done" | "error">("idle");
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
      <aside className="w-56 shrink-0 border-r border-neutral-200 dark:border-neutral-800 bg-white dark:bg-neutral-900 flex flex-col max-md:hidden">
        <div className="px-5 py-5">
          <span className="text-lg font-bold text-emerald-600">🥬 FoodRescue AI</span>
          <p className="text-[10px] text-neutral-400 mt-0.5">synthetic demo data</p>
        </div>
        <nav className="flex-1 px-3 space-y-1">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-emerald-50 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-300"
                    : "text-neutral-600 dark:text-neutral-400 hover:bg-neutral-100 dark:hover:bg-neutral-800"
                }`
              }
            >
              <span>{n.icon}</span> {n.label}
            </NavLink>
          ))}
        </nav>
        <button
          onClick={resetDemo}
          disabled={resetState === "busy"}
          className={`m-3 mt-0 btn-secondary justify-center text-sm ${
            resetState === "done" ? "!bg-emerald-600 !text-white" :
            resetState === "error" ? "!bg-red-600 !text-white" : ""}`}
          title="Reset to the seeded Fairview demo dataset"
        >
          {resetState === "busy" ? "Resetting…" :
           resetState === "done" ? "✅ Reset done" :
           resetState === "error" ? "⛔ Reset failed" : "🔄 Demo reset"}
        </button>
        <button
          onClick={() => setDark(!dark)}
          className="m-3 btn-secondary justify-center text-sm"
        >
          {dark ? "☀️ Light mode" : "🌙 Dark mode"}
        </button>
      </aside>

      <main className="flex-1 min-w-0">
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/surplus" element={<Surplus />} />
          <Route path="/recipients" element={<Recipients />} />
          <Route path="/predictions" element={<Predictions />} />
          <Route path="/matching" element={<Matching />} />
          <Route path="/routing" element={<Routing />} />
          <Route path="/whatif" element={<WhatIf />} />
          <Route path="/impact" element={<Impact />} />
          <Route path="/assistant" element={<Assistant />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
