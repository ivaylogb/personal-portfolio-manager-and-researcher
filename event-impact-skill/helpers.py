"""
event-impact-skill — pure-function helpers.

These do the price math; the methodology lives in SKILL.md. Functions here
are deliberately small and testable:

  - event_window_returns: T-window returns for a single event
  - historical_event_dates: ticker → list of past earnings events
  - peer_runup: avg pre-event return across a peer set
  - bucket_runup / bucket_surprise: setup-feature classifiers
  - cluster_by_setup: groups historical events by feature buckets
  - summarize_returns: distribution stats for a list of returns
  - infer_peers_from_watchlist: ticker → peer list from watchlist.yaml

Network dependency: yfinance for prices and earnings dates. Same caveat as
elsewhere in the project — yfinance estimates can be GAAP/adjusted-mismatched
for utilities, surface this in SKILL.md output.
"""

from __future__ import annotations

import logging
import statistics
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import yaml
import yfinance as yf

log = logging.getLogger(__name__)


# ────────────────────────────────────────────────────────────────────
# Data classes
# ────────────────────────────────────────────────────────────────────

@dataclass
class EventReturns:
    """T-window returns anchored to T-1 close (last pre-event close)."""
    pre_runup: Optional[float]      # T-21 → T-1 (one-month run-in)
    reaction: Optional[float]       # T-1   → T+1 (immediate post-event)
    short_drift: Optional[float]    # T+1   → T+5
    long_drift: Optional[float]     # T+1   → T+20


@dataclass
class HistoricalEvent:
    """One past earnings event with prices and surprise."""
    event_date: date
    actual_eps: Optional[float]
    estimated_eps: Optional[float]
    surprise_pct: Optional[float]   # (actual - est) / |est|, fraction
    returns: EventReturns

    @property
    def surprise_direction(self) -> str:
        """beat | miss | inline (|surprise| < 1%)"""
        s = self.surprise_pct
        if s is None:
            return "unknown"
        if abs(s) < 0.01:
            return "inline"
        return "beat" if s > 0 else "miss"

    @property
    def surprise_magnitude(self) -> str:
        """small | medium | large | unknown"""
        s = self.surprise_pct
        if s is None:
            return "unknown"
        a = abs(s)
        if a < 0.05:
            return "small"
        if a < 0.15:
            return "medium"
        return "large"


# ────────────────────────────────────────────────────────────────────
# Price-window returns
# ────────────────────────────────────────────────────────────────────

def _trading_close_at_offset(
    closes: pd.Series, anchor: date, offset_days: int,
) -> Optional[float]:
    """
    Return the close `offset_days` trading-days from `anchor`.
    `offset_days` is in trading days (positive = after, negative = before).
    Returns None if out of range.
    """
    # closes is indexed by trading-day Timestamps.
    idx = closes.index
    # Find the first index >= anchor
    matches = idx[idx >= pd.Timestamp(anchor)]
    if len(matches) == 0:
        return None
    anchor_idx = idx.get_loc(matches[0])

    target_idx = anchor_idx + offset_days
    if target_idx < 0 or target_idx >= len(closes):
        return None
    return float(closes.iloc[target_idx])


def event_window_returns(
    ticker: str,
    event_date: date,
    *,
    history_buffer_days: int = 60,
) -> EventReturns:
    """
    For a given ticker and event date, compute the T-window returns.

    Anchored to T-1 close (last close before the event). All returns are
    decimal fractions (0.05 = +5%).

    If insufficient history exists around the event, fields default to None.
    """
    # Pull a window around the event with buffer for both sides
    start = event_date - timedelta(days=history_buffer_days)
    end = event_date + timedelta(days=history_buffer_days)
    df = yf.download(
        ticker,
        start=start.isoformat(),
        end=end.isoformat(),
        progress=False,
        auto_adjust=True,
    )
    if df is None or df.empty:
        return EventReturns(None, None, None, None)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    closes = df["Close"].dropna()

    # T-1 = the LAST close STRICTLY BEFORE the event date
    pre_event = closes[closes.index < pd.Timestamp(event_date)]
    if pre_event.empty:
        return EventReturns(None, None, None, None)
    t_minus_1 = float(pre_event.iloc[-1])

    # T-21 = approx 21 trading days before T-1
    if len(pre_event) >= 22:
        t_minus_21 = float(pre_event.iloc[-22])
    else:
        t_minus_21 = None

    # T+N = N trading days after the event date (>=)
    post_event = closes[closes.index >= pd.Timestamp(event_date)]

    def _post_n(n: int) -> Optional[float]:
        if len(post_event) > n:
            return float(post_event.iloc[n])
        return None

    t_plus_1 = _post_n(0)        # first trading day on/after event = T+1 in our framing
    t_plus_5 = _post_n(4)        # 5 days after T+1 → index 4
    t_plus_20 = _post_n(19)

    pre_runup = (t_minus_1 / t_minus_21 - 1) if t_minus_21 else None
    reaction = (t_plus_1 / t_minus_1 - 1) if t_plus_1 else None
    short_drift = (t_plus_5 / t_plus_1 - 1) if (t_plus_1 and t_plus_5) else None
    long_drift = (t_plus_20 / t_plus_1 - 1) if (t_plus_1 and t_plus_20) else None

    return EventReturns(pre_runup, reaction, short_drift, long_drift)


# ────────────────────────────────────────────────────────────────────
# Historical earnings events
# ────────────────────────────────────────────────────────────────────

def historical_event_dates(
    ticker: str,
    *,
    only_past: bool = True,
) -> List[Tuple[date, Optional[float], Optional[float]]]:
    """
    Get historical earnings event dates with actual + estimated EPS.

    Returns list of (event_date, actual_eps, estimated_eps), newest first.

    yfinance's earnings_dates field provides ~8-12 quarters of history with
    estimates. Older history requires a paid source.
    """
    try:
        t = yf.Ticker(ticker)
        df = t.earnings_dates
    except Exception as e:
        log.warning("yfinance earnings_dates failed for %s: %s", ticker, e)
        return []
    if df is None or df.empty:
        return []
    rows = []
    for idx, row in df.iterrows():
        # idx is a Timestamp; coerce to date
        try:
            ev = idx.date() if hasattr(idx, "date") else None
        except Exception:
            continue
        if ev is None:
            continue
        if only_past and ev > date.today():
            continue
        actual = row.get("Reported EPS")
        est = row.get("EPS Estimate")
        actual = None if pd.isna(actual) else float(actual)
        est = None if pd.isna(est) else float(est)
        rows.append((ev, actual, est))
    rows.sort(key=lambda r: r[0], reverse=True)
    return rows


def historical_events(
    ticker: str,
    *,
    only_past: bool = True,
    max_events: int = 20,
) -> List[HistoricalEvent]:
    """
    Materialize HistoricalEvent objects with returns and surprise computed.
    Bounded to `max_events` to avoid yfinance hammering for stale tickers.
    """
    raw = historical_event_dates(ticker, only_past=only_past)[:max_events]
    out = []
    for ev_date, actual, est in raw:
        returns = event_window_returns(ticker, ev_date)
        if est and est != 0 and actual is not None:
            surprise = (actual - est) / abs(est)
        else:
            surprise = None
        out.append(HistoricalEvent(
            event_date=ev_date,
            actual_eps=actual,
            estimated_eps=est,
            surprise_pct=surprise,
            returns=returns,
        ))
    return out


# ────────────────────────────────────────────────────────────────────
# Peer co-movement
# ────────────────────────────────────────────────────────────────────

def peer_runup(
    peers: List[str],
    event_date: date,
    *,
    window_trading_days: int = 21,
) -> Optional[float]:
    """
    Average pre-event run-up across the peer set: mean of (peer T-1 / peer T-21 - 1).

    Returns None if no peers had usable price history.
    """
    runups = []
    for p in peers:
        r = event_window_returns(p, event_date)
        if r.pre_runup is not None:
            runups.append(r.pre_runup)
    if not runups:
        return None
    return sum(runups) / len(runups)


# ────────────────────────────────────────────────────────────────────
# Bucketing
# ────────────────────────────────────────────────────────────────────

def bucket_runup(runup: Optional[float]) -> str:
    """
    Bucket a return into setup categories.
    Boundaries belong to the LESS-EXTREME bucket (left-inclusive on negative
    side, right-exclusive on positive):
      runup < -5%               -> bearish
      -5% <= runup <  +5%       -> neutral
      +5% <= runup < +15%       -> bullish
      runup >= +15%             -> euphoric
      None                      -> unknown
    """
    if runup is None:
        return "unknown"
    if runup < -0.05:
        return "bearish"
    if runup < 0.05:
        return "neutral"
    if runup < 0.15:
        return "bullish"
    return "euphoric"


# ────────────────────────────────────────────────────────────────────
# Cluster + summarize
# ────────────────────────────────────────────────────────────────────

def cluster_by_setup(
    events: List[HistoricalEvent],
    peer_runups_by_date: Dict[date, Optional[float]],
) -> Dict[Tuple[str, str], List[HistoricalEvent]]:
    """
    Bucket events by (own_runup_bucket, peer_runup_bucket).
    `peer_runups_by_date` is precomputed from `peer_runup()` per event date.
    """
    out: Dict[Tuple[str, str], List[HistoricalEvent]] = {}
    for e in events:
        own = bucket_runup(e.returns.pre_runup)
        peer = bucket_runup(peer_runups_by_date.get(e.event_date))
        out.setdefault((own, peer), []).append(e)
    return out


def summarize_returns(returns: List[Optional[float]]) -> Dict[str, Optional[float]]:
    """
    {mean, median, p25, p75, win_rate, n} for a list of returns.
    Drops None values. Returns None for stats if n=0.
    """
    vals = [r for r in returns if r is not None]
    n = len(vals)
    if n == 0:
        return {"mean": None, "median": None, "p25": None, "p75": None, "win_rate": None, "n": 0}
    vals_sorted = sorted(vals)
    return {
        "mean": sum(vals) / n,
        "median": statistics.median(vals),
        "p25": vals_sorted[max(0, n // 4)],
        "p75": vals_sorted[min(n - 1, (3 * n) // 4)],
        "win_rate": sum(1 for v in vals if v > 0) / n,
        "n": n,
    }


# ────────────────────────────────────────────────────────────────────
# Watchlist peer inference
# ────────────────────────────────────────────────────────────────────

def infer_peers_from_watchlist(
    ticker: str,
    watchlist_path: str | Path = "watchlist.yaml",
    *,
    exclude_self: bool = True,
) -> List[str]:
    """
    Find the watchlist group containing `ticker` and return its other members.
    Returns empty list if ticker isn't in any group.
    """
    path = Path(watchlist_path)
    if not path.exists():
        log.warning("watchlist not found at %s", path)
        return []
    data = yaml.safe_load(path.read_text())
    groups = data.get("groups", {})
    ticker_upper = ticker.upper()
    for group_name, group in groups.items():
        members = [t["ticker"].upper() for t in group.get("tickers", [])]
        if ticker_upper in members:
            if exclude_self:
                return [t for t in members if t != ticker_upper]
            return members
    return []


# ────────────────────────────────────────────────────────────────────
# CLI / self-test
# ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    ap = argparse.ArgumentParser(description="event-impact helpers self-test")
    ap.add_argument("ticker", default="AMAT", nargs="?")
    ap.add_argument("--event-date", default="2026-05-14",
                    help="upcoming event date (YYYY-MM-DD)")
    ap.add_argument("--watchlist", default="watchlist.yaml")
    args = ap.parse_args()

    ev_date = date.fromisoformat(args.event_date)

    print(f"--- Peers for {args.ticker} (from {args.watchlist}) ---")
    peers = infer_peers_from_watchlist(args.ticker, args.watchlist)
    print(f"  {peers}")

    print(f"\n--- Current setup for upcoming {args.ticker} event {ev_date} ---")
    own_runup = event_window_returns(args.ticker, ev_date).pre_runup
    print(f"  {args.ticker} pre-runup: {own_runup:+.2%}" if own_runup is not None else "  pre-runup: N/A")
    pr = peer_runup(peers, ev_date) if peers else None
    print(f"  peer pre-runup: {pr:+.2%}" if pr is not None else "  peer pre-runup: N/A")
    print(f"  → bucket: own={bucket_runup(own_runup)}, peer={bucket_runup(pr)}")

    print(f"\n--- Historical events for {args.ticker} ---")
    events = historical_events(args.ticker, only_past=True)
    print(f"  {len(events)} events found")
    for e in events[:5]:
        s = f"{e.surprise_pct:+.1%}" if e.surprise_pct is not None else "N/A"
        r = f"{e.returns.reaction:+.2%}" if e.returns.reaction is not None else "N/A"
        print(f"  {e.event_date}  surprise={s:7s} T+1={r:7s} ({e.surprise_direction})")

    if not events:
        import sys
        sys.exit(0)
    # cluster + summarize
    print(f"\n--- Cluster summary ---")
    peer_runups = {e.event_date: peer_runup(peers, e.event_date) for e in events}
    clusters = cluster_by_setup(events, peer_runups)
    for (own_b, peer_b), evs in clusters.items():
        s = summarize_returns([e.returns.reaction for e in evs])
        if s["n"]:
            print(
                f"  own={own_b:8s} peer={peer_b:8s}  n={s['n']:2d}  "
                f"T+1 mean={s['mean']:+.2%} median={s['median']:+.2%} "
                f"win_rate={s['win_rate']*100:.0f}%"
            )
