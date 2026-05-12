# personal-portfolio-manager-and-researcher

A personal-research framework for monitoring an equity portfolio against a
user-defined watchlist, structured around four pipelines:

1. **Daily collector** — earnings calendar + price action + transcripts +
   LLM-synthesized morning brief
2. **Holdings-watch** — SEC 8-K + Form 4 filings + price-trigger alerts on
   your held tickers
3. **Daily-decisions** — rules engine that evaluates user-defined
   conditions against monitored tickers
4. **Methodology skills** — `event-impact` (catalyst setup analysis) and
   `thesis-explorer` (landscape mapping for new investment themes)

**Not financial advice.** This framework surfaces structure; you make
decisions. See [DISCLAIMER.md](DISCLAIMER.md).

---

## Quick start

### Requirements

- Python 3.10+
- An Anthropic API key (for the synthesis layer; optional but recommended)
- 1-2 GB free disk for dependencies if you use yfinance + pandas

### Install

```bash
git clone <this-repo>
cd personal-portfolio-manager-and-researcher

# Set up Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Set up your data
cp portfolio.example.yaml portfolio.yaml      # edit with your positions
cp watchlist.example.yaml watchlist.yaml      # edit with your tickers
cp config/.env.example config/.env            # add your API keys
```

### Configure

Edit `config/.env`:

```bash
ANTHROPIC_API_KEY=sk-ant-...                          # for synthesis
EDGAR_USER_AGENT="Your Name your@email.com"           # required for SEC fetches
```

Edit `portfolio.yaml` with your real positions. Each position can carry
optional `rules:` that the decision engine evaluates daily. See
[daily-decisions/RULES.md](daily-decisions/RULES.md) for the full rule
catalog, and [daily-decisions/STARTER_RULES.md](daily-decisions/STARTER_RULES.md)
for paste-ready rule patterns per thesis.

Edit `watchlist.yaml` with the broader universe you want monitored
(catalysts, prices, sector context).

### Run

The single-command daily run:

```bash
./morning.sh
```

This runs (in order):
1. `daily-collector/collect.py --analyze` → `briefs/{date}-morning.md`
2. `holdings-watch/watch.py` → `briefs/alerts/{date}-{HHMM}.md`
3. `daily-decisions/decide.py` → `briefs/decisions/{date}.md`

Each pipeline can also be run independently:

```bash
python3 daily-collector/collect.py --watchlist watchlist.yaml --output briefs/ --analyze
python3 holdings-watch/watch.py
python3 daily-decisions/decide.py
```

## What you'll see

### Morning brief (`briefs/{date}-morning.md`)

- Upcoming earnings (next 7 days) from your watchlist
- Recent earnings results (last 2 days)
- Transcripts where available (Motley Fool scraping with LLM-discovered URLs)
- Notable 10-day price moves
- LLM-synthesized Analysis section (themes, setups, open questions)

See [`examples/sample-morning-brief.md`](examples/sample-morning-brief.md).

### Holdings-watch alert (`briefs/alerts/{date}-{HHMM}.md`)

- New SEC filings on held tickers since last run (8-K classified by Item
  severity; Form 4 surfaced)
- Unusual price moves on held tickers (>2σ with ≥5% absolute change)
- Idempotent — re-runs skip already-seen filings

### Decision view (`briefs/decisions/{date}.md`)

- Triggered rules — conditions you wrote that fired today
- Approaching rules — conditions within 80% of triggering
- Earnings calendar for monitored names (within 14 days)
- Notable price moves
- Held-position P&L context
- Universe summary by group

## Methodology skills

Two markdown-only skills demonstrate research methodology. They're
designed to be invoked by an LLM (Claude Code, Cowork, etc.) with the
methodology in `SKILL.md` driving the analysis.

### `thesis-explorer/SKILL.md`

7-step methodology for mapping an investment theme to investable
candidates. Input: thesis statement + time horizon. Output: value-chain
map + 5-10 name shortlist + watchlist diff.

Worked examples in `examples/`:
- [thesis-explorer-glass-for-chips.md](examples/thesis-explorer-glass-for-chips.md) —
  applying the methodology to glass-in-semiconductor substrates
- [supply-chain-deep-dive-cerebras.md](examples/supply-chain-deep-dive-cerebras.md) —
  end-to-end supply chain mapping for an event-driven thesis

### `event-impact-skill/SKILL.md`

Past-event → price-move hypothesis generator. Pulls historical
analogous events + peer co-movement, clusters by setup conditions,
synthesizes probability-weighted scenarios.

Worked example:
- [scenario-analysis-cerebras-ipo.md](examples/scenario-analysis-cerebras-ipo.md) —
  scenario probability framework applied to a binary event

## Examples directory

Five worked analyses demonstrating the framework in action:

| File | What it shows |
|---|---|
| [`sample-morning-brief.md`](examples/sample-morning-brief.md) | Output format of the daily collector |
| [`thesis-explorer-glass-for-chips.md`](examples/thesis-explorer-glass-for-chips.md) | thesis-explorer methodology end-to-end |
| [`scenario-analysis-cerebras-ipo.md`](examples/scenario-analysis-cerebras-ipo.md) | Binary-event scenario framework |
| [`supply-chain-deep-dive-cerebras.md`](examples/supply-chain-deep-dive-cerebras.md) | Layer-by-layer supply chain mapping |
| [`social-signal-pressure-test-wyfi.md`](examples/social-signal-pressure-test-wyfi.md) | Rules-based defense against momentum-driven hype |

These examples are **illustrative of the methodology, not investment
recommendations.** Each reflects publicly available information as of a
specific date; conclusions may be wrong, stale, or inapplicable.

## Architecture notes

### Swap-in pattern for paid data sources

The framework is designed so that free data sources (yfinance, SEC
EDGAR, Motley Fool scraping) can be swapped for paid providers (Aiera,
Daloopa, FactSet, S&P CIQ, AlphaSense) by:

1. Implementing the adapter against the paid API
2. Registering it in `daily-collector/adapters/base.py`
3. Changing one line in `config/data-sources.yaml`

Code is unchanged. See `daily-collector/adapters/transcripts.py` for the
Aiera stub showing the intended pattern.

### Rules engine

Rules are user-defined conditions evaluated against per-ticker context
(price, returns, earnings date, recent 8-K severity). Each rule type
implements an `evaluate(ctx)` method returning `(triggered, proximity,
message)`. New rule types are easy to add — see
[lib/rules.py](lib/rules.py) and [daily-decisions/RULES.md](daily-decisions/RULES.md).

The rules engine **does not generate recommendations**. It evaluates
conditions you wrote. The output is "rule X triggered" or "rule X is
approaching its threshold" — the operator decides what to do with that
information.

### What this is NOT

- A trading bot. It executes no orders.
- A real-time market data feed. Prices may be delayed or stale.
- A recommendation system. See [DISCLAIMER.md](DISCLAIMER.md).

## Contributing

Pull requests welcome. Focus areas:

- Additional adapters (Polygon, FMP, Alpha Vantage, news feeds)
- More rule types (volatility-conditional triggers, sector-relative triggers, etc.)
- Test coverage (currently the codebase has inline self-tests; a proper
  pytest suite is a natural addition)
- Improvements to the synthesis prompts in `synthesize.py`

Before opening a PR:
- Run `python3 lib/portfolio.py portfolio.example.yaml` to confirm the
  schema loads cleanly
- Run `python3 lib/rules.py` to confirm the rules engine self-test passes
- Run `python3 event-impact-skill/helpers.py` to confirm helper tests pass

## License

MIT — see [LICENSE](LICENSE).

## Disclaimer

See [DISCLAIMER.md](DISCLAIMER.md). Not financial advice.
