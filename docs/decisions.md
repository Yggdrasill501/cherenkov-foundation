# Decisions

Format: ID — date — decision — why — revisit when.

**D-001 — 2026-12-02 — Online TypeScript (Vercel), offline Python.**
Vercel deploys Next.js natively; Python there is limited and slow to cold-start. Ingest/training/evals never sit on a
request path. Bridge = `web/data/corpus.json` + `web/data/schemas/*.json`, exported by the pipeline.
Revisit if the corpus outgrows a bundled file (move to a hosted vector DB, e.g. Postgres + pgvector).

**D-002 — 2026-12-02 — First jurisdictions: CZ (go-to-market) + DE (consulted party, decommissioning, adapter).**
Germany bars new commercial reactor licences (§7(1) AtG), so DE is not a build market. Czechia has an active new build
programme and borders DE/AT, so the transboundary flow is real. Revisit after the hackathon: PL next.

**D-003 — 2026-12-02 — Pydantic is the schema source of truth.**
Exported to JSON Schema for the web app; zod mirrors validate model output server-side.

**D-004 — 2026-12-02 — Coverage statuses, not safety verdicts.**
`addressed | partial | gap | not_applicable | cannot_verify`. Keeps the agent out of decisions reserved for licensed humans.

**D-005 — 2026-12-02 — Base model for adapters: `Qwen/Qwen3-14B` (LoRA).** Dense (no merge step), fits one H100,
supports LoRA and tool calls in training data on Nebius. Alternative kept for the baseline: `Qwen3-30B-A3B-Instruct-2507`
(cheap serverless base, but MoE adapters must be merged before deploying). Revisit if a European model gains LoRA support on Nebius.

**D-006 — 2026-12-02 — Landing hero footage: "Timelapse Temelín" (Wikimedia Commons, CC BY-SA 4.0).**
Czech plant matches the CZ go-to-market story; free licence, no stock subscription. Re-encoded to
`web/public/video/temelin.{webm,mp4}` (1600px, no audio, ~2–3 MB) plus a poster frame. CC BY-SA requires attribution:
the credit line in the landing footer must stay. Source: https://commons.wikimedia.org/wiki/File:Temelin.ogv (author Rkocman).
Mock UI on the landing uses the fictional project and fixture law only, labelled "illustrative".

**D-007 — 2026-12-02 — No European base model for now.** No Mistral or other European model can be fine-tuned on Nebius
(docs/nebius.md). The sovereignty story rests on open weights + EU data residency, not on model origin.

**D-008 — 2026-12-02 — Serving: dedicated endpoints, one per adapter.** Nebius serves fine-tuned weights only on dedicated
endpoints (custom weights in beta, on request); multi-LoRA per request is not documented. Ask Nebius support on day 1.
Fallback for the demo: base + prompt + tools on serverless, with adapter wins shown from offline evals.

**D-009 — 2026-12-02 — Product = platform of country specialists, not a fine-tuned model.**
A specialist = versioned law + procedure graph + tools + case file + adapter + human expert. Adapters are trained on
tool-use trajectories (how a specialist works), with tool results executed against the real corpus. Adding a country = a Country Pack.

**D-010 — 2026-12-02 — Vercel services: one project, three services, only `web` public.** Root `vercel.json` deploys
`web` (Next.js, public catch-all), `pipeline` (FastAPI `main:app`, internal live corpus search) and `local_train` (FastAPI
`main:app`, internal read-only training status). `web` holds bindings `PIPELINE_URL` and `LOCAL_TRAIN_URL`.
`/api/search` falls back to the committed snapshot so the demo survives a pipeline outage. `mlx-lm` is marked
`sys_platform == 'darwin'` so `local_train` installs on Vercel's Linux; training and inference stay on the Mac.
Project Root Directory must be the repo root (it was `web` before).
