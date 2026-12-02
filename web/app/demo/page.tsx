import Link from "next/link";

// Phase 9 of the plan: dossier upload → compliance matrix (CZ) → German consultation draft (DE adapter) → sign.
// Until the agent routes exist, this page links the one live piece: versioned retrieval.
export default function Demo() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-24">
      <Link href="/" className="text-sm text-muted hover:text-ink">← Cherenkov Foundation</Link>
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
    </main>
  );
}
