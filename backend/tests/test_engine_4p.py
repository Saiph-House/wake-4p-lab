import json
from pathlib import Path

import pytest

from wake_lab.engine_4p import FourParamLLM, FourParamWeights, softmax


def _load_tick_tock() -> dict:
    data_path = Path(__file__).resolve().parents[1] / "data" / "tick_tock.json"
    return json.loads(data_path.read_text(encoding="utf-8"))


def test_softmax_sums_to_one_and_handles_large_logits() -> None:
    p0, p1 = softmax((1000.0, 1001.0))
    assert pytest.approx(p0 + p1, rel=1e-9) == 1.0
    assert p1 > p0


def test_train_tick_tock_converges_deterministically() -> None:
    dataset = _load_tick_tock()
    model = FourParamLLM(FourParamWeights(alp=0.1, hce=-0.1, shem=-0.1, shaun=0.1))

    history = model.train(tokens=dataset["tokens"], epochs=20, learning_rate=0.5)

    assert len(history) == 20
    assert history[-1]["avg_loss"] < history[0]["avg_loss"]
    assert model.weights.hce > 0.0
    assert model.weights.shem > 0.0
    assert model.weights.alp < 0.0
    assert model.weights.shaun < 0.0
    assert model.generate(dataset["vocab"], start_token=0, steps=5) == (
        "tick tock tick tock tick tock"
    )


def test_rejects_out_of_range_tokens() -> None:
    model = FourParamLLM()
    with pytest.raises(ValueError):
        model.forward(2)
    with pytest.raises(ValueError):
        model.train_step(0, 9)
    with pytest.raises(ValueError):
        model.generate(["tick", "tock"], start_token=5, steps=3)
