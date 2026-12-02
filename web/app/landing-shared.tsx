// Shared bits for the landing page mockups. Everything shown is illustrative: fictional project, fixture law.

export type Status = "addressed" | "partial" | "gap" | "cannot_verify";

export const matrixRows: { req: string; where: string; status: Status }[] = [
  { req: "Site report: seismic hazard", where: "Ch. 2.5, §2.5.1", status: "addressed" },
  { req: "Site report: flooding", where: "Ch. 2.4", status: "addressed" },
  { req: "Extreme weather", where: "Ch. 2.3, partly", status: "partial" },
  { req: "Transboundary impact screening", where: "not found", status: "gap" },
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
