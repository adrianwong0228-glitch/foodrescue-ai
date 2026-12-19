import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  TrendingUp, Handshake, Truck, BarChart3, ArrowRight, Leaf, Wheat, Milk,
  UtensilsCrossed, Snowflake, Package,
} from "lucide-react";

const CATS = [
  { name: "Bakery", img: "/img/cat-bakery.jpg", icon: Wheat },
  { name: "Produce", img: "/img/cat-produce.jpg", icon: Leaf },
  { name: "Dairy", img: "/img/cat-dairy.jpg", icon: Milk },
  { name: "Prepared meals", img: "/img/cat-prepared.jpg", icon: UtensilsCrossed },
  { name: "Frozen", img: "/img/cat-frozen.jpg", icon: Snowflake },
  { name: "Packaged", img: "/img/cat-packaged.jpg", icon: Package },
];

const STEPS = [
  { n: "01", title: "Predict", text: "Gradient-boosted models forecast weekly surplus per donor and category before it becomes waste." },
  { n: "02", title: "Match", text: "An explainable five-factor score pairs every donation with the right recipient — reasons included." },
  { n: "03", title: "Redistribute", text: "Capacity-aware routes move food where it is needed, urgent stops first." },
  { n: "04", title: "Measure", text: "Rescued kilograms, meal equivalents and avoided emissions — every figure disclosed as an estimate." },
];

export default function Landing() {
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 12);
    window.addEventListener("scroll", on);
    return () => window.removeEventListener("scroll", on);
  }, []);

  return (
    <div className="bg-cream dark:bg-forest-deep min-h-screen">
      <header className={`sticky top-0 z-20 transition-colors ${scrolled ? "bg-cream/95 dark:bg-forest-deep/95 border-b border-cream-deep dark:border-forest-soft/40" : ""}`}>
        <div className="max-w-6xl mx-auto flex items-center justify-between px-6 py-4">
          <p className="font-display text-xl font-bold text-forest dark:text-cream">
            FoodRescue<span className="text-gold"> AI</span>
          </p>
          <div className="flex items-center gap-6">
            <a href="#process" className="hidden md:block text-sm font-semibold text-charcoal-soft hover:text-forest dark:text-sage/80 dark:hover:text-sage">How it works</a>
            <a href="#categories" className="hidden md:block text-sm font-semibold text-charcoal-soft hover:text-forest dark:text-sage/80 dark:hover:text-sage">Food types</a>
            <Link to="/dashboard" className="btn">Get started <ArrowRight size={15} /></Link>
          </div>
        </div>
      </header>

      {/* full-bleed hero */}
      <section className="grid lg:grid-cols-2 min-h-[600px] max-lg:mt-16">
        <div className="px-6 lg:pl-12 py-16 flex flex-col justify-center max-w-2xl">
          <div className="step-line w-16 mb-6" />
          <p className="badge bg-sage/25 text-forest dark:text-sage mb-6 w-fit">
            Arbiter Hacks V1 — Rethinking Waste Track
          </p>
          <h1 className="font-display font-bold text-forest dark:text-cream text-5xl xl:text-6xl leading-[1.05] tracking-tight">
            Good food deserves a&nbsp;<span className="text-gold">second chance.</span>
          </h1>
          <p className="mt-6 text-charcoal-soft dark:text-sage/85 text-lg leading-relaxed max-w-lg">
            Built for food rescue coordinators, NGOs, food banks and
            community redistribution networks. FoodRescue AI predicts
            surplus, matches it to partner organisations with explainable
            scoring, and moves it efficiently — turning would-be waste
            into meals.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Link to="/dashboard" className="btn text-base px-7 py-3.5">
              Open the platform <ArrowRight size={17} />
            </Link>
            <Link to="/assistant" className="btn-secondary text-base px-7 py-3.5">
              Ask the assistant
            </Link>
          </div>
          <p className="mt-8 text-xs text-charcoal-soft/70 dark:text-sage/60">
            All demo data is synthetic — fictional city of Fairview. Impact
            factors are disclosed demo assumptions.
          </p>
        </div>
        <div className="relative min-h-[320px] img-zoom">
          <img src="/img/hero-vegetables.jpg" alt="Fresh market vegetables"
            className="absolute inset-0 w-full h-full object-cover" />
          <div className="absolute inset-0 bg-forest/20" />
          <div className="absolute bottom-6 left-6 right-6 md:right-auto bg-cream dark:bg-forest rounded-lg px-5 py-4 shadow-lg max-w-xs">
            <p className="font-display text-2xl font-bold text-forest dark:text-cream">259.8 kg</p>
            <p className="text-xs text-charcoal-soft dark:text-sage/80 mt-0.5">
              of surplus currently open for rescue in the live demo dataset
            </p>
          </div>
        </div>
      </section>

      {/* process */}
      <section id="process" className="bg-forest text-cream py-20">
        <div className="max-w-6xl mx-auto px-6">
          <h2 className="font-display text-4xl font-bold">Your rescue network, coordinated in four steps.</h2>
          <p className="text-sage/85 mt-3 max-w-2xl">Whether you coordinate a food bank's daily intake or an NGO's city-wide redistribution, the platform handles prediction, matching and logistics so your team can focus on people.</p>
          <div className="mt-12 grid md:grid-cols-4 gap-8">
            {STEPS.map((s) => (
              <div key={s.n}>
                <div className="step-line w-full mb-5" />
                <p className="font-display text-gold text-sm font-bold tracking-widest">{s.n}</p>
                <h3 className="font-display text-2xl font-semibold mt-2">{s.title}</h3>
                <p className="text-sage/85 text-sm leading-relaxed mt-3">{s.text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* categories strip */}
      <section id="categories" className="max-w-6xl mx-auto px-6 py-20">
        <div className="flex items-end justify-between flex-wrap gap-4">
          <h2 className="font-display text-4xl font-bold text-forest dark:text-cream">
            Every kind of surplus, handled.
          </h2>
          <p className="text-sm text-charcoal-soft dark:text-sage/80 max-w-sm">
            Six food categories with category-specific handling, cold-chain
            checks and safety rules.
          </p>
        </div>
        <div className="mt-10 grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
          {CATS.map(({ name, img, icon: Icon }) => (
            <div key={name} className="card overflow-hidden group">
              <div className="aspect-[4/3] overflow-hidden">
                <img src={img} alt={name} className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" />
              </div>
              <div className="px-3 py-3 flex items-center gap-2">
                <Icon size={15} className="text-forest dark:text-sage" />
                <p className="text-sm font-semibold">{name}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* feature + CTA */}
      <section className="max-w-6xl mx-auto px-6 pb-24">
        <div className="card p-8 md:p-12 grid md:grid-cols-2 gap-10 items-center">
          <div>
            <p className="badge bg-gold/20 text-gold-deep dark:text-gold w-fit">Built for coordinators, NGOs and food banks</p>
            <h2 className="font-display text-3xl font-bold text-forest dark:text-cream mt-4">
              No black-box matching.
            </h2>
            <p className="text-charcoal-soft dark:text-sage/85 mt-4 leading-relaxed">
              Every recommendation shows its five-factor score, the reasons
              behind it and what blocked alternatives. A HiGHS linear program
              proves the allocation is optimal for the stated objective — and
              food-safety flags always require human approval.
            </p>
            <Link to="/matching" className="btn mt-6">
              See the matching engine <ArrowRight size={15} />
            </Link>
          </div>
          <div className="grid grid-cols-2 gap-4">
            {[
              { icon: TrendingUp, t: "Forecast MAE 1.83 kg", d: "vs 8.87 baseline on held-out weeks" },
              { icon: Handshake, t: "32/32 proven optimal", d: "HiGHS solver across benchmark scenarios" },
              { icon: Truck, t: "Urgency-first routing", d: "stops expiring < 2 h go first" },
              { icon: BarChart3, t: "68 automated tests", d: "plus browser-level e2e evidence" },
            ].map(({ icon: Icon, t, d }) => (
              <div key={t} className="card p-4">
                <Icon size={18} className="text-gold-deep dark:text-gold" />
                <p className="font-display font-bold text-forest dark:text-cream mt-2">{t}</p>
                <p className="text-xs text-charcoal-soft dark:text-sage/75 mt-1 leading-relaxed">{d}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <footer className="border-t border-cream-deep dark:border-forest-soft/40 py-8 text-center text-xs text-charcoal-soft/70 dark:text-sage/60">
        FoodRescue AI — built for Arbiter Hacks V1 · Synthetic data · Disclosed assumptions · MIT licensed
      </footer>
    </div>
  );
}
