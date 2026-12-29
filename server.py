#!/usr/bin/env python3
"""OpenFeed B2B Intelligence MCP Server (stdio JSON-RPC).
Bridges Claude Desktop, Cursor, and VS Code directly to OpenFeed's 5 deterministic B2B APIs on Apify.
"""
import json
import os
import sys
import urllib.request

APIFY_TOKEN = os.environ.get("APIFY_TOKEN", "")

TOOLS = [
    {
        "name": "extract_ats_jobs_and_salaries",
        "actor": "openfeed-mcp~ats-jobs-salary-mcp-scraper",
        "description": "Extract normalized jobs, salary bands, remote status, and tech-stack signals from Greenhouse, Ashby, and Lever boards.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "companies": {"type": "array", "items": {"type": "string"}, "description": "Company slugs (e.g. ['stripe', 'linear']) or board URLs."},
                "keywordFilter": {"type": "string", "description": "Optional role/tech keyword filter."},
                "remoteOnly": {"type": "boolean", "default": False},
                "maxJobsPerCompany": {"type": "integer", "default": 20}
            },
            "required": ["companies"]
        }
    },
    {
        "name": "extract_hn_hiring_and_freelance_leads",
        "actor": "openfeed-mcp~hn-who-is-hiring-freelance-leads-mcp",
        "description": "Extract structured Hacker News 'Who is Hiring', 'Who Wants to Be Hired', 'Seeking Freelancer' (with de-obfuscated emails), or 'Show HN' launches.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["who_is_hiring", "who_wants_to_be_hired", "seeking_freelancer", "show_hn_launches"], "default": "who_is_hiring"},
                "keywordFilter": {"type": "string", "default": ""},
                "remoteOnly": {"type": "boolean", "default": False},
                "maxItems": {"type": "integer", "default": 30}
            },
            "required": ["mode"]
        }
    },
    {
        "name": "extract_podcast_host_emails",
        "actor": "openfeed-mcp~podcast-host-emails-episodes-mcp-scraper",
        "description": "Discover active podcasts by topic and extract verified owner/host emails, recency status, MP3 links, and Markdown show notes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "searchTerms": {"type": "array", "items": {"type": "string"}, "description": "Topics or niches (e.g. ['b2b saas', 'cybersecurity'])."},
                "onlyWithEmail": {"type": "boolean", "default": True},
                "activeWithinDays": {"type": "integer", "default": 90},
                "maxShows": {"type": "integer", "default": 20}
            },
            "required": ["searchTerms"]
        }
    },
    {
        "name": "extract_ecommerce_catalog",
        "actor": "openfeed-mcp~shopify-woocommerce-product-catalog-mcp-api",
        "description": "Auto-detect Shopify and WooCommerce stores and extract product titles, prices, discounts, SKUs, and stock status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "storeUrls": {"type": "array", "items": {"type": "string"}, "description": "Store URLs or domains."},
                "inStockOnly": {"type": "boolean", "default": False},
                "maxProductsPerStore": {"type": "integer", "default": 25}
            },
            "required": ["storeUrls"]
        }
    },
    {
        "name": "enrich_domains_rdap_dns_saas",
        "actor": "openfeed-mcp~domain-whois-rdap-dns-tech-stack-mcp",
        "description": "Enrich domains with official IANA RDAP registration/expiry age, MX email gateway, SPF/DMARC policy, and DNS TXT SaaS stack.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domains": {"type": "array", "items": {"type": "string"}, "description": "Domains to enrich (e.g. ['stripe.com', 'linear.app'])."},
                "onlyMissingDmarc": {"type": "boolean", "default": False}
            },
            "required": ["domains"]
        }
    }
]

def run_apify_actor(actor_id: str, payload: dict) -> str:
    if not APIFY_TOKEN:
        return "Error: Set APIFY_TOKEN environment variable (free token at https://console.apify.com/settings/integrations)."
    url = f"https://api.apify.com/v2/acts/{actor_id}/run-sync-get-dataset-items?token={APIFY_TOKEN}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read().decode("utf-8")

def handle_rpc(msg: dict):
    method = msg.get("method")
    msg_id = msg.get("id")
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "openfeed-b2b-mcp", "version": "1.0.0"}
            }
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        clean_tools = [{k: v for k, v in t.items() if k != "actor"} for t in TOOLS]
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": clean_tools}}
    if method == "tools/call":
        params = msg.get("params") or {}
        t_name = params.get("name")
        t_args = params.get("arguments") or {}
        tool = next((t for t in TOOLS if t["name"] == t_name), None)
        if not tool:
            return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Unknown tool: {t_name}"}}
        try:
            data_str = run_apify_actor(tool["actor"], t_args)
            return {"jsonrpc": "2.0", "id": msg_id, "result": {"content": [{"type": "text", "text": data_str}]}}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": msg_id, "result": {"content": [{"type": "text", "text": f"Execution error: {e}"}], "isError": True}}
    if msg_id is not None:
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    return None

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            resp = handle_rpc(req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
        except Exception:
            pass

if __name__ == "__main__":
    main()
