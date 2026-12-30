"""Pure Python 4-parameter bigram language model (alp, hce, shem, shaun)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any


def softmax(logits: tuple[float, float]) -> tuple[float, float]:
    """Numerically stable 2-element softmax."""
    max_val = max(logits)
    exp0 = math.exp(logits[0] - max_val)
    exp1 = math.exp(logits[1] - max_val)
    total = exp0 + exp1
    return (exp0 / total, exp1 / total)


@dataclass
class FourParamWeights:
    """The 2x2 bigram weight matrix named after Finnegans Wake sigla."""

    alp: float = 0.1      # token 0 -> token 0
    hce: float = -0.1     # token 0 -> token 1
    shem: float = -0.1    # token 1 -> token 0
    shaun: float = 0.1    # token 1 -> token 1

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


class FourParamLLM:
    """Minimal, deterministic 2-token, 4-parameter bigram model."""

    def __init__(self, weights: FourParamWeights | None = None) -> None:
        self.weights = weights if weights is not None else FourParamWeights()

    def forward(self, token_id: int) -> tuple[float, float]:
        if token_id == 0:
            return (self.weights.alp, self.weights.hce)
        if token_id == 1:
            return (self.weights.shem, self.weights.shaun)
        raise ValueError(f"Token ID out of range for 2-token model: {token_id}")

    def predict_probs(self, token_id: int) -> tuple[float, float]:
        return softmax(self.forward(token_id))

    def train_step(
        self,
        current_token: int,
        target_token: int,
        learning_rate: float = 0.5,
    ) -> dict[str, Any]:
        if target_token not in (0, 1):
            raise ValueError(f"Target token out of range for 2-token model: {target_token}")

        logits = self.forward(current_token)
        probs = softmax(logits)
        prob_target = max(probs[target_token], 1e-12)
        loss = -math.log(prob_target)

        grad0 = probs[0] - (1.0 if target_token == 0 else 0.0)
        grad1 = probs[1] - (1.0 if target_token == 1 else 0.0)

        if current_token == 0:
            self.weights.alp -= learning_rate * grad0
            self.weights.hce -= learning_rate * grad1
        else:
            self.weights.shem -= learning_rate * grad0
            self.weights.shaun -= learning_rate * grad1

        return {
            "current_token": current_token,
            "target_token": target_token,
            "logits": [round(logits[0], 6), round(logits[1], 6)],
            "probs": [round(probs[0], 6), round(probs[1], 6)],
            "loss": round(loss, 6),
            "weights": {k: round(v, 6) for k, v in self.weights.to_dict().items()},
        }

    def train(
        self,
        tokens: list[int],
        epochs: int = 20,
        learning_rate: float = 0.5,
    ) -> list[dict[str, Any]]:
        if len(tokens) < 2:
            raise ValueError("Training sequence must contain at least 2 tokens.")

        history: list[dict[str, Any]] = []
        for epoch in range(1, epochs + 1):
            epoch_losses: list[float] = []
            for idx in range(len(tokens) - 1):
                step = self.train_step(
                    current_token=tokens[idx],
                    target_token=tokens[idx + 1],
                    learning_rate=learning_rate,
                )
                epoch_losses.append(step["loss"])

            avg_loss = sum(epoch_losses) / len(epoch_losses)
            history.append(
                {
                    "epoch": epoch,
                    "avg_loss": round(avg_loss, 6),
                    "weights": {k: round(v, 6) for k, v in self.weights.to_dict().items()},
                    "p_tick_to_tock": round(self.predict_probs(0)[1], 6),
                    "p_tock_to_tick": round(self.predict_probs(1)[0], 6),
                }
            )
        return history

    def generate(self, vocab: list[str], start_token: int = 0, steps: int = 5) -> str:
        if len(vocab) != 2:
            raise ValueError(f"Expected vocab of length 2, got {len(vocab)}")
        if start_token not in (0, 1):
            raise ValueError(f"Start token out of range: {start_token}")

        token = start_token
        output = [vocab[token]]
        for _ in range(steps):
            probs = self.predict_probs(token)
            token = 0 if probs[0] >= probs[1] else 1
            output.append(vocab[token])
        return " ".join(output)
