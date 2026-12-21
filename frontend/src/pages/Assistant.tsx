import { useRef, useState } from "react";
import { post, type AssistantAnswer } from "../api";
import { PageHeader } from "../components/ui";

const SUGGESTIONS = [
  "How much food has been allocated?",
  "What is the current waste situation?",
  "Any food safety concerns?",
  "Why was donation 1 matched?",
];

interface Msg {
  role: "user" | "ai";
  text: string;
  sources?: string[];
  details?: string | null;
  followUps?: string[];
}

export default function Assistant() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  async function ask(q: string) {
    if (!q.trim() || busy) return;
    setMsgs((m) => [...m, { role: "user", text: q }]);
    setInput(""); setBusy(true);
    try {
      const a = await post<AssistantAnswer>("/assistant/ask", { question: q });
      setMsgs((m) => [...m, {
        role: "ai", text: a.answer, sources: a.sources,
        details: (a as any).details ?? null,
        followUps: (a as any).follow_ups ?? [],
      }]);
    } catch (e: any) {
      setMsgs((m) => [...m, { role: "ai", text: `Error: ${e.message}` }]);
    }
    setBusy(false);
    setTimeout(() => boxRef.current?.scrollTo({ top: 1e9, behavior: "smooth" }), 80);
  }

  const chips = msgs.length === 0 ? SUGGESTIONS : (msgs[msgs.length - 1]?.followUps ?? SUGGESTIONS);

  return (
    <div className="p-8 max-w-3xl flex flex-col h-screen">
      <PageHeader title="AI Assistant" subtitle="Answers every question from live application data only — it cannot invent statistics." />

      <div ref={boxRef} className="flex-1 overflow-y-auto space-y-3 pb-4">
        {msgs.length === 0 && (
          <div className="card p-6 text-sm text-charcoal-soft/85 dark:text-charcoal-soft/70">
            👋 Ask me about allocated food, open surplus, match explanations, food-safety flags or
            delivery routes. I only answer from the live database — if the data isn't there, I'll say so.
          </div>
        )}
        {msgs.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`p-4 max-w-[85%] text-sm leading-relaxed rounded-[10px] ${
              m.role === "user"
                ? "bg-forest text-white dark:bg-sage dark:text-charcoal"
                : "card"
            }`}>
              <p>{m.text}</p>
              {m.details && <DetailsBlock text={m.details} />}
            </div>
          </div>
        ))}
        {busy && <p className="text-xs text-charcoal-soft/70 pl-2">thinking (querying the database)…</p>}
      </div>

      <div className="flex flex-wrap gap-2 mb-3">
        {chips.map((s) => (
          <button key={s} className="badge bg-cream-deep dark:bg-forest-soft/40 text-charcoal-soft dark:text-charcoal-soft/60 hover:bg-sage/20 dark:hover:bg-forest-soft/40 cursor-pointer border-0 px-3 py-1.5"
            onClick={() => ask(s)}>
            {s}
          </button>
        ))}
      </div>

      <div className="flex gap-2">
        <input className="input" placeholder="Ask about impact, waste, matching, safety or routing…"
          value={input} onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && ask(input)} />
        <button className="btn" disabled={busy || !input.trim()} onClick={() => ask(input)}>Send</button>
      </div>
    </div>
  );
}

function DetailsBlock({ text }: { text: string }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="mt-3 border-t border-cream-deep dark:border-forest-soft/40 pt-2">
      <button
        className="text-[11px] font-semibold text-forest dark:text-sage hover:underline bg-transparent border-0 p-0 cursor-pointer"
        onClick={() => setOpen(!open)}
      >
        {open ? "Hide details ▲" : "View details ▼"}
      </button>
      {open && <p className="text-[11px] text-charcoal-soft/80 dark:text-sage/70 mt-2 leading-relaxed">{text}</p>}
    </div>
  );
}
