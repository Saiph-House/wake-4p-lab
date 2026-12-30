"""Localhost-only FastAPI bridge for the 4-parameter Wake-Mux sandbox."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from wake_lab.channels import (
    HIGH_LOSS_THRESHOLD,
    MAX_EPOCHS,
    MAX_LEARNING_RATE,
    MAX_STEPS,
    MAX_TOKENS,
    RunConfig,
    run_wake_mux,
)
from wake_lab.ledger import RunLedger

BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = BACKEND_ROOT / "data"
DEFAULT_DB_PATH = BACKEND_ROOT / "runs.db"


class RunRequest(BaseModel):
    """Strict Pydantic v2 payload accepted by POST /api/run."""

    dataset_name: str = Field(default="tick_tock", min_length=1, max_length=64)
    epochs: int = Field(default=20)
    learning_rate: float = Field(default=0.5)
    start_token: int = Field(default=0)
    steps: int = Field(default=5)
    initial_weights: dict[str, float] | None = Field(default=None)


class RunResponse(BaseModel):
    """Typed response returned by POST /api/run."""

    run_id: str
    result: dict[str, Any]


def create_app(
    data_dir: Path = DEFAULT_DATA_DIR,
    db_path: Path = DEFAULT_DB_PATH,
) -> FastAPI:
    """App factory allowing isolated temporary paths during pytest runs."""
    app = FastAPI(
        title="wake-4p-lab API",
        version="0.1.0",
        description="Localhost-only API for the 4-parameter LLM and 4-channel Wake-Mux sandbox.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:5173",
            "http://localhost:5173",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    ledger = RunLedger(db_path=db_path)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "bind": "127.0.0.1",
            "bounds": {
                "max_epochs": MAX_EPOCHS,
                "max_steps": MAX_STEPS,
                "max_tokens": MAX_TOKENS,
                "max_learning_rate": MAX_LEARNING_RATE,
                "high_loss_threshold": HIGH_LOSS_THRESHOLD,
            },
        }

    @app.get("/api/datasets")
    def list_datasets() -> dict[str, list[str]]:
        if not data_dir.is_dir():
            return {"datasets": []}
        names = sorted(p.stem for p in data_dir.glob("*.json") if p.is_file())
        return {"datasets": names}

    @app.post("/api/run", response_model=RunResponse)
    def execute_run(req: RunRequest) -> RunResponse:
        cfg = RunConfig(
            dataset_name=req.dataset_name,
            epochs=req.epochs,
            learning_rate=req.learning_rate,
            start_token=req.start_token,
            steps=req.steps,
            initial_weights=req.initial_weights,
        )
        try:
            pipeline_result = run_wake_mux(config=cfg, data_dir=data_dir)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        result_dict = pipeline_result.to_dict()
        run_id = ledger.append(result_dict)
        return RunResponse(run_id=run_id, result=result_dict)

    @app.get("/api/runs")
    def list_runs(limit: int = 20) -> dict[str, list[dict[str, Any]]]:
        return {"runs": ledger.list_recent(limit=limit)}

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str) -> dict[str, Any]:
        record = ledger.get(run_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
        return record

    return app


app = create_app()
