# holdings-watch

Agentic monitoring layer over your portfolio. Runs N times daily, scans
SEC filings + price action on your held tickers, writes a delta alert.

## What it does on each run

1. Loads `portfolio.yaml` (open positions, skipping any `_status: example`)
2. Loads `state.json` (last-seen filings + last run time)
3. Pulls SEC filings (8-K, Form 4) since last run for each held ticker
4. Pulls today's price action; flags >2σ moves with ≥5% absolute change
5. Writes `briefs/alerts/YYYY-MM-DD-HHMM.md`
6. Updates `state.json` so next run only surfaces NEW items

## Setup

One-time:

```bash
# SEC requires a User-Agent with a contact email. Set in shell or config/.env.
export EDGAR_USER_AGENT="Your Name your@email.com"
```

Make sure `portfolio.yaml` has your real positions (and you've removed
the `_status: example` flag from each).

## Run

```bash
# Default — looks back to last run, or 7 days if first run
python3 holdings-watch/watch.py

# Override lookback
python3 holdings-watch/watch.py --since 14

# Tighter price trigger
python3 holdings-watch/watch.py --sigma 3

# Preview without writing state
python3 holdings-watch/watch.py --dry-run -v
```

## Schedule it

Once you're happy with the alerts, set it on a schedule. Two paths:

**Cowork schedule skill** (interactive):
- In Cowork, ask Claude: `/schedule "Run holdings-watch" — twice daily at 8am and 4pm ET`
- Cowork will create a scheduled task that runs the command above

**macOS launchd** (background):
- A simple launchd plist at `~/Library/LaunchAgents/com.example.holdings-watch.plist`
- Triggers at fixed times; logs to `~/Library/Logs/holdings-watch.log`
- Template available on request

## What gets alerted

**SEC filings** — grouped by severity:
- **HIGH:** Material agreements (1.01), asset deals (2.01), control changes (5.01),
  CEO/CFO changes (5.02), bankruptcy (1.03), accountant changes (4.01),
  restatement (4.02), exit/disposal incl. layoffs (2.05), impairments (2.06),
  delisting notices (3.01), 13D filings
- **MED:** Earnings (2.02), Reg FD (7.01), other events (8.01), Form 4
  (insider transactions), unregistered equity sales (3.02)
- **LOW:** Bylaw amendments, vote submissions, exhibits-only filings

**Price moves** — sigma-based with absolute floor:
- Default: |daily return| > 2σ AND |daily return| ≥ 5%
- Severity escalates with sigma magnitude (≥4σ = high)
- Range break flags (new 60-day high / low)

## Files

```
holdings-watch/
├── watch.py                      orchestrator
├── adapters/
│   ├── sec_edgar.py              EDGAR client + 8-K item severity map
│   └── price_triggers.py         yfinance + sigma logic
├── state.json                    seen-filings cache + last-run timestamp
├── .cache/edgar/
│   └── company_tickers.json      ticker→CIK map (refreshed every 30 days)
└── README.md                     this file
```

## Caveats / known gaps

- **News feed is not wired in.** SEC 8-Ks catch most material company events
  but lag wire services by hours. A real news adapter (Benzinga, Polygon,
  NewsAPI, or even Google News RSS) would close the gap. Deferred until you
  decide on a source.
- **Scheduling is manual.** Wire to launchd or the Cowork schedule skill once
  you've validated the alert content.
- **Form 4 isn't parsed.** We surface the filing existence but don't extract
  who/how-many-shares/buy-or-sell from the XML. Easy to add.
- **No de-dup across same-day runs.** Each invocation writes its own alert
  file. The `seen_filings` cache prevents the same FILING from appearing
  twice but if you run at 9am and 10am you'll get two files. That's by
  design — easier to skim a chronological log than reconcile diffs.
