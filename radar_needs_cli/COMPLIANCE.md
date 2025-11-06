# Compliance & Ethical Usage Guidelines

## Overview

Radar de Necesidades CLI es una herramienta de investigación y análisis de mercado diseñada para uso personal y no comercial. Este documento describe las mejores prácticas, requisitos legales y consideraciones éticas al usar esta herramienta.

## General Principles

1. **Respeto a los Términos de Servicio (TOS):** Siempre cumple con los TOS de cada plataforma
2. **Rate Limiting:** Respeta los límites de tasa para evitar sobrecargar servidores
3. **Uso No Comercial:** Para scraping no oficial, limita el uso a investigación personal
4. **Privacidad:** No almacenes ni compartas información personal identificable
5. **Transparencia:** Identifícate apropiadamente en User-Agents

## Data Sources Compliance

### ✅ Official APIs (Recommended)

#### Reddit API
- **Status:** Official API (praw)
- **Terms:** https://www.reddit.com/wiki/api-terms
- **Rate Limits:** 60 requests/minute
- **Authentication:** OAuth2 required
- **Compliance:**
  - ✅ Use official API when credentials available
  - ✅ Respect rate limits (implemented via `aiolimiter`)
  - ✅ Include proper User-Agent
  - ⚠️ Do not scrape if banned or API access revoked

**Setup:**
```bash
# Register app at https://www.reddit.com/prefs/apps
# Choose "script" type
# Add credentials to .env
```

#### Product Hunt API
- **Status:** Official GraphQL API
- **Terms:** https://api.producthunt.com/v2/docs
- **Rate Limits:** ~100 requests/hour (undocumented)
- **Authentication:** OAuth2 token required
- **Compliance:**
  - ✅ Use official API only
  - ✅ Respect rate limits (1 req/sec implemented)
  - ⚠️ Review API terms for commercial use

**Setup:**
```bash
# Create app at https://www.producthunt.com/v2/oauth/applications
# Add PH_TOKEN to .env
```

#### StackOverflow/StackExchange API
- **Status:** Official REST API
- **Terms:** https://stackexchange.com/legal/api-terms-of-use
- **Rate Limits:** 300 requests/day (unauth), 10,000/day (auth)
- **Authentication:** Optional API key
- **Compliance:**
  - ✅ Use official API
  - ✅ Include app key in requests
  - ✅ Respect throttling and backoff headers
  - ✅ Attribute data to StackExchange

#### GitHub API
- **Status:** Official REST API v3
- **Terms:** https://docs.github.com/en/site-policy/github-terms/github-terms-of-service
- **Rate Limits:** 60/hour (unauth), 5000/hour (auth)
- **Authentication:** Personal Access Token (optional)
- **Compliance:**
  - ✅ Use official API
  - ✅ Respect rate limits
  - ✅ Include authentication for higher limits
  - ⚠️ Do not use data for training ML models without permission

#### YouTube Data API v3
- **Status:** Official API
- **Terms:** https://developers.google.com/youtube/terms/api-services-terms-of-service
- **Rate Limits:** 10,000 quota units/day
- **Authentication:** API key required
- **Compliance:**
  - ✅ Use official API only
  - ✅ Respect quota limits
  - ✅ Display YouTube attribution
  - ❌ Do not download videos
  - ❌ Do not use for spam or manipulation

### ⚠️ Unofficial/Scraping (Use with Caution)

#### Google Trends (pytrends)
- **Status:** Unofficial library, uses public web interface
- **Terms:** Google's general TOS apply
- **Rate Limits:** Aggressive rate limiting by Google
- **Compliance:**
  - ✅ Use `pytrends` library (implements delays)
  - ✅ Personal research only
  - ⚠️ Google may block IP if rate limit exceeded
  - ❌ Do not use for commercial purposes without Google's permission

**Mitigation:**
```env
# Configure conservative rate limits
GTRENDS_DELAY_MIN=2.0
GTRENDS_DELAY_MAX=5.0
```

#### Twitter/X (snscrape)
- **Status:** ⚠️ Unofficial scraping tool (DEPRECATED)
- **Terms:** Twitter API TOS prohibit scraping
- **Compliance:**
  - ⚠️ Use official Twitter API v2 instead (requires paid access)
  - ⚠️ `snscrape` violates Twitter TOS
  - ❌ **Not recommended:** Twitter actively bans scrapers
  - ✅ If using official API, follow https://developer.twitter.com/en/developer-terms/policy

**Recommendation:** Disable Twitter source or use official API only.

```env
# Disable unofficial Twitter scraping
TWITTER_USE_SNSCRAPE_FALLBACK=false
```

#### Quora (Scraping)
- **Status:** Unofficial scraping
- **Terms:** Quora TOS prohibit automated access
- **Compliance:**
  - ❌ Scraping violates Quora TOS
  - ⚠️ Use only for personal research
  - ⚠️ Respect `robots.txt`
  - ✅ Implement delays (2-5 seconds)
  - **Disabled by default**

```env
# Keep disabled unless essential
QUORA_ENABLED=false
```

#### App Store & Play Store Reviews
- **Status:** Public data, unofficial libraries
- **Terms:** Apple/Google TOS
- **Compliance:**
  - ✅ Use `app-store-scraper` and `google-play-scraper` libraries
  - ✅ Personal research and analysis
  - ⚠️ Do not republish reviews verbatim
  - ⚠️ Respect rate limits
  - ❌ Do not manipulate ratings/reviews

## Rate Limiting Best Practices

All providers implement rate limiting via `aiolimiter` and exponential backoff:

```python
# Example configuration
MAX_CONCURRENT_REQUESTS=5
DEFAULT_RATE_LIMIT=1.0  # requests per second
MAX_RETRIES=3
```

**Implemented Safeguards:**
- ✅ Configurable delays between requests
- ✅ Exponential backoff on failures (2s, 4s, 8s, 16s)
- ✅ Concurrent request limiting
- ✅ Retry with jitter to avoid thundering herd

## Data Retention & Privacy

### Personal Data
- **Do NOT store:** Email addresses, phone numbers, full names, addresses
- **Do store (anonymized):** Usernames (public), post content (public), timestamps

### GDPR Compliance (if applicable)
```env
# Configure data retention
DATA_RETENTION_DAYS=90  # Auto-delete data older than 90 days
```

### Right to Deletion
If a user requests deletion of their data:
```bash
# Manual deletion (implement if needed)
# Delete from database where author = 'username'
```

## User-Agent Policy

All HTTP requests include a transparent User-Agent:

```python
User-Agent: Mozilla/5.0 (compatible; RadarNeedsCLI/0.1; +https://github.com/radar-needs-cli)
```

This allows website administrators to:
- Identify the bot
- Contact maintainers if issues arise
- Block the bot if necessary

## robots.txt Compliance

For any scraping operations, the tool should:
- ✅ Check `robots.txt` before scraping
- ✅ Respect `Disallow` directives
- ✅ Honor `Crawl-delay` if specified

**Implementation:**
```python
# Check robots.txt before scraping (TODO: implement)
# See: https://www.robotstxt.org/
```

## Commercial Use Restrictions

**This tool is designed for personal, non-commercial use.**

### Prohibited Commercial Uses:
- ❌ Selling scraped data
- ❌ Building commercial products on unofficial APIs
- ❌ High-frequency automated trading/arbitrage
- ❌ Spam or manipulation campaigns

### Allowed Uses:
- ✅ Personal market research
- ✅ Academic research (with proper attribution)
- ✅ Internal company research (if using official APIs)
- ✅ Open-source contributions

### To Use Commercially:
1. **Use ONLY official APIs**
2. Review each platform's commercial terms
3. Obtain necessary licenses/approvals
4. Consider paid API tiers for higher limits

## Reporting Issues

If you encounter issues with any data source:

1. **API Errors:** Check credentials and rate limits
2. **Blocks/Bans:** Reduce request frequency, wait 24 hours
3. **TOS Violations:** Disable offending source immediately
4. **Legal Concerns:** Consult with legal counsel

## Disabling Scraping

To use ONLY official APIs:

```env
# Force official APIs only
NO_SCRAPE_MODE=true

# Disable specific sources
QUORA_ENABLED=false
TWITTER_USE_SNSCRAPE_FALLBACK=false
REDDIT_USE_SCRAPER_FALLBACK=false
```

Or use command-line flag:
```bash
radar run --no-scrape
```

## Updates & Changes

- **Last Updated:** 2024-05-11
- **Review Frequency:** Quarterly
- **Responsibility:** Users must stay informed of TOS changes

## Disclaimer

**THIS SOFTWARE IS PROVIDED "AS IS" WITHOUT WARRANTY OF ANY KIND.**

Users are solely responsible for:
- Compliance with applicable laws
- Adherence to platform Terms of Service
- Consequences of misuse

The maintainers:
- Do not endorse TOS violations
- Are not liable for user actions
- Reserve the right to disable features if necessary

## Resources

- **Reddit API Terms:** https://www.reddit.com/wiki/api-terms
- **Product Hunt API:** https://api.producthunt.com/v2/docs
- **GitHub API Terms:** https://docs.github.com/en/site-policy
- **StackExchange API:** https://stackexchange.com/legal/api-terms-of-use
- **robots.txt Specification:** https://www.robotstxt.org/
- **GDPR Overview:** https://gdpr.eu/

## Questions?

Open an issue on GitHub or consult with a legal professional for specific compliance questions.

---

**Remember: With great power comes great responsibility. Use this tool ethically and responsibly.**
