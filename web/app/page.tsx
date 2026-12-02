import Link from "next/link";
import { HeroVideo } from "./hero-video";
import { Eyebrow, matrixRows, StatusPill, SUBMISSION_DATE } from "./landing-shared";
import { ProductTour } from "./product-tour";

// Where "Start a pilot" goes. TODO: replace with a real contact address or form.
const PILOT_HREF = "/demo";
const REPO_URL = "https://github.com/Yggdrasill501/cherenkov-foundation";

/* ------------------------------------------------------------------ content (from the pitch deck, Dec 2026) */

const problems = [
  ["Licensing", "Thousands of pages per plant", "Safety cases, licence applications and environmental assessments, written and rewritten by hand for each regulator."],
  ["Engineering", "Knowledge trapped in silos", "Teams work in separate systems with static documents, so each new project largely starts from scratch."],
  ["Construction", "Every weld must be documented", "Nuclear-grade quality assurance turns every step on site into records, inspections and sign-offs."],
];

const nextDoor = [
  ["€10.9–15bn", "estimated cost", "For one new state-owned unit of about 1,100–1,200 MW at Jaslovské Bohunice. Westinghouse is studying an AP1000 for the site."],
  ["2040", "target completion", "Siting permit in 2024, US agreement in January 2026, named a strategic investment in September 2026."],
  ["39 years", "how long Mochovce 4 took", "Construction started in 1987; the unit was connected to the grid in October 2026."],
];

const whyNow = [
  ["4", "startup reactors went critical in weeks", "Antares, Valar Atomics, Deployable Energy and Aalo reached criticality in June–July 2026 under the US DOE pilot programme."],
  ["Part 57", "autonomous operation, in the rules", "The US NRC's proposed microreactor rule allows off-site and autonomous operation and fleet licensing."],
  ["Rev 0", "AI drafts licensing documents", "A DOE demo used AI to turn a safety analysis into NRC licensing documents; experts rated it a solid first draft."],
];

const demoSteps = [
  ["Dossier", "Upload the project; the agent extracts the facts."],
  ["Czech matrix", "Every requirement, as of the submission date, each row cited."],
  ["German draft", "Cross-border consultation papers, written in German."],
  ["Sign", "A licensed human reviews and signs."],
];

const demoStats = [
  ["225", "real legal provisions", "Czech Atomic and EIA Acts, German Atomic Energy and EIA Acts, two EU directives."],
  ["As of", "law picked by date", "Old versions are excluded automatically; a law change means re-run and diff."],
  ["Gate", "uncited claims blocked in code", "No citation, or one not valid on the date, and nothing leaves."],
];

const phases = [
  ["Site and siting licence", "Consultants assess sites and assemble applications by hand", "Screen sites against each country's criteria; a cited compliance matrix"],
  ["EIA and cross-border consultation", "Neighbours consulted in their own language; months of translation and replies", "Draft in the neighbour's language; map every comment to a requirement and a reply"],
  ["Safety report → construction licence", "Thousands of pages; traceability kept in spreadsheets", "Requirement-to-chapter traceability, gap detection, cited answers to regulator questions"],
  ["Supply chain and construction", "A missing certificate can stop a site", "Check supplier papers and nonconformance reports; draft fixes for engineers to sign"],
  ["Operation and decommissioning", "Ten-yearly safety reviews; Germany dismantling a whole fleet", "Re-run everything against today's law and show exactly what changed"],
];

const buildAgents = [
  ["Licensing agent", "Safety case and licence, per regulator."],
  ["Permitting agent", "Site studies, environment, permits."],
  ["Engineering agent", "One change updates every document."],
  ["Construction agent", "Site cameras write the quality record and compare progress against the schedule every day."],
  ["Safety agent", "Checks everything against the safety case."],
  ["Commissioning agent", "Tests, handover, remote operation."],
];

const operateAgents = [
  ["Video inspection", "Cameras, drones and robots do the plant rounds: spot leaks, check equipment, log every round automatically."],
  ["Maintenance and outage", "Plan refuelling outages, write work orders, and document each task from technicians' cameras."],
  ["Supply chain", "Track thousands of nuclear-grade parts, suppliers and certificates, and reorder before anything blocks the build."],
  ["Guidance", "Smart glasses guide a junior technician step by step through a procedure, catching mistakes as they happen."],
];

const safety = [
  ["Proven reactors", "No physics experiments", "Licensed designs from established vendors. We change how plants get built, not the reactor."],
  ["Humans sign", "Licensed engineers approve everything", "Agents draft and check; qualified people review and take responsibility."],
  ["Hyper-compliant", "Every regulation tracked and cited", "Each requirement maps to its official source, in force on the right date. No source, no claim."],
  ["A gate in code, not a prompt", "No safety verdicts, ever", "Agents report coverage, not “safe”. Anything unverifiable goes to a human."],
];

const whyWin = [
  ["Everything, one company", "Site to running plant", "Licence, permits, engineering, build and handover, then on to the next. We never own the plant."],
  ["Faster", "Agents work in parallel, around the clock", "The paperwork that sets the pace of a nuclear build stops being the bottleneck."],
  ["Small team, AI-empowered", "A few experts do the work of hundreds", "Agents operate the software and write the pages; specialists decide and sign."],
  ["Moats that grow", "Each country makes the next cheaper", "Versioned law with full history, expert-verified evals, a log of every regulator question."],
];

const roadmap = [
  ["Step 1 · revenue now", "Licensing and documentation packages", "Paid per package, signed by licensed engineers. First markets: Czech and Slovak new builds, and German decommissioning."],
  ["Step 2 · on site", "Construction quality records", "Site cameras and agents produce the quality-assurance record, first on lower-stakes energy sites, then nuclear."],
  ["Step 3 · the company", "Turnkey nuclear power plants", "We deliver finished plants, hand them over and build the next, faster each time."],
];

/* --------------------------------------------------------------- primitives */

function Card({ className = "", children }: { className?: string; children: React.ReactNode }) {
  return (
    <div className={`rounded-2xl border border-line bg-card shadow-[0_1px_0_rgba(12,13,10,0.04),0_12px_32px_-16px_rgba(12,13,10,0.18)] ${className}`}>
      {children}
    </div>
  );
}

function Label({ children }: { children: React.ReactNode }) {
  return <div className="text-[13px] font-medium text-green-deep">{children}</div>;
}

function H2({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <h2 className={`mt-5 font-serif text-4xl leading-[1.05] tracking-[-0.01em] md:text-6xl ${className}`}>{children}</h2>;
}

function Sources({ children, dark = false }: { children: React.ReactNode; dark?: boolean }) {
  return <p className={`mt-10 text-xs leading-relaxed ${dark ? "text-white/40" : "text-muted"}`}>{children}</p>;
}

/* --------------------------------------------------------------------- page */

export default function Home() {
  return (
    <main className="overflow-x-clip">
      {/* nav */}
      <header className="sticky top-0 z-40 bg-paper/80 backdrop-blur supports-[backdrop-filter]:bg-paper/70">
        <nav className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 text-sm" aria-label="Main">
          <a href="#top" className="flex items-center gap-2 font-semibold tracking-tight">
            <span className="relative flex h-5 w-5 items-center justify-center rounded-full bg-ink" aria-hidden="true">
              <span className="h-2 w-2 rounded-full bg-green" />
            </span>
            Cherenkov Foundation
          </a>
          <div className="hidden items-center gap-6 text-muted lg:flex">
            <a href="#problem" className="hover:text-ink">Problem</a>
            <a href="#why-now" className="hover:text-ink">Why now</a>
            <a href="#product" className="hover:text-ink">Product</a>
            <a href="#demo" className="hover:text-ink">Demo</a>
            <a href="#safety" className="hover:text-ink">Safety</a>
            <a href="#roadmap" className="hover:text-ink">Roadmap</a>
            <a href={REPO_URL} target="_blank" rel="noopener noreferrer" className="hover:text-ink">GitHub ↗</a>
          </div>
          <Link href="/demo" className="rounded-full bg-ink px-4 py-2 font-medium text-white transition hover:bg-ink-2">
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
          <Eyebrow>The AI-native nuclear builder for Europe</Eyebrow>
          <h1 className="mt-5 font-serif text-[2.9rem] leading-[0.98] tracking-[-0.02em] sm:text-[3.5rem] md:text-[5rem] lg:text-[4.75rem] xl:text-[5.5rem]">
            We build nuclear <em className="mark not-italic md:italic">power plants.</em>
          </h1>
          <p className="mx-auto mt-5 max-w-xl text-base leading-relaxed text-muted sm:text-lg lg:mx-0 lg:max-w-md">
            We are not a software company. Software is a solved problem. We build nuclear power plants: safely, faster, one
            after another. Agents write and cite the paperwork; licensed engineers sign it.
          </p>
          <div className="mt-7 flex flex-row flex-wrap items-center justify-center gap-3 lg:justify-start">
            <Link
              href="/demo"
              className="rounded-full bg-green px-5 py-3 font-medium text-ink shadow-[0_8px_24px_-8px_rgba(118,185,0,0.7)] transition hover:brightness-105 sm:px-6"
            >
              See the agent
            </Link>
            <a href="#pilot" className="rounded-full border border-line bg-card px-5 py-3 font-medium transition hover:border-ink/30 sm:px-6">
              Run a pilot
            </a>
          </div>
        </div>

        {/* video stage */}
        <div className="relative">
          <div className="relative aspect-[4/3] overflow-hidden rounded-[24px] bg-ink sm:aspect-[16/10] sm:rounded-[28px] lg:aspect-auto lg:h-[calc(100svh-7rem)] lg:max-h-[780px] lg:min-h-[480px]">
            <HeroVideo />
            <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-transparent" aria-hidden="true" />
            <p className="absolute left-4 top-4 z-10 hidden rounded-full bg-black/40 px-3 py-1 font-mono text-[11px] text-white/85 backdrop-blur sm:block">
              Temelín, Czechia · planned site of the first Czech small reactor
            </p>
          </div>

          {/* floating product card, overhanging the footage */}
          <div className="absolute -bottom-6 right-4 z-10 hidden sm:block sm:w-[370px] lg:bottom-5 lg:right-5">
            <div className="rounded-2xl border border-line bg-white/95 p-4 text-ink shadow-[0_24px_60px_-20px_rgba(12,13,10,0.45)] backdrop-blur-md">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="text-xs font-semibold">Compliance matrix · Cherenkov-1</div>
                  <div className="font-mono text-[10px] text-muted">jurisdiction CZ · as of {SUBMISSION_DATE}</div>
                </div>
                <span className="shrink-0 whitespace-nowrap rounded-full bg-ink px-2 py-0.5 font-mono text-[10px] text-green">adapter: cz</span>
              </div>
              <ul className="mt-3 divide-y divide-line text-[12px]">
                {matrixRows.map((r) => (
                  <li key={r.req} className="flex items-center justify-between gap-3 py-1.5">
                    <span className="min-w-0">
                      <span className="block truncate">{r.req}</span>
                      <span className="block truncate font-mono text-[9px] text-muted">{r.cite}</span>
                    </span>
                    <StatusPill s={r.status} />
                  </li>
                ))}
              </ul>
              <div className="mt-2 font-mono text-[9px] text-muted">fictional project · real provisions · illustrative mapping</div>
            </div>
          </div>
        </div>
      </section>

      {/* problem */}
      <section id="problem" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-28 md:py-36">
        <Eyebrow>The problem</Eyebrow>
        <H2 className="max-w-4xl">
          Nuclear is slow because of paperwork and project management, <span className="text-muted">not physics.</span>
        </H2>
        <div className="mt-14 grid gap-4 md:grid-cols-3">
          {problems.map(([label, title, body]) => (
            <Card key={label} className="p-7">
              <Label>{label}</Label>
              <h3 className="mt-2 text-xl font-semibold tracking-tight">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{body}</p>
            </Card>
          ))}
        </div>

        <div className="mt-24">
          <Label>A real example, next door</Label>
          <h3 className="mt-3 max-w-3xl font-serif text-3xl leading-tight md:text-5xl">
            Slovakia&apos;s next reactor: one unit, billions of euros, more than a decade away.
          </h3>
          <div className="mt-12 grid gap-px overflow-hidden rounded-2xl border border-line bg-line md:grid-cols-3">
            {nextDoor.map(([value, label, body]) => (
              <div key={label} className="bg-card p-8">
                <div className="font-serif text-5xl tracking-tight md:text-6xl">{value}</div>
                <div className="mt-2 font-medium">{label}</div>
                <p className="mt-2 text-sm leading-relaxed text-muted">{body}</p>
              </div>
            ))}
          </div>
          <p className="mt-8 max-w-3xl text-lg">
            <span className="font-semibold">Next door in Czechia:</span>{" "}
            <span className="text-muted">
              ČEZ plans up to 3 GW of small reactors, the first at Temelín. Every year cut from a schedule like this saves financing
              costs and brings revenue forward.
            </span>
          </p>
          <Sources>
            Sources: World Nuclear Association, World Nuclear News, NEI Magazine, The Slovak Spectator (2025–2026); ČEZ (2026). Olkiluoto 3
            took about 18 years from construction start to regular production; Flamanville 3 about 17 to grid.
          </Sources>
        </div>
      </section>

      {/* why now */}
      <section id="why-now" className="scroll-mt-20 bg-ink text-white">
        <div className="mx-auto max-w-6xl px-5 py-28 md:py-36">
          <Eyebrow dark>Why now</Eyebrow>
          <H2>
            In 2026, speed in nuclear <span className="text-green">became possible.</span>
          </H2>
          <div className="mt-16 grid gap-12 md:grid-cols-3">
            {whyNow.map(([value, label, body]) => (
              <div key={value} className="border-t border-white/15 pt-6">
                <div className="font-serif text-6xl text-green md:text-7xl">{value}</div>
                <div className="mt-3 text-lg font-medium">{label}</div>
                <p className="mt-2 text-sm leading-relaxed text-white/60">{body}</p>
              </div>
            ))}
          </div>
          <Sources dark>
            Sources: US DOE (July 2026), NRC proposed Part 57 (May 2026), DOE Office of Nuclear Energy and ANS Nuclear News (March–April 2026).
          </Sources>
        </div>
      </section>

      {/* product tour */}
      <section id="product" className="scroll-mt-20 border-b border-line bg-card/60">
        <div className="mx-auto max-w-6xl px-5 py-28 md:py-36">
          <div className="max-w-3xl">
            <Eyebrow>The product</Eyebrow>
            <H2>
              Specialists hate software. <span className="text-muted">So our agents operate it.</span>
            </H2>
            <p className="mt-5 text-lg text-muted">
              For 20 years we optimised software for people. That was a detour, a small step on the journey. Now agents do the software
              work, and experts get back to building the world.
            </p>
          </div>
          <ProductTour />
        </div>
      </section>

      {/* live demo */}
      <section id="demo" className="scroll-mt-20 bg-ink text-white">
        <div className="mx-auto max-w-6xl px-5 py-28 md:py-36">
          <Eyebrow dark>The demo</Eyebrow>
          <H2 className="max-w-4xl">
            Cherenkov-1: a fictional Czech SMR, <span className="text-green">from dossier to signature.</span>
          </H2>
          <ol className="mt-14 grid gap-3 md:grid-cols-4">
            {demoSteps.map(([title, body], i) => (
              <li key={title} className="relative rounded-2xl border border-white/10 bg-white/[0.04] p-6">
                <div className="font-mono text-xs text-green">0{i + 1}</div>
                <div className="mt-2 text-lg font-medium">{title}</div>
                <p className="mt-1 text-sm text-white/60">{body}</p>
                {i < demoSteps.length - 1 && (
                  <span className="absolute -right-3 top-1/2 z-10 hidden -translate-y-1/2 text-green md:block" aria-hidden="true">→</span>
                )}
              </li>
            ))}
          </ol>
          <div className="mt-16 grid gap-12 md:grid-cols-3">
            {demoStats.map(([value, label, body]) => (
              <div key={value}>
                <div className="font-serif text-6xl text-green">{value}</div>
                <div className="mt-2 text-lg font-medium">{label}</div>
                <p className="mt-2 text-sm leading-relaxed text-white/60">{body}</p>
              </div>
            ))}
          </div>
          <div className="mt-14 flex flex-col items-start gap-6 border-t border-white/10 pt-8 md:flex-row md:items-center md:justify-between">
            <p className="max-w-xl text-sm text-white/45">
              Germany is consulted, not built in: §7(1) AtG bars new power reactor licences there. We use German law for cross-border
              consultation and decommissioning.
            </p>
            <Link href="/demo" className="shrink-0 rounded-full bg-green px-6 py-3 font-medium text-ink transition hover:brightness-110">
              Open the demo <span aria-hidden="true">→</span>
            </Link>
          </div>
        </div>
      </section>

      {/* where we win */}
      <section id="phases" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-28 md:py-36">
        <Eyebrow>Where we win</Eyebrow>
        <H2>Every phase of a plant&apos;s life.</H2>
        <div className="mt-14 overflow-x-auto rounded-2xl border border-line bg-card">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="bg-paper text-xs uppercase tracking-wider text-muted">
              <tr>
                <th scope="col" className="px-6 py-4 font-medium">Phase</th>
                <th scope="col" className="px-6 py-4 font-medium">Slow today</th>
                <th scope="col" className="px-6 py-4 font-medium">What our agents do</th>
              </tr>
            </thead>
            <tbody>
              {phases.map(([phase, slow, agents], i) => (
                <tr key={phase} className="border-t border-line align-top">
                  <th scope="row" className="px-6 py-5 font-medium">
                    <span className="mr-3 font-mono text-xs text-green-deep">0{i + 1}</span>
                    {phase}
                  </th>
                  <td className="px-6 py-5 text-muted">{slow}</td>
                  <td className="px-6 py-5">
                    <span className="mr-2 inline-block h-1.5 w-1.5 -translate-y-0.5 rounded-full bg-green" aria-hidden="true" />
                    {agents}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* agents */}
      <section id="agents" className="scroll-mt-20 border-y border-line bg-card/60">
        <div className="mx-auto max-w-6xl px-5 py-28 md:py-36">
          <Eyebrow>Agents everywhere, not just paperwork</Eyebrow>
          <H2>Agents across the plant&apos;s whole life.</H2>

          <div className="mt-14 grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
            <div>
              <div className="font-serif text-7xl tracking-tight md:text-8xl">1,000s</div>
              <div className="mt-2 text-lg font-medium">of pages for a whole plant, generated and cited</div>
              <p className="mt-3 text-muted">
                Give the engine a site and a reactor design. It writes the full plan: safety case, licence, environmental assessment,
                engineering, procurement, schedule. Licensed engineers review and sign.
              </p>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              {buildAgents.map(([title, body]) => (
                <Card key={title} className="p-5">
                  <Label>{title}</Label>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted">{body}</p>
                </Card>
              ))}
            </div>
          </div>

          <div className="mt-16">
            <div className="text-sm font-medium text-muted">And in operation</div>
            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {operateAgents.map(([title, body]) => (
                <div key={title} className="rounded-2xl border border-line p-5">
                  <Label>{title}</Label>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted">{body}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="mt-12 rounded-2xl bg-ink p-7 text-white md:flex md:items-center md:gap-8">
            <div className="shrink-0 font-mono text-xs uppercase tracking-wider text-green">Why open-weights models</div>
            <p className="mt-2 text-white/75 md:mt-0">
              Nuclear design data can fall under EU export control, so self-hosting is a requirement. Our models run inside the plant&apos;s
              isolated network, auditable and tuned per country.
            </p>
          </div>
        </div>
      </section>

      {/* safety */}
      <section id="safety" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-28 md:py-36">
        <Eyebrow>Safety and compliance</Eyebrow>
        <H2>
          Faster never means <span className="mark">less safe.</span>
        </H2>
        <div className="mt-14 grid gap-4 md:grid-cols-2">
          {safety.map(([label, title, body]) => (
            <Card key={label} className="p-8">
              <Label>{label}</Label>
              <h3 className="mt-2 text-2xl font-semibold tracking-tight">{title}</h3>
              <p className="mt-2 leading-relaxed text-muted">{body}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* why we win */}
      <section id="why-we-win" className="scroll-mt-20 border-t border-line">
        <div className="mx-auto max-w-6xl px-5 py-28 md:py-36">
          <Eyebrow>Why we win</Eyebrow>
          <H2 className="max-w-4xl">A small team can now run what slows a plant down.</H2>
          <div className="mt-14 grid gap-px overflow-hidden rounded-2xl border border-line bg-line md:grid-cols-2">
            {whyWin.map(([label, title, body]) => (
              <div key={label} className="bg-card p-8">
                <Label>{label}</Label>
                <h3 className="mt-2 text-xl font-semibold tracking-tight">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* roadmap */}
      <section id="roadmap" className="mx-auto max-w-6xl scroll-mt-20 px-5 pb-28 md:pb-36">
        <Eyebrow>Path to market</Eyebrow>
        <H2 className="max-w-3xl">Revenue from year one, whole plants as the goal.</H2>
        <div className="mt-14">
          <div className="relative h-1 rounded-full bg-line" aria-hidden="true">
            <div className="absolute inset-y-0 left-0 w-[66%] rounded-full bg-green" />
          </div>
          <ol className="mt-8 grid gap-10 md:grid-cols-3">
            {roadmap.map(([step, title, body]) => (
              <li key={step}>
                <Label>{step}</Label>
                <h3 className="mt-2 text-xl font-semibold tracking-tight">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{body}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* CTA */}
      <section id="pilot" className="scroll-mt-20 px-3 pb-3 md:px-5 md:pb-5">
        <div className="green-glow mx-auto max-w-[1400px] overflow-hidden rounded-[32px] px-6 py-24 text-white md:py-32">
          <div className="mx-auto max-w-5xl text-center">
            <p className="font-mono text-xs uppercase tracking-wider text-green">An AI-empowered vertical</p>
            <h2 className="mx-auto mt-5 max-w-4xl font-serif text-5xl leading-[1.02] tracking-[-0.02em] md:text-7xl">
              We don&apos;t sell software to builders. <em className="text-green">We are the builder.</em>
            </h2>
          </div>
          <div className="mx-auto mt-14 grid max-w-4xl gap-4 text-left md:grid-cols-[1.3fr_1fr]">
            <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-7">
              <div className="font-mono text-xs uppercase tracking-wider text-green">Pilot · one real programme</div>
              <p className="mt-3 text-xl leading-snug">
                We draft a real documentation package; your engineers judge it. <span className="text-green">Pay only if it saves time.</span>
              </p>
              <div className="mt-6 flex flex-wrap gap-3">
                <Link href={PILOT_HREF} className="rounded-full bg-green px-6 py-3 font-medium text-ink shadow-[0_0_48px_rgba(118,185,0,0.45)] transition hover:brightness-110">
                  Start a pilot
                </Link>
                <Link href="/demo" className="rounded-full border border-white/20 px-6 py-3 font-medium transition hover:border-white/40">
                  See the agent
                </Link>
              </div>
            </div>
            <div className="rounded-2xl border border-white/10 p-7">
              <div className="font-mono text-xs uppercase tracking-wider text-white/50">Join us</div>
              <p className="mt-3 text-lg leading-snug">
                Hiring a nuclear-licensing co-founder and advisors who have written safety cases and licence applications.
              </p>
              <p className="mt-4 text-sm text-white/50">Berlin</p>
            </div>
          </div>
        </div>
      </section>

      {/* footer */}
      <footer className="mx-auto flex max-w-6xl flex-col gap-3 px-5 py-10 text-xs text-muted md:flex-row md:items-center md:justify-between">
        <span>
          Cherenkov Foundation · Berlin · named after the glow of a reactor pool ·{" "}
          <a className="underline hover:text-ink" href={REPO_URL} target="_blank" rel="noopener noreferrer">GitHub</a>
        </span>
        <span>
          Hero footage: “Timelapse Temelín” by Rkocman,{" "}
          <a className="underline hover:text-ink" href="https://commons.wikimedia.org/wiki/File:Temelin.ogv" target="_blank" rel="noopener noreferrer">Wikimedia Commons</a>,{" "}
          <a className="underline hover:text-ink" href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 4.0</a>, re-encoded for web.
        </span>
      </footer>
    </main>
  );
}
