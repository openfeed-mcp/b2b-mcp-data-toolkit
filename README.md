# OpenFeed B2B Intelligence MCP Server (`openfeed-b2b-mcp`)

[![openfeed-mcp/b2b-mcp-data-toolkit MCP server](https://glama.ai/mcp/servers/openfeed-mcp/b2b-mcp-data-toolkit/badges/score.svg)](https://glama.ai/mcp/servers/openfeed-mcp/b2b-mcp-data-toolkit)

A standalone, MIT-licensed Python **Model Context Protocol (MCP)** server (`server.py`) that executes **zero-proxy, zero-API-key B2B intelligence queries** directly from your machine or Docker container against official public JSON, RSS, RDAP, and DNS-over-HTTPS endpoints.

---

## Included MCP Tools (Implemented Locally in `server.py`)

1. **`extract_ats_jobs_and_salaries`** — Queries official Ashby, Greenhouse, and Lever public JSON APIs to return normalized open roles, salary bands, remote status, and tech-stack keywords.
2. **`extract_hn_hiring_and_freelance_leads`** — Queries the Hacker News Algolia API to extract structured *Who is Hiring*, *Who Wants to Be Hired*, freelance/contract leads, and *Show HN* launches.
3. **`extract_podcast_host_emails`** — Searches the Apple Podcasts API and parses live XML/RSS feeds to extract verified podcast owner/producer contact emails.
4. **`extract_ecommerce_catalog`** — Auto-detects public Shopify (`/products.json`) and WooCommerce (`/wp-json/wc/store/v1/products`) stores to extract live pricing and stock availability.
5. **`enrich_domains_rdap_dns_saas`** — Queries official IANA RDAP registries and Google DNS-over-HTTPS (`MX`, `TXT`, `_dmarc`) to extract domain registration dates, SPF/DMARC policies, and B2B SaaS stack fingerprints.

---

## Local Installation & Usage (No API Keys Required)

### Option A: Run Directly with Python 3.10+

```bash
git clone https://github.com/openfeed-mcp/b2b-mcp-data-toolkit.git
cd b2b-mcp-data-toolkit
pip install httpx beautifulsoup4 markdownify
```

Add to your `claude_desktop_config.json` or `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "openfeed-b2b": {
      "command": "python3",
      "args": ["/absolute/path/to/b2b-mcp-data-toolkit/server.py"]
    }
  }
}
```

### Option B: Run via Docker

```bash
docker build -t openfeed-b2b-mcp .
```

```json
{
  "mcpServers": {
    "openfeed-b2b": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "openfeed-b2b-mcp"]
    }
  }
}
```

---

## Cloud Scaling (High-Volume Batch Runs & Datasets)

For high-concurrency cloud extraction or scheduled pipelines via [Apify](https://apify.com/openfeed-mcp):
- [ATS Jobs, Salaries & Tech Stack Cloud Actor](https://apify.com/openfeed-mcp/ats-jobs-salary-mcp-scraper)
- [Hacker News Hiring & Freelance Leads Cloud Actor](https://apify.com/openfeed-mcp/hn-who-is-hiring-freelance-leads-mcp)
- [Podcast Host Emails & Active Shows Cloud Actor](https://apify.com/openfeed-mcp/podcast-host-emails-episodes-mcp-scraper)
- [Shopify & WooCommerce Catalog Cloud Actor](https://apify.com/openfeed-mcp/shopify-woocommerce-product-catalog-mcp-api)
- [Domain RDAP, DNS & SaaS Stack Cloud Actor](https://apify.com/openfeed-mcp/domain-whois-rdap-dns-tech-stack-mcp)

Sample CSV outputs are available in [`samples/`](samples/), with full curated B2B datasets available for [Active Tech Podcasts](https://stietz.gumroad.com/l/b2b-tech-podcasts) and [Hiring Tech Companies](https://stietz.gumroad.com/l/tech-hiring-signals).


### Curated B2B Datasets & Samples
Free CSV samples are included in [`samples/`](samples/) (`40 B2B Podcasts`, `25 Hiring Tech Companies`, `25 New Show HN Startups`).
- **[499 Verified B2B Tech Leads Mega-Bundle (All 3 Full CSVs — $35, Save 40%)](https://stietz.gumroad.com/l/b2b-mega-bundle)**

## License

MIT License — see [`LICENSE`](LICENSE).
