#!/usr/bin/env python3
"""Workspace SG static site builder. Content: content/raw/*.html (body fragments, byte-identical to Blogger)
+ content/meta.json. Output: dist/ with the SAME paths as the Blogger site (/2026/12/<slug>.html, /p/<slug>.html)."""
import json, re, os, html, datetime, pathlib, shutil

ROOT = pathlib.Path(__file__).parent
SITE = "https://www.workspace-sg.com"
NAME = "Workspace SG"
TAGLINE = "Google Workspace, made simpler for Singapore businesses."
DESC = "Google Workspace, made simpler for Singapore businesses. Understand pricing, choose the right plan and get your business email set up with confidence."
REF = "https://referworkspace.app.goo.gl/7ika"
CALC_ART = "https://claude.ai/artifact/BtHfSikcvkjN5giq36h31z"
meta = json.load(open(ROOT / "content/meta.json"))
SRC = {m["url"]: m for m in meta}
RAW = {
 "/2026/12/google-workspace-for-23-person.html": "12-admin", "/2026/12/google-workspace-invoices-gst-and-uen.html": "11-invoices",
 "/2026/12/is-there-government-grant-for-google.html": "10-grants", "/2026/12/google-workspace-in-singapore-buy.html": "09-reseller",
 "/2026/12/google-workspace-vs-zoho-mail-and-zoho.html": "08-zoho", "/2026/12/google-workspace-business-starter-vs.html": "07-plans",
 "/2026/12/moving-from-microsoft-365-to-google.html": "06-migrate", "/2026/12/free-gmail-vs-google-workspace-for-sole.html": "05-freegmail",
 "/2026/12/how-to-set-up-business-email-on-your.html": "04-setup", "/2026/12/google-workspace-vs-microsoft-365-for.html": "03-m365",
 "/2026/12/google-workspace-price-singapore-2026.html": "02-price", "/2026/12/google-workspace-promo-code-singapore.html": "01-promo",
 "/p/start-here-set-up-your-singapore.html": "start", "/p/about-workspace-sg-and-how-this-site.html": "about",
 "/p/google-workspace-deals-singapore.html": "deals"}
# Topic clusters (GPT review §3A) — label shown on cards + article meta
CLUSTER = {"01-promo": "Pricing & plans", "02-price": "Pricing & plans", "07-plans": "Pricing & plans", "11-invoices": "Pricing & plans",
 "04-setup": "Business email", "05-freegmail": "Business email", "12-admin": "Setup & admin",
 "03-m365": "Comparisons", "08-zoho": "Comparisons", "09-reseller": "Comparisons",
 "06-migrate": "Migration & grants", "10-grants": "Migration & grants"}
# Short card titles (GPT review §3B); the long SEO title stays as <title>/H1
SHORT = {"12-admin": "Admin setup checklist for a small Singapore company",
 "11-invoices": "Workspace invoices, GST and your UEN",
 "10-grants": "Is there a government grant for Google Workspace?",
 "09-reseller": "Buy from a Singapore reseller or direct from Google?",
 "08-zoho": "Google Workspace vs Zoho Mail and Zoho Workplace",
 "07-plans": "Business Starter vs Standard vs Plus: which plan?",
 "06-migrate": "Moving from Microsoft 365 to Google Workspace",
 "05-freegmail": "Free Gmail vs Google Workspace for a sole proprietor",
 "04-setup": "Set up business email on your own domain (20 minutes)",
 "03-m365": "Google Workspace vs Microsoft 365 for a Singapore SME",
 "02-price": "Google Workspace prices in Singapore, every plan in SGD",
 "01-promo": "Google Workspace promo code: what really exists"}
SUB = {"12-admin": "Secure the admin account, set up recovery, a shared hello@ inbox and billing — 30 minutes.",
 "11-invoices": "Who bills you, how the 9% GST appears, and where to download tax invoices for IRAS.",
 "10-grants": "PSG ended in September 2026; what the EDGE Grant, bank bundles and Google's own offer still give you.",
 "09-reseller": "List prices, reseller bundles, bank packs and how to switch later.",
 "08-zoho": "SGD prices side by side, where each wins, and who should pick which.",
 "07-plans": "What Starter lacks, when Standard pays off, who needs Plus, how to switch safely.",
 "06-migrate": "What Google's import tool copies, the order of steps, MX/SPF changes and costs.",
 "05-freegmail": "What S$9.40 a month adds, the free domain-forwarding workaround, and its catch.",
 "04-setup": "Sign-up, domain check, MX, SPF/DKIM/DMARC records and free hello@ aliases.",
 "03-m365": "Both priced in SGD per user, what each plan includes, and a plain rule for choosing.",
 "02-price": "Annual vs flexible, the first-year offer, worked examples for 1 to 25 people.",
 "01-promo": "No public codes exist. How the 10% referral offer works and what Google's checkout decides."}
NAV = [("Home", "/"), ("Start here", "/p/start-here-set-up-your-singapore.html"), ("Promo code & prices", "/2026/12/google-workspace-promo-code-singapore.html"),
 ("Set up email", "/2026/12/how-to-set-up-business-email-on-your.html"), ("Compare", "/2026/12/google-workspace-vs-microsoft-365-for.html"),
 ("Calculator", "/calculator.html"), ("Deals", "/p/google-workspace-deals-singapore.html"), ("About", "/p/about-workspace-sg-and-how-this-site.html")]

OLD_DISC = "Disclosure: that is my referral link. If you go on to pay for Workspace, Google pays me a referral reward. It costs you nothing and does not change your price."
NEW_DISC = "Referral disclosure: this page contains my Google Workspace referral link. If you sign up through it and meet Google's eligibility requirements, Google pays me a referral reward. There is no extra fee for using the link; the 10% offer and your final subscription price are subject to Google's offer and checkout terms."

def normalise(body):
    b = body.replace("https://workspacesg.blogspot.com", "").replace("https://www.workspace-sg.com", "")
    b = b.replace(CALC_ART, "/calculator.html")
    b = b.replace(OLD_DISC, NEW_DISC)
    b = b.replace("The link gives you 10% off the first year of a Business plan; it never costs you anything extra and never changes your price.",
                  "The link gives you 10% off the first year of a Business plan; there is no extra fee for using it, and your final price is set by Google's checkout.")
    b = b.replace("Google Workspace promo code Singapore: the only real discount", "Google Workspace promo code Singapore: what really exists")
    b = b.replace('rel="nofollow sponsored"', 'rel="sponsored nofollow"')
    b = re.sub(r'<a href="(https://referworkspace[^"]*)">', r'<a href="\1" rel="sponsored nofollow">', b)
    b = re.sub(r'<table border="1" cellpadding="6" style="border-collapse:collapse;">', '<table>', b)
    return b

def wordmark():
    return ('<a class="brand" href="/" aria-label="Workspace SG home"><svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">'
            '<rect width="28" height="28" rx="6" fill="#3678D5"/><path d="M6 8l4 12 4-8 4 8 4-12" fill="none" stroke="#fff" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/></svg>'
            '<span>Workspace <b>SG</b></span></a>')

def head(title, desc, url, extra=""):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}"><link rel="canonical" href="{SITE}{url}">
<meta property="og:site_name" content="{NAME}"><meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}"><meta property="og:url" content="{SITE}{url}"><meta property="og:type" content="{'article' if url.startswith('/2026') else 'website'}"><meta property="og:image" content="{SITE}/og.png">
<meta name="twitter:card" content="summary_large_image"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">
<link rel="stylesheet" href="/site.css">{extra}</head><body>"""

def header():
    nav = "".join(f'<a href="{h}">{t}</a>' for t, h in NAV)
    return f'<header class="top"><div class="wrap bar">{wordmark()}<nav class="nav" aria-label="Main">{nav}</nav><button class="menu" aria-label="Menu" onclick="document.body.classList.toggle(\'nav-open\')">☰</button></div></header>'

def footer():
    return f"""<footer class="foot"><div class="wrap"><div class="fgrid"><div><strong>{NAME}</strong><p>{TAGLINE} Independent; not affiliated with Google or Microsoft. Prices are checked against Google's Singapore pricing page on the date shown in each guide.</p></div>
<div><strong>Guides</strong><ul><li><a href="/p/start-here-set-up-your-singapore.html">Start here</a></li><li><a href="/2026/12/google-workspace-promo-code-singapore.html">Promo code &amp; the 10% offer</a></li><li><a href="/2026/12/google-workspace-price-singapore-2026.html">Prices in SGD</a></li><li><a href="/2026/12/how-to-set-up-business-email-on-your.html">Set up business email</a></li><li><a href="/calculator.html">Cost calculator</a></li><li><a href="/p/google-workspace-deals-singapore.html">Deals that really exist</a></li></ul></div>
<div><strong>Site</strong><ul><li><a href="/p/about-workspace-sg-and-how-this-site.html">About &amp; disclosure</a></li><li><a href="/feed.xml">RSS</a></li><li><a href="/sitemap.xml">Sitemap</a></li></ul></div></div>
<p class="fine">© {datetime.date.today().year} Workspace SG · Some links are referral links (disclosed on each page). Google Workspace is a trademark of Google LLC.</p></div></footer></body></html>"""

def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'

ORG = {"@context": "https://schema.org", "@type": "Organization", "name": NAME, "url": SITE + "/", "logo": SITE + "/favicon.svg", "sameAs": ["https://dev.to/codex_moneya_6ea83ca96f3"], "areaServed": "SG"}
WEB = {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": SITE + "/", "description": DESC, "inLanguage": "en-SG"}

def faq_ld(body):
    m = re.search(r'<h2>FAQ</h2>\s*(.*?)(?=<h2>|<p><em>Prices|<p><em>Steps|<p><em>Google prices|$)', body, re.S)
    if not m: return None
    qa = re.findall(r'<strong>([^<]+\?)</strong>\s*(.*?)(?=<br>|<strong>|</p>|<p>)', m.group(1), re.S)
    items = []
    for q, a in qa:
        a = re.sub(r'<[^>]+>', '', a).strip()
        if a: items.append({"@type": "Question", "name": html.unescape(q.strip()), "acceptedAnswer": {"@type": "Answer", "text": html.unescape(a)}})
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": items} if items else None

def fmt(d): return datetime.datetime.fromisoformat(d).strftime("%-d %B %Y")

def article(url, key):
    m = SRC[url]; body = normalise(open(ROOT / f"content/raw/{key}.html").read())
    is_post = url.startswith("/2026")
    lds = [jsonld(ORG)]
    if is_post:
        lds.append(jsonld({"@context": "https://schema.org", "@type": "BlogPosting", "headline": m["title"], "description": m["desc"], "datePublished": m["published"], "dateModified": m["updated"], "author": {"@type": "Organization", "name": NAME}, "publisher": {"@type": "Organization", "name": NAME, "logo": {"@type": "ImageObject", "url": SITE + "/favicon.svg"}}, "mainEntityOfPage": SITE + url, "inLanguage": "en-SG", "keywords": ", ".join(m["labels"])}))
    f = faq_ld(body)
    if f: lds.append(jsonld(f))
    cl = CLUSTER.get(key)
    metaline = (f'<p class="meta">{("<span class=\"tag\">" + cl + "</span> ") if cl else ""}Published {fmt(m["published"])}' + (f' · Updated {fmt(m["updated"])}' if m["updated"][:10] != m["published"][:10] else "") + ' · Prices checked on the date in the title; Google\'s Singapore pricing page is authoritative.</p>') if is_post else ""
    related = ""
    if is_post:
        sib = [(k, u) for u, k in RAW.items() if CLUSTER.get(k) == cl and k != key]
        if sib: related = '<aside class="related"><h2>More in ' + cl + '</h2><ul>' + "".join(f'<li><a href="{u}">{SHORT[k]}</a></li>' for k, u in sib) + '</ul></aside>'
    out = head(m["title"] + " | " + NAME, m["desc"], url, "".join(lds)) + header()
    out += f'<main class="wrap article"><article><h1>{html.escape(m["title"])}</h1>{metaline}<div class="body">{body}</div></article>{related}<p class="back"><a href="/p/start-here-set-up-your-singapore.html">← Start here: the 7-step setup checklist</a></p></main>' + footer()
    return out

def card(key, url):
    m = SRC[url]
    return f'<a class="card" href="{url}"><span class="tag">{CLUSTER[key]}</span><h3>{html.escape(SHORT[key])}</h3><p>{html.escape(SUB[key])}</p><span class="more">Read the guide →</span></a>'

def home():
    hero = open(ROOT / "content/raw/home-hero.html").read().replace(SITE, "").replace(CALC_ART, "/calculator.html")
    hero = hero.replace('<h2 class="wsg-h">', '<h1 class="wsg-h">').replace('businesses.</h2>', 'businesses.</h1>')
    hero = re.sub(r'<h3 class="wsg-h3 wsg-latest">Latest guides</h3>\s*', '', hero)
    posts = [u for u in RAW if u.startswith("/2026")]
    cards = "".join(card(RAW[u], u) for u in posts)
    out = head(NAME + " — Google Workspace, made simpler for Singapore businesses", DESC, "/", jsonld(ORG) + jsonld(WEB)) + header()
    out += f'<main class="wrap home">{hero}<section class="guides"><h2 class="wsg-h3">Practical guides for Singapore SMEs</h2><p class="wsg-note">Pricing, business email, comparisons, setup and migration — one question per guide, in SGD, dated.</p><div class="cards">{cards}</div></section></main>' + footer()
    return out

def calculator():
    art = open(ROOT / "content/raw/calculator-artifact.html").read()
    art = art.replace("https://workspacesg.blogspot.com", "").replace("https://www.workspace-sg.com", "")
    art = re.sub(r'<meta name="claude:viewport-fit-sides"[^>]*>', '', art)
    art = art.replace('<title>Workspace Cost Calculator SG</title>', '')
    theme = "<style>:root{--accent:#3678D5;--tint:#e8f0fb;--bg:#F4F6FA;--fg:#101A38;--muted:#5f6b7a;--line:#d7dde8}:root:not([data-theme=\"light\"]){--accent:#3678D5}body{font-family:var(--font-body)}.top,.foot{font-family:Inter,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}</style>"
    out = head("Google Workspace cost calculator (SGD, with GST) | " + NAME, "Work out what Google Workspace costs your Singapore business per month and per year, in SGD with 9% GST, annual vs flexible, with the first-year referral offer applied.", "/calculator.html", jsonld(ORG)) + header()
    out += '<main class="calc">' + art + theme + '</main>' + footer()
    return out

def notfound():
    return head("Page not found | " + NAME, "Page not found.", "/404.html") + header() + '<main class="wrap article"><h1>Page not found</h1><p>Try the <a href="/p/start-here-set-up-your-singapore.html">Start here</a> checklist or the <a href="/">home page</a>.</p></main>' + footer()

def sitemap():
    urls = ["/", "/p/start-here-set-up-your-singapore.html", "/p/about-workspace-sg-and-how-this-site.html", "/p/google-workspace-deals-singapore.html", "/calculator.html"] + [u for u in RAW if u.startswith("/2026")]
    def lm(u): return (SRC[u]["updated"][:10] if u in SRC else datetime.date.today().isoformat())
    return '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f'<url><loc>{SITE}{u}</loc><lastmod>{lm(u)}</lastmod></url>' for u in urls) + '</urlset>'

def feed():
    posts = sorted([u for u in RAW if u.startswith("/2026")], key=lambda u: SRC[u]["published"], reverse=True)
    items = "".join(f'<item><title>{html.escape(SRC[u]["title"])}</title><link>{SITE}{u}</link><guid>{SITE}{u}</guid><pubDate>{datetime.datetime.fromisoformat(SRC[u]["published"]).strftime("%a, %d %b %Y %H:%M:%S %z")}</pubDate><description>{html.escape(SRC[u]["desc"])}</description></item>' for u in posts)
    return f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{NAME}</title><link>{SITE}/</link><description>{html.escape(DESC)}</description>{items}</channel></rss>'

def main():
    dist = ROOT / "dist"
    if dist.exists(): shutil.rmtree(dist)
    for url, key in RAW.items():
        p = dist / url.lstrip("/"); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(article(url, key))
    (dist / "index.html").write_text(home())
    (dist / "calculator.html").write_text(calculator())
    (dist / "404.html").write_text(notfound())
    (dist / "sitemap.xml").write_text(sitemap()); (dist / "feed.xml").write_text(feed())
    (dist / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    (dist / "_headers").write_text("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n")
    (dist / "_redirects").write_text("/search /  302\n/search/* /  302\n/feeds/posts/default /feed.xml 301\n/feeds/posts/default?alt=rss /feed.xml 301\n")
    shutil.copy(ROOT / "static/site.css", dist / "site.css"); shutil.copy(ROOT / "static/favicon.svg", dist / "favicon.svg")
    if (ROOT / "static/og.png").exists(): shutil.copy(ROOT / "static/og.png", dist / "og.png")
    print("built", len(list(dist.rglob("*.html"))), "html files")

if __name__ == "__main__": main()
