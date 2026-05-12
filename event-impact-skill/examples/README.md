# Worked examples

Run examples on your Mac (yfinance is required, sandbox blocks it):

```bash
python3 event-impact-skill/helpers.py AMAT --event-date 2026-05-14
python3 event-impact-skill/helpers.py CEG  --event-date 2026-05-11
python3 event-impact-skill/helpers.py OKLO --event-date 2026-05-12
```

Save the output to a markdown file in this folder for posterity. Format:
`{TICKER}-{YYYY-MM-DD}.md`. These serve as ground-truth for regression
testing the skill's output as the methodology evolves.

Suggested first batch (per HANDOFF.md Build 2 plan):
- `AMAT-2026-05-14.md` — high-bar setup, WFE peers running
- `CEG-2026-05-11.md`  — clean setup, group not yet rerated
- `OKLO-2026-05-12.md` — pre-revenue speculative; tests qualitative-event fallback
