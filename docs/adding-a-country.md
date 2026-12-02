# Adding a country

Draft checklist. Finalise after CZ and DE are done.

1. **Sources**: add the official law portal, the regulator's decrees and guides to `pipeline/corpus/SOURCES.md` with URL and reuse terms. Stop if reuse isn't permitted.
2. **Ingest**: write `pipeline/corpus/ingest/<cc>.py` producing `Provision` records with `valid_from`/`valid_to`.
3. **Prove versions**: add one two-version provision to `scripts/prove_as_of.py` and run it.
4. **Router**: add the country code + authority language to `web/lib/router.ts` and `pipeline/src/cherenkov/router.py`.
5. **Data**: run `datagen` with the country's scenario specs (~300), validate, have a native speaker review 10–20%.
6. **Eval baseline**: base + prompt + retrieval.
7. **Train** the adapter only if step 6 shows gaps an adapter can fix; compare; keep it only if it wins.
8. **Export** the corpus snapshot to `web/data/` and deploy.
