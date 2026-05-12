# Install kit — Claude Code plugin setup

This gets `/earnings`, `/thesis`, `/catalysts`, `/morning-note`, `/sector`, and
the earnings-reviewer + market-researcher agents installed in your local Claude
Code, with MCP connections configured for Tier 0 (free) providers.

## Prereqs

- Claude Code installed and authenticated (`claude --version` should work)
- Python 3.11+ (for the daily collector)
- `ffmpeg` available on PATH (only needed if Whisper transcription is used)

## Step 1 — Add the Anthropic financial-services marketplace

```bash
claude plugin marketplace add anthropics/claude-for-financial-services
```

This registers the marketplace; nothing's installed yet.

## Step 2 — Install the plugins (order matters)

```bash
# Core skills + connectors. Install this first — the agents depend on it.
claude plugin install financial-analysis@claude-for-financial-services

# Vertical: earnings, thesis tracker, catalysts, screening, sector reports.
# This is your highest-leverage install.
claude plugin install equity-research@claude-for-financial-services

# Named workflow agents
claude plugin install earnings-reviewer@claude-for-financial-services
claude plugin install market-researcher@claude-for-financial-services
```

## Step 3 — Override the default `.mcp.json` with our Tier 0 version

The financial-analysis plugin ships an `.mcp.json` pointing at enterprise
providers (Daloopa, FactSet, S&P CIQ, etc.). Without API keys for those, the
connectors won't activate. We replace it with `mcp-config-template.json` which:

- Removes paid connectors that need keys (they fail silently otherwise)
- Keeps the ones with free tiers (MT Newswires)
- Adds stubs for paid providers, ready to uncomment when keys arrive

```bash
# Locate the financial-analysis plugin directory.
# On macOS/Linux this is typically:
PLUGIN_DIR="$HOME/.claude/plugins/marketplaces/anthropics/claude-for-financial-services/plugins/vertical-plugins/financial-analysis"

# Backup the original
cp "$PLUGIN_DIR/.mcp.json" "$PLUGIN_DIR/.mcp.json.bak"

# Replace with our Tier 0 template
cp install-kit/mcp-config-template.json "$PLUGIN_DIR/.mcp.json"
```

If your plugin dir is somewhere else, find it with:

```bash
claude plugin list --paths   # if available, or:
find ~ -name "claude-for-financial-services" -type d 2>/dev/null
```

## Step 4 — Verify

Open a Claude Code session in any directory:

```bash
claude
```

In the session, try:

```
/earnings NVDA Q3-2026
```

Expected: the earnings-analysis skill activates, attempts to pull data,
generates a quarterly update report draft. Without paid connectors, it'll
lean on web search + EDGAR — slower but functional.

```
/thesis NVDA
```

Expected: thesis tracker scaffolds an entry for NVDA (will live in Claude
Code's working directory as a markdown file you can iterate on).

```
/catalysts
```

Expected: pulls upcoming earnings dates + scheduled events for tickers in
context.

## Step 5 — Wire your watchlist into Claude Code

Drop `watchlist.yaml` into any directory you'll launch Claude Code from
(or the home directory of your investing project). The agents read context
files in CWD by default.

```bash
mkdir -p ~/investing
cp watchlist.yaml ~/investing/
cd ~/investing
claude
```

## When paid creds land

For each new provider:

1. Uncomment its block in the active `.mcp.json` (the one in the plugin dir,
   not the template — though it's worth keeping the template in sync as a
   reference).
2. Add the env var to `config/.env`.
3. Update `config/data-sources.yaml` to make it primary for the relevant
   data type (e.g. Aiera as primary for transcripts).
4. Restart your Claude Code session.

No Python or skill changes required.

## Troubleshooting

**MCP server fails to start** — check `claude plugin logs`. Most failures
are missing env vars. The template comments which env var each block needs.

**`/earnings` errors out** — the skill expects access to a fundamentals
provider. Without one, it'll fall back to EDGAR + web search; this is
intentional but slower. If you hit a hard error, check that
`financial-analysis` is installed (`claude plugin list`).

**Slash commands don't appear** — restart Claude Code; commands are loaded
at session start.
