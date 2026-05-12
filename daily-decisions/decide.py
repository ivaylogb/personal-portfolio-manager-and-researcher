#!/usr/bin/env python3
"""
daily-decisions — rules-based daily decision view.

Reads portfolio.yaml (positions + watching + rules), builds per-ticker
context (price, recent returns, upcoming earnings, recent 8-K severity),
evaluates user-defined rules, writes a markdown decision view to
briefs/decisions/{date}.md.

Does NOT make buy/sell recommendations. Surfaces:
  - Rules the user wrote that triggered today
  - Rules approaching their threshold (proximity ≥ 0.80)
  - Catalyst calendar (earnings within 14 days)
  - Notable price moves on monitored tickers
  - Held-position P&L context

Usage (run on your Mac):
    python3 daily-decisions/decide.py
    python3 daily-decisions/decide.py --portfolio path/to/portfolio.yaml
    python3 daily-decisions/decide.py --dry-run         # preview, no write
    python3 daily-decisions/decide.py --tickers NET VST CEG    # subset only
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "holdings-watch"))

from lib.portfolio import load as load_portfolio, Position, WatchingEntry  # noqa: E402
from lib.rules import Context, evaluate_rules, RuleStatus  # noqa: E402

log = logging.getLogger("daily-decisions")

DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "briefs" / "decisions"


# ────────────────────────────────────────────────────────────────────
# Context building (network — works on Mac, falls back gracefully)
# ────────────────────────────────────────────────────────────────────

def build_contexts(
    tickers: List[str],
    *,
    cost_basis_by_ticker: Dict[str, float],
    catalyst_window_days: int = 14,
) -> Dict[str, Context]:
    """
    Build per-ticker Context objects. Uses yfinance for prices and
    earnings_dates. Returns empty Contexts if yfinance is unavailable
    (Cowork sandbox blocks it; works on Mac).
    """
    contexts: Dict[str, Context] = {}

    try:
        import pandas as pd
        import yfinance as yf
    except ImportError:
        log.error("yfinance not installed; cannot build context")
        for t in tickers:
            contexts[t] = Context(ticker=t, cost_basis=cost_basis_by_ticker.get(t))
        return contexts

    # ── Prices: bulk download for all tickers, ~30 trading days ──
    end = date.today() + timedelta(days=1)
    start = end - timedelta(days=45)
    log.info("Pulling prices for %d tickers...", len(tickers))
    try:
        df = yf.download(
            tickers,
            start=start.isoformat(),
            end=end.isoformat(),
            progress=False,
            auto_adjust=True,
            group_by="ticker",
        )
    except Exception as e:
        log.warning("Bulk price fetch failed: %s. Falling back to empty contexts.", e)
        for t in tickers:
            contexts[t] = Context(ticker=t, cost_basis=cost_basis_by_ticker.get(t))
        return contexts

    today = date.today()

    for t in tickers:
        ctx = Context(ticker=t, cost_basis=cost_basis_by_ticker.get(t))

        # ── Price-derived fields ──
        try:
            if len(tickers) == 1:
                # yfinance returns flat columns for single-ticker downloads
                closes = df["Close"].dropna() if "Close" in df.columns else None
            else:
                # MultiIndex columns: (ticker, "Close")
                if (t, "Close") in df.columns:
                    closes = df[(t, "Close")].dropna()
                else:
                    closes = None

            if closes is not None and len(closes) >= 2:
                ctx.last_price = float(closes.iloc[-1])
                ret_1 = float(closes.iloc[-1] / closes.iloc[-2] - 1)
                ctx.daily_return = ret_1
                if len(closes) >= 6:
                    ctx.week_return = float(closes.iloc[-1] / closes.iloc[-6] - 1)
                if len(closes) >= 22:
                    ctx.month_return = float(closes.iloc[-1] / closes.iloc[-22] - 1)
        except Exception as e:
            log.debug("price parse failed for %s: %s", t, e)

        # ── Upcoming earnings ──
        try:
            tobj = yf.Ticker(t)
            ed = tobj.earnings_dates
            if ed is not None and not ed.empty:
                # earnings_dates is indexed by Timestamp; future events have NaN actuals
                future = ed[ed.index >= pd.Timestamp(today)]
                if not future.empty:
                    next_dt = future.index.min()
                    next_d = next_dt.date() if hasattr(next_dt, "date") else None
                    if next_d:
                        delta = (next_d - today).days
                        if 0 <= delta <= catalyst_window_days:
                            ctx.next_earnings_date = next_d
                            ctx.days_to_earnings = delta
        except Exception as e:
            log.debug("earnings parse failed for %s: %s", t, e)

        # ── Recent 8-K (TODO — wire in via holdings-watch state.json) ──
        # For v1, we leave recent_8k_severity as None. holdings-watch
        # already collects this; a future iteration can read its state.

        contexts[t] = ctx

    return contexts


# ────────────────────────────────────────────────────────────────────
# Decision logic
# ────────────────────────────────────────────────────────────────────

@dataclass
class TickerDecision:
    ticker: str
    is_held: bool
    is_etf: bool
    thesis_tag: str
    cost_basis: Optional[float]
    shares: Optional[float]
    ctx: Context
    rule_statuses: List[RuleStatus]

    @property
    def triggered(self) -> List[RuleStatus]:
        return [s for s in self.rule_statuses if s.triggered]

    @property
    def approaching(self) -> List[RuleStatus]:
        return [s for s in self.rule_statuses if s.approaching]

    @property
    def market_value(self) -> Optional[float]:
        if self.ctx.last_price is None or self.shares is None:
            return None
        return self.ctx.last_price * self.shares

    @property
    def unrealized_pnl(self) -> Optional[float]:
        if self.market_value is None or self.cost_basis is None or not self.shares:
            return None
        return self.market_value - self.cost_basis * self.shares

    @property
    def unrealized_pnl_pct(self) -> Optional[float]:
        if self.cost_basis is None or self.cost_basis <= 0 or self.ctx.last_price is None:
            return None
        return self.ctx.last_price / self.cost_basis - 1


def make_decisions(
    portfolio,
    *,
    tickers_filter: Optional[List[str]] = None,
    catalyst_window_days: int = 14,
) -> List[TickerDecision]:
    """For each monitored ticker, build context, evaluate rules, return decisions."""
    monitored = portfolio.all_monitored_tickers(exclude_examples=False)
    if tickers_filter:
        wanted = {t.upper() for t in tickers_filter}
        monitored = [t for t in monitored if t in wanted]

    cost_basis = {p.ticker: p.cost_basis for p in portfolio.positions if p.cost_basis}
    contexts = build_contexts(
        monitored,
        cost_basis_by_ticker=cost_basis,
        catalyst_window_days=catalyst_window_days,
    )

    decisions: List[TickerDecision] = []
    for t in monitored:
        ctx = contexts.get(t, Context(ticker=t))
        pos = portfolio.position(t)
        watch = portfolio.watching_entry(t)

        # Rules — combine position rules + watching rules (rare to have both,
        # but possible during a partial-exit setup)
        rules: List[dict] = []
        if pos and not pos.is_example:
            rules.extend(pos.rules)
        if watch and not watch.is_example:
            rules.extend(watch.rules)

        try:
            statuses = evaluate_rules(rules, ctx) if rules else []
        except ValueError as e:
            log.warning("rule eval failed for %s: %s", t, e)
            statuses = []

        # ETF flag — check positions first (held ETFs), then watching
        if pos and pos.kind == "etf":
            is_etf = True
        elif watch and watch.kind == "etf":
            is_etf = True
        else:
            is_etf = False
        thesis_tag = (pos.thesis_tag if pos else "") or (watch.thesis_tag if watch else "")

        decisions.append(TickerDecision(
            ticker=t,
            is_held=(pos is not None and not pos.is_example and pos.shares > 0),
            is_etf=is_etf,
            thesis_tag=thesis_tag,
            cost_basis=pos.cost_basis if pos else None,
            shares=pos.shares if pos else None,
            ctx=ctx,
            rule_statuses=statuses,
        ))

    return decisions


# ────────────────────────────────────────────────────────────────────
# Markdown rendering
# ────────────────────────────────────────────────────────────────────

def render_decisions(
    decisions: List[TickerDecision],
    *,
    portfolio,
    run_at: datetime,
) -> str:
    n_total = len(decisions)
    n_held = sum(1 for d in decisions if d.is_held)
    n_with_rules = sum(1 for d in decisions if d.rule_statuses)
    triggered = [(d, s) for d in decisions for s in d.triggered]
    approaching = [(d, s) for d in decisions for s in d.approaching]
    upcoming_earnings = [
        d for d in decisions
        if d.ctx.next_earnings_date and d.ctx.days_to_earnings is not None
    ]
    upcoming_earnings.sort(key=lambda d: d.ctx.days_to_earnings)
    big_moves = [
        d for d in decisions
        if d.ctx.daily_return is not None and abs(d.ctx.daily_return) >= 0.05
    ]
    big_moves.sort(key=lambda d: -abs(d.ctx.daily_return))

    lines = [
        f"# Daily decisions — {run_at:%Y-%m-%d}",
        "",
        f"_Owner: {portfolio.owner or '(unset)'}_  "
        f"_Monitored: {n_total}_  "
        f"_Held: {n_held}_  "
        f"_With rules: {n_with_rules}_",
        "",
    ]

    if portfolio.contains_examples:
        lines += [
            "> ⚠ portfolio.yaml still contains example positions. "
            "Decision-engine sees example rules but skips them as instructed.",
            "",
        ]

    # ── Triggered ──
    lines += ["## ✅ Triggered today", ""]
    if not triggered:
        lines += ["_(no rules triggered)_", ""]
    else:
        for d, s in triggered:
            held_marker = " (held)" if d.is_held else ""
            lines.append(
                f"- **{d.ticker}**{held_marker} — `{s.rule_type}`: {s.message}"
            )
            if s.notes:
                lines.append(f"  _{s.notes}_")
        lines.append("")

    # ── Approaching ──
    lines += ["## ⚠ Approaching (proximity ≥ 80%)", ""]
    if not approaching:
        lines += ["_(none)_", ""]
    else:
        for d, s in approaching:
            held_marker = " (held)" if d.is_held else ""
            lines.append(
                f"- **{d.ticker}**{held_marker} — `{s.rule_type}` "
                f"[{s.proximity:.0%}]: {s.message}"
            )
            if s.notes:
                lines.append(f"  _{s.notes}_")
        lines.append("")

    # ── Catalyst calendar ──
    lines += ["## 🗓 Earnings within 14 days", ""]
    if not upcoming_earnings:
        lines += ["_(no earnings on monitored tickers in window)_", ""]
    else:
        for d in upcoming_earnings:
            held_marker = " (held)" if d.is_held else ""
            n_rules = len(d.rule_statuses)
            rules_marker = f" — {n_rules} rules" if n_rules else ""
            lines.append(
                f"- **{d.ticker}**{held_marker} — "
                f"{d.ctx.next_earnings_date} (in {d.ctx.days_to_earnings}d){rules_marker}"
            )
        lines.append("")

    # ── Notable price moves ──
    lines += ["## 📈 Notable price moves (|daily| ≥ 5%)", ""]
    if not big_moves:
        lines += ["_(no >5% moves on monitored tickers)_", ""]
    else:
        for d in big_moves[:15]:
            arrow = "▲" if d.ctx.daily_return > 0 else "▼"
            held_marker = " (held)" if d.is_held else ""
            lines.append(
                f"- **{d.ticker}**{held_marker} {arrow} "
                f"{d.ctx.daily_return:+.2%} — close ${d.ctx.last_price:.2f}"
            )
        lines.append("")

    # ── Held positions context ──
    held = [d for d in decisions if d.is_held]
    if held:
        lines += ["## 📋 Held positions", ""]
        for d in held:
            pnl = d.unrealized_pnl
            pnl_pct = d.unrealized_pnl_pct
            mv = d.market_value
            price = d.ctx.last_price
            n_rules = len(d.rule_statuses)
            n_trig = len(d.triggered)
            rules_marker = ""
            if n_rules:
                rules_marker = f" — {n_trig}/{n_rules} rules triggered"
            if pnl is None:
                lines.append(
                    f"- **{d.ticker}** — {d.shares:.0f} sh @ ${d.cost_basis:.2f}, "
                    f"current price unknown{rules_marker}"
                )
            else:
                lines.append(
                    f"- **{d.ticker}** — {d.shares:.0f} sh @ ${d.cost_basis:.2f}, "
                    f"current ${price:.2f}, MV ${mv:,.0f}, "
                    f"P&L {pnl:+,.0f} ({pnl_pct:+.1%}){rules_marker}"
                )
        lines.append("")

    # ── Universe summary by group ──
    by_group: Dict[str, List[TickerDecision]] = defaultdict(list)
    for d in decisions:
        if d.thesis_tag:
            by_group[d.thesis_tag].append(d)
    if by_group:
        lines += ["## 🔭 Universe by group (last close, daily change)", ""]
        for group_name in sorted(by_group):
            lines.append(f"**{group_name}**")
            for d in by_group[group_name]:
                ret = (
                    f"{d.ctx.daily_return:+.1%}"
                    if d.ctx.daily_return is not None
                    else "—"
                )
                price = (
                    f"${d.ctx.last_price:.2f}"
                    if d.ctx.last_price is not None
                    else "$—"
                )
                lines.append(f"- {d.ticker}: {price} ({ret})")
            lines.append("")

    # ── All defined rules — full status ──
    rule_decisions = [d for d in decisions if d.rule_statuses]
    if rule_decisions:
        lines += ["## 📝 All defined rules — status", ""]
        for d in rule_decisions:
            lines.append(f"**{d.ticker}**" + (" (held)" if d.is_held else ""))
            for s in d.rule_statuses:
                if s.triggered:
                    icon = "✅"
                elif s.approaching:
                    icon = "⚠"
                else:
                    icon = "·"
                lines.append(
                    f"- {icon} `{s.rule_type}` [{s.proximity:.0%}]: {s.message}"
                )
            lines.append("")

    lines += [
        "---",
        "",
        f"_Generated by daily-decisions at {run_at:%Y-%m-%d %H:%M:%S}_",
    ]
    return "\n".join(lines) + "\n"


# ────────────────────────────────────────────────────────────────────
# CLI
# ────────────────────────────────────────────────────────────────────

def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="Daily decision view based on user-defined rules."
    )
    ap.add_argument("--portfolio", default=str(PROJECT_ROOT / "portfolio.yaml"))
    ap.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    ap.add_argument(
        "--tickers", nargs="+",
        help="Restrict analysis to these tickers (default: all monitored)",
    )
    ap.add_argument(
        "--catalyst-window", type=int, default=14,
        help="Days ahead to flag earnings (default 14)",
    )
    ap.add_argument("--dry-run", action="store_true",
                    help="Don't write the file; print to stdout instead")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    p = load_portfolio(args.portfolio)
    log.info(
        "Loaded %d positions, %d watching, %d with rules",
        len(p.positions), len(p.watching),
        sum(1 for x in p.positions + p.watching if x.rules),
    )

    decisions = make_decisions(
        p,
        tickers_filter=args.tickers,
        catalyst_window_days=args.catalyst_window,
    )

    run_at = datetime.now()
    md = render_decisions(decisions, portfolio=p, run_at=run_at)

    if args.dry_run:
        print(md)
        return 0

    out_path = Path(args.output_dir) / f"{run_at:%Y-%m-%d}.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md)
    log.info("Wrote decision view to %s", out_path)

    n_trig = sum(len(d.triggered) for d in decisions)
    n_app = sum(len(d.approaching) for d in decisions)
    log.info("%d rules triggered, %d approaching", n_trig, n_app)
    return 0


if __name__ == "__main__":
    sys.exit(main())
