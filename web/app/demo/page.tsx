import type { Metadata } from "next";
import Link from "next/link";
import { CORPUS_SIZE, search } from "@/lib/corpus";
import { PDF, SheetViewer } from "./sheet-viewer";

const REPO_URL = "https://github.com/Yggdrasill501/cherenkov-foundation";

const DEMO_TITLE = "Demo: Cherenkov-1";
const DEMO_DESCRIPTION =
  "Fictional SMR project in Czechia: a ten-sheet concept drawing set, and the licensing agent's versioned retrieval of the law in force on a given date.";

export const metadata: Metadata = {
  title: DEMO_TITLE,
  description: DEMO_DESCRIPTION,
  openGraph: { type: "website", siteName: "Cherenkov Foundation", title: DEMO_TITLE, description: DEMO_DESCRIPTION, url: "/demo" },
  twitter: { card: "summary_large_image", title: DEMO_TITLE, description: DEMO_DESCRIPTION },
};

// One query, two dates either side of the 2025-07-01 amendment of the Czech Atomic Act (263/2016 Sb.).
const QUERY = "povolení k umístění jaderného zařízení";
const PROVISION = "§ 9 odst. 1";
const DATES = ["2025-06-30", "2025-07-01"] as const;
const apiHref = (day: string) => `/api/search?${new URLSearchParams({ q: QUERY, jurisdiction: "CZ", as_of: day })}`;
const versions = DATES.map((day) => ({
  day,
  hit: search(QUERY, ["CZ"], day, 5).find((h) => h.provision.provision_id === PROVISION && h.provision.act_id === "263/2016 Sb."),
}));
const other = (day: string) => versions.find((v) => v.day !== day)?.hit?.provision.text.split("\n") ?? [];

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

      {/* licensing agent: versioned retrieval, rendered from the corpus snapshot at build time */}
      <section className="mt-20">
        <p className="text-[13px] font-medium text-green-deep">Licensing agent</p>
        <h2 className="mt-2 font-serif text-3xl tracking-tight md:text-4xl">Then the paperwork, cited to the law in force.</h2>
        <p className="mt-3 max-w-2xl text-muted">
          Law is versioned. The agent asks for the provisions valid on the submission date, so the same question on two dates returns
          different law. Here the Czech Atomic Act&apos;s licensing list, one day apart:
        </p>
        <div className="mt-6 grid gap-4 md:grid-cols-2">
          {versions.map(({ day, hit }) => (
            <div key={day} className="rounded-2xl border border-line bg-card p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-ink px-3 py-1 font-mono text-[11px] text-white">as of {day}</span>
                <a
                  href={apiHref(day)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-mono text-[11px] text-muted underline decoration-line underline-offset-2 hover:text-ink"
                >
                  /api/search ↗
                </a>
              </div>
              {hit ? (
                <>
                  <p className="mt-3 font-mono text-[11px] text-muted">{hit.citation}</p>
                  <ul className="mt-3 space-y-1 text-[13px] leading-snug" lang="cs">
                    {hit.provision.text.split("\n").map((line, j) => (
                      <li
                        key={j}
                        className={
                          other(day).includes(line) ? "" : "-mx-2 rounded-md bg-green-soft px-2 py-0.5"
                        }
                      >
                        {line}
                      </li>
                    ))}
                  </ul>
                  <a href={hit.provision.url} target="_blank" rel="noopener noreferrer" className="mt-3 inline-block text-xs text-muted underline underline-offset-2 hover:text-ink">
                    Official text, e-Sbírka ↗
                  </a>
                </>
              ) : (
                <p className="mt-3 text-sm text-muted">No provision found.</p>
              )}
            </div>
          ))}
        </div>
        <p className="mt-3 text-xs text-muted">
          Highlighted lines differ between the two versions. Real provisions from the corpus behind the agent ({CORPUS_SIZE} provisions: Czech
          and German atomic and EIA acts, two EU directives).
        </p>
      </section>
    </main>
  );
}
