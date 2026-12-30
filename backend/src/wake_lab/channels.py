"""4-channel Wake-Mux execution harness wrapping the 4-parameter LLM.

Channels:
- CH 00 (ALP): Raw dataset retrieval into an unformatted staging buffer.
- CH 01 (HCE): Read-only watchdog enforcing compute/epoch/step bounds.
- CH 02 (Shem): Payload validation, NaN/Inf guards, and poison-pill quarantine.
- CH 03 (Shaun): Stateless probabilistic word math (no disk write, no network).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any

from wake_lab.engine_4p import FourParamLLM, FourParamWeights

MAX_EPOCHS = 200
MAX_STEPS = 50
MAX_TOKENS = 256
MAX_LEARNING_RATE = 5.0
HIGH_LOSS_THRESHOLD = 0.65


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class RunConfig:
    """Typed parameters governing a single 4-channel execution run."""

    dataset_name: str = "tick_tock"
    epochs: int = 20
    learning_rate: float = 0.5
    start_token: int = 0
    steps: int = 5
    initial_weights: dict[str, float] | None = None


@dataclass
class ChannelEvent:
    """Single immutable-style trace entry emitted by one Wake-Mux channel."""

    channel: str
    role: str
    status: str
    timestamp: str
    detail: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PipelineResult:
    """Complete lineage artifact returned from a 4-channel run."""

    status: str  # "VERIFIED" | "HALTED_HCE" | "QUARANTINED_SHEM"
    config: dict[str, Any]
    trace: list[dict[str, Any]]
    generated: str | None = None
    final_weights: dict[str, float] | None = None
    final_loss: float | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def ch00_alp_load_dataset(data_dir: Path, dataset_name: str) -> tuple[dict[str, Any], ChannelEvent]:
    """CH 00 (ALP): Load raw dataset JSON into an unformatted staging buffer."""
    dataset_path = (data_dir / f"{dataset_name}.json").resolve()
    if dataset_path.parent != data_dir.resolve() or not dataset_path.is_file():
        raise FileNotFoundError(f"Dataset not found inside data_dir: {dataset_name}")

    payload = json.loads(dataset_path.read_text(encoding="utf-8"))
    event = ChannelEvent(
        channel="CH 00 (ALP)",
        role="The Stream / Raw Context Staging",
        status="OK",
        timestamp=_utc_now(),
        detail={
            "dataset_name": dataset_name,
            "vocab_size": len(payload.get("vocab", [])) if isinstance(payload, dict) else 0,
            "token_count": len(payload.get("tokens", [])) if isinstance(payload, dict) else 0,
        },
    )
    return payload, event


def ch01_hce_watchdog(config: RunConfig, payload: dict[str, Any]) -> tuple[bool, ChannelEvent]:
    """CH 01 (HCE): Read-only resource and boundary check before compute."""
    violations: list[str] = []
    if config.epochs < 1 or config.epochs > MAX_EPOCHS:
        violations.append(f"epochs={config.epochs} outside [1, {MAX_EPOCHS}]")
    if config.steps < 1 or config.steps > MAX_STEPS:
        violations.append(f"steps={config.steps} outside [1, {MAX_STEPS}]")
    if not math.isfinite(config.learning_rate) or not (0.0 < config.learning_rate <= MAX_LEARNING_RATE):
        violations.append(f"learning_rate={config.learning_rate} outside (0, {MAX_LEARNING_RATE}]")

    tokens = payload.get("tokens", []) if isinstance(payload, dict) else []
    if isinstance(tokens, list) and len(tokens) > MAX_TOKENS:
        violations.append(f"token_count={len(tokens)} exceeds {MAX_TOKENS}")

    ok = len(violations) == 0
    event = ChannelEvent(
        channel="CH 01 (HCE)",
        role="The Monument / Read-Only Resource Watchdog",
        status="OK" if ok else "HALTED",
        timestamp=_utc_now(),
        detail={
            "bounds": {
                "max_epochs": MAX_EPOCHS,
                "max_steps": MAX_STEPS,
                "max_tokens": MAX_TOKENS,
                "max_learning_rate": MAX_LEARNING_RATE,
            },
            "violations": violations,
        },
    )
    return ok, event


def ch02_shem_sanitize_input(
    config: RunConfig,
    payload: dict[str, Any],
) -> tuple[bool, list[str], ChannelEvent]:
    """CH 02 (Shem): Validate token IDs, vocab shape, and numeric sanity."""
    issues: list[str] = []

    if not isinstance(payload, dict):
        issues.append("payload must be a JSON object")
    else:
        vocab = payload.get("vocab")
        tokens = payload.get("tokens")

        if not isinstance(vocab, list) or len(vocab) != 2 or not all(isinstance(w, str) and w.strip() for w in vocab):
            issues.append("vocab must be a list of exactly 2 non-empty strings")

        if not isinstance(tokens, list) or len(tokens) < 2:
            issues.append("tokens must be a list of at least 2 integers")
        else:
            bad = [t for t in tokens if not isinstance(t, int) or isinstance(t, bool) or t not in (0, 1)]
            if bad:
                issues.append(f"out-of-range or non-integer token IDs detected: {bad[:5]}")

    if config.start_token not in (0, 1):
        issues.append(f"start_token={config.start_token} out of range (expected 0 or 1)")

    if config.initial_weights is not None:
        required_keys = {"alp", "hce", "shem", "shaun"}
        if set(config.initial_weights.keys()) != required_keys:
            issues.append("initial_weights must contain exactly alp, hce, shem, shaun")
        else:
            for k, v in config.initial_weights.items():
                if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(float(v)):
                    issues.append(f"non-finite weight for {k}: {v}")

    ok = len(issues) == 0
    event = ChannelEvent(
        channel="CH 02 (Shem)",
        role="The Glitch / Input Sanitizer & Quarantine Gate",
        status="OK" if ok else "QUARANTINED",
        timestamp=_utc_now(),
        detail={"issues": issues},
    )
    return ok, issues, event


def ch03_shaun_synthesize(
    config: RunConfig,
    payload: dict[str, Any],
) -> tuple[dict[str, Any], ChannelEvent]:
    """CH 03 (Shaun): Stateless 4-parameter LLM execution (no disk, no network)."""
    if config.initial_weights is not None:
        weights = FourParamWeights(
            alp=float(config.initial_weights["alp"]),
            hce=float(config.initial_weights["hce"]),
            shem=float(config.initial_weights["shem"]),
            shaun=float(config.initial_weights["shaun"]),
        )
    else:
        weights = FourParamWeights()

    model = FourParamLLM(weights=weights)
    history = model.train(
        tokens=payload["tokens"],
        epochs=config.epochs,
        learning_rate=config.learning_rate,
    )
    generated = model.generate(
        vocab=payload["vocab"],
        start_token=config.start_token,
        steps=config.steps,
    )
    final_weights = {k: round(v, 6) for k, v in model.weights.to_dict().items()}
    final_loss = history[-1]["avg_loss"]

    result = {
        "generated": generated,
        "final_weights": final_weights,
        "final_loss": final_loss,
        "history": history,
    }
    event = ChannelEvent(
        channel="CH 03 (Shaun)",
        role="The Validator / Stateless Word-Math Coprocessor",
        status="OK",
        timestamp=_utc_now(),
        detail={
            "generated": generated,
            "final_loss": final_loss,
            "final_weights": final_weights,
        },
    )
    return result, event


def run_wake_mux(config: RunConfig, data_dir: Path) -> PipelineResult:
    """Execute the full 4-channel Wake-Mux pipeline and return full trace lineage."""
    trace: list[ChannelEvent] = []
    flags: list[str] = []

    # CH 00: ALP retrieves raw context
    payload, alp_event = ch00_alp_load_dataset(data_dir=data_dir, dataset_name=config.dataset_name)
    trace.append(alp_event)

    # CH 01: HCE verifies read-only operational bounds
    hce_ok, hce_event = ch01_hce_watchdog(config=config, payload=payload)
    trace.append(hce_event)
    if not hce_ok:
        return PipelineResult(
            status="HALTED_HCE",
            config=asdict(config),
            trace=[e.to_dict() for e in trace],
            flags=list(hce_event.detail["violations"]),
        )

    # CH 02: Shem validates payload and quarantines poison pills
    shem_ok, issues, shem_event = ch02_shem_sanitize_input(config=config, payload=payload)
    trace.append(shem_event)
    if not shem_ok:
        return PipelineResult(
            status="QUARANTINED_SHEM",
            config=asdict(config),
            trace=[e.to_dict() for e in trace],
            flags=issues,
        )

    # CH 03: Shaun runs stateless 4-parameter LLM
    synth, shaun_event = ch03_shaun_synthesize(config=config, payload=payload)
    trace.append(shaun_event)

    # Post-run loss anomaly check surfaced as a flag (non-destructive)
    if not math.isfinite(synth["final_loss"]) or synth["final_loss"] > HIGH_LOSS_THRESHOLD:
        flags.append(f"HIGH_LOSS_FLAG:{synth['final_loss']}")

    return PipelineResult(
        status="VERIFIED",
        config=asdict(config),
        trace=[e.to_dict() for e in trace],
        generated=synth["generated"],
        final_weights=synth["final_weights"],
        final_loss=synth["final_loss"],
        history=synth["history"],
        flags=flags,
    )
