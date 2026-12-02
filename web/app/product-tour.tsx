"use client";

import { useEffect, useRef, useState } from "react";
import { matrixRows, StatusPill } from "./landing-shared";

/* Scroll-driven product tour: the workspace window stays pinned while the steps scroll past.
   Each step swaps the window's view, and each view shows the menu, popover or modal for that step.
   Fictional project (Cherenkov-1) and illustrative mapping; every citation is a real provision from web/data/corpus.json
   valid on the mock submission date 2026-12-01. */

const steps = [
  {
    menu: "Dossier",
    icon: "▤",
    title: "Drop in the dossier",
    body: "Design summary, site data, draft safety-report chapters. PDFs, Word and spreadsheets: the agent reads them all, page by page.",
  },
  {
    menu: "Project facts",
    icon: "◇",
    title: "Facts, with their source",
    body: "Every fact links back to the page it came from. Anything the dossier doesn't say is listed as unknown, never guessed.",
  },
  {
    menu: "Law, as of",
    icon: "§",
    title: "The law in force on your date",
    body: "Pick the submission date and the agent retrieves only the provisions valid on that day. Superseded versions stay visible but out of scope.",
  },
  {
    menu: "Compliance matrix",
    icon: "▦",
    title: "Every requirement, mapped",
    body: "Each requirement points to where the dossier covers it, or is marked as a gap. Open any row to see the citation behind it.",
  },
  {
    menu: "DE consultation",
    icon: "⇄",
    title: "Drafted in the authority's language",
    body: "The same facts become the German cross-border consultation package, written by the German adapter, with every statement cited.",
  },
  {
    menu: "Sign-off",
    icon: "✍︎",
    title: "People sign. Always.",
    body: "The agent prepares, a licensed engineer decides. Nothing leaves the workspace without a human signature.",
  },
] as const;

/* ------------------------------------------------------------------ views */

function Menu({ className = "", children }: { className?: string; children: React.ReactNode }) {
  return (
    <div className={`absolute z-20 rounded-xl border border-line bg-card p-1.5 text-[12px] shadow-[0_18px_40px_-12px_rgba(12,13,10,0.35)] ${className}`}>
      {children}
    </div>
  );
}

function MenuItem({ active = false, children }: { active?: boolean; children: React.ReactNode }) {
  return (
    <div className={`flex items-center justify-between gap-6 rounded-lg px-3 py-2 ${active ? "bg-green-soft" : "text-muted"}`}>
      {children}
    </div>
  );
}

function DossierView() {
  const files = [
    ["Cherenkov-1 design summary.pdf", "48 pp", 100],
    ["Site data: seismic & hydrology.xlsx", "12 sheets", 100],
    ["PSAR draft, ch. 2 Site.docx", "131 pp", 100],
    ["PSAR draft, ch. 3 Design.docx", "214 pp", 72],
    ["Environmental baseline.pdf", "86 pp", 0],
  ] as const;
  return (
    <div className="space-y-4">
      <div className="rounded-xl border-2 border-dashed border-line bg-paper px-4 py-6 text-center text-[12px] text-muted">
        Drop PDF, DOCX or XLSX here
      </div>
      <ul className="divide-y divide-line rounded-xl border border-line text-[12px]">
        {files.map(([name, size, pct]) => (
          <li key={name} className="flex items-center gap-3 px-4 py-2.5">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-paper font-mono text-[9px] text-muted">
              {name.split(".").pop()?.toUpperCase()}
            </span>
            <span className="min-w-0 flex-1">
              <span className="block truncate">{name}</span>
              <span className="mt-1 block h-1 overflow-hidden rounded-full bg-line">
                <span className="block h-full rounded-full bg-green" style={{ width: `${pct}%` }} />
              </span>
            </span>
            <span className="w-24 shrink-0 text-right font-mono text-[10px] text-muted">
              {pct === 100 ? `${size} · read` : pct === 0 ? "queued" : `reading ${pct}%`}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function FactsView() {
  const facts = [
    ["Project", "Cherenkov-1", "design summary, p. 1"],
    ["Reactor", "SMR, pressurised water", "design summary, p. 3"],
    ["Site country", "CZ (fictional site)", "site data, sheet 1"],
    ["Neighbour within screening distance", "DE", "site data, sheet 4"],
    ["Submission date", "2026-12-01", "cover letter"],
  ] as const;
  return (
    <div className="relative">
      <ul className="divide-y divide-line rounded-xl border border-line text-[12px]">
        {facts.map(([k, v, src]) => (
          <li key={k} className="grid grid-cols-[1fr_1fr_auto] items-center gap-3 px-4 py-2.5">
            <span className="text-muted">{k}</span>
            <span className="font-medium">{v}</span>
            <span className="rounded-md bg-paper px-2 py-0.5 font-mono text-[10px] text-muted">{src}</span>
          </li>
        ))}
        <li className="grid grid-cols-[1fr_1fr_auto] items-center gap-3 bg-green-soft/50 px-4 py-2.5">
          <span className="text-muted">Cooling water source</span>
          <span className="font-medium">unknown</span>
          <span className="rounded-md border border-ink/15 bg-card px-2 py-0.5 font-mono text-[10px]">resolve ▾</span>
        </li>
      </ul>
      <Menu className="right-2 top-[calc(100%-6px)] w-56">
        <MenuItem active>Ask the dossier author <span>↵</span></MenuItem>
        <MenuItem>Mark not applicable</MenuItem>
        <MenuItem>Keep as open gap</MenuItem>
      </Menu>
    </div>
  );
}

function LawView() {
  return (
    <div className="relative space-y-3">
      <div className="flex flex-wrap items-center gap-2 text-[12px]">
        {["CZ", "DE", "EU"].map((j) => (
          <span key={j} className="rounded-full border border-line px-3 py-1">{j}</span>
        ))}
        <span className="ml-auto rounded-full bg-ink px-3 py-1 font-mono text-[11px] text-white">as of 2026-12-01 ▾</span>
      </div>
      <Menu className="right-0 top-10 w-64">
        <MenuItem active>2026-12-01 · submission date <span>✓</span></MenuItem>
        <MenuItem>Today · 2026-12-02</MenuItem>
        <MenuItem>Pick a date…</MenuItem>
      </Menu>
      <ul className="space-y-2 pt-1 font-mono text-[11px]">
        <li className="rounded-xl border border-line px-4 py-2.5 text-muted">
          <div className="flex justify-between gap-3 line-through decoration-muted/50"><span>263/2016 Sb. § 9 odst. 1</span><span>2017 → 2025-07-01</span></div>
          <div className="mt-1">superseded before 2026-12-01: excluded</div>
        </li>
        <li className="rounded-xl border border-line px-4 py-2.5 text-muted">
          <div className="flex justify-between gap-3 line-through decoration-muted/50"><span>100/2001 Sb. § 9f odst. 1</span><span>from 2027-01-01</span></div>
          <div className="mt-1">not yet in force on 2026-12-01: excluded</div>
        </li>
        <li className="rounded-xl border border-green bg-green-soft px-4 py-2.5">
          <div className="flex justify-between gap-3"><span>263/2016 Sb. § 9 odst. 1</span><span>in force</span></div>
          <div className="mt-1 text-muted">valid from 2025-07-01 · licence to site a nuclear installation</div>
        </li>
        <li className="rounded-xl border border-green bg-green-soft px-4 py-2.5">
          <div className="flex justify-between gap-3"><span>UVPG § 59 Abs. 1</span><span>in force</span></div>
          <div className="mt-1 text-muted">valid from 2026-11-18 · public participation in DE, projects abroad</div>
        </li>
      </ul>
    </div>
  );
}

function MatrixView() {
  return (
    <div className="relative">
      <div className="mb-3 flex items-center gap-1 text-[12px]">
        <span className="rounded-full bg-ink px-3 py-1 text-white">All 4</span>
        <span className="rounded-full px-3 py-1 text-muted">Gaps 1</span>
        <span className="rounded-full px-3 py-1 text-muted">Partial 1</span>
        <span className="ml-auto rounded-full border border-line px-3 py-1">Export ↓</span>
      </div>
      <div className="overflow-hidden rounded-xl border border-line text-[12px]">
        {matrixRows.map((r) => (
          <div
            key={r.req}
            className={`grid grid-cols-[1fr_auto] items-center gap-3 border-t border-line px-4 py-2.5 first:border-t-0 ${r.status === "gap" ? "bg-green-soft/50" : ""}`}
          >
            <span>
              {r.req}
              <span className="block font-mono text-[10px] text-muted">{r.where}</span>
            </span>
            <StatusPill s={r.status} />
          </div>
        ))}
      </div>
      <div className="absolute left-6 right-6 top-[calc(100%-0.25rem)] z-20 rounded-xl border border-line bg-card p-4 text-[12px] shadow-[0_24px_48px_-12px_rgba(12,13,10,0.4)] sm:left-auto sm:w-72">
        <div className="flex items-center justify-between">
          <span className="font-semibold">EIA documentation in German</span>
          <StatusPill s="gap" />
        </div>
        <p className="mt-2 text-muted">Documentation must also be submitted in the affected state&apos;s official language. Germany is affected; no German version found.</p>
        <p className="mt-2 rounded-md bg-paper px-2 py-1.5 font-mono text-[10px] text-muted">100/2001 Sb. § 13 odst. 3, version valid from 2017-11-01</p>
        <div className="mt-3 flex gap-2">
          <span className="rounded-full bg-ink px-3 py-1 text-white">Draft in German</span>
          <span className="rounded-full border border-line px-3 py-1">Assign</span>
        </div>
      </div>
    </div>
  );
}

function DraftView() {
  return (
    <div className="relative">
      <div className="mb-3 flex items-center gap-2 text-[12px]">
        <span className="inline-flex rounded-full border border-line p-0.5">
          <span className="rounded-full px-3 py-0.5 text-muted">CZ</span>
          <span className="rounded-full bg-ink px-3 py-0.5 text-white">DE</span>
        </span>
        <span className="ml-auto rounded-full bg-ink px-2 py-0.5 font-mono text-[10px] text-green">adapter: de</span>
      </div>
      <div className="rounded-xl border border-line p-5">
        <div className="font-mono text-[10px] text-muted">Unterlagen zur grenzüberschreitenden Beteiligung · Entwurf</div>
        <div className="mt-3 text-[13px] font-semibold">1. Beschreibung des Vorhabens</div>
        <p className="mt-2 font-serif text-[16px] leading-snug">
          Das Vorhaben Cherenkov-1 umfasst die Errichtung eines kleinen modularen Reaktors an einem Standort in Tschechien.
          Die Unterlagen werden auch in deutscher Sprache vorgelegt.<sup className="ml-0.5 font-sans text-[10px] text-muted">[1]</sup>{" "}
          Die zuständige deutsche Behörde macht das Vorhaben in den voraussichtlich betroffenen Gebieten bekannt.
          <sup className="ml-0.5 font-sans text-[10px] text-muted">[2]</sup>
        </p>
        <div className="mt-3 space-y-0.5 border-t border-line pt-2 font-mono text-[10px] text-muted">
          <p>[1] 100/2001 Sb. § 13 odst. 3, Fassung gültig ab 2017-11-01</p>
          <p>[2] UVPG § 59 Abs. 1, Fassung gültig ab 2026-11-18</p>
        </div>
      </div>
      <div className="absolute -right-1 top-24 z-20 hidden w-52 rounded-xl border border-line bg-card p-3 text-[11px] shadow-[0_18px_40px_-12px_rgba(12,13,10,0.35)] sm:block">
        <div className="font-semibold">Facts used</div>
        <ul className="mt-1.5 space-y-1 text-muted">
          <li>Project · Cherenkov-1</li>
          <li>Site country · CZ</li>
          <li>Neighbour · DE</li>
        </ul>
      </div>
    </div>
  );
}

function SignOffView() {
  return (
    <div className="relative h-full min-h-[320px]">
      <div className="space-y-2 opacity-40" aria-hidden="true">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="h-9 rounded-lg bg-line/70" />
        ))}
      </div>
      <div className="absolute inset-0 flex items-center justify-center rounded-xl bg-ink/20 backdrop-blur-[2px]">
        <div className="w-[92%] max-w-sm rounded-2xl border border-line bg-card p-5 text-[12px] shadow-[0_32px_64px_-16px_rgba(12,13,10,0.5)]">
          <div className="text-[14px] font-semibold">Send for review and signature</div>
          <div className="mt-1 text-muted">Cherenkov-1 · siting licence · as of 2026-12-01</div>
          <div className="mt-4 grid grid-cols-3 gap-2 text-center">
            {[["2", "addressed"], ["1", "partial"], ["1", "gap"]].map(([n, l]) => (
              <div key={l} className="rounded-lg bg-paper py-2">
                <div className="font-serif text-2xl">{n}</div>
                <div className="font-mono text-[10px] text-muted">{l}</div>
              </div>
            ))}
          </div>
          <ul className="mt-4 space-y-2">
            {["Every statement carries a citation", "No safety determination made by the agent", "Open gaps listed for the reviewer"].map((t) => (
              <li key={t} className="flex items-center gap-2">
                <span className="flex h-4 w-4 items-center justify-center rounded bg-green text-[10px] text-ink">✓</span>
                {t}
              </li>
            ))}
          </ul>
          <div className="mt-4 flex items-center justify-between rounded-lg border border-line px-3 py-2">
            <span className="text-muted">Reviewer</span>
            <span>Licensed engineer ▾</span>
          </div>
          <div className="mt-4 rounded-full bg-green py-2 text-center font-medium text-ink">Send for signature</div>
        </div>
      </div>
    </div>
  );
}

const views = [DossierView, FactsView, LawView, MatrixView, DraftView, SignOffView];

/* ----------------------------------------------------------------- window */

function Workspace({ active, onSelect }: { active: number; onSelect?: (i: number) => void }) {
  const View = views[active];
  return (
    <div className="flex h-full flex-col overflow-hidden rounded-2xl border border-line bg-card shadow-[0_1px_0_rgba(12,13,10,0.04),0_40px_80px_-32px_rgba(12,13,10,0.35)]">
      <div className="flex items-center gap-3 border-b border-line px-4 py-3">
        <span className="flex gap-1.5" aria-hidden="true">
          <span className="h-2.5 w-2.5 rounded-full bg-line" />
          <span className="h-2.5 w-2.5 rounded-full bg-line" />
          <span className="h-2.5 w-2.5 rounded-full bg-line" />
        </span>
        <span className="truncate text-[12px] text-muted">
          Cherenkov-1 <span className="px-1">/</span> <span className="text-ink">{steps[active].menu}</span>
        </span>
        <span className="ml-auto hidden font-mono text-[10px] text-muted sm:inline">illustrative</span>
      </div>
      <div className="flex min-h-0 flex-1">
        <nav className="hidden w-48 shrink-0 border-r border-line bg-paper/60 p-2 sm:block" aria-label="Workspace sections">
          {steps.map((s, i) => (
            <button
              key={s.menu}
              type="button"
              onClick={() => onSelect?.(i)}
              aria-current={i === active ? "step" : undefined}
              className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-[12px] transition ${
                i === active ? "bg-card font-medium text-ink shadow-sm" : "text-muted hover:text-ink"
              }`}
            >
              <span className={`flex h-5 w-5 items-center justify-center rounded-md text-[11px] ${i === active ? "bg-green text-ink" : "bg-line/70"}`}>
                {s.icon}
              </span>
              {s.menu}
            </button>
          ))}
        </nav>
        <div key={active} className="tour-in min-w-0 flex-1 overflow-visible p-5">
          <View />
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------- tour */

export function ProductTour() {
  const [active, setActive] = useState(0);
  const stepRefs = useRef<(HTMLDivElement | null)[]>([]);

  // Active step = the step whose centre is closest to the viewport's centre. Steps hidden on small screens have no
  // height and are skipped, so this is a no-op on the stacked mobile layout.
  useEffect(() => {
    let raf = 0;
    const update = () => {
      raf = 0;
      const mid = window.innerHeight / 2;
      let best = -1;
      let bestDist = Infinity;
      stepRefs.current.forEach((el, i) => {
        if (!el) return;
        const r = el.getBoundingClientRect();
        if (r.height === 0) return;
        const dist = Math.abs(r.top + r.height / 2 - mid);
        if (dist < bestDist) {
          bestDist = dist;
          best = i;
        }
      });
      if (best >= 0) setActive(best);
    };
    const onScroll = () => {
      if (!raf) raf = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  const select = (i: number) => stepRefs.current[i]?.scrollIntoView({ behavior: "smooth", block: "center" });

  return (
    <>
      {/* desktop: pinned window, scrolling steps */}
      <div className="mt-10 hidden gap-14 lg:grid lg:grid-cols-[0.75fr_1.25fr]">
        <div>
          {steps.map((s, i) => (
            <div
              key={s.menu}
              ref={(el) => { stepRefs.current[i] = el; }}
              data-step={i}
              className="flex min-h-[72vh] items-center"
            >
              <div className={`transition-opacity duration-300 ${i === active ? "opacity-100" : "opacity-30"}`}>
                <div className="font-mono text-xs text-muted">0{i + 1} · {s.menu}</div>
                <h3 className="mt-3 font-serif text-4xl leading-tight tracking-[-0.01em]">{s.title}</h3>
                <p className="mt-3 max-w-sm text-muted">{s.body}</p>
              </div>
            </div>
          ))}
        </div>
        <div className="sticky top-[calc(50vh-280px)] h-[560px] self-start">
          <Workspace active={active} onSelect={select} />
          <div className="mt-4 flex justify-center gap-1.5" aria-hidden="true">
            {steps.map((s, i) => (
              <span key={s.menu} className={`h-1.5 rounded-full transition-all ${i === active ? "w-6 bg-green" : "w-1.5 bg-line"}`} />
            ))}
          </div>
        </div>
      </div>

      {/* mobile / tablet: each step with its own window */}
      <div className="mt-14 space-y-16 lg:hidden">
        {steps.map((s, i) => (
          <div key={s.menu}>
            <div className="font-mono text-xs text-muted">0{i + 1} · {s.menu}</div>
            <h3 className="mt-2 font-serif text-3xl leading-tight">{s.title}</h3>
            <p className="mt-2 text-muted">{s.body}</p>
            <div className="mt-6 min-h-[420px]">
              <Workspace active={i} />
            </div>
          </div>
        ))}
      </div>
    </>
  );
}
