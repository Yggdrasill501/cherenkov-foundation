import type { Metadata } from "next";
import { Inter, Instrument_Serif } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin", "latin-ext"], variable: "--font-inter", display: "swap" });
const instrument = Instrument_Serif({
  subsets: ["latin", "latin-ext"],
  weight: "400",
  style: ["normal", "italic"],
  variable: "--font-instrument",
  display: "swap",
});

const TITLE = "Cherenkov Foundation: nuclear power, licensed at software speed";
const DESCRIPTION =
  "We build nuclear power plants in Europe. Open-weights AI agents write, trace and cite the licensing dossier; licensed engineers sign it.";

export const metadata: Metadata = {
  // Absolute base for og:image / twitter:image URLs. Override per environment with NEXT_PUBLIC_SITE_URL.
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "https://cherenkov-foundation.vercel.app"),
  title: { default: TITLE, template: "%s · Cherenkov Foundation" },
  description: DESCRIPTION,
  openGraph: { type: "website", siteName: "Cherenkov Foundation", title: TITLE, description: DESCRIPTION, url: "/" },
  twitter: { card: "summary_large_image", title: TITLE, description: DESCRIPTION },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${instrument.variable}`}>
      <body className="min-h-screen font-sans antialiased">{children}</body>
    </html>
  );
}
