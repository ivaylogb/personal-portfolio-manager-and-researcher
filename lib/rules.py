"""
Rule engine for daily-decisions.

Rules are user-defined conditions on portfolio.yaml entries. The engine
evaluates each rule against a per-ticker `Context` and returns a `RuleStatus`:
  - triggered: bool
  - proximity: float in [0, 1] — how close to triggering
                (1.0 = triggered, 0.0 = far)
  - message:   human-readable explanation

This is deliberately a thin abstraction. Each rule type is a small class
with one method, `evaluate(ctx)`. New rule types are easy to add.

The engine does NOT make buy/sell recommendations. It evaluates rules the
user has written. Output is "rule X triggered" or "rule X is approaching" —
the user decides what to do with that.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional

log = logging.getLogger(__name__)


# ────────────────────────────────────────────────────────────────────
# Status + Context
# ────────────────────────────────────────────────────────────────────

@dataclass
class RuleStatus:
    triggered: bool
    proximity: float            # 0.0 = far, 1.0 = at trigger
    message: str
    rule_type: str = ""
    notes: str = ""

    @property
    def approaching(self) -> bool:
        """True if rule isn't triggered but is within 80% of triggering."""
        return (not self.triggered) and self.proximity >= 0.80


@dataclass
class Context:
    """Per-ticker context the rules evaluate against. All fields optional."""
    ticker: str = ""
    last_price: Optional[float] = None
    daily_return: Optional[float] = None         # last day's return (decimal)
    week_return: Optional[float] = None          # last 5 trading days
    month_return: Optional[float] = None         # last 21 trading days
    cost_basis: Optional[float] = None           # for held positions
    next_earnings_date: Optional[date] = None    # upcoming earnings (if any, within ~14d)
    days_to_earnings: Optional[int] = None       # convenience: (next_earnings - today)
    recent_8k_severity: Optional[str] = None     # "high"|"med"|"low"|None — best of last N days
    recent_8k_summary: str = ""                  # brief description if high-sev
    has_recent_news: bool = False                # any 8-K within last 3 days (for "no_news" rules)


# ────────────────────────────────────────────────────────────────────
# Rule registry
# ────────────────────────────────────────────────────────────────────

class Rule(ABC):
    """Base class for rule types. Subclasses set TYPE and implement evaluate."""
    TYPE: str = ""

    def __init__(self, params: Dict[str, Any]):
        self.params = params
        self.notes = str(params.get("notes", ""))

    @abstractmethod
    def evaluate(self, ctx: Context) -> RuleStatus:
        ...

    def _status(
        self,
        triggered: bool,
        proximity: float,
        message: str,
    ) -> RuleStatus:
        return RuleStatus(
            triggered=triggered,
            proximity=max(0.0, min(1.0, proximity)),
            message=message,
            rule_type=self.TYPE,
            notes=self.notes,
        )


# ── price-level rules ──

class EnterIfBelow(Rule):
    """Trigger when last_price falls to/below `price`. Watching-list rule."""
    TYPE = "enter_if_below"

    def evaluate(self, ctx: Context) -> RuleStatus:
        target = float(self.params["price"])
        if ctx.last_price is None:
            return self._status(False, 0.0, "no price data")
        if ctx.last_price <= target:
            return self._status(
                True, 1.0,
                f"${ctx.last_price:.2f} ≤ ${target:.2f} (entry trigger)",
            )
        # Proximity: how close are we, normalized to ±15% above target
        gap = (ctx.last_price - target) / target
        proximity = max(0.0, 1.0 - gap / 0.15)
        return self._status(
            False, proximity,
            f"${ctx.last_price:.2f} vs target ${target:.2f} (+{gap:.1%} above)",
        )


class TrimIfAbove(Rule):
    """Trigger when last_price reaches/exceeds `price`. Held-position rule."""
    TYPE = "trim_if_above"

    def evaluate(self, ctx: Context) -> RuleStatus:
        target = float(self.params["price"])
        if ctx.last_price is None:
            return self._status(False, 0.0, "no price data")
        if ctx.last_price >= target:
            return self._status(
                True, 1.0,
                f"${ctx.last_price:.2f} ≥ ${target:.2f} (trim trigger)",
            )
        gap = (target - ctx.last_price) / target
        proximity = max(0.0, 1.0 - gap / 0.15)
        return self._status(
            False, proximity,
            f"${ctx.last_price:.2f} vs target ${target:.2f} (-{gap:.1%} below)",
        )


class ExitIfBelow(Rule):
    """Stop-loss: trigger when last_price falls to/below `price`."""
    TYPE = "exit_if_below"

    def evaluate(self, ctx: Context) -> RuleStatus:
        target = float(self.params["price"])
        if ctx.last_price is None:
            return self._status(False, 0.0, "no price data")
        if ctx.last_price <= target:
            return self._status(
                True, 1.0,
                f"${ctx.last_price:.2f} ≤ stop ${target:.2f} (EXIT trigger)",
            )
        gap = (ctx.last_price - target) / target
        proximity = max(0.0, 1.0 - gap / 0.10)  # tighter proximity for stop-loss
        return self._status(
            False, proximity,
            f"${ctx.last_price:.2f} vs stop ${target:.2f} (+{gap:.1%} above)",
        )


class AddIfBelow(Rule):
    """Add to existing position on weakness."""
    TYPE = "add_if_below"

    def evaluate(self, ctx: Context) -> RuleStatus:
        target = float(self.params["price"])
        if ctx.last_price is None:
            return self._status(False, 0.0, "no price data")
        if ctx.last_price <= target:
            return self._status(
                True, 1.0,
                f"${ctx.last_price:.2f} ≤ ${target:.2f} (add trigger)",
            )
        gap = (ctx.last_price - target) / target
        proximity = max(0.0, 1.0 - gap / 0.15)
        return self._status(
            False, proximity,
            f"${ctx.last_price:.2f} vs add target ${target:.2f}",
        )


# ── %-based rules ──

class TrimIfAboveCostPct(Rule):
    """Trim if cumulative gain from cost basis exceeds N%."""
    TYPE = "trim_if_above_pct"

    def evaluate(self, ctx: Context) -> RuleStatus:
        target_pct = float(self.params["pct_from_cost"]) / 100.0
        if ctx.last_price is None or ctx.cost_basis is None or ctx.cost_basis <= 0:
            return self._status(False, 0.0, "missing price or cost_basis")
        gain = (ctx.last_price - ctx.cost_basis) / ctx.cost_basis
        if gain >= target_pct:
            return self._status(
                True, 1.0,
                f"+{gain:.1%} from cost ≥ +{target_pct:.0%} (trim trigger)",
            )
        proximity = max(0.0, gain / target_pct) if target_pct > 0 else 0.0
        return self._status(
            False, proximity,
            f"{gain:+.1%} from cost (target +{target_pct:.0%})",
        )


class EnterIfDropPct(Rule):
    """Trigger on a daily drop ≥ |drop_pct|. Optionally require no recent news."""
    TYPE = "enter_if_drop_pct"

    def evaluate(self, ctx: Context) -> RuleStatus:
        threshold = float(self.params["drop_pct"]) / 100.0  # negative number expected
        if threshold > 0:
            threshold = -threshold  # accept positive convention as well
        on_no_news = bool(self.params.get("on_no_news", False))

        if ctx.daily_return is None:
            return self._status(False, 0.0, "no daily return data")

        # Trigger requires drop AND optional no-news condition
        drop_ok = ctx.daily_return <= threshold
        news_ok = (not on_no_news) or (not ctx.has_recent_news)

        if drop_ok and news_ok:
            news_note = " (no recent news)" if on_no_news else ""
            return self._status(
                True, 1.0,
                f"daily {ctx.daily_return:+.1%} ≤ {threshold:+.0%}{news_note}",
            )
        if drop_ok and not news_ok:
            return self._status(
                False, 0.5,
                f"daily {ctx.daily_return:+.1%} matched but recent news present "
                f"(suppressed by on_no_news)",
            )

        # Not yet at threshold — proximity = ratio of return to threshold
        if ctx.daily_return <= 0:
            proximity = min(1.0, abs(ctx.daily_return) / abs(threshold))
        else:
            proximity = 0.0
        return self._status(
            False, proximity,
            f"daily {ctx.daily_return:+.1%} vs threshold {threshold:+.0%}",
        )


# ── catalyst / news rules ──

class CatalystProximity(Rule):
    """Flag if upcoming earnings/event is within N days."""
    TYPE = "catalyst_proximity"

    def evaluate(self, ctx: Context) -> RuleStatus:
        days_threshold = int(self.params["days"])
        if ctx.days_to_earnings is None:
            return self._status(False, 0.0, "no upcoming earnings on file")
        if ctx.days_to_earnings <= days_threshold:
            return self._status(
                True, 1.0,
                f"earnings in {ctx.days_to_earnings}d (≤{days_threshold}d window)",
            )
        # Not yet — proximity is how much of the lookahead window we're at
        # (further out = less proximity)
        proximity = max(0.0, 1.0 - (ctx.days_to_earnings - days_threshold) / 14.0)
        return self._status(
            False, proximity,
            f"earnings in {ctx.days_to_earnings}d (window: ≤{days_threshold}d)",
        )


class Unusual8K(Rule):
    """Flag if a recent 8-K has severity at or above the threshold."""
    TYPE = "unusual_8k"
    _RANK = {"low": 0, "med": 1, "high": 2}

    def evaluate(self, ctx: Context) -> RuleStatus:
        target = str(self.params.get("severity", "high")).lower()
        target_rank = self._RANK.get(target, 2)
        actual = ctx.recent_8k_severity
        if actual is None:
            return self._status(False, 0.0, "no recent 8-K")
        actual_rank = self._RANK.get(actual.lower(), 0)
        if actual_rank >= target_rank:
            summary = f": {ctx.recent_8k_summary}" if ctx.recent_8k_summary else ""
            return self._status(
                True, 1.0,
                f"recent 8-K severity={actual}{summary}",
            )
        return self._status(
            False, actual_rank / target_rank if target_rank else 0.0,
            f"recent 8-K severity={actual} (threshold={target})",
        )


class ManualReviewIf(Rule):
    """
    Qualitative trigger — Claude / the user reviews. Not auto-evaluated.
    Always reports as 'pending review' in the daily decision output.
    """
    TYPE = "manual_review_if"

    def evaluate(self, ctx: Context) -> RuleStatus:
        condition = str(self.params.get("condition", ""))
        return self._status(
            False, 0.0,
            f"manual review condition: {condition}",
        )


# ────────────────────────────────────────────────────────────────────
# Registry + factory
# ────────────────────────────────────────────────────────────────────

_RULE_TYPES: Dict[str, type] = {
    cls.TYPE: cls for cls in [
        EnterIfBelow,
        TrimIfAbove,
        ExitIfBelow,
        AddIfBelow,
        TrimIfAboveCostPct,
        EnterIfDropPct,
        CatalystProximity,
        Unusual8K,
        ManualReviewIf,
    ]
}


def known_rule_types() -> List[str]:
    return sorted(_RULE_TYPES.keys())


def make_rule(spec: Dict[str, Any]) -> Rule:
    """Construct a Rule from a spec dict (parsed from YAML)."""
    rtype = spec.get("type")
    if rtype not in _RULE_TYPES:
        raise ValueError(
            f"Unknown rule type {rtype!r}; known: {known_rule_types()}"
        )
    return _RULE_TYPES[rtype](spec)


def evaluate_rules(
    rule_specs: List[Dict[str, Any]],
    ctx: Context,
) -> List[RuleStatus]:
    """Build rules from specs and evaluate against ctx. Bad specs raise."""
    return [make_rule(spec).evaluate(ctx) for spec in rule_specs]


# ────────────────────────────────────────────────────────────────────
# Self-test
# ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import json
    from datetime import timedelta

    ctx = Context(
        ticker="NET",
        last_price=80.00,
        daily_return=-0.07,
        cost_basis=100.00,
        next_earnings_date=date.today() + timedelta(days=5),
        days_to_earnings=5,
        recent_8k_severity="high",
        recent_8k_summary="Item 2.05 — workforce reduction announced",
        has_recent_news=True,
    )

    specs = [
        {"type": "enter_if_below", "price": 75.00},
        {"type": "enter_if_drop_pct", "drop_pct": -10, "on_no_news": True},
        {"type": "trim_if_above_pct", "pct_from_cost": 100},
        {"type": "catalyst_proximity", "days": 7},
        {"type": "unusual_8k", "severity": "high"},
        {"type": "manual_review_if", "condition": "CEO change"},
    ]

    print(f"Context: {ctx.ticker} @ ${ctx.last_price}")
    for s in evaluate_rules(specs, ctx):
        marker = "✅ TRIGGERED" if s.triggered else (
            "⚠ APPROACHING" if s.approaching else "  "
        )
        print(f"  {marker:18s}  [{s.proximity:.2f}]  {s.rule_type}: {s.message}")
    print(f"\nKnown rule types: {known_rule_types()}")
