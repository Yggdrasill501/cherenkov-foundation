import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { ImageResponse } from "next/og";

// Link-preview card for X, LinkedIn, Slack etc. Rendered once at build time (static route).
// Fonts: Instrument Serif and Inter (SIL OFL), bundled in web/assets.

export const alt = "Cherenkov Foundation: we build nuclear power plants. Agents write and cite the licensing paperwork; licensed engineers sign it.";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const INK = "#0c0d0a";
const GREEN = "#76b900";

const font = (f: string) => readFile(join(process.cwd(), "assets", f));

const rows: [string, string, string][] = [
  ["Siting licence", "263/2016 Sb. § 9 odst. 1", "addressed"],
  ["Transboundary notification", "100/2001 Sb. § 13 odst. 1", "partial"],
  ["EIA documentation in German", "100/2001 Sb. § 13 odst. 3", "gap"],
];

const pill: Record<string, { background: string; color: string }> = {
  addressed: { background: GREEN, color: INK },
  partial: { background: "#e8f3d1", color: INK },
  gap: { background: INK, color: "#ffffff" },
};

export default async function Image() {
  const [serif, serifItalic, inter, interSemi] = await Promise.all([
    font("InstrumentSerif-Regular.ttf"),
    font("InstrumentSerif-Italic.ttf"),
    font("Inter-Regular.ttf"),
    font("Inter-SemiBold.ttf"),
  ]);

  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "64px 72px",
          background: `radial-gradient(60% 70% at 85% 110%, rgba(118,185,0,0.35), transparent 70%), ${INK}`,
          color: "#ffffff",
          fontFamily: "Inter",
        }}
      >
        {/* brand */}
        <div style={{ display: "flex", alignItems: "center", gap: 14, fontSize: 28, fontWeight: 600 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "center", width: 34, height: 34, borderRadius: 999, background: "#ffffff" }}>
            <div style={{ width: 14, height: 14, borderRadius: 999, background: GREEN }} />
          </div>
          Cherenkov Foundation
        </div>

        <div style={{ display: "flex", alignItems: "flex-end", justifyContent: "space-between", gap: 48 }}>
          {/* headline */}
          <div style={{ display: "flex", flexDirection: "column", maxWidth: 640 }}>
            <div style={{ display: "flex", flexDirection: "column", fontFamily: "Instrument Serif", fontSize: 104, lineHeight: 0.95, letterSpacing: -2 }}>
              <span>We build nuclear</span>
              <span style={{ fontStyle: "italic", color: GREEN }}>power plants.</span>
            </div>
            <div style={{ marginTop: 28, fontSize: 28, lineHeight: 1.35, color: "rgba(255,255,255,0.7)" }}>
              Agents write and cite the licensing paperwork. Licensed engineers sign it.
            </div>
          </div>

          {/* compliance-matrix card */}
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              width: 400,
              padding: 22,
              borderRadius: 20,
              background: "#ffffff",
              color: INK,
              boxShadow: "0 24px 60px -20px rgba(0,0,0,0.6)",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: 17, fontWeight: 600 }}>Compliance matrix</span>
              <span style={{ fontSize: 13, padding: "3px 10px", borderRadius: 999, background: INK, color: GREEN }}>CZ · as of 2026-12-01</span>
            </div>
            {rows.map(([req, cite, status]) => (
              <div key={req} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 14, paddingTop: 14, borderTop: "1px solid #e2e0d6" }}>
                <div style={{ display: "flex", flexDirection: "column" }}>
                  <span style={{ fontSize: 16 }}>{req}</span>
                  <span style={{ fontSize: 12, color: "#66665e", marginTop: 2 }}>{cite}</span>
                </div>
                <span style={{ fontSize: 13, padding: "3px 10px", borderRadius: 999, ...pill[status] }}>{status}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    ),
    {
      ...size,
      fonts: [
        { name: "Instrument Serif", data: serif, style: "normal", weight: 400 },
        { name: "Instrument Serif", data: serifItalic, style: "italic", weight: 400 },
        { name: "Inter", data: inter, style: "normal", weight: 400 },
        { name: "Inter", data: interSemi, style: "normal", weight: 600 },
      ],
    },
  );
}
