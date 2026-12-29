# OpenFeed B2B & MCP Data Intelligence Toolkit

Fast, deterministic, zero-proxy data extraction APIs built for **Claude Code, Cursor, Codex, n8n, Make**, and **B2B Growth / RevOps** teams via the [Apify MCP Server](https://apify.com/openfeed-mcp).

## Quick-Start: Add All 5 B2B Tools to Claude Desktop or Cursor (MCP)

Copy [`mcp-configs/claude_cursor_mcp.json`](mcp-configs/claude_cursor_mcp.json) into your MCP client configuration to give your AI agent instant live access to all 5 structured APIs:

| Tool / Actor | Live Data Extracted | Store & API Link |
| :--- | :--- | :--- |
| **ATS Jobs, Salaries & Tech Stack API** | Greenhouse, Ashby & Lever jobs, normalized compensation, remote flags & B2B tech-stack signals | [Run on Apify](https://apify.com/openfeed-mcp/ats-jobs-salary-mcp-scraper) |
| **Hacker News Hiring, Freelance & Show HN API** | Monthly *Who is Hiring*, *Who Wants to Be Hired*, *Seeking Freelancer* (de-obfuscated emails) & *Show HN* | [Run on Apify](https://apify.com/openfeed-mcp/hn-who-is-hiring-freelance-leads-mcp) |
| **Podcast Host Emails & Active Shows API** | Verified owner/producer emails from RSS, podfade filter (`activeWithinDays`), MP3s & Markdown notes | [Run on Apify](https://apify.com/openfeed-mcp/podcast-host-emails-episodes-mcp-scraper) |
| **Shopify & WooCommerce Catalog API** | Universal product catalog, live pricing, sale status, SKU, stock availability & clean Markdown | [Run on Apify](https://apify.com/openfeed-mcp/shopify-woocommerce-product-catalog-mcp-api) |
| **Domain WHOIS (RDAP), DNS, DMARC & SaaS Stack** | Official IANA RDAP domain age/expiry, MX provider, SPF/DMARC security policy & TXT SaaS fingerprints | [Run on Apify](https://apify.com/openfeed-mcp/domain-whois-rdap-dns-tech-stack-mcp) |

---

## Free Sample Dataset Inside: Active B2B & Tech Podcasts (Verified Host Emails)

Check [`samples/B2B_Tech_Podcasts_SAMPLE_40.csv`](samples/B2B_Tech_Podcasts_SAMPLE_40.csv) for a **40-row live sample** enriched with:
- Direct host/producer contact email (`noreply@` stripped)
- Active status (`<= 60 days` since latest episode, `10+` episodes)
- Target B2B buyer persona, ideal sponsor fit, and personalized episode icebreaker.

Need the complete **219-row Verified B2B Tech Podcasts CSV** ready for immediate PR/sponsorship outreach, or want to run live custom queries?
- **Live Self-Serve Extraction:** [Podcast Host Emails & Episodes API on Apify Store](https://apify.com/openfeed-mcp/podcast-host-emails-episodes-mcp-scraper)
- **Download Full 219-Row Enriched CSV ($19 Instant Download):** [Get the Complete B2B & Tech Podcasts Dataset on Gumroad](https://stietz.gumroad.com/l/b2b-tech-podcasts)

---

## Free Sample Dataset #2: Actively Hiring Tech Companies (Salaries + DNS SaaS Stack)

Check [`samples/Tech_Companies_Hiring_Signals_SAMPLE_25.csv`](samples/Tech_Companies_Hiring_Signals_SAMPLE_25.csv) for a **25-company live sample** combining ATS hiring velocity, compensation bands, DNS-verified SaaS stack, DMARC security status, and AI cold-email hooks.

- **Live Self-Serve APIs:** [ATS Jobs API](https://apify.com/openfeed-mcp/ats-jobs-salary-mcp-scraper) + [Domain RDAP & SaaS Stack API](https://apify.com/openfeed-mcp/domain-whois-rdap-dns-tech-stack-mcp)
- **Download Full 80-Company Enriched CSV ($19 Instant Download):** [Get the Tech Hiring & SaaS Stack Dataset on Gumroad](https://stietz.gumroad.com/l/tech-hiring-signals)
