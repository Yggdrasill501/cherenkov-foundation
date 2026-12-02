# Architecture: a platform of country specialists

## The idea

We are not building "a model that is good at regulations". We are building a **platform that runs country specialists**:
agents that work the way a senior Czech or German licensing specialist works. They know the procedure, follow the law
as it changes, use the authority's formats, remember every exchange with the regulator, and know when to hand a question to a human.

A fine-tuned model is one of six parts of a specialist, and the easiest one to replace.

| Part of a country specialist | What it gives | Implemented as | Changes how often |
|---|---|---|---|
| 1. **Law, versioned** | What the rules are, on any date | Corpus per country with `valid_from/valid_to`; watcher that detects changes on official portals | Daily |
| 2. **Procedure graph** | Which stage we are in, what comes next, which authority, which documents, which deadlines and participation steps | Data: a state machine per country and phase, each step cited | When law changes |
| 3. **Tools** | Acting, not just answering: search law, check citations, draft in authority templates, schedule deadlines, escalate | Shared tool set with country-specific implementations | Rarely |
| 4. **Case file (memory)** | Everything submitted, every regulator question and answer, every commitment made | Per-project store; retrieval over it | Every interaction |
| 5. **Country adapter** | Thinks, writes and cites like a local: register, terminology, document structure, the order a specialist works in | LoRA on the shared base model, trained on tool-use trajectories | Per release |
| 6. **Human specialist** | Licensed judgement and signature; their edits become eval and training data | Reviewer console, escalation queue | Always in the loop |

Adding a country means adding a **Country Pack** (parts 1, 2, 5 and a named human expert, plus templates and a glossary). The platform does not change.

## The platform

```
                         ┌──────────────────────────────────────────────┐
  project / regulator ─► │  Orchestrator (project lead agent)           │
  questions, dossiers    │  plans work across jurisdictions, assigns    │
                         │  tasks, merges results, tracks deadlines     │
                         └───────┬──────────────┬──────────────┬────────┘
                                 ▼              ▼              ▼
                         ┌────────────┐ ┌────────────┐ ┌────────────┐
                         │ CZ         │ │ DE         │ │ PL, SK …   │  country specialists
                         │ specialist │ │ specialist │ │ (packs)    │  = adapter + tools + pack data
                         └─────┬──────┘ └─────┬──────┘ └─────┬──────┘
                               └──────────────┼──────────────┘
   shared core ───────────────────────────────┼──────────────────────────────────────────────
   Law service (search as_of, change watch) · Procedure service · Case file · Validation gate
   (citations exist + valid on date, no safety verdicts, schema) · Audit log · Reviewer console · Eval harness
   ───────────────────────────────────────────┼──────────────────────────────────────────────
                                              ▼
                     Models on Nebius: Qwen3-14B base (+ CZ / DE LoRA), teacher, embeddings
```

The **validation gate** is code, not prompting. Nothing leaves the platform unless every citation exists in the law service,
is valid on the date it was checked against, and no sentence states a safety verdict. Failing items become `cannot_verify` and go to a human.

## How a specialist works (agent loop)

Tools (one definition in `pipeline/src/cherenkov/tools.py`, shared by training data and the web runtime):

| Tool | Does |
|---|---|
| `search_law(query, jurisdiction, as_of, k)` | Versioned retrieval with ready citations |
| `get_procedure_stage(jurisdiction, phase)` | Stage, required documents, authority, participation steps, deadlines |
| `check_citation(jurisdiction, act_id, provision_id, as_of)` | Exists and valid on that date? |
| `draft_document(kind, language, outline)` | Drafts in the authority's template |
| `ask_human_expert(question, reason)` | Escalates to the licensed country specialist |
| `record_commitment(text, due_date)` | Writes a promise to the regulator into the case file |

A typical episode: task arrives → specialist checks the procedure stage → searches law as of the submission date →
checks citations → drafts, or asks when facts are missing, or escalates when judgement is needed → the gate validates → a human reviews.

## Example: Cherenkov-1 (the demo)

1. The orchestrator receives the dossier of a fictional Czech SMR. It sees the site is near the border, so cross-border EIA consultation applies.
2. The **CZ specialist** finds the current licensing stage, builds the compliance matrix against Czech law as of the submission date, and lists the gaps.
3. The **DE specialist** drafts the German-language consultation package for German authorities and the public, citing German and EU transboundary provisions.
4. Both specialists write to the same case file. Facts must agree across languages; the eval harness checks that.
5. A German comment comes back. The DE specialist maps it to the requirement, drafts a reply, and records any commitment with a due date.
6. Humans review and sign in the console.

## Online vs offline

| | Online (`web/`, Vercel) | Offline (`pipeline/`, local / GPU) |
|---|---|---|
| Language | TypeScript, Next.js | Python, uv |
| Does | Landing, demo UI, orchestrator + specialist agent loop (`/api/*`), validation gate | Corpus ingest + change watch, procedure graphs, datagen, validators, LoRA training, evals |
| Calls | Nebius (OpenAI-compatible, tool calling) | Nebius (teacher, fine-tuning jobs) |
| Reads | `web/data/corpus.json`, `web/data/schemas/*.json`, tool definitions | `pipeline/corpus/**`, `pipeline/data/**` |

Hackathon: the corpus ships with the build and the case file lives in the browser session. After the hackathon, the case file and
law service move to Postgres + pgvector (decision pending), and long agent runs move to background jobs.

## Serving on Nebius (from `docs/nebius.md`)

- Base model: `Qwen/Qwen3-14B`, LoRA (no European model can be fine-tuned on Nebius, see D-007).
- Fine-tuned adapters are served only on **dedicated endpoints** (custom weights in beta, on request). Assume one endpoint per adapter; ask Nebius support about multi-LoRA.
- Demo fallback if the beta isn't granted in time: base model + prompt + tools on serverless, and the adapter's eval wins shown from offline runs.
- Fine-tuning data stays in the EU (Finland). Dedicated endpoints can be pinned to an EU region. That is the sovereignty story.

## Fine-tuning trains how the specialist works

The adapter learns **behaviour**: which tool to call when, in what order a specialist works, how to write and cite in that
country's register, when to ask and when to escalate. It never learns rule text, limits or numbers; those come from tools.

Training examples are **tool-use trajectories**: the teacher chooses the calls, our code executes them against the real corpus,
so tool results are real, not invented. The validators reject any final answer whose citations weren't returned by a tool in that episode.
Size: ~300 per country to test the pipeline, then 1–1.5k. A human reviews 10–20%.

## Evals

Compare *base + prompt + tools* vs *base + adapter + tools* per country:
- task outcome: requirement coverage, status accuracy, draft quality (human-rated sample);
- trajectory: right tools, right order, no wasted calls, correct escalation and asking;
- safety rails: citation validity, uncited-claim rate (~0), safety-verdict rate (~0);
- language and terminology correctness; cross-specialist fact consistency.

Keep an adapter only where it beats prompting.

## Core schemas (`pipeline/src/cherenkov/schemas.py`)

`Provision`, `Citation`, `ProjectFacts`, `ComplianceItem` (coverage status, evidence, citations), `ComplianceMatrix`, `DraftSection`.
Next: `ProcedureStage`, `CaseFileEntry` (submission, regulator question, answer, commitment), `Trajectory`.

## Business shape (for the pitch)

Cherenkov is a **developer** that builds plants; the specialist platform is the internal edge that collapses licensing time and cost.
Each country we enter adds a Country Pack, which makes the next project there faster. Later the platform can be licensed to
other developers, utilities and regulators.
