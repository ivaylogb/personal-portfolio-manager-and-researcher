# Examples — worked methodology analyses

Five worked analyses demonstrating the personal-portfolio-manager-and-researcher framework in
action. Each was generated using the methodology skills in
`thesis-explorer/`, `event-impact-skill/`, and the daily-collector
pipeline.

**These are illustrative, not investment recommendations.** Each
reflects publicly available information as of the date in the filename
or document body. Conclusions may be wrong, stale, or inapplicable to
your situation. See [`../DISCLAIMER.md`](../DISCLAIMER.md).

---

## What's here

### `sample-morning-brief.md`

Output of the daily-collector pipeline. Shows the format you'll see in
`briefs/{date}-morning.md` when you run `morning.sh`:
- Upcoming earnings (next 7 days)
- Recent earnings results
- Notable 10-day price moves
- LLM-synthesized Analysis section (themes, setups, open questions)

This particular brief is from 2026-05-09 with an AI-supply-chain-focused
watchlist. The structure is the deliverable; the specific names are
illustrative.

### `thesis-explorer-glass-for-chips.md`

End-to-end application of the `thesis-explorer` methodology to the
glass-in-semiconductors thesis (substrates, through-glass vias, EUV
photomask blanks, optical fiber).

Demonstrates:
- Value-chain mapping (raw materials → fab → cooling → power →
  networking → real estate)
- "Discovered vs not" framing — separating the obvious bid-up names
  from the genuinely under-discovered ones
- Tier-by-tier public-stock identification
- Honest filters on what's investable now vs noise

### `scenario-analysis-cerebras-ipo.md`

Binary-event scenario framework applied to the Cerebras IPO. Shows:
- Setup snapshot (final pricing, demand, risk factors)
- Two-sided narrative steel-manning
- Probability-weighted scenarios (strong / in-line / weak / postponed)
- Per-ticker read-through tables for each scenario

This is the structure you'd use for any binary catalyst event (FDA
decision, election outcome, court ruling).

### `supply-chain-deep-dive-cerebras.md`

Layer-by-layer supply chain map for an event-driven thesis. Goes
beyond the obvious competitors and direct customers to identify
non-obvious second-order beneficiaries (cooling, power generation,
storage, contract manufacturing, materials).

Demonstrates how to walk a supply chain end-to-end, separating
US-listed accessible names from foreign-listed exposures requiring ADR
trading or higher friction.

### `social-signal-pressure-test-wyfi.md`

How the framework handles "everyone is saying X is a winner" framing.
Shows:
- Verifying the underlying business is real
- Quantifying how much of the thesis is already priced in
- Identifying the asymmetric-entry window (and confirming it's
  typically passed by the time the social signal arrives)
- The defensive rule patterns that capture only re-entries on real
  weakness

This example is intentionally a "don't chase" case. The methodology is
designed to defend against momentum-driven narrative entries.

---

## How to use these examples

1. **Read for methodology, not for picks.** The specific tickers and
   conclusions are anchored to a specific date. The structure and
   reasoning approach are reusable.

2. **Apply the same skills to your own thesis.** When you have a theme
   you're researching, follow the same 7-step thesis-explorer
   methodology (or scenario framework, or supply-chain mapping). The
   `SKILL.md` files in `thesis-explorer/` and `event-impact-skill/`
   describe each step.

3. **Generate your own examples.** Save your analyses to
   `briefs/themes/` locally (gitignored) so they don't crowd the public
   examples directory. Over time, your local `briefs/themes/` becomes
   your personal research library.

---

## A note on stale data

These examples reference market data, prices, and events as of specific
dates in 2026. They are NOT updated as conditions change. The
narratives may have evolved; the price levels are historical; the
catalyst probabilities should be re-evaluated with current information.

Treat them as **frozen worked examples**, not live research.
