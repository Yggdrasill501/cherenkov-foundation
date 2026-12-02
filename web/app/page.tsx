import Link from "next/link";
import { HeroVideo } from "./hero-video";
import { Eyebrow, matrixRows, StatusPill } from "./landing-shared";
import { ProductTour } from "./product-tour";

/* ------------------------------------------------------------------ content */

const stats = [
  { value: "~18", unit: "years", label: "Olkiluoto 3, from construction start to regular production (2005 → 2023)" },
  { value: "~17", unit: "years", label: "Flamanville 3, from construction start to grid connection (2007 → 2024)" },
  { value: "10k+", unit: "pages", label: "of safety analysis, environmental assessment and traceability in a single licence application" },
];

const phases = [
  ["Site screening", "Candidate sites checked against each country's siting criteria, with a cited reason for every exclusion."],
  ["Siting licence", "Requirement-to-evidence matrix, versioned to the submission date."],
  ["EIA & cross-border", "Consultation documents in the neighbour's language; every public comment traced to a response."],
  ["Construction licence", "Safety-report traceability, gap detection, cited answers to regulator questions."],
  ["Supply chain", "Supplier QA paperwork checked against the codes that apply, before parts ship."],
  ["Construction QA", "Nonconformances linked to the requirements and chapters they touch, in minutes."],
  ["Operating licence", "Chapters regenerated from as-built data with traceability intact."],
  ["Operation", "Periodic review: re-run the matrix against today's law and see what changed."],
  ["Decommissioning", "Germany is dismantling a whole fleet. Its licensing experience is where our German adapter learns."],
];

const principles = [
  ["Every claim cited", "Source, provision and version date on every regulatory statement. No citation, and the agent says it could not verify."],
  ["Law is versioned", "Every provision keeps its valid-from and valid-to dates. We check against the law in force on your submission date."],
  ["No safety verdicts", "We report documentation coverage. Whether a design is safe is for licensed engineers and the regulator to decide."],
  ["Open weights, your servers", "Nuclear design data can fall under export control. The whole agent runs on infrastructure you control."],
];

/* --------------------------------------------------------------- primitives */

function Card({ className = "", children }: { className?: string; children: React.ReactNode }) {
  return (
    <div className={`rounded-2xl border border-line bg-card shadow-[0_1px_0_rgba(12,13,10,0.04),0_12px_32px_-16px_rgba(12,13,10,0.18)] ${className}`}>
      {children}
    </div>
  );
}

/* --------------------------------------------------------------------- page */

export default function Home() {
  return (
    <main className="overflow-x-clip">
      {/* nav */}
      <header className="sticky top-0 z-40 border-b border-transparent bg-paper/80 backdrop-blur supports-[backdrop-filter]:bg-paper/70">
        <nav className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4 text-sm" aria-label="Main">
          <a href="#top" className="flex items-center gap-2 font-semibold tracking-tight">
            <span className="relative flex h-5 w-5 items-center justify-center rounded-full bg-ink" aria-hidden="true">
              <span className="h-2 w-2 rounded-full bg-green" />
            </span>
            Cherenkov Foundation
          </a>
          <div className="hidden items-center gap-7 text-muted md:flex">
            <a href="#problem" className="hover:text-ink">Problem</a>
            <a href="#how" className="hover:text-ink">How it works</a>
            <a href="#lifecycle" className="hover:text-ink">Lifecycle</a>
            <a href="#principles" className="hover:text-ink">Principles</a>
          </div>
          <Link
            href="/demo"
            className="rounded-full bg-ink px-4 py-2 font-medium text-white transition hover:bg-ink-2"
          >
            See the agent <span aria-hidden="true">→</span>
          </Link>
        </nav>
      </header>

      {/* hero: text left, footage right, sized so the whole frame fits the first screen */}
      <section
        id="top"
        className="mx-auto grid max-w-7xl items-center gap-8 px-5 pt-6 sm:pt-10 lg:min-h-[calc(100svh-4.5rem)] lg:grid-cols-[0.9fr_1.1fr] lg:gap-14 lg:py-6"
      >
        <div className="text-center lg:text-left">
          <Eyebrow>AI-native nuclear developer · Europe</Eyebrow>
          <h1 className="mt-5 font-serif text-[2.6rem] leading-[0.98] sm:text-[3.25rem] tracking-[-0.02em] md:text-[5rem] lg:text-[4.5rem] xl:text-[5.25rem]">
            Nuclear power, licensed at <em className="mark not-italic md:italic">software speed.</em>
          </h1>
          <p className="mx-auto mt-5 max-w-xl text-base leading-relaxed text-muted sm:text-lg lg:mx-0 lg:max-w-md">
            The physics of nuclear power is solved. The paperwork is what takes the years. We build plants with AI agents
            that write, trace and cite the licensing dossier, and licensed engineers sign it.
          </p>
          <div className="mt-7 flex flex-row flex-wrap items-center justify-center gap-3 lg:justify-start">
            <Link
              href="/demo"
              className="rounded-full bg-green px-5 py-3 font-medium text-ink shadow-[0_8px_24px_-8px_rgba(118,185,0,0.7)] sm:px-6 transition hover:brightness-105"
            >
              Watch the agent work
            </Link>
            <a href="#how" className="rounded-full border border-line bg-card px-5 py-3 font-medium transition hover:border-ink/30 sm:px-6">
              How it works
            </a>
          </div>
        </div>

        {/* video stage */}
        <div className="relative">
          <div className="relative aspect-[4/3] overflow-hidden rounded-[24px] bg-ink sm:aspect-[16/10] sm:rounded-[28px] lg:aspect-auto lg:h-[calc(100svh-7rem)] lg:max-h-[780px] lg:min-h-[480px]">
            <HeroVideo />
            <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-transparent" aria-hidden="true" />
            <p className="absolute bottom-5 left-6 z-10 hidden font-mono text-[11px] text-white/75 sm:block">
              Temelín, Czechia · timelapse
            </p>
          </div>

          {/* floating product card, overhanging the footage */}
          <div className="absolute -bottom-6 right-4 z-10 hidden sm:block sm:w-[360px] lg:right-5 lg:bottom-5">
            <div className="rounded-2xl border border-line bg-white/95 p-4 text-ink shadow-[0_24px_60px_-20px_rgba(12,13,10,0.45)] backdrop-blur-md">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="text-xs font-semibold">Compliance matrix · Cherenkov-1</div>
                  <div className="font-mono text-[10px] text-muted">jurisdiction CZ · as of 2026-03-01</div>
                </div>
                <span className="shrink-0 whitespace-nowrap rounded-full bg-ink px-2 py-0.5 font-mono text-[10px] text-green">adapter: cz</span>
              </div>
              <ul className="mt-3 divide-y divide-line text-[12px]">
                {matrixRows.map((r) => (
                  <li key={r.req} className="flex items-center justify-between gap-3 py-1.5">
                    <span className="truncate">{r.req}</span>
                    <StatusPill s={r.status} />
                  </li>
                ))}
              </ul>
              <div className="mt-2 font-mono text-[9px] text-muted">illustrative · fictional project · fixture law</div>
            </div>
          </div>
        </div>
      </section>

      {/* problem */}
      <section id="problem" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-28 md:py-36">
        <h2 className="max-w-4xl font-serif text-4xl leading-[1.08] tracking-[-0.01em] md:text-6xl">
          The bottleneck in European nuclear isn&apos;t physics.{" "}
          <span className="text-muted">It&apos;s tens of thousands of pages, written against law that keeps changing.</span>
        </h2>
        <div className="mt-16 grid gap-px overflow-hidden rounded-2xl border border-line bg-line md:grid-cols-3">
          {stats.map((s) => (
            <div key={s.label} className="bg-card p-8">
              <div className="flex items-baseline gap-2">
                <span className="font-serif text-6xl tracking-tight">{s.value}</span>
                <span className="text-sm text-muted">{s.unit}</span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-muted">{s.label}</p>
            </div>
          ))}
        </div>
      </section>

      {/* how it works */}
      <section id="how" className="scroll-mt-20 border-y border-line bg-card/60">
        <div className="mx-auto max-w-6xl px-5 py-28 md:py-36">
          <div className="max-w-2xl">
            <Eyebrow>How it works</Eyebrow>
            <h2 className="mt-5 font-serif text-4xl leading-tight tracking-[-0.01em] md:text-6xl">
              From dossier to signed submission.
            </h2>
            <p className="mt-4 text-lg text-muted">
              One pipeline for every country. Adding a country means adding its law and a small adapter, not a new team.
            </p>
          </div>

          <ProductTour />
        </div>
      </section>

      {/* cross-border */}
      <section className="bg-ink text-white">
        <div className="mx-auto grid max-w-6xl items-center gap-16 px-5 py-28 md:grid-cols-[1.1fr_1fr] md:py-36">
          <div>
            <Eyebrow dark>The demo</Eyebrow>
            <h2 className="mt-5 font-serif text-4xl leading-tight tracking-[-0.01em] md:text-6xl">
              Two jurisdictions. Two languages. <span className="text-green">One set of facts.</span>
            </h2>
            <p className="mt-5 max-w-lg text-lg text-white/65">
              Cherenkov-1 is a fictional SMR in Czechia. The agent builds the Czech compliance matrix, then drafts the
              German-language cross-border consultation package for German authorities and the German public, from the same facts.
            </p>
            <p className="mt-4 max-w-lg text-sm text-white/45">
              Germany is consulted, not built in: §7(1) AtG bars new power reactor licences there. We use German regulation for
              consultation, decommissioning and engineering rigour.
            </p>
          </div>

          <div className="relative">
            <div className="grid grid-cols-2 gap-4">
              {[
                { cc: "CZ", role: "Site country", lines: ["Licensing authority", "Czech", "Compliance matrix"] },
                { cc: "DE", role: "Consulted party", lines: ["Authorities + public", "German", "Consultation package"] },
              ].map((j) => (
                <div key={j.cc} className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
                  <div className="font-serif text-6xl">{j.cc}</div>
                  <div className="mt-1 text-sm text-green">{j.role}</div>
                  <ul className="mt-5 space-y-2 text-sm text-white/65">
                    {j.lines.map((l) => (
                      <li key={l} className="border-t border-white/10 pt-2">{l}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
            <div className="mt-4 rounded-2xl border border-green/40 bg-green/10 p-5 font-mono text-[12px] text-white/80">
              <div className="text-green">adapter_trace</div>
              <div className="mt-2">matrix.cz &nbsp;&nbsp;→ base + cz · Czech · every row cited</div>
              <div>consult.de &nbsp;→ base + de · German · every claim cited</div>
              <div className="mt-2 text-[10px] text-white/40">illustrative</div>
            </div>
          </div>
        </div>
      </section>

      {/* lifecycle */}
      <section id="lifecycle" className="scroll-mt-20 py-28 md:py-36">
        <div className="mx-auto max-w-6xl px-5">
          <Eyebrow>Lifecycle</Eyebrow>
          <h2 className="mt-5 max-w-3xl font-serif text-4xl leading-tight tracking-[-0.01em] md:text-6xl">
            One agent, from site screening to decommissioning.
          </h2>
          <p className="mt-4 max-w-2xl text-lg text-muted">
            Consultancies bill by the hour. Generic copilots can&apos;t cite a law version a regulator will accept. We do both jobs: fast, and cited.
          </p>
        </div>
        <ol className="no-scrollbar mt-14 flex snap-x snap-mandatory gap-4 rail overflow-x-auto pt-2 pb-10">
          {phases.map(([title, body], i) => (
            <li key={title} className="w-[270px] shrink-0 snap-start">
              <Card className="flex h-full flex-col p-6">
                <div className="flex items-center gap-3">
                  <span className="flex h-7 w-7 items-center justify-center rounded-full bg-ink font-mono text-[11px] text-green">{i}</span>
                  <span className="h-px flex-1 bg-line" aria-hidden="true" />
                </div>
                <h3 className="mt-5 font-semibold tracking-tight">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{body}</p>
              </Card>
            </li>
          ))}
        </ol>
      </section>

      {/* principles */}
      <section id="principles" className="scroll-mt-20 border-t border-line">
        <div className="mx-auto max-w-6xl px-5 py-28 md:py-36">
          <div className="grid gap-12 md:grid-cols-[1fr_1.4fr]">
            <div>
              <Eyebrow>Principles</Eyebrow>
              <h2 className="mt-5 font-serif text-4xl leading-tight tracking-[-0.01em] md:text-5xl">
                Built for a regulator who reads every line.
              </h2>
              <p className="mt-4 text-muted">
                Our adapters learn the regulator&apos;s language and document style. They never memorise the law: every requirement, limit
                and threshold comes from retrieval and carries a citation.
              </p>
            </div>
            <div className="grid gap-px overflow-hidden rounded-2xl border border-line bg-line sm:grid-cols-2">
              {principles.map(([t, b]) => (
                <div key={t} className="bg-card p-7">
                  <div className="flex items-center gap-2 font-semibold tracking-tight">
                    <span className="h-2 w-2 rounded-full bg-green" aria-hidden="true" />
                    {t}
                  </div>
                  <p className="mt-3 text-sm leading-relaxed text-muted">{b}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-5 pb-5">
        <div className="green-glow mx-auto max-w-[1400px] overflow-hidden rounded-[32px] px-6 py-28 text-center text-white md:py-40">
          <h2 className="mx-auto max-w-3xl font-serif text-5xl leading-[1.02] tracking-[-0.02em] md:text-7xl">
            Clean power is a paperwork problem. <em className="text-green">We&apos;re solving it.</em>
          </h2>
          <p className="mx-auto mt-6 max-w-lg text-white/60">
            Give the agent a dossier and watch it build a cited compliance matrix and a German consultation draft.
          </p>
          <Link
            href="/demo"
            className="mt-10 inline-block rounded-full bg-green px-7 py-3.5 font-medium text-ink shadow-[0_0_48px_rgba(118,185,0,0.45)] transition hover:brightness-110"
          >
            See the agent <span aria-hidden="true">→</span>
          </Link>
        </div>
      </section>

      {/* footer */}
      <footer className="mx-auto flex max-w-6xl flex-col gap-3 px-5 py-10 text-xs text-muted md:flex-row md:items-center md:justify-between">
        <span>Cherenkov Foundation · named after the glow of a reactor pool</span>
        <span>
          Hero footage: “Timelapse Temelín” by Rkocman,{" "}
          <a className="underline hover:text-ink" href="https://commons.wikimedia.org/wiki/File:Temelin.ogv">Wikimedia Commons</a>,{" "}
          <a className="underline hover:text-ink" href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>, re-encoded for web.
        </span>
      </footer>
    </main>
  );
}
