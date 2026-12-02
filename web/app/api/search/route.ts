import { NextResponse } from "next/server";
import { z } from "zod";
import { search } from "@/lib/corpus";

const Query = z.object({
  q: z.string().min(1),
  jurisdiction: z.string().default("CZ,DE,EU,INTL"),
  as_of: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).default(() => new Date().toISOString().slice(0, 10)),
  k: z.coerce.number().int().min(1).max(20).default(5),
});

// GET /api/search?q=siting+licence&jurisdiction=CZ&as_of=2025-06-30
export function GET(req: Request) {
  const params = Object.fromEntries(new URL(req.url).searchParams);
  const parsed = Query.safeParse(params);
  if (!parsed.success) return NextResponse.json({ error: z.treeifyError(parsed.error) }, { status: 400 });
  const { q, jurisdiction, as_of, k } = parsed.data;
  return NextResponse.json({ as_of, hits: search(q, jurisdiction.split(","), as_of, k) });
}
