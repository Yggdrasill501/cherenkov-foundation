"use client";

import { useEffect, useState } from "react";

export const PDF = "/drawings/cherenkov-1-drawing-set.pdf";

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

const src = (i: number) => `/drawings/sheets/${String(i + 1).padStart(2, "0")}.png`;

/* Big sheet viewer: current sheet large, thumbnails below, arrow keys to page. Images are PNG renders of the PDF. */
export function SheetViewer() {
  const [i, setI] = useState(1);
  const n = sheets.length;
  const go = (d: number) => setI((v) => (v + d + n) % n);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "ArrowRight") go(1);
      if (e.key === "ArrowLeft") go(-1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const [num, title] = sheets[i];

  return (
    <div className="overflow-hidden rounded-[24px] border border-line bg-card shadow-[0_24px_60px_-24px_rgba(12,13,10,0.35)]">
      {/* toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-4 py-3 text-sm">
        <div className="flex min-w-0 items-center gap-3">
          <span className="rounded-full bg-ink px-2.5 py-0.5 font-mono text-[11px] text-green">{num}</span>
          <span className="truncate font-medium">{title}</span>
          <span className="hidden font-mono text-[11px] text-muted sm:inline">
            sheet {i + 1} / {n} · rev 0 · concept
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => go(-1)} className="rounded-full border border-line px-3 py-1.5 hover:border-ink/30" aria-label="Previous sheet">
            ←
          </button>
          <button onClick={() => go(1)} className="rounded-full border border-line px-3 py-1.5 hover:border-ink/30" aria-label="Next sheet">
            →
          </button>
          <a
            href={`${PDF}#page=${i + 1}`}
            target="_blank"
            rel="noopener noreferrer"
            className="rounded-full bg-ink px-4 py-1.5 font-medium text-white transition hover:bg-ink-2"
          >
            Open PDF ↗
          </a>
        </div>
      </div>

      {/* sheet */}
      <a href={`${PDF}#page=${i + 1}`} target="_blank" rel="noopener noreferrer" className="block bg-white">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img key={i} src={src(i)} alt={`${num} ${title}`} className="tour-in block aspect-[420/297] w-full" />
      </a>

      {/* thumbnails */}
      <div className="flex gap-2 overflow-x-auto border-t border-line bg-paper p-3">
        {sheets.map(([sn, st], j) => (
          <button
            key={sn}
            onClick={() => setI(j)}
            className={`shrink-0 rounded-lg border-2 p-0.5 text-left transition ${j === i ? "border-green" : "border-transparent hover:border-line"}`}
            aria-label={`${sn} ${st}`}
            aria-current={j === i}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={src(j)} alt="" loading="lazy" className="aspect-[420/297] w-28 rounded-md border border-line bg-white" />
            <span className="mt-1 block px-0.5 font-mono text-[10px] text-muted">{sn}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
