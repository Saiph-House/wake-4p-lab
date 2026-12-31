# wake-4p-lab

**Wake-Mux 4-Channel Execution Harness & CPU-Only 4-Parameter Bigram LLM**

* **DOI:** Pending `v1.0.0` Zenodo mint (backfilled post-release)
* **License:** MIT (software deposit; see `.zenodo.json` and `CITATION.cff`)

## Authorship & Provenance

* **Author:** James J. Hood
* **Affiliation:** Saiph House LLC
* **ORCID:** `https://orcid.org/0009-0002-6456-7295`
* **Repository:** `https://github.com/Saiph-House/wake-4p-lab`

## Scope Boundaries & Exclusions

* **CH 03 Quarantine (`QUARANTINE_CH03`):** `CH 03` (`shaun`) executes stateless probabilistic word math only—no filesystem writes, no database custody, and no outbound network calls.
* **CPU-Only Sandbox (`CPU_ONLY`):** Pure-Python 4-parameter bigram model (`alp`, `hce`, `shem`, `shaun`) with no multi-GB weights or external cloud APIs.
* **Standalone Public Lab (`STANDALONE_NO_SAIPH_CORE`):** Intentionally unlinked from private `saiph-core` and `project-monarch` production infrastructure so anyone can clone and verify independently.
* **Corpus Hygiene:** Full-text *Finnegans Wake* markdown files (`data/`) and SQLite run logs (`runs.db`) remain gitignored; only minimal fixtures live in `backend/data/`.

## Clean-Room Quickstart (One Command)

Requires Ubuntu/POSIX shell and Python 3.12+ (`uv`):

```bash
./scripts/precheck.sh
```

Expected output:

* Forbidden sidecar, DB, and secret-file hygiene check passes.
* `wake_4p_lab_context.xml` validates cleanly.
* `pytest` smoke suite passes (`15 passed`).

## Verification Receipts (`FW-I-05` & `FW-I-07`)

Clean-room checks executed locally against gitignored `data/Book 1.md`:

* **Gate 1 — Anchor Localization (`FW-I-05`):** `6/6` verbatim Episode 5 anchors hit inside Episode 5 (`8,283` tokens), `0/6` in the rest of Book 1 (`72,759` tokens), and `0.000` mean across 200 shuffled trials.
* **Gate 2 & 2B — Decoy + Paper-Town Rejection (`FW-I-05`):** `TP=3 TN=5 FP=0 FN=0` (rejecting Episode 1 decoys and synthetic Wake-Mux reboot phrases).
* **Gate 3 — Cross-Episode Generalization (`FW-I-07`):** `TP=6 TN=6 FP=0 FN=0`, `true_in_other=0`, `shuffled_ep7_mean=0.000` across Episode 7 (`9,642` tokens) and the rest of Book 1 (`71,400` tokens).
* **Heuristic Routing Sanity Check (`SCENE 05`):** `3/3` exact channel matches (`CH_00_ALP`: 6, `CH_02_SHEM`: 4, `CH_03_SHAUN`: 5).

## Repository Layout

* `backend/src/wake_lab/` — `engine_4p.py`, `channels.py`, `api.py`, `ledger.py`
* `backend/data/` — `tick_tock.json`, `wake_noisy.json`, `wake_pairs.json`
* `backend/tests/` — unit, API/ledger, corpus, and smoke tests
* `frontend/` — Vite + React 19 + TypeScript viewer (WCAG 2.2 AA & Section 508)
* `scripts/` — `precheck.sh`, `run_dev.sh`
* `.zenodo.json`, `CITATION.cff`, `wake_4p_lab_context.xml`

## How to Cite

See `CITATION.cff` and `.zenodo.json`. A permanent Zenodo DOI citation will be backfilled here after the `v1.0.0` release is archived.
