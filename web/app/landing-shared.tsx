// Shared bits for the landing page mockups.
// Project Cherenkov-1 is fictional and the requirement → dossier mapping is illustrative, but every citation below is a
// real provision from web/data/corpus.json, valid on the mock submission date (SUBMISSION_DATE).

export const SUBMISSION_DATE = "2026-12-01";

export type Status = "addressed" | "partial" | "gap" | "cannot_verify";

export const matrixRows: { req: string; where: string; status: Status; cite: string }[] = [
  { req: "Siting licence from the regulator", where: "Application, ch. 1", status: "addressed", cite: "263/2016 Sb. § 9 odst. 1 · v. 2025-07-01" },
  { req: "Decision timeline in the schedule", where: "Schedule, § 3", status: "addressed", cite: "263/2016 Sb. § 19 odst. 2 · v. 2025-07-01" },
  { req: "Transboundary notification", where: "EIA notice, partly", status: "partial", cite: "100/2001 Sb. § 13 odst. 1 · v. 2017-11-01" },
  { req: "EIA documentation in German", where: "not found", status: "gap", cite: "100/2001 Sb. § 13 odst. 3 · v. 2017-11-01" },
];

const statusStyle: Record<Status, string> = {
  addressed: "bg-green text-ink",
  partial: "bg-green-soft text-ink",
  gap: "bg-ink text-white",
  cannot_verify: "border border-line text-muted",
};

export function StatusPill({ s }: { s: Status }) {
  return (
    <span className={`rounded-full px-2 py-0.5 font-mono text-[10px] leading-4 whitespace-nowrap ${statusStyle[s]}`}>
      {s}
    </span>
  );
}

export function Eyebrow({ children, dark = false }: { children: React.ReactNode; dark?: boolean }) {
  return (
    <p
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${
        dark ? "border-white/15 text-white/70" : "border-line bg-card text-muted"
      }`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-green" aria-hidden="true" />
      {children}
    </p>
  );
}
