# Disclaimer

**personal-portfolio-manager-and-researcher is a personal research and monitoring framework. It is NOT
investment advice, financial advice, or a recommendation to buy, sell, or hold
any security.**

## What this software is

- A set of Python scripts and Markdown methodology docs for organizing
  investment research, tracking holdings, monitoring SEC filings and price
  action, and writing your own thesis analyses.
- A rules engine for evaluating user-defined conditions against monitored
  tickers. The rules are written by **you**, and the engine simply checks
  whether the conditions you wrote have been met.

## What this software is NOT

- A trading bot. It executes no orders.
- A recommendation engine. It surfaces structure; you make decisions.
- A source of financial advice. The author is not a licensed financial
  advisor, broker, or fiduciary. Nothing in this repository constitutes
  professional financial guidance.
- A reliable source of real-time market data. The system uses free data
  providers (yfinance, SEC EDGAR) which may have delays, gaps, or errors.

## Risk acknowledgment

- All investment decisions involve risk, including the risk of total loss
  of principal.
- Historical performance is not indicative of future results.
- The example analyses included in `examples/` are illustrative of the
  framework's methodology and reflect publicly available information as of
  a specific date. **Their conclusions may be wrong, stale, or
  inapplicable to your situation.**
- Outputs from this framework (alerts, decision views, theme analyses)
  must be independently verified before acting on them. Treat the
  framework as a tool for organizing your own thinking, not as a source of
  truth.

## Data sources and terms

- **yfinance:** unofficial Yahoo Finance scraper. Not affiliated with
  Yahoo. Subject to rate limits and Yahoo's terms of service.
- **SEC EDGAR:** public US government data. Requires identifying
  User-Agent per SEC's [fair access guidelines](https://www.sec.gov/os/accessing-edgar-data).
  Set `EDGAR_USER_AGENT` to your name and email.
- **Anthropic API:** subject to Anthropic's terms of service if you use
  the optional synthesis features.
- **Third-party transcript sources** (Motley Fool, Seeking Alpha, etc.):
  scraping may violate their terms of service. This repository does
  **not** include any scraped transcript content; you are responsible
  for compliance with source terms if you use the included adapters
  against those sources.

## No warranty

The software is provided "as is" without warranty of any kind. See the
LICENSE file for full terms.

## Use at your own risk

By using this software, you acknowledge that you understand these
limitations and accept full responsibility for any investment decisions
or actions you take based on its output.
