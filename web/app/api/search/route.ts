import { NextResponse } from "next/server";
import { z } from "zod";
import { search, type Hit } from "@/lib/corpus";
import { callService, serviceUrl } from "@/lib/services";

const Query = z.object({
  q: z.string().min(1),
  jurisdiction: z.string().default("CZ,DE,EU,INTL"),
  as_of: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).default(() => new Date().toISOString().slice(0, 10)),
  k: z.coerce.number().int().min(1).max(20).default(5),
});

// GET /api/search?q=siting+licence&jurisdiction=CZ&as_of=2025-06-30
// Asks the internal `pipeline` service (live corpus) when it is bound; otherwise, or if it fails,
// searches the snapshot in web/data/corpus.json. `source` says which one answered.
export async function GET(req: Request) {
  const params = Object.fromEntries(new URL(req.url).searchParams);
  const parsed = Query.safeParse(params);
  if (!parsed.success) return NextResponse.json({ error: z.treeifyError(parsed.error) }, { status: 400 });
  const { q, jurisdiction, as_of, k } = parsed.data;

  if (serviceUrl("PIPELINE_URL", "search")) {
    const qs = new URLSearchParams({ q, jurisdiction, as_of, k: String(k) });
    try {
      const live = await callService<{ as_of: string; hits: Hit[] }>("PIPELINE_URL", `search?${qs}`);
      return NextResponse.json({ ...live, source: "pipeline" });
    } catch (err) {
      console.error("[api/search] pipeline service failed, using snapshot:", err);
    }
  }
  return NextResponse.json({ as_of, hits: search(q, jurisdiction.split(","), as_of, k), source: "snapshot" });
}
