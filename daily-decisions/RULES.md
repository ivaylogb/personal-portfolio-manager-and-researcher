# Rule catalog — daily-decisions

Every rule type that `lib/rules.py` understands. Use this as a reference
when adding rules to `portfolio.yaml` (under `positions[].rules:` or
`watching[].rules:`).

Rules never recommend buy/sell. They evaluate conditions you wrote and
flag matches in the daily decision view. **You decide what to do.**

---

## Rule status semantics

Every rule returns:

- **triggered**: condition met today
- **proximity**: 0.0–1.0 (1.0 = at trigger)
- **approaching**: not triggered, but proximity ≥ 0.80

The decision view groups rules by status: triggered → approaching → all-rules-status.

---

## Price-level rules

### `enter_if_below`
Trigger when last close ≤ price. Use on **watching** entries.

```yaml
- { type: enter_if_below, price: 280.00, notes: "First entry on weakness toward 200d MA" }
```

Proximity scales linearly within 15% above the target.

### `add_if_below`
Same as `enter_if_below` but semantically for held positions you want to add to.

```yaml
- { type: add_if_below, price: 65.00, notes: "Add half-position on a 20% drawdown" }
```

### `trim_if_above`
Trigger when last close ≥ price. Use on **held** positions.

```yaml
- { type: trim_if_above, price: 250.00, notes: "Take 25% off above $250" }
```

### `exit_if_below` (stop-loss)
Trigger when last close ≤ price. Tighter proximity window (10%) than entry rules.

```yaml
- { type: exit_if_below, price: 60.00, notes: "Stop-loss at 25% from entry" }
```

---

## Percent-from-cost rules

### `trim_if_above_pct`
Trigger when current price represents ≥ N% gain over cost basis. Held only.

```yaml
- { type: trim_if_above_pct, pct_from_cost: 100, notes: "Trim some on a double" }
- { type: trim_if_above_pct, pct_from_cost: 200, notes: "Trim more on a triple" }
```

Proximity = current_gain / target_gain.

---

## Daily-move rules

### `enter_if_drop_pct`
Trigger on a daily drop ≥ |drop_pct|. Optionally suppress if recent news is present.

```yaml
# Buy any 10% dip
- { type: enter_if_drop_pct, drop_pct: -10, notes: "Generic buy-the-dip" }

# Buy 10% dips ONLY when they look like noise (no recent 8-K)
- { type: enter_if_drop_pct, drop_pct: -10, on_no_news: true, notes: "Buy panic selling" }
```

`on_no_news: true` requires zero 8-K filings in the last 3 days. The NET-style
"layoff dip" trade = `on_no_news: false` (the news IS the trigger).

---

## Catalyst rules

### `catalyst_proximity`
Flag when an upcoming earnings/event is within N days.

```yaml
- { type: catalyst_proximity, days: 7, notes: "Print this week — review setup" }
- { type: catalyst_proximity, days: 14, notes: "Print in two weeks — start watching" }
```

Useful as a "nudge me to think about positioning" — pair with the
event-impact-skill to actually run the analysis.

---

## SEC filing rules

### `unusual_8k`
Flag when a recent 8-K has severity ≥ threshold. Held positions only.

```yaml
# Flag any high-severity 8-K (CEO change, layoffs, restatement, etc.)
- { type: unusual_8k, severity: high, notes: "Material event — review immediately" }

# Lower bar: flag medium too (Reg FD, 8.01 Other Events)
- { type: unusual_8k, severity: med, notes: "Anything notable" }
```

Severity mapping is in `holdings-watch/adapters/sec_edgar.py:ITEM_SEVERITY`.

---

## Manual rules

### `manual_review_if`
Doesn't auto-evaluate. Always shows up as "pending review" in the decision
view as a reminder to think.

```yaml
- type: manual_review_if
  condition: "FERC ruling adverse on co-located load"
  notes: "Re-read the thesis if FERC narrows behind-the-meter scope"
```

Use when the trigger is qualitative — political/regulatory developments,
competitive dynamics, leadership changes that aren't in 8-Ks.

---

## Common patterns

**Position lifecycle for a long-only position you want to compound:**

```yaml
- ticker: NET
  shares: 100
  cost_basis: 80.50
  thesis_tag: cyber_security
  rules:
    - { type: add_if_below,        price: 70.00, notes: "Add on weakness" }
    - { type: trim_if_above_pct,   pct_from_cost: 100, notes: "Trim 25% on a double" }
    - { type: trim_if_above_pct,   pct_from_cost: 200, notes: "Trim 25% more on a triple" }
    - { type: exit_if_below,       price: 60.00, notes: "Stop-loss at 25% drawdown" }
    - { type: unusual_8k,          severity: high, notes: "Material event flag" }
    - { type: catalyst_proximity,  days: 7, notes: "Earnings — review setup" }
```

**Watch-only entry plan (no position yet):**

```yaml
- ticker: CEG
  thesis_tag: power_nuclear
  kind: stock
  rules:
    - { type: enter_if_below,     price: 280.00, notes: "Enter on weakness toward 200d MA" }
    - { type: enter_if_drop_pct,  drop_pct: -10, on_no_news: true, notes: "Buy noise dips" }
    - { type: catalyst_proximity, days: 14, notes: "Two-week heads-up" }
```

**Speculative / binary names — proximity only:**

```yaml
- ticker: OKLO
  thesis_tag: power_nuclear
  kind: stock
  rules:
    - { type: catalyst_proximity, days: 14, notes: "Earnings = qualitative event" }
    - type: manual_review_if
      condition: "NRC licensing milestone or new customer LOI"
      notes: "Binary catalyst — re-read thesis"
```

**ETFs — only price-level rules apply:**

```yaml
- ticker: SMH
  thesis_tag: macro_etfs
  kind: etf
  rules:
    - { type: enter_if_drop_pct, drop_pct: -8, notes: "Add semis hedge on big drawdown" }
```

ETFs skip earnings + 8-K rules automatically (no underlying SEC filings to track).

---

## Adding a new rule type

1. Subclass `Rule` in `lib/rules.py`, set `TYPE`, implement `evaluate(ctx)`
2. Register it in the `_RULE_TYPES` dict at the bottom of that file
3. Add the type name to `_KNOWN_RULE_TYPES` in `lib/portfolio.py` (loader validation)
4. Document it here

Keep rules **deterministic and side-effect-free**. The engine evaluates rules
many times per day across many tickers — they should be cheap pure functions.
