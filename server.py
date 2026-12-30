#!/usr/bin/env python3
"""OpenFeed B2B Intelligence MCP Server — Standalone Local Execution (stdio JSON-RPC).
Executes real zero-proxy queries locally via public JSON/RSS/RDAP/DNS endpoints with zero API keys required.
"""
import asyncio
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
import httpx
from markdownify import markdownify as md

TECH_SIGNALS = [
    "python", "typescript", "javascript", "golang", "rust", "react", "next.js",
    "node.js", "aws", "gcp", "azure", "kubernetes", "docker", "postgres",
    "snowflake", "pytorch", "openai", "anthropic", "llm", "rag", "stripe"
]

SAAS_SIGNATURES = [
    ("Google Workspace", ["_spf.google.com", "google-site-verification", "aspmx.l.google.com"]),
    ("Microsoft 365", ["spf.protection.outlook.com", "mail.protection.outlook.com"]),
    ("Cloudflare", ["cloudflare.com", "cloudflare.net"]),
    ("AWS", ["amazonses.com", "awsdns-", "amazon-domain-verification"]),
    ("HubSpot", ["hubspot", "spf.hubspot.com"]),
    ("Stripe", ["stripe-verification"]),
    ("OpenAI", ["openai-domain-verification"]),
    ("Atlassian", ["atlassian-domain-verification"]),
    ("SendGrid", ["sendgrid.net"]),
    ("Zendesk", ["zendesk.com"]),
]

RE_EMAIL = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
ITUNES_NS = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"

def clean_md(raw: str, limit: int = 4000) -> str:
    if not raw:
        return ""
    txt = md(html.unescape(raw), strip=["script", "style", "img"]).strip()
    return re.sub(r"\n{3,}", "\n\n", txt)[:limit]

def detect_stack(txt: str) -> list:
    tl = txt.lower()
    return [t for t in TECH_SIGNALS if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", tl)]

async def tool_ats_jobs(args: dict) -> list:
    companies = (args.get("companies") or ["linear"])[:5]
    kw = (args.get("keywordFilter") or "").lower().strip()
    remote_only = bool(args.get("remoteOnly", False))
    max_per = min(int(args.get("maxJobsPerCompany", 10)), 50)
    out = []

    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        for co in companies:
            slug = co.strip().rstrip("/").split("/")[-1]
            jobs = []
            r = await client.get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
            if r.status_code == 200:
                for j in r.json().get("jobs", []):
                    comp = (j.get("compensation") or {}).get("compensationTierSummary") or ""
                    desc = clean_md(j.get("descriptionHtml") or j.get("descriptionPlain") or "")
                    rem = bool(j.get("isRemote")) or "remote" in (j.get("location") or "").lower()
                    jobs.append({
                        "company": slug, "ats": "ashby", "title": j.get("title", ""),
                        "location": j.get("location", ""), "is_remote": rem,
                        "compensation": comp, "tech_stack": detect_stack(desc),
                        "apply_url": j.get("jobUrl") or ""
                    })
            if not jobs:
                r = await client.get(f"https://boards-api.greenhouse.io/v1/boards/{slug.lower()}/jobs?content=true")
                if r.status_code == 200:
                    for j in r.json().get("jobs", []):
                        loc = (j.get("location") or {}).get("name") or ""
                        desc = clean_md(j.get("content") or "")
                        jobs.append({
                            "company": slug, "ats": "greenhouse", "title": j.get("title", ""),
                            "location": loc, "is_remote": "remote" in loc.lower(),
                            "compensation": "", "tech_stack": detect_stack(desc),
                            "apply_url": j.get("absolute_url") or ""
                        })
            if not jobs:
                r = await client.get(f"https://api.lever.co/v0/postings/{slug.lower()}?mode=json")
                if r.status_code == 200 and isinstance(r.json(), list):
                    for j in r.json():
                        loc = (j.get("categories") or {}).get("location") or ""
                        desc = clean_md(j.get("description") or "")
                        jobs.append({
                            "company": slug, "ats": "lever", "title": j.get("text", ""),
                            "location": loc, "is_remote": "remote" in loc.lower(),
                            "compensation": "", "tech_stack": detect_stack(desc),
                            "apply_url": j.get("hostedUrl") or ""
                        })
            count = 0
            for item in jobs:
                if remote_only and not item["is_remote"]:
                    continue
                if kw and kw not in f"{item['title']} {' '.join(item['tech_stack'])}".lower():
                    continue
                out.append(item)
                count += 1
                if count >= max_per:
                    break
    return out

async def tool_hn_leads(args: dict) -> list:
    mode = args.get("mode", "who_is_hiring")
    kw = (args.get("keywordFilter") or "").lower().strip()
    limit = min(int(args.get("maxItems", 15)), 50)
    out = []

    async with httpx.AsyncClient(timeout=15.0) as client:
        if mode == "show_hn_launches":
            r = await client.get("https://hn.algolia.com/api/v1/search_by_date", params={"tags": "show_hn", "hitsPerPage": limit})
            for h in r.json().get("hits", []):
                title = h.get("title") or ""
                if kw and kw not in title.lower():
                    continue
                out.append({"title": title, "author": h.get("author"), "url": h.get("url"), "hn_url": f"https://news.ycombinator.com/item?id={h.get('objectID')}"})
            return out

        phrase = "Who wants to be hired?" if mode == "who_wants_to_be_hired" else "Who is hiring?"
        sr = await client.get("https://hn.algolia.com/api/v1/search_by_date", params={"query": phrase, "tags": "story,author_whoishiring", "hitsPerPage": 3})
        hits = sr.json().get("hits", [])
        if not hits:
            return []
        tid = hits[0]["objectID"]
        full = await client.get(f"https://hn.algolia.com/api/v1/items/{tid}")
        for c in (full.json().get("children") or []):
            txt = clean_md(c.get("text") or "", 2500)
            if not txt:
                continue
            if mode == "seeking_freelancer" and not re.search(r"\b(contract|freelance|part-time)\b", txt.lower()):
                continue
            if kw and kw not in txt.lower():
                continue
            out.append({
                "header": txt.splitlines()[0][:140],
                "emails": list(dict.fromkeys(RE_EMAIL.findall(txt))),
                "tech_stack": detect_stack(txt),
                "hn_url": f"https://news.ycombinator.com/item?id={c.get('id')}",
                "excerpt": txt[:600]
            })
            if len(out) >= limit:
                break
    return out

async def tool_podcast_emails(args: dict) -> list:
    terms = (args.get("searchTerms") or ["b2b saas"])[:3]
    max_shows = min(int(args.get("maxShows", 10)), 25)
    out = []

    async with httpx.AsyncClient(timeout=14.0, follow_redirects=True) as client:
        feeds = []
        for t in terms:
            r = await client.get("https://itunes.apple.com/search", params={"media": "podcast", "entity": "podcast", "term": t, "limit": max_shows * 2})
            if r.status_code == 200:
                feeds.extend(r.json().get("results", []))
        for sh in feeds:
            f_url = sh.get("feedUrl")
            if not f_url:
                continue
            try:
                xr = await client.get(f_url, timeout=10.0)
                if xr.status_code != 200:
                    continue
                root = ET.fromstring(xr.content[:800_000])
                ch = root.find("channel")
                if ch is None:
                    continue
                owner = ch.find(f"{ITUNES_NS}owner")
                em = ""
                if owner is not None and owner.find(f"{ITUNES_NS}email") is not None:
                    em = (owner.findtext(f"{ITUNES_NS}email") or "").strip()
                if not em:
                    found = RE_EMAIL.findall(ch.findtext("description") or "")
                    em = found[0] if found else ""
                if args.get("onlyWithEmail", True) and not em:
                    continue
                out.append({
                    "podcast_name": sh.get("collectionName"),
                    "host": sh.get("artistName"),
                    "contact_email": em,
                    "episode_count": sh.get("trackCount"),
                    "rss_feed": f_url
                })
                if len(out) >= max_shows:
                    break
            except Exception:
                continue
    return out

async def tool_ecommerce_catalog(args: dict) -> list:
    urls = (args.get("storeUrls") or [])[:3]
    max_p = min(int(args.get("maxProductsPerStore", 10)), 40)
    out = []
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"}
    async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=15.0) as client:
        for u in urls:
            s = u.strip().rstrip("/")
            if not s.startswith("http"):
                s = "https://" + s
            p = urlparse(s)
            base = f"{p.scheme}://{p.netloc}"
            r = await client.get(f"{base}/products.json?limit={max_p}")
            if r.status_code == 200 and "json" in r.headers.get("content-type", ""):
                for prod in (r.json().get("products") or [])[:max_p]:
                    v0 = (prod.get("variants") or [{}])[0]
                    out.append({
                        "store": p.netloc, "platform": "shopify", "title": prod.get("title"),
                        "price": v0.get("price"), "in_stock": bool(v0.get("available", True)),
                        "url": f"{base}/products/{prod.get('handle', '')}"
                    })
                continue
            rw = await client.get(f"{base}/wp-json/wc/store/v1/products?per_page={max_p}")
            if rw.status_code == 200 and isinstance(rw.json(), list):
                for prod in rw.json()[:max_p]:
                    pr = prod.get("prices") or {}
                    div = 10 ** int(pr.get("currency_minor_unit") or 2)
                    out.append({
                        "store": p.netloc, "platform": "woocommerce", "title": prod.get("name"),
                        "price": round(float(pr.get("price") or 0) / div, 2),
                        "in_stock": bool(prod.get("is_in_stock", True)), "url": prod.get("permalink")
                    })
    return out

async def tool_domain_intel(args: dict) -> list:
    domains = (args.get("domains") or ["stripe.com"])[:10]
    out = []
    transport = httpx.AsyncHTTPTransport(local_address="0.0.0.0")
    async with httpx.AsyncClient(transport=transport, follow_redirects=True, timeout=12.0) as client:
        for raw in domains:
            dom = raw.strip().lower().split("://")[-1].split("/")[0].replace("www.", "")
            async def qdns(name, qt):
                for url in ("https://cloudflare-dns.com/dns-query", "https://dns.google/resolve"):
                    try:
                        r = await client.get(url, params={"name": name, "type": qt}, headers={"Accept": "application/dns-json"})
                        if r.status_code == 200:
                            return [a.get("data", "").strip('"') for a in (r.json().get("Answer") or [])]
                    except Exception:
                        continue
                return []

            mx, txt, dmarc = await asyncio.gather(qdns(dom, "MX"), qdns(dom, "TXT"), qdns(f"_dmarc.{dom}", "TXT"))
            reg_date = ""
            for r_url in (f"https://rdap.org/domain/{dom}", f"https://pubapi.registry.google/rdap/domain/{dom}"):
                try:
                    rdap = await client.get(r_url, timeout=8.0)
                    if rdap.status_code == 200:
                        for ev in (rdap.json().get("events") or []):
                            if "registration" in (ev.get("eventAction") or "").lower():
                                reg_date = ev.get("eventDate", "")
                                break
                        if reg_date:
                            break
                except Exception:
                    continue
            dmarc_pol = "missing"
            for dm in dmarc:
                if "v=dmarc1" in dm.lower():
                    m = re.search(r"p\s*=\s*([a-zA-Z]+)", dm)
                    dmarc_pol = m.group(1).lower() if m else "present"
            blob = " ".join(mx + txt).lower()
            saas = [name for name, toks in SAAS_SIGNATURES if any(t in blob for t in toks)]
            out.append({
                "domain": dom, "registered_at": reg_date, "has_spf": any("v=spf1" in t.lower() for t in txt),
                "dmarc_policy": dmarc_pol, "detected_saas_stack": saas, "mx_records": mx[:3]
            })
    return out

TOOLS = [
    {
        "name": "extract_ats_jobs_and_salaries",
        "fn": tool_ats_jobs,
        "description": "Query official Ashby, Greenhouse, and Lever JSON APIs directly to extract open roles, compensation bands, remote flags, and tech-stack keywords.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "companies": {"type": "array", "items": {"type": "string"}, "description": "Company board slugs (e.g. ['linear', 'stripe'])."},
                "keywordFilter": {"type": "string", "default": ""},
                "remoteOnly": {"type": "boolean", "default": False},
                "maxJobsPerCompany": {"type": "integer", "default": 10}
            },
            "required": ["companies"]
        }
    },
    {
        "name": "extract_hn_hiring_and_freelance_leads",
        "fn": tool_hn_leads,
        "description": "Query Hacker News Algolia JSON API to extract structured 'Who is Hiring', 'Who Wants to Be Hired', contract/freelance leads, or Show HN launches.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["who_is_hiring", "who_wants_to_be_hired", "seeking_freelancer", "show_hn_launches"], "default": "who_is_hiring"},
                "keywordFilter": {"type": "string", "default": ""},
                "maxItems": {"type": "integer", "default": 15}
            },
            "required": ["mode"]
        }
    },
    {
        "name": "extract_podcast_host_emails",
        "fn": tool_podcast_emails,
        "description": "Search Apple Podcasts API and parse live RSS feeds locally to extract verified podcast owner/host emails and episode counts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "searchTerms": {"type": "array", "items": {"type": "string"}, "description": "Topics to search (e.g. ['b2b saas', 'cybersecurity'])."},
                "onlyWithEmail": {"type": "boolean", "default": True},
                "maxShows": {"type": "integer", "default": 10}
            },
            "required": ["searchTerms"]
        }
    },
    {
        "name": "extract_ecommerce_catalog",
        "fn": tool_ecommerce_catalog,
        "description": "Extract product titles, live pricing, and stock status from public Shopify (/products.json) and WooCommerce Store APIs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "storeUrls": {"type": "array", "items": {"type": "string"}, "description": "Shopify or WooCommerce store URLs."},
                "maxProductsPerStore": {"type": "integer", "default": 10}
            },
            "required": ["storeUrls"]
        }
    },
    {
        "name": "enrich_domains_rdap_dns_saas",
        "fn": tool_domain_intel,
        "description": "Query official IANA RDAP and Google DNS-over-HTTPS to extract domain registration date, SPF/DMARC security policy, MX records, and SaaS stack fingerprints.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domains": {"type": "array", "items": {"type": "string"}, "description": "Domains to inspect (e.g. ['stripe.com', 'linear.app'])."}
            },
            "required": ["domains"]
        }
    }
]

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
                "serverInfo": {"name": "openfeed-b2b-mcp", "version": "1.1.0"}
            }
        }
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        clean = [{k: v for k, v in t.items() if k != "fn"} for t in TOOLS]
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": clean}}
    if method == "tools/call":
        params = msg.get("params") or {}
        t_name = params.get("name")
        t_args = params.get("arguments") or {}
        tool = next((t for t in TOOLS if t["name"] == t_name), None)
        if not tool:
            return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Unknown tool: {t_name}"}}
        try:
            res = asyncio.run(tool["fn"](t_args))
            return {"jsonrpc": "2.0", "id": msg_id, "result": {"content": [{"type": "text", "text": json.dumps(res, indent=2)}]}}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": msg_id, "result": {"content": [{"type": "text", "text": f"Error: {e}"}], "isError": True}}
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
