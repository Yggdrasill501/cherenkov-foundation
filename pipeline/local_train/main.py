"""HTTP entrypoint for the `local_train` Vercel service (internal: reached by `web` through LOCAL_TRAIN_URL).

Read-only status of the local MLX LoRA smoke test: config, dataset sizes, training log tail, eval results if
written. It does NOT train or run inference: MLX needs Apple Silicon and the model weights (models/, gitignored)
are never deployed. Training stays a local command (see README.md).

Local: `uv run uvicorn main:app --reload` (from pipeline/local_train/), or `vercel dev` from the repo root.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI

HERE = Path(__file__).resolve().parent
app = FastAPI(title="Cherenkov local_train", docs_url=None, redoc_url=None)


def _lines(path: Path) -> int | None:
    return sum(1 for line in path.open(encoding="utf-8") if line.strip()) if path.exists() else None


def _read(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.exists() else None


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/status")
def status() -> dict:
    log = _read(HERE / "train.log")
    results = HERE / "results.json"
    return {
        "lora_config": _read(HERE / "lora_config.yaml"),
        "data": {
            "mlx_train": _lines(HERE / "data" / "mlx" / "train.jsonl"),
            "mlx_valid": _lines(HERE / "data" / "mlx" / "valid.jsonl"),
            "trajectories_train": _lines(HERE / "data" / "trajectories_train.jsonl"),
            "trajectories_valid": _lines(HERE / "data" / "trajectories_valid.jsonl"),
            "eval_prompts": _lines(HERE / "data" / "eval_prompts.jsonl"),
        },
        "train_log_tail": log.splitlines()[-40:] if log else None,
        "results": json.loads(results.read_text(encoding="utf-8")) if results.exists() else None,
        "can_train_here": False,
    }
