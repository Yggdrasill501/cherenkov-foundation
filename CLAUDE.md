# Cherenkov Foundation — CLAUDE.md

## What we're building

Cherenkov Foundation builds nuclear power plants with AI agents doing the paperwork that makes them slow.
The bottleneck in European nuclear is not physics. It is licensing: tens of thousands of pages of
safety analysis, environmental assessment and requirements traceability, written against national law
that changes over time, reviewed by a regulator, and often consulted across borders.

The product in this repo is the **Licensing Agent**. Given a project dossier (design summary, site data,
draft report chapters) it:

1. extracts the project facts (`ProjectFacts`);
2. retrieves the requirements that apply in the jurisdiction **as of a date** (versioned law corpus);
3. builds a **compliance matrix**: every requirement → where the dossier addresses it, or a gap, with citations;
4. drafts submission text (report sections, transboundary consultation documents) in the authority's language;
5. hands everything to licensed humans to review and sign. The agent never makes a safety determination.

Hackathon demo: a fictional SMR project in Czechia ("Cherenkov-1"). The agent builds the Czech compliance
matrix and drafts the German-language transboundary (Espoo / EIA) consultation package for German authorities
and the German public. Same architecture as a cross-border car accident: two jurisdictions, two languages, one set of facts.

Deployed on **Vercel** from **GitHub**. Root `README.md` has the setup.

## Architecture in one picture

```
dossier (PDF/text) ──► extractor (base model) ──► ProjectFacts (JSON)
                                                     │
                           jurisdiction router (project site: CZ; consulted party: DE)
                                                     │
      requirements ◄── retrieval: versioned corpus (Euratom + IAEA + CZ + DE), queried "as of" date
                                                     │
                       base model + country LoRA adapter (cz | de)
                                                     ▼
          ComplianceMatrix + drafted sections (with citations) ──► reviewer UI ──► human sign-off
```

Online (Vercel, TypeScript): `web/` serves the landing page, the demo UI and `/api/*` routes that call
Nebius (OpenAI-compatible) and search a corpus snapshot shipped with the build.
Offline (local, Python): `pipeline/` ingests the corpus, generates synthetic training data, validates it,
trains adapters and runs evals. Its outputs (corpus snapshot, JSON Schemas) are exported into `web/data/`.

Details: `docs/architecture.md`. Pitch logic per phase: `docs/where-we-win.md`.

## Hard constraints

- **Open-weights models only**, served on Nebius Token Factory (OpenAI-compatible API, serverless LoRA).
  Key in `.env` as `NEBIUS_API_KEY` (and in Vercel project env). Never commit `.env`. Never print the key.
- **Fine-tuning context is capped at 8k tokens.** Keep every training example under ~6k tokens.
- **Adapters learn behaviour, never law.** A country adapter learns the regulator's language and terminology,
  document conventions (structure of a safety report, an EIA, a licence application), how to search and cite
  national sources, and how to reason about that licensing system. It must NOT be trained to recite statutes,
  limits, dose values or thresholds. All regulatory content comes from retrieval and is cited.
- **Every regulatory statement carries a citation** (source, act, provision, version date). No citation → the
  agent says it could not verify, or asks.
- **Law is versioned.** Retrieval always queries "as of" a date (default: the submission date set on the project).
- **The agent never makes a safety determination.** It records where the dossier addresses a requirement and
  where it doesn't. "Adequate", "safe", "compliant" are the regulator's and the licensed engineer's call.
  Statuses are about documentation coverage: `addressed | partial | gap | not_applicable | cannot_verify`.
- **Germany context:** §7(1) AtG bars new licences for commercial power reactors in Germany; the last plants shut
  in April 2023. We use German regulation for (a) the German-language adapter, (b) transboundary consultation when
  a neighbour builds, (c) decommissioning, where Germany has the most recent experience in Europe, and (d) KTA-style engineering rigour.
  Never claim we will build a power reactor in Germany.
- **No real personal data.** Projects, sites and people in synthetic data are fictional. Do not imitate a real
  operator's or regulator's branding or documents as if they were genuine.
- **Before using any Nebius endpoint or fine-tuning feature**, check current Nebius docs (model IDs, LoRA support,
  multi-adapter serving and per-request selection, data format, deployment). Do not guess; write findings to `docs/nebius.md`.

## Country layer design

Start with **CZ** (go-to-market: active new build programme) and **DE** (consulted party + decommissioning).
PL, SK, NL, SE next. Design for 27 without building 27.

- Base model: shared. Prefer a European open model (e.g. Mistral) if it supports LoRA on Nebius and matches Qwen3 on our evals; record in `docs/decisions.md`.
- EU/international layer: prompts + retrieval over Euratom directives, WENRA reference levels, IAEA safety standards. Only train an EU adapter if evals show prompts aren't enough.
- Country adapters: one LoRA per country, NOT per country × domain. Domain (licensing, EIA, decommissioning) comes from retrieval, tools and prompts.
- Router: picks the adapter per output document from the authority it is addressed to. Log which adapter produced each part (`adapter_trace`).
- Adapter interface: same inputs (`ProjectFacts`, retrieved provisions, task) → same output schema. Adding a country never changes the pipeline.

## Versioned corpus

- Official sources only. Exact URLs + licence/reuse terms per source in `pipeline/corpus/SOURCES.md`. Check reuse is permitted before ingesting.
- One record per provision: `{jurisdiction, source, act_id, act_title, provision_id, text, language, valid_from, valid_to, url, retrieved_at, binding}`.
- `search(query, jurisdiction, as_of, k)` returns only provisions valid on `as_of`, each with a ready citation string.
- Hybrid search (keyword + embeddings from an open model).
- Hackathon scope: the provisions the demo touches (licensing stages and application contents, safety analysis report contents, EIA + transboundary consultation, siting criteria) for CZ, DE, Euratom, Espoo.
- `pipeline/scripts/prove_as_of.py` shows two versions of one provision and proves `as_of` picks the right one.

## Schemas

Source of truth: Pydantic in `pipeline/src/cherenkov/schemas.py`. Exported to JSON Schema in `web/data/schemas/`
by `uv run cherenkov export-schemas`. The web app validates against those (zod mirrors in `web/lib/schemas.ts`).

## Working rules

- Small, testable steps. Run code; don't claim it works without running it.
- Record non-obvious decisions in `docs/decisions.md`.
- Ask before spending money on large generation or training runs (state estimated tokens/cost).
- Never put regulatory content into training targets that isn't backed by a retrieved, cited passage.
- Keep the demo path simple: one flow, judge's own input → real output.
- Python: `uv` in `pipeline/`. Web: `pnpm` from the repo root (pnpm workspace + Turborepo; app lives in `web/`), Node ≥ 20 (`.nvmrc`).
