# Security policy

## Reporting a vulnerability

If you discover a security issue, please report it via private disclosure
rather than a public GitHub issue.

Open a security advisory at: `https://github.com/<your-org>/<your-repo>/security/advisories/new`

Or email the maintainer directly (replace with your contact).

**Please do NOT:**
- Post API keys, tokens, or other credentials in public issues
- Share screenshots that include your `config/.env` file contents
- Open a public issue describing how to exploit a vulnerability before
  the maintainer has had a chance to respond

## Scope

In-scope security concerns include:
- Credential leakage paths (e.g., file globs that might capture `.env`)
- Path-traversal risks in the file I/O paths used by adapters
- Dependency vulnerabilities that affect the published code

Out-of-scope:
- Decisions you make based on the framework's output (not a security issue)
- Behavior of third-party data sources (yfinance, SEC EDGAR, etc.)

## Local security expectations

If you fork or run this software:

1. **Never commit `config/.env`.** The `.gitignore` excludes it; if you
   move files around, double-check it stays excluded.
2. **Never commit `portfolio.yaml` with real positions** to a public fork.
   Use `portfolio.example.yaml` as the public-facing schema demonstration.
3. **Set a meaningful `EDGAR_USER_AGENT`** when using holdings-watch. SEC
   rate-limits and blocks anonymous scraping.
4. **Review any AI-generated analysis (e.g., from `synthesize.py`)** before
   acting. LLM output can be confidently wrong.
