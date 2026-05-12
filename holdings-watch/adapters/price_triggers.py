"""
Price-action trigger adapter.

Detects unusual price moves on watched tickers using yfinance. Two signals:

  1. Sigma move: today's return relative to N-day rolling stdev of returns.
     A 2-sigma move is the default trigger threshold. For high-vol tickers
     (RGTI, OKLO) where 2 sigma is normal, we also enforce a minimum
     absolute move of ABS_FLOOR.

  2. Range break: today's close outside the 60-day high/low. Useful for
     trend confirmation (or breakdown).

Reads price history via the existing project adapter for consistency.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, timedelta
from typing import List, Optional

import pandas as pd
import yfinance as yf

log = logging.getLogger(__name__)

DEFAULT_LOOKBACK_DAYS = 60
DEFAULT_SIGMA_THRESHOLD = 2.0
ABS_FLOOR = 0.05   # 5% minimum absolute move; suppresses noise on quiet tickers
                   # AND prevents tier-1-vol tickers from constant alerts


@dataclass
class PriceAlert:
    ticker: str
    as_of: date
    last_close: float
    daily_return: float            # decimal (-0.07 = -7%)
    sigma: float                   # how many stdevs away from mean daily return
    direction: str                 # "up" | "down"
    range_break: Optional[str] = None  # "new_high" | "new_low" | None
    severity: str = "med"

    def __post_init__(self):
        # Severity escalates with sigma magnitude
        abs_sig = abs(self.sigma)
        if abs_sig >= 4:
            self.severity = "high"
        elif abs_sig >= 2:
            self.severity = "med"
        else:
            self.severity = "low"


def fetch_history(
    ticker: str,
    *,
    days: int = DEFAULT_LOOKBACK_DAYS + 5,
) -> pd.DataFrame:
    """Pull adjusted close history. Returns a DataFrame indexed by date."""
    end = date.today() + timedelta(days=1)
    start = end - timedelta(days=days)
    df = yf.download(
        ticker,
        start=start.isoformat(),
        end=end.isoformat(),
        progress=False,
        auto_adjust=True,
    )
    if df is None or df.empty:
        return pd.DataFrame()
    # yfinance occasionally returns a MultiIndex column DataFrame even for a single ticker.
    # Flatten if so. (This is the same gotcha the project's prices.py adapter handles.)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


def detect_alerts(
    tickers: List[str],
    *,
    sigma_threshold: float = DEFAULT_SIGMA_THRESHOLD,
    abs_floor: float = ABS_FLOOR,
    lookback_days: int = DEFAULT_LOOKBACK_DAYS,
) -> List[PriceAlert]:
    """
    For each ticker, fetch history, compute today's sigma move, return alerts
    that exceed both the sigma threshold and the absolute floor.
    """
    alerts: List[PriceAlert] = []
    for ticker in tickers:
        try:
            df = fetch_history(ticker, days=lookback_days + 5)
        except Exception as e:
            log.warning("Price fetch failed for %s: %s", ticker, e)
            continue
        if df.empty or "Close" not in df.columns or len(df) < 10:
            log.debug("Not enough price history for %s", ticker)
            continue

        closes = df["Close"].dropna()
        if len(closes) < 10:
            continue

        returns = closes.pct_change().dropna()
        if len(returns) < 5:
            continue

        last_return = float(returns.iloc[-1])
        # Use returns excluding today as the reference distribution to avoid
        # contaminating sigma with the move we're trying to detect.
        ref = returns.iloc[:-1]
        sigma_unit = float(ref.std(ddof=1)) if len(ref) > 1 else 0.0
        if sigma_unit <= 0:
            continue
        sigma = last_return / sigma_unit

        if abs(sigma) < sigma_threshold:
            continue
        if abs(last_return) < abs_floor:
            continue

        as_of = closes.index[-1].date() if hasattr(closes.index[-1], "date") else date.today()
        last_close = float(closes.iloc[-1])
        direction = "up" if last_return > 0 else "down"

        # Range break check
        recent = closes.iloc[-(lookback_days + 1):-1]  # last N days excluding today
        range_break = None
        if len(recent) > 5:
            if last_close > recent.max():
                range_break = "new_high"
            elif last_close < recent.min():
                range_break = "new_low"

        alerts.append(PriceAlert(
            ticker=ticker.upper(),
            as_of=as_of,
            last_close=last_close,
            daily_return=last_return,
            sigma=sigma,
            direction=direction,
            range_break=range_break,
        ))

    # Sort by severity then by sigma magnitude
    severity_rank = {"high": 0, "med": 1, "low": 2}
    alerts.sort(key=lambda a: (severity_rank[a.severity], -abs(a.sigma)))
    return alerts


# ────────────────────────────────────────────────────────────────────
# CLI / self-test
# ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    ap = argparse.ArgumentParser(description="Price-trigger self-test")
    ap.add_argument("tickers", nargs="*", default=["NVDA", "NET", "VST"])
    ap.add_argument("--sigma", type=float, default=DEFAULT_SIGMA_THRESHOLD)
    args = ap.parse_args()

    alerts = detect_alerts(args.tickers, sigma_threshold=args.sigma)
    print(f"{len(alerts)} alerts (sigma >= {args.sigma}, |return| >= {ABS_FLOOR*100:.0f}%):")
    for a in alerts:
        rb = f" [{a.range_break}]" if a.range_break else ""
        print(
            f"  [{a.severity:4s}] {a.ticker:6s} {a.as_of} "
            f"{a.daily_return:+.2%} ({a.sigma:+.1f}σ) "
            f"close=${a.last_close:.2f}{rb}"
        )
