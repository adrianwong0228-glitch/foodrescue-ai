import { useEffect, useState, type ReactNode } from "react";

export function Kpi({ label, value, sub, tone = "forest" }: {
  label: string; value: string | number; sub?: string; tone?: string;
}) {
  const tones: Record<string, string> = {
    forest: "text-forest dark:text-sage",
    gold: "text-gold-deep dark:text-gold",
    blue: "text-sky-700 dark:text-sky-400",
    red: "text-red-700 dark:text-red-400",
  };
  return (
    <div className="card p-5">
      <p className="text-[11px] font-bold uppercase tracking-[0.08em] text-charcoal-soft/80 dark:text-sage/70">{label}</p>
      <p className={`kpi-value text-3xl mt-2 ${tones[tone]}`}>{value}</p>
      {sub && <p className="text-xs text-charcoal-soft/75 dark:text-sage/65 mt-1.5">{sub}</p>}
    </div>
  );
}

export function PageHeader({ title, subtitle, children }: {
  title: string; subtitle?: string; children?: ReactNode;
}) {
  return (
    <div className="flex items-start justify-between gap-4 flex-wrap mb-8">
      <div>
        <h1 className="font-display text-3xl font-bold text-forest dark:text-cream">{title}</h1>
        {subtitle && <p className="text-sm text-charcoal-soft dark:text-sage/80 mt-1.5">{subtitle}</p>}
      </div>
      {children && <div className="flex gap-2 items-center">{children}</div>}
    </div>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`skeleton ${className}`} />;
}

export function SkeletonCards({ n = 4 }: { n?: number }) {
  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      {Array.from({ length: n }).map((_, i) => (
        <Skeleton key={i} className="h-28" />
      ))}
    </div>
  );
}

export function Loading({ label = "Loading live data…" }: { label?: string }) {
  return (
    <div className="space-y-4">
      <SkeletonCards />
      <Skeleton className="h-64" />
      <p className="text-xs text-charcoal-soft/60 dark:text-sage/50">{label}</p>
    </div>
  );
}

export function ErrorBox({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="card p-6 border-red-300 dark:border-red-800 bg-red-50 dark:bg-red-950/30">
      <p className="text-red-700 dark:text-red-300 text-sm font-medium">{message}</p>
      {onRetry && <button onClick={onRetry} className="btn-secondary mt-3 text-sm">Retry</button>}
    </div>
  );
}

export function Empty({ text }: { text: string }) {
  return <div className="card p-12 text-center text-sm text-charcoal-soft/70 dark:text-sage/60">{text}</div>;
}

export function useFetch<T>(fn: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let alive = true;
    setLoading(true);
    fn().then((d) => alive && (setData(d), setError(null)))
      .catch((e) => alive && setError(String(e.message || e)))
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);
  return { data, error, loading, reload: () => setTick((t) => t + 1) };
}
