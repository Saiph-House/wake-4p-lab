import sqlite3
from pathlib import Path

from fastapi import HTTPException
import pytest

from wake_lab.api import RunRequest, create_app
from wake_lab.ledger import RunLedger

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _get_endpoint(app, path: str, method: str):
    for route in app.routes:
        if getattr(route, "path", None) == path and method in getattr(route, "methods", set()):
            return route.endpoint
    raise AssertionError(f"Route {method} {path} not found")


def test_ledger_append_only_and_retrieval(tmp_path: Path) -> None:
    db_path = tmp_path / "runs.db"
    ledger = RunLedger(db_path=db_path)

    sample = {
        "status": "VERIFIED",
        "config": {"dataset_name": "tick_tock"},
        "final_loss": 0.05,
        "generated": "tick tock tick tock tick tock",
    }
    run_id = ledger.append(sample, run_id="RUN-FIXED-001")
    fetched = ledger.get(run_id)

    assert fetched is not None
    assert fetched["run_id"] == "RUN-FIXED-001"
    assert fetched["dataset_name"] == "tick_tock"
    assert fetched["status"] == "VERIFIED"

    # Append-only primary key protection
    with pytest.raises(sqlite3.IntegrityError):
        ledger.append(sample, run_id="RUN-FIXED-001")

    recent = ledger.list_recent(limit=5)
    assert len(recent) == 1
    assert recent[0]["run_id"] == "RUN-FIXED-001"


def test_api_health_datasets_run_and_lookup(tmp_path: Path) -> None:
    app = create_app(data_dir=DATA_DIR, db_path=tmp_path / "api_runs.db")

    health_fn = _get_endpoint(app, "/api/health", "GET")
    datasets_fn = _get_endpoint(app, "/api/datasets", "GET")
    run_fn = _get_endpoint(app, "/api/run", "POST")
    get_run_fn = _get_endpoint(app, "/api/runs/{run_id}", "GET")
    list_runs_fn = _get_endpoint(app, "/api/runs", "GET")

    assert health_fn()["status"] == "ok"
    assert health_fn()["bind"] == "127.0.0.1"
    assert "tick_tock" in datasets_fn()["datasets"]

    resp = run_fn(RunRequest(dataset_name="tick_tock", epochs=20, steps=5))
    assert resp.result["status"] == "VERIFIED"
    assert resp.result["generated"] == "tick tock tick tock tick tock"

    fetched = get_run_fn(resp.run_id)
    assert fetched["run_id"] == resp.run_id
    assert fetched["status"] == "VERIFIED"
    assert len(list_runs_fn(limit=10)["runs"]) == 1


def test_api_missing_dataset_and_run_return_404(tmp_path: Path) -> None:
    app = create_app(data_dir=DATA_DIR, db_path=tmp_path / "api_404.db")

    run_fn = _get_endpoint(app, "/api/run", "POST")
    get_run_fn = _get_endpoint(app, "/api/runs/{run_id}", "GET")

    with pytest.raises(HTTPException) as exc_ds:
        run_fn(RunRequest(dataset_name="does_not_exist"))
    assert exc_ds.value.status_code == 404

    with pytest.raises(HTTPException) as exc_run:
        get_run_fn("RUN-MISSING")
    assert exc_run.value.status_code == 404
