import Link from "next/link";

const REPO_URL = "https://github.com/Yggdrasill501/cherenkov-foundation";
const PDF = "/drawings/cherenkov-1-drawing-set.pdf";
const sheets = [
  ["G-000", "Cover sheet and drawing register"],
  ["C-001", "Site layout plan"],
  ["A-101", "Power block general arrangement"],
  ["A-102", "Reactor building, operating floor"],
  ["A-301", "Reactor building section A-A"],
  ["M-001", "Process flow diagram"],
  ["E-001", "Main single-line diagram"],
  ["S-101", "Foundations and site investigation"],
  ["I-101", "Main control room layout"],
  ["G-201", "Construction logistics plan"],
] as const;

// Phase 9 of the plan: dossier upload → compliance matrix (CZ) → German consultation draft (DE adapter) → sign.
// Until the agent routes exist, this page links the one live piece: versioned retrieval.
export default function Demo() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-24">
      <div className="flex items-center justify-between text-sm">
        <Link href="/" className="text-muted hover:text-ink">← Cherenkov Foundation</Link>
        <a href={REPO_URL} target="_blank" rel="noopener noreferrer" className="text-muted underline decoration-green decoration-2 underline-offset-2 hover:text-ink">
          Source on GitHub ↗
        </a>
      </div>
      <h1 className="mt-6 font-serif text-5xl tracking-tight">Licensing Agent: demo</h1>
      <p className="mt-4 text-muted">
        Fictional project <span className="text-ink font-medium">Cherenkov-1</span>, an SMR in Czechia. The agent builds the Czech compliance matrix,
        then drafts the German-language cross-border consultation package.
      </p>
      <ol className="mt-10 space-y-3 text-sm">
        <li className="rounded-lg border border-line bg-card p-4">1 · Upload dossier → project facts <span className="text-muted">(coming)</span></li>
        <li className="rounded-lg border border-line bg-card p-4">2 · Compliance matrix, CZ, as of submission date <span className="text-muted">(coming)</span></li>
        <li className="rounded-lg border border-line bg-card p-4">3 · German consultation draft, DE adapter <span className="text-muted">(coming)</span></li>
        <li className="rounded-lg border border-line bg-card p-4">
          Live now: versioned retrieval:{" "}
          <a className="underline decoration-green decoration-2 underline-offset-2" href="/api/search?q=siting+licence&jurisdiction=CZ&as_of=2025-06-30">as of 2025-06-30</a>
          {" vs "}
          <a className="underline decoration-green decoration-2 underline-offset-2" href="/api/search?q=siting+licence&jurisdiction=CZ&as_of=2025-07-01">as of 2025-07-01</a>
          <span className="text-muted"> (fixture data)</span>
        </li>
      </ol>

      {/* engineering agent output: concept drawing set */}
      <section id="drawings" className="mt-24 scroll-mt-20 md:-mx-40">
        <p className="text-[13px] font-medium text-green-deep">Engineering agent · drawings</p>
        <h2 className="mt-3 font-serif text-4xl leading-tight tracking-tight">Cherenkov-1 concept drawing set</h2>
        <p className="mt-3 max-w-2xl text-muted">
          From the same project facts, the engineering agent drafts the plant drawings: site plan, general arrangement, reactor building
          plan and section, process flow, single-line diagram, foundations, control room and construction logistics. Ten A3 sheets, one PDF.
        </p>
        <div className="mt-6 flex flex-wrap gap-3 text-sm">
          <a href={PDF} target="_blank" rel="noopener noreferrer" className="rounded-full bg-ink px-5 py-2.5 font-medium text-white transition hover:bg-ink-2">
            Open the PDF ↗
          </a>
          <a href={PDF} download className="rounded-full border border-line bg-card px-5 py-2.5 font-medium transition hover:border-ink/30">
            Download (A3, 10 sheets)
          </a>
        </div>
        <div className="mt-8 overflow-hidden rounded-2xl border border-line bg-card">
          <object data={`${PDF}#view=FitH`} type="application/pdf" className="hidden h-[80vh] w-full md:block" aria-label="Cherenkov-1 concept drawing set">
            <a href={PDF}>Open the drawing set (PDF)</a>
          </object>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/drawings/sheets/02.png" alt="Site layout plan, sheet C-001" className="block w-full md:hidden" />
        </div>
        <ul className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
          {sheets.map(([num, title], i) => (
            <li key={num}>
              <a href={`${PDF}#page=${i + 1}`} target="_blank" rel="noopener noreferrer" className="group block">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={`/drawings/sheets/${String(i + 1).padStart(2, "0")}.png`}
                  alt={`${num} ${title}`}
                  loading="lazy"
                  className="aspect-[420/297] w-full rounded-lg border border-line bg-white object-cover transition group-hover:border-ink/30"
                />
                <span className="mt-1.5 block font-mono text-[11px] text-green-deep">{num}</span>
                <span className="block text-xs text-muted">{title}</span>
              </a>
            </li>
          ))}
        </ul>
        <p className="mt-6 text-xs leading-relaxed text-muted">
          Fictional project. Concept drawings, not for construction. Layout, dimensions and ratings are illustrative, and no sheet makes a
          safety determination: every sheet leaves the check and approval fields for licensed engineers.
        </p>
      </section>
    </main>
  );
}
