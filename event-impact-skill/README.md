# event-impact-skill

Past-event → price-move hypothesis generator. Given an upcoming catalyst
date for a ticker, finds historical analogous events and synthesizes a
probability-weighted scenario.

This is a **Claude skill** (methodology in `SKILL.md`) plus **Python
helpers** for the price math (`helpers.py`).

## Layout

```
event-impact-skill/
├── SKILL.md         methodology + invocation guide for Claude
├── helpers.py       pure-function helpers — event-window math, peer logic
├── examples/
│   └── ...          worked examples (validation cases)
└── README.md        this file
```

## Quick test

```bash
# Pull AMAT history, compute current setup against peers
python3 event-impact-skill/helpers.py AMAT --event-date 2026-05-14

# Or for any ticker on the watchlist
python3 event-impact-skill/helpers.py CEG --event-date 2026-05-11
```

## Use from Claude

Once installed/discoverable as a skill, invoke during analysis:
> Use event-impact for AMAT going into 5/14. Pull peers from the
> watchlist; report n_analogs and confidence.

Claude reads `SKILL.md`, follows the methodology, calls into `helpers.py`
for the math.

## Compose with the rest of the project

- `daily-collector` flags upcoming earnings → event-impact builds the setup
- `holdings-watch` flags a price trigger near earnings → event-impact tells
  you whether the price action is consistent with historical analogs
- `/morning-note` plugin can call into this for any earnings ticker

## Caveats — read SKILL.md before trusting output

- Historical sample is small (~8-12 quarters per ticker)
- yfinance EPS surprise field can be GAAP/adjusted-mismatched (utilities
  especially) — the skill flags suspicious surprises
- Pre-revenue speculative names (OKLO, RGTI, IONQ) have no useful
  EPS-conditional history
- Conditional descriptive statistics ≠ causal inference
