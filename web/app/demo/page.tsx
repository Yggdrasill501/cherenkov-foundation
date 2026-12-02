import Link from "next/link";
import { PDF, SheetViewer } from "./sheet-viewer";

const REPO_URL = "https://github.com/Yggdrasill501/cherenkov-foundation";

const pipeline = [
  ["01", "Dossier → project facts", "Design summary, site data and draft chapters become one facts model.", "coming"],
  ["02", "Czech compliance matrix", "Every requirement in force on the submission date, mapped and cited.", "coming"],
  ["03", "German consultation draft", "Cross-border package written by the DE adapter, every statement cited.", "coming"],
] as const;

export default function Demo() {
  return (
    <main className="mx-auto max-w-7xl px-5 pb-24 pt-8">
      <div className="flex items-center justify-between text-sm">
        <Link href="/" className="text-muted hover:text-ink">← Cherenkov Foundation</Link>
        <a href={REPO_URL} target="_blank" rel="noopener noreferrer" className="text-muted underline decoration-green decoration-2 underline-offset-2 hover:text-ink">
          Source on GitHub ↗
        </a>
      </div>

      {/* hero: the drawing set, first thing on screen */}
      <div className="mt-8 grid gap-6 lg:grid-cols-[1fr_auto] lg:items-end">
        <div>
          <p className="text-[13px] font-medium text-green-deep">Demo · fictional project Cherenkov-1, an SMR in Czechia</p>
          <h1 className="mt-2 font-serif text-4xl leading-[1.05] tracking-tight md:text-6xl">
            One set of facts. <span className="text-muted">The whole plant on paper.</span>
          </h1>
          <p className="mt-3 max-w-2xl text-muted">
            From the project facts, the engineering agent drafts the plant drawings: site plan, layouts, reactor building section, process
            flow, electrical, foundations, control room and construction logistics. Ten A3 sheets, one PDF, ready for engineers to check.
          </p>
        </div>
        <div className="flex flex-wrap gap-3 text-sm">
          <a href={PDF} target="_blank" rel="noopener noreferrer" className="rounded-full bg-green px-5 py-2.5 font-medium text-ink shadow-[0_8px_24px_-8px_rgba(118,185,0,0.7)] transition hover:brightness-105">
            Open full PDF ↗
          </a>
          <a href={PDF} download className="rounded-full border border-line bg-card px-5 py-2.5 font-medium transition hover:border-ink/30">
            Download
          </a>
        </div>
      </div>

      <div className="mt-8">
        <SheetViewer />
      </div>
      <p className="mt-3 text-xs text-muted">
        Concept drawings, not for construction. Layout, dimensions and ratings are illustrative; no sheet makes a safety determination.
        Check and approval fields are left for licensed engineers. Use ← → to page.
      </p>

      {/* licensing agent pipeline */}
      <section className="mt-20">
        <p className="text-[13px] font-medium text-green-deep">Licensing agent</p>
        <h2 className="mt-2 font-serif text-3xl tracking-tight md:text-4xl">Then the paperwork, cited to the law in force.</h2>
        <div className="mt-6 grid gap-3 md:grid-cols-4">
          {pipeline.map(([n, title, body, status]) => (
            <div key={n} className="rounded-2xl border border-line bg-card p-5">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs text-green-deep">{n}</span>
                <span className="rounded-full border border-line px-2 py-0.5 font-mono text-[10px] text-muted">{status}</span>
              </div>
              <div className="mt-2 font-medium">{title}</div>
              <p className="mt-1 text-sm text-muted">{body}</p>
            </div>
          ))}
          <div className="rounded-2xl bg-ink p-5 text-white">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs text-green">live</span>
              <span className="h-2 w-2 rounded-full bg-green" aria-hidden="true" />
            </div>
            <div className="mt-2 font-medium">Versioned retrieval</div>
            <p className="mt-1 text-sm text-white/60">Same query, two dates, different law:</p>
            <div className="mt-3 flex flex-wrap gap-2 font-mono text-[11px]">
              <a className="rounded-full border border-white/20 px-2.5 py-1 hover:border-green" href="/api/search?q=siting+licence&jurisdiction=CZ&as_of=2025-06-30">as of 2025-06-30</a>
              <a className="rounded-full border border-white/20 px-2.5 py-1 hover:border-green" href="/api/search?q=siting+licence&jurisdiction=CZ&as_of=2025-07-01">as of 2025-07-01</a>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
