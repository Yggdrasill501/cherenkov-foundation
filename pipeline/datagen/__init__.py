"""Synthetic training data for the country LoRA adapters (DE first, CZ with the same code).

Pipeline (run from `pipeline/`):

    uv run python datagen/generate.py --cc de --max-examples 20      # dry-run, mock teacher
    uv run python datagen/validate.py --cc de
    uv run python datagen/build_train.py --cc de

Each script also runs as a module (`uv run python -m datagen.generate ...`). When run as a file, the script
puts `pipeline/` on `sys.path` itself so `import datagen.*` works either way.

Hard rule: adapters learn BEHAVIOUR, never law. Every regulatory statement in a target must be backed by a
provision that was put into the example's context by retrieval, and cited. `validate.py` enforces it in code.
"""
