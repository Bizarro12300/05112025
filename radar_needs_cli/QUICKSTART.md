# Quickstart Guide

## Installation (5 minutes)

```bash
# 1. Install dependencies
make setup

# 2. Configure environment
cp .env.example .env
# Edit .env with your API credentials (optional for demo)

# 3. Initialize database
poetry run radar db init
```

## Quick Demo (No credentials required)

```bash
# Run automated demo with Google Trends
./scripts/demo_run.sh
```

## Interactive Mode

```bash
poetry run radar run
```

Follow the prompts:
1. Choose "generar" to auto-generate keyword suggestions
2. Select hits from the list
3. Choose time window (e.g., "14d")
4. Select data sources (1,2,3 for Reddit, ProductHunt, Google Trends)
5. View results and export if desired

## Manual Workflow

```bash
# 1. Add keywords
poetry run radar keywords add --kw "habit tracker" --kw "AI assistant"

# 2. Ingest data
poetry run radar ingest --source gtrends --kw "habit tracker" --since 30d

# If you have Reddit credentials:
poetry run radar ingest --source reddit --kw "productivity app" --since 7d --limit 100

# 3. Analyze
poetry run radar analyze --window 14d --top 10

# 4. Export
poetry run radar export --fmt md --path out/report
```

## Getting API Credentials

### Reddit (Recommended - Free)
1. Go to https://www.reddit.com/prefs/apps
2. Click "Create App" or "Create Another App"
3. Choose "script" type
4. Fill in name: "Radar Needs CLI"
5. Redirect URI: http://localhost:8080
6. Copy `client_id` and `client_secret` to `.env`

### Product Hunt (Free)
1. Go to https://www.producthunt.com/v2/oauth/applications
2. Create new application
3. Copy API token to `.env` as `PH_TOKEN`

### GitHub (Optional - Free)
1. Go to https://github.com/settings/tokens
2. Generate new token (classic)
3. Select scope: `public_repo`
4. Copy token to `.env` as `GITHUB_TOKEN`

### YouTube (Optional - Free tier available)
1. Go to https://console.cloud.google.com/
2. Create project
3. Enable YouTube Data API v3
4. Create credentials (API key)
5. Copy to `.env` as `YOUTUBE_API_KEY`

## Troubleshooting

### "No data found"
- Ensure you've run ingestion first: `radar ingest`
- Check that keywords exist: `radar keywords list`
- Try broader time window: `--since 30d`

### "Provider not available"
- Check credentials in `.env`
- Verify API keys are active
- Try Google Trends (no credentials needed)

### Rate limit errors
- Reduce `MAX_CONCURRENT_REQUESTS` in `.env`
- Increase `DEFAULT_RATE_LIMIT` delay
- Wait and retry

### Import errors
- Reinstall dependencies: `poetry install`
- Download spaCy models: `python -m spacy download en_core_web_sm`

## Next Steps

- Read [README.md](README.md) for detailed documentation
- Review [COMPLIANCE.md](COMPLIANCE.md) for ethical usage
- Explore `radar --help` for all commands
- Check examples in `scripts/`

## Getting Help

- Documentation: README.md
- Issues: https://github.com/your-repo/radar-needs-cli/issues
- Examples: scripts/demo_run.sh
