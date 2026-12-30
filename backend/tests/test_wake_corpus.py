from pathlib import Path

from wake_lab.api import create_app
from wake_lab.channels import RunConfig, run_wake_mux

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _get_endpoint(app, path: str, method: str):
    for route in app.routes:
        if getattr(route, "path", None) == path and method in getattr(route, "methods", set()):
            return route.endpoint
    raise AssertionError(f"Route {method} {path} not found")


def test_wake_pairs_converges_cleanly() -> None:
    result = run_wake_mux(RunConfig(dataset_name="wake_pairs", epochs=20, steps=3), DATA_DIR)

    assert result.status == "VERIFIED"
    assert result.generated == "riverrun past riverrun past"
    assert result.final_loss is not None and result.final_loss < 0.2
    assert result.flags == []


def test_wake_noisy_triggers_high_loss_flag() -> None:
    result = run_wake_mux(RunConfig(dataset_name="wake_noisy", epochs=10, steps=3), DATA_DIR)

    assert result.status == "VERIFIED"
    assert result.final_loss is not None and result.final_loss > 0.65
    assert any(flag.startswith("HIGH_LOSS_FLAG:") for flag in result.flags)


def test_api_discovers_all_three_datasets(tmp_path: Path) -> None:
    app = create_app(data_dir=DATA_DIR, db_path=tmp_path / "datasets.db")
    list_fn = _get_endpoint(app, "/api/datasets", "GET")
    datasets = list_fn()["datasets"]

    assert datasets == ["tick_tock", "wake_noisy", "wake_pairs"]
