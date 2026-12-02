# Where we win, phase by phase

The thesis: a nuclear plant is a physics problem wrapped in a documentation problem, and the documentation problem
sets the schedule. Olkiluoto 3 took about 18 years from construction start to regular production (2005 → 2023),
Flamanville 3 about 17 (2007 → grid connection 2024). Delays come from design changes, supply-chain quality failures
and licensing iterations, all of which sit in documents.

Who we compete with at each step:
- **Engineering consultancies**: excellent people, manual, paid by the hour. Their incentive is more hours.
- **Generic AI copilots**: fast, but closed models on non-EU infrastructure, no versioned law, no citations a regulator accepts.
- **Document management systems**: store the documents but can't read or reason over them.

Our edge in one line: **cited, versioned, per-country regulatory reasoning on open-weights models the customer can host themselves.**
Nuclear design information can fall under export control (EU dual-use rules), so self-hostable open weights are a requirement, not a nice-to-have.

---

| # | Phase | What is slow today | What the agent does | Why we win |
|---|---|---|---|---|
| 0 | **Site screening** | Consultants assess candidate sites one by one | Screens sites against the siting criteria retrieved for that country (seismic, flooding, population, cooling water), with a cited reason for each exclusion | Same pipeline for every country; adding a country = corpus + small adapter |
| 1 | **Siting licence** | Application assembled by hand from dozens of studies | Compliance matrix of siting requirements → dossier evidence; drafts the application structure | Matrix is versioned to the submission date; when a decree changes, we re-run and diff |
| 2 | **EIA + transboundary (Espoo)** | Neighbouring states and their public must be consulted in their own language; translation and response handling take months | Drafts the transboundary documentation in German (and other languages), tracks comments from the public and authorities, maps each to a requirement and a response | **Demo flow.** Country adapters write in the authority's own register, not as a translation |
| 3 | **Safety report (PSAR) → construction licence** | Thousands of pages; requirement traceability is kept in spreadsheets | Requirement ↔ chapter traceability, gap detection, drafts of descriptive sections, answers to regulator questions (RAIs) with citations | Every sentence cites a provision valid on the date; uncited claims are blocked in code |
| 4 | **Supply chain qualification** | Nuclear-grade QA paperwork; a missing certificate can stop a site | Checks supplier documentation against the QA requirements that apply (national + code/standard), flags gaps before parts ship | One schema for every document type, so a new standard is new data, not new code |
| 5 | **Construction QA** | Nonconformance reports, inspection records, as-built vs design | Classifies NCRs, links them to affected requirements and safety-report chapters, drafts dispositions for the engineer to sign | Change impact analysis across the whole dossier in minutes |
| 6 | **Commissioning → operating licence** | Final safety report + technical specifications rebuilt from as-built | Regenerates affected chapters from as-built data, keeps traceability intact | The matrix from phase 3 carries through: no restart |
| 7 | **Operation** | Periodic safety reviews (about every 10 years), event reporting, modifications | Re-runs the matrix against the law **as of** today and lists what changed since licence | Versioned corpus makes "what changed" a query |
| 8 | **Decommissioning** | Germany is dismantling a whole fleet; licence applications for dismantling are large and repetitive | DE adapter drafts decommissioning licence chapters against German law | Germany's recent experience is the best training ground in Europe, and it's revenue while new builds are licensed |

## The moats that grow

1. **Reviewer-verified eval sets per country.** Native-language nuclear engineers mark examples correct. Slow to build and hard to copy.
2. **Versioned corpora with history.** Anyone can scrape current law; few keep every past version with valid-from/valid-to dates.
3. **Regulator question log.** Every question a regulator asks, and the answer that closed it, becomes training data (behaviour) and retrieval data (content).
4. **Cost per country.** One base model + one small adapter + a corpus. Competitors build per-country teams.

## What we never claim

- The agent does not decide whether something is safe. Licensed engineers and the regulator do.
- We do not plan power reactors in Germany (§7(1) AtG forbids new licences). German regulation is for language, cross-border consultation and decommissioning.
