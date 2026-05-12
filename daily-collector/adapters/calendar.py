"""
Earnings calendar adapters.

Tier 0:  yfinance (free, has earnings dates with BMO/AMC tagging)
Tier 1:  FMP — stub
Tier 4:  factset — stub
"""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Optional

from adapters.base import CalendarAdapter, EarningsEvent, register

log = logging.getLogger(__name__)


# ────────────────────────────────────────────────────────────────────
# yfinance — free
# ────────────────────────────────────────────────────────────────────

class YFinanceCalendarAdapter:
    """
    Single yfinance fetch per ticker per orchestrator run, cached on the
    adapter instance. upcoming() and recent() share that cache, so the
    common pattern of calling both back-to-back doesn't double the network.
    """

    name = "yfinance"

    def __init__(self):
        self._cache: dict[str, object] = {}

    def _fetch_one(self, ticker: str):
        """Return cached DataFrame for ticker, fetching once if needed."""
        if ticker in self._cache:
            return self._cache[ticker]
        try:
            import yfinance as yf
        except ImportError:
            log.error("yfinance not installed.")
            self._cache[ticker] = None
            return None
        try:
            cal = yf.Ticker(ticker).get_earnings_dates(limit=8)
        except Exception as e:
            log.debug(f"yfinance lookup failed for {ticker}: {e}")
            cal = None
        self._cache[ticker] = cal
        return cal

    def _walk(
        self,
        tickers: list[str],
        keep,                    # callable: event_date -> bool
        timing_unknown: str = "?",
    ) -> list[EarningsEvent]:
        events: list[EarningsEvent] = []
        for ticker in tickers:
            cal = self._fetch_one(ticker)
            if cal is None or getattr(cal, "empty", True):
                continue
            for ts, row in cal.iterrows():
                event_date = ts.date() if hasattr(ts, "date") else ts
                if not keep(event_date):
                    continue

                # Infer BMO/AMC from the timestamp's hour. yfinance returns
                # a tz-aware Timestamp where .hour reflects exchange-local
                # time (e.g. 16 for 4pm EDT = AMC, 6-8 for BMO).
                timing = timing_unknown
                if hasattr(ts, "hour"):
                    timing = "BMO" if ts.hour < 9 else "AMC"

                events.append(
                    EarningsEvent(
                        ticker=ticker,
                        date=event_date,
                        timing=timing,
                        period=_infer_period(event_date),
                        eps_estimate=_safe_float(row.get("EPS Estimate")),
                        eps_actual=_safe_float(row.get("Reported EPS")),
                    )
                )
        events.sort(key=lambda e: (e.date, e.ticker))
        return events

    def upcoming(
        self, tickers: list[str], days_ahead: int = 7
    ) -> list[EarningsEvent]:
        today = date.today()
        cutoff = today + timedelta(days=days_ahead)
        return self._walk(
            tickers, keep=lambda d: today <= d <= cutoff, timing_unknown="AMC"
        )

    def recent(
        self, tickers: list[str], days_back: int = 2
    ) -> list[EarningsEvent]:
        today = date.today()
        cutoff = today - timedelta(days=days_back)
        return self._walk(
            tickers, keep=lambda d: cutoff <= d < today, timing_unknown="?"
        )


# ────────────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────────────

def _safe_float(v) -> Optional[float]:
    try:
        if v is None:
            return None
        f = float(v)
        return f if f == f else None      # NaN != NaN
    except (TypeError, ValueError):
        return None


def _infer_period(d: date) -> str:
    """
    Heuristic fiscal-period label from earnings call date.

    Maps to the quarter that JUST ENDED — accurate for calendar-fiscal-year
    companies (most), wrong for off-calendar fiscals:

      NVDA  fiscal year ends late Jan  → its May call is Q1 of next FY
      AMAT  fiscal year ends Oct       → its May call is Q2 of its FY
      ORCL  fiscal year ends May       → its May/Jun call is Q4
      CRM   fiscal year ends Jan       → its May call is Q1 of next FY
      ARM   fiscal year ends Mar

    For those the period label is approximate; the date in the brief is
    always authoritative. Fiscal-year-correct labels would need per-ticker
    fiscalYearEnd metadata (yfinance.Ticker.info exposes it but adds an
    extra HTTP per ticker).
    """
    month = d.month
    year = d.year
    if month <= 2:
        return f"Q4-{year - 1}"           # Jan-Feb call → Oct-Dec quarter
    elif month <= 5:
        return f"Q1-{year}"               # Mar-May call → Jan-Mar quarter
    elif month <= 8:
        return f"Q2-{year}"               # Jun-Aug call → Apr-Jun quarter
    elif month <= 11:
        return f"Q3-{year}"               # Sep-Nov call → Jul-Sep quarter
    else:
        return f"Q3-{year}"               # Dec call (rare) → late Q3


# Register
register("calendar", "yfinance", YFinanceCalendarAdapter())
