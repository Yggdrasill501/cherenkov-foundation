// Online mirror of pipeline/src/cherenkov/corpus.py. Same as_of semantics: valid_from <= day < valid_to.
import snapshot from "@/data/corpus.json";

export type Provision = {
  jurisdiction: "EU" | "INTL" | "CZ" | "DE";
  source: string;
  act_id: string;
  act_title: string;
  provision_id: string;
  text: string;
  language: string;
  valid_from: string; // YYYY-MM-DD
  valid_to: string | null;
  url: string;
  retrieved_at: string;
  binding: string;
  phases: string[];
};

export type Hit = { provision: Provision; score: number; citation: string };

const provisions = snapshot as Provision[];
export const CORPUS_SIZE = provisions.length;

const tokens = (s: string) => s.toLowerCase().match(/[\p{L}\p{N}_]+/gu) ?? [];

export const validOn = (p: Provision, day: string) => p.valid_from <= day && (p.valid_to === null || day < p.valid_to);

export const citation = (p: Provision) =>
  `${p.provision_id} ${p.act_id} (${p.act_title}), version valid from ${p.valid_from}`;

export function search(query: string, jurisdictions: string[], asOf: string, k = 5): Hit[] {
  const pool = provisions.filter((p) => validOn(p, asOf) && jurisdictions.includes(p.jurisdiction));
  if (!pool.length) return [];
  const docs = pool.map((p) => tokens(`${p.act_title} ${p.provision_id} ${p.text}`));
  const avg = docs.reduce((a, d) => a + d.length, 0) / docs.length;
  const df = new Map<string, number>();
  for (const d of docs) for (const t of new Set(d)) df.set(t, (df.get(t) ?? 0) + 1);
  const q = tokens(query);
  const [k1, b] = [1.5, 0.75];
  return pool
    .map((p, i) => {
      const d = docs[i];
      const tf = new Map<string, number>();
      for (const t of d) tf.set(t, (tf.get(t) ?? 0) + 1);
      let score = 0;
      for (const t of q) {
        const f = tf.get(t);
        if (!f) continue;
        const n = df.get(t)!;
        const idf = Math.log(1 + (docs.length - n + 0.5) / (n + 0.5));
        score += (idf * f * (k1 + 1)) / (f + k1 * (1 - b + (b * d.length) / avg));
      }
      return { provision: p, score, citation: citation(p) };
    })
    .filter((h) => h.score > 0)
    .sort((a, z) => z.score - a.score)
    .slice(0, k);
}
