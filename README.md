# Helios Experimentation

Production-grade A/B testing platform for the Helios Commerce marketplace. Deterministic assignment, always-valid sequential testing, variance reduction, and automatic winner promotion — all from scratch in stdlib Python with polyglot SDKs.

## Signature techniques

- **SHA-256 bucketing** — 10 000 basis-point buckets, byte-identical across Python / Java / Go / R
- **mSPRT** — always-valid sequential test (mixture SPRT in log-space, overflow-safe)
- **CUPED** — pre-experiment covariate adjustment; 4.2% variance reduction on checkout demo
- **SRM** — chi-square sample-ratio mismatch detector
- **Bayesian A/B** — Beta-Binomial posterior in R
- **Auto-promotion decision engine** — `SHIP` / `WATCH` / `STOP` / `NEUTRAL`

## Languages

| Language | Component |
|---|---|
| Python | stats engine (CUPED, mSPRT, Wald SPRT, SRM, power/MDE), assignment SDK, analysis pipeline, CLI |
| Go | assignment SDK + edge service |
| Java | assignment SDK (parity-verified) |
| R | Bayesian Beta-Binomial posterior |

**Parity vector (all languages match):** `bucket("u0", "checkout_button_v3") = 1617 → control`

## Run it

```bash
python -m venv .venv
.venv/Scripts/pip install -e shared/forge -e shared/contracts -e ".[test]"

python -m xp demo --config experiments/checkout_button_v3.json
```

## Test it

```bash
pytest tests -q
```

## Part of the Helios Commerce portfolio

| Repo | Platform |
|---|---|
| helios-lakehouse | Medallion lakehouse — produces the data this platform consumes |
| **helios-experimentation** | This repo — A/B testing platform |
| helios-streaming | Anomaly detection with EWMA/CUSUM/BOCPD |
| helios-churn-clv | BG/NBD, Gamma-Gamma, Cox survival, uplift |
