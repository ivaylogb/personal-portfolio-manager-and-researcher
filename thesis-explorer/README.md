# thesis-explorer

Investment-thesis landscape mapper. Given a theme or thesis, produces a
value-chain map plus a 5-10 name shortlist with bull cases and watchlist
diff.

This is a **methodology-only skill** — no Python helpers. Claude reads
`SKILL.md` and drives the analysis through web search + watchlist
intersection + structured prompting.

## Use it

In Claude / Cowork:

> Use thesis-explorer for: liquid cooling adoption in AI datacenters
> (rack power densities crossing 100kW/rack). Time horizon: 12mo. Skip
> mega-caps with <10% exposure.

Claude reads `SKILL.md`, follows the 7-step methodology, writes a report
to `briefs/themes/{slug}-{date}.md`.

## Files

```
thesis-explorer/
├── SKILL.md      methodology — read first
└── README.md     this file
```

## Honest limits

- Web-search-bounded; missing the proprietary research depth of
  AlphaSense / S&P CIQ
- US-listed bias unless the thesis prompts for international searches
- Stale within ~3 months for fast-moving themes
- Does not make buy/sell recommendations — surfaces structure for you to
  decide
