"""
Price adapters.

Tier 0:  yfinance (free, daily OHLCV)
Tier 2:  polygon (intraday + options) — stub
Tier 4:  factset — stub

All implement PriceAdapter Protocol from base.py.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Optional

from adapters.base import PriceAdapter, PriceBar, register

log = logging.getLogger(__name__)


# ────────────────────────────────────────────────────────────────────
# yfinance — free, daily bars
# ────────────────────────────────────────────────────────────────────

class YFinancePriceAdapter:
    name = "yfinance"

    def history(self, ticker: str, start: date, end: date) -> list[PriceBar]:
        try:
            import yfinance as yf
            import pandas as pd
        except ImportError:
            log.error("yfinance/pandas not installed.")
            return []

        try:
            df = yf.download(
                ticker,
                start=start.isoformat(),
                end=end.isoformat(),
                progress=False,
                auto_adjust=True,
            )
        except Exception as e:
            log.warning(f"yfinance failed for {ticker}: {e}")
            return []

        if df is None or df.empty:
            return []

        # Newer yfinance returns MultiIndex columns even for single-ticker
        # downloads, e.g. [('Open','MU'), ('Close','MU'), ...]. Without
        # flattening, itertuples produces fields named _1/_2/_3 (not
        # Open/High/Low) and tup.Open raises AttributeError. Drop the inner
        # level to get back to plain ['Open','High','Low','Close','Volume'].
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        bars = []
        # itertuples returns scalars (not Series), so float(tup.Open) is
        # safe — sidesteps pandas 2.2+ FutureWarning on float(Series).
        for tup in df.itertuples():
            bars.append(
                PriceBar(
                    ticker=ticker,
                    date=tup.Index.date(),
                    open=float(tup.Open),
                    high=float(tup.High),
                    low=float(tup.Low),
                    close=float(tup.Close),
                    volume=int(tup.Volume),
                )
            )
        return bars


# ────────────────────────────────────────────────────────────────────
# Polygon (Tier 2) — stub. Wire up when POLYGON_API_KEY is set.
# ────────────────────────────────────────────────────────────────────

class PolygonPriceAdapter:
    name = "polygon"

    def history(self, ticker: str, start: date, end: date) -> list[PriceBar]:
        raise NotImplementedError(
            "Polygon adapter not yet implemented. When POLYGON_API_KEY lands, "
            "implement using polygon-api-client: "
            "https://polygon.io/docs/stocks/getting-started"
        )


# ────────────────────────────────────────────────────────────────────
# Register at import time
# ────────────────────────────────────────────────────────────────────

register("prices", "yfinance", YFinancePriceAdapter())
register("prices", "polygon", PolygonPriceAdapter())  # available but raises if used
