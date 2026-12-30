import json
from pathlib import Path

from wake_lab.channels import (
    RunConfig,
    ch01_hce_watchdog,
    ch02_shem_sanitize_input,
    run_wake_mux,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def test_run_wake_mux_happy_path_tick_tock() -> None:
    result = run_wake_mux(RunConfig(dataset_name="tick_tock", epochs=20, steps=5), DATA_DIR)

    assert result.status == "VERIFIED"
    assert result.generated == "tick tock tick tock tick tock"
    assert len(result.trace) == 4
    assert [e["channel"] for e in result.trace] == [
        "CH 00 (ALP)",
        "CH 01 (HCE)",
        "CH 02 (Shem)",
        "CH 03 (Shaun)",
    ]
    assert result.final_loss is not None and result.final_loss < 0.2
    assert result.flags == []


def test_ch01_hce_halts_on_excess_epochs() -> None:
    result = run_wake_mux(RunConfig(dataset_name="tick_tock", epochs=999, steps=5), DATA_DIR)

    assert result.status == "HALTED_HCE"
    assert len(result.trace) == 2
    assert result.generated is None
    assert any("epochs=999" in f for f in result.flags)


def test_ch02_shem_quarantines_poison_pill_tokens(tmp_path: Path) -> None:
    bad_file = tmp_path / "poison.json"
    bad_file.write_text(
        json.dumps({"name": "poison", "vocab": ["tick", "tock"], "tokens": [0, 1, 99]}),
        encoding="utf-8",
    )

    result = run_wake_mux(RunConfig(dataset_name="poison", epochs=5, steps=3), tmp_path)

    assert result.status == "QUARANTINED_SHEM"
    assert len(result.trace) == 3
    assert result.generated is None
    assert any("out-of-range" in f for f in result.flags)


def test_ch02_shem_rejects_non_finite_weights() -> None:
    cfg = RunConfig(initial_weights={"alp": float("nan"), "hce": 0.0, "shem": 0.0, "shaun": 0.0})
    ok, issues, _ = ch02_shem_sanitize_input(cfg, {"vocab": ["tick", "tock"], "tokens": [0, 1]})
    assert not ok
    assert any("non-finite" in i for i in issues)


def test_ch01_hce_checks_learning_rate_bounds() -> None:
    ok, event = ch01_hce_watchdog(RunConfig(learning_rate=50.0), {"vocab": ["a", "b"], "tokens": [0, 1]})
    assert not ok
    assert event.status == "HALTED"
