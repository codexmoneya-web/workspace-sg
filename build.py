#!/usr/bin/env python3
"""Workspace SG static site builder (design system v2, December 2026).
Content: content/raw/*.html (article bodies) + content/meta.json. Output: dist/.
URLs are FIXED: every page keeps its published path (/2026/12/<slug>.html, /p/<slug>.html, /calculator.html).
Four templates: guide, compare (pricing/comparison), deals, calculator."""
import json, re, html, datetime, pathlib, shutil, os, subprocess
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).parent
SITE = "https://www.workspace-sg.com"
NAME = "Workspace SG"
TAGLINE = "Independent business software guides, comparisons and tools for Singapore SMEs."
DESC = "Independent guides, comparisons and cost calculators for Singapore SMEs, starting with Google Workspace: prices in SGD, verified deals, business email setup and Microsoft 365 comparisons."
REF = "https://referworkspace.app.goo.gl/7ika"
CALC_ART = "https://claude.ai/artifact/BtHfSikcvkjN5giq36h31z"
CHECKED = "10 December 2026"
# PRODUCTION = Cloudflare Pages build of branch "main" (or a local build). Any other branch is a PREVIEW: noindex meta + robots Disallow + X-Robots-Tag.
BRANCH = os.environ.get("CF_PAGES_BRANCH", "")
PREVIEW = bool(BRANCH) and BRANCH != "main"
# Author component: swap this dict for a Person (name, url, sameAs) later; templates do not change.
AUTHOR = {"type": "Organization", "name": "Workspace SG Editorial Team", "url": "/p/about-workspace-sg-and-how-this-site.html#who-writes-this",
          "blurb": "Guides are written and maintained by the Workspace SG Editorial Team in Singapore, from each vendor's own documentation and public pricing pages. Workspace SG is independent and not affiliated with Google, Microsoft or Zoho."}

meta = json.load(open(ROOT / "content/meta.json"))
SRC = {m["url"]: m for m in meta}
U = {  # key -> fixed published URL
 "01-promo": "/2026/12/google-workspace-promo-code-singapore.html", "02-price": "/2026/12/google-workspace-price-singapore-2026.html",
 "03-m365": "/2026/12/google-workspace-vs-microsoft-365-for.html", "04-setup": "/2026/12/how-to-set-up-business-email-on-your.html",
 "05-freegmail": "/2026/12/free-gmail-vs-google-workspace-for-sole.html", "06-migrate": "/2026/12/moving-from-microsoft-365-to-google.html",
 "07-plans": "/2026/12/google-workspace-business-starter-vs.html", "08-zoho": "/2026/12/google-workspace-vs-zoho-mail-and-zoho.html",
 "09-reseller": "/2026/12/google-workspace-in-singapore-buy.html", "10-grants": "/2026/12/is-there-government-grant-for-google.html",
 "11-invoices": "/2026/12/google-workspace-invoices-gst-and-uen.html", "12-admin": "/2026/12/google-workspace-for-23-person.html",
 "13-cancel": "/2026/12/cancel-downgrade-or-renew-google-workspace-singapore.html",
 "start": "/p/start-here-set-up-your-singapore.html", "about": "/p/about-workspace-sg-and-how-this-site.html",
 "deals": "/p/google-workspace-deals-singapore.html", "tools": "/p/recommended-tools-for-singapore-smes.html"}
CALC = "/calculator.html"
EC = "/email-security-check.html"
# Email Security Fix Pack on Gumroad: fill both on deploy day (product must exist, licence keys ON). Empty = buy box hidden.
FIX_URL = os.environ.get("WSG_FIX_URL", "https://sheetdiff.gumroad.com/l/email-security-fix-pack-sg")
FIX_PID = os.environ.get("WSG_FIX_PID", "qDIghfoxGPQylYLt46Fetw==")
RAWFILE = {"about": "about-v2"}
POSTS = ["13-cancel", "12-admin", "11-invoices", "10-grants", "09-reseller", "08-zoho", "07-plans", "06-migrate", "05-freegmail", "04-setup", "03-m365", "02-price", "01-promo"]
TYPE = {"01-promo": "deals", "deals": "deals", "02-price": "compare", "03-m365": "compare", "07-plans": "compare", "08-zoho": "compare", "09-reseller": "compare"}
CLUSTER = {"01-promo": "Pricing and plans", "02-price": "Pricing and plans", "07-plans": "Pricing and plans", "11-invoices": "Pricing and plans", "13-cancel": "Pricing and plans",
 "04-setup": "Business email and setup", "05-freegmail": "Business email and setup", "12-admin": "Business email and setup",
 "03-m365": "Comparisons", "08-zoho": "Comparisons", "09-reseller": "Comparisons", "06-migrate": "Migration and grants", "10-grants": "Migration and grants",
 "deals": "Deals", "start": "Guides", "about": "About", "tools": "Guides"}
# H1 + <title>: one clear intent each. The long original titles are kept as the dek/description, not as the title tag.
TITLE = {
 "01-promo": "Google Workspace promo code Singapore: what really exists (December 2026)",
 "02-price": "Google Workspace price in Singapore (2026): every plan in SGD",
 "03-m365": "Google Workspace vs Microsoft 365 for a Singapore SME",
 "04-setup": "How to set up business email on your own domain in Singapore",
 "05-freegmail": "Free Gmail vs Google Workspace for a sole proprietor in Singapore",
 "06-migrate": "Moving from Microsoft 365 to Google Workspace: a Singapore checklist",
 "07-plans": "Google Workspace Business Starter vs Standard vs Plus: which plan?",
 "08-zoho": "Google Workspace vs Zoho Mail in Singapore: prices and who should pick which",
 "09-reseller": "Google Workspace in Singapore: buy from a reseller or direct from Google?",
 "10-grants": "Is there a government grant for Google Workspace in Singapore?",
 "11-invoices": "Google Workspace invoices, GST and UEN in Singapore",
 "12-admin": "Google Workspace admin setup checklist for a small Singapore company",
 "13-cancel": "Cancel, downgrade or renew Google Workspace: the Singapore rules",
 "start": "Start here: set up your Singapore business online",
 "about": "About Workspace SG: editorial policy, method and disclosure",
 "deals": "Google Workspace deals in Singapore (December 2026): every verified discount",
 "tools": "Recommended tools and templates for a Singapore small business"}
SHORT = {"13-cancel": "Cancel, downgrade or renew Google Workspace", "12-admin": "Admin setup checklist for a small Singapore company", "11-invoices": "Workspace invoices, GST and your UEN",
 "10-grants": "Is there a government grant for Google Workspace?", "09-reseller": "Buy from a Singapore reseller or direct from Google?",
 "08-zoho": "Google Workspace vs Zoho Mail and Zoho Workplace", "07-plans": "Business Starter vs Standard vs Plus: which plan?",
 "06-migrate": "Moving from Microsoft 365 to Google Workspace", "05-freegmail": "Free Gmail vs Google Workspace for a sole proprietor",
 "04-setup": "Set up business email on your own domain (20 minutes)", "03-m365": "Google Workspace vs Microsoft 365 for a Singapore SME",
 "02-price": "Google Workspace prices in Singapore, every plan in SGD", "01-promo": "Google Workspace promo code: what really exists",
 "start": "Start here: the 7-step setup checklist", "deals": "Verified Google Workspace deals in Singapore", "about": "About, method and disclosure", "tools": "Recommended tools and templates"}
DEK = {"13-cancel": "What cancelling costs on Flexible and Annual plans, when you can downgrade, and how to leave without losing mail.",
 "12-admin": "Secure the admin account, set up recovery, a shared hello@ inbox and billing, in about 30 minutes.",
 "11-invoices": "Who bills you, how the 9% GST appears, and where to download tax invoices for IRAS.",
 "10-grants": "PSG ended in September 2026. What the EDGE Grant, bank bundles and Google's own offer still give you.",
 "09-reseller": "List prices, reseller bundles, bank packs, and how to switch later.",
 "08-zoho": "SGD prices side by side, where each wins, and who should pick which.",
 "07-plans": "What Starter lacks, when Standard pays off, who needs Plus, and how to switch safely.",
 "06-migrate": "What Google's import tool copies, the order of steps, the MX and SPF changes, and the costs.",
 "05-freegmail": "What S$9.40 a month adds, the free domain-forwarding workaround, and its catch.",
 "04-setup": "Sign-up, domain check, MX, SPF, DKIM and DMARC records, and free hello@ aliases.",
 "03-m365": "Both priced in SGD per user, what each plan includes, and a plain rule for choosing.",
 "02-price": "Annual against flexible billing, GST, the introductory and referral offers, and worked examples for 1 to 25 people.",
 "01-promo": "Google issues no public promo codes; the one card-linked code we found is Visa's. How the 10% referral offer works, who qualifies, and what Google's checkout decides.",
 "start": "Seven steps from domain to tidy invoices, with our pick, one honest alternative and the real cost in SGD for each.",
 "deals": "The ways to pay less, who qualifies for each, what stacks, and what does not exist.",
 "about": "Who writes Workspace SG, how prices are checked, how corrections work and how the site earns money.",
 "tools": "Our own Setup Kit and Email Fix Pack, plus six well-reviewed third-party templates, with one honest line on who each is for and how we earn from the links."}
METADESC = {"deals": "The real ways to pay less for Google Workspace in Singapore in December 2026, who qualifies, what stacks, and what is a myth. Checked monthly.",
 "about": "Workspace SG is an independent Singapore guide to business software. Editorial policy, how prices are checked, corrections and referral disclosure.",
 "tools": "A disclosed shortlist for a Singapore small business on Google Workspace: our Setup Kit and Email Fix Pack, plus six well-reviewed Google Sheets and Notion templates and who each is for."}
GLANCE = {
 "03-m365": [("Choose Google Workspace if", "you work in the browser, share documents more than you email them, and want the larger pooled storage at the mid tier."),
             ("Choose Microsoft 365 if", "your people live in desktop Excel and Word, and clients send .docx and .xlsx all day."),
             ("On price", "the entry and mid tiers are within a few cents of each other per user once Microsoft's USD prices are converted.")],
 "08-zoho": [("Choose Zoho Mail if", "you are a one-person business that only needs email on your own domain: from S$1.33 a month per mailbox."),
             ("Choose Google Workspace if", "your team shares files, meets clients on video and expects everyone to know the tools already."),
             ("The gap", "about S$5 to S$15 more per person per month for Workspace.")],
 "07-plans": [("Business Starter", "fine if your team lives in Gmail and Meet, keeps files elsewhere and never records a meeting."),
              ("Business Standard", "the right plan for most Singapore firms of two to ten people."),
              ("Business Plus", "for firms that must keep and search records for regulators, lawyers or auditors.")],
 "09-reseller": [("Buy direct from Google if", "you have fewer than ten people, nobody to migrate, and are comfortable in an admin console."),
                 ("Buy through a reseller if", "you want someone local to migrate you and answer the phone, or need a GST-registered local vendor invoice."),
                 ("Brand-new company?", "check your bank's Start Digital pack first; free months beat any discount.")],
 "02-price": [("Annual plan", "S$9.40, S$18.80 or S$29.40 per user per month for Starter, Standard and Plus."),
              ("Flexible monthly", "S$11.20, S$22.40 or S$35.20; about 19% more, cancel any month."),
              ("With 9% GST", "Starter on the annual plan is S$10.25 per user per month on the invoice.")]}
OFFERS = [
 ("ref", "Referral benefit", "10% off the first year", [("Provider", "Google Workspace, through a referral link"), ("Who qualifies", "new Workspace customers on Business Starter, Standard or Plus; new domain only"), ("Expires", "no end date published"), ("Stacks", "with the annual-plan price"), ("Verified", "9 December 2026")]),
 ("pub", "Public promotion", "Google's introductory price", [("Provider", "Google, on its Singapore pricing page"), ("Who qualifies", "new customers; Google's checkout decides which offer applies"), ("Terms", "banner and tiles say 50% off for 3 months; the footnote says first 20 users for 12 months"), ("Stacks", "not necessarily with the referral offer"), ("Verified", "12 December 2026")]),
 ("pub", "Card offer", "Visa: 30% off Business Plus", [("Provider", "Visa, for Visa Business Signature or Business Infinite cards"), ("Who qualifies", "new or upgrading customers on Business Plus, paying with an eligible Visa Business card; once per customer"), ("Expires", "31 December 2026"), ("Stacks", "no, Visa says it cannot be grouped with any other offer or code"), ("Verified", "12 December 2026")]),
 ("pub", "Public pricing", "About 16% less on the annual plan", [("Provider", "Google Workspace"), ("Who qualifies", "anyone"), ("Catch", "you pay for the committed seats for 12 months, even if someone leaves"), ("Stacks", "yes, the 10% is taken off the annual price"), ("Verified", "12 December 2026")]),
 ("pub", "Bank bundle", "UOB Start Digital: 6 months free", [("Provider", "UOB, through its partner"), ("Who qualifies", "businesses that take two Start Digital solutions; Starter up to 4 users"), ("Catch", "24-month contract; confirm the price after the free months"), ("Stacks", "no"), ("Verified", "8 December 2026")]),
 ("pub", "Bank bundle", "DBS Start Digital: 12 months free", [("Provider", "DBS, through its partner"), ("Who qualifies", "businesses new to both Workspace and the paired solution; 3 Starter users"), ("Catch", "must bundle with Xero or Talenox; confirm the price after month 12"), ("Stacks", "no"), ("Verified", "8 December 2026")]),
 ("pub", "Reseller price", "Reseller first-20-seat price", [("Provider", "a Singapore reseller (Exabytes as the example)"), ("Who qualifies", "anyone buying yearly plans through the reseller"), ("Catch", "card price on the same page is higher; migration is extra; ask for a written quote"), ("Stacks", "no, a reseller account cannot take a referral discount"), ("Verified", "8 December 2026")])]
# next-step box: primary contextual action per page, then the other two
CTA = {"calc": ("Calculate your business cost", CALC), "compare": ("Compare your options", U["03-m365"]), "qualify": ("See whether you qualify", U["deals"]),
       "pricing": ("Check current plans and pricing", U["02-price"]), "sub": ("Calculate your Workspace subscription", CALC), "plans": ("Pick the right plan", U["07-plans"])}
NEXT = {"01-promo": ["qualify", "calc", "plans"], "deals": ["calc", "plans", "compare"], "02-price": ["calc", "plans", "qualify"], "07-plans": ["calc", "qualify", "compare"],
 "03-m365": ["calc", "pricing", "qualify"], "08-zoho": ["calc", "pricing", "compare"], "09-reseller": ["qualify", "calc", "pricing"], "10-grants": ["qualify", "calc", "pricing"],
 "11-invoices": ["calc", "pricing", "qualify"], "04-setup": ["sub", "plans", "qualify"], "05-freegmail": ["sub", "pricing", "compare"], "06-migrate": ["sub", "plans", "qualify"],
 "12-admin": ["sub", "plans", "qualify"], "13-cancel": ["plans", "pricing", "qualify"], "start": ["sub", "compare", "qualify"], "calc-page": ["qualify", "plans", "compare"]}
NAV = [
 ("Explore", [("Start here", U["start"], "The 7-step setup checklist"), ("Business email", U["04-setup"], "Email on your own domain"), ("Google Workspace plans", U["07-plans"], "Starter, Standard or Plus"), ("Free Gmail or Workspace?", U["05-freegmail"], "For sole proprietors"), ("Email security check", EC, "Free SPF, DKIM, DMARC check"), ("Recommended tools", U["tools"], "Templates we would use, disclosed")]),
 ("Compare", [("Google Workspace vs Microsoft 365", U["03-m365"], "Priced in SGD, with a rule for choosing"), ("Google Workspace vs Zoho Mail", U["08-zoho"], "When the cheaper option is right"), ("Reseller or direct from Google", U["09-reseller"], "Three ways to buy")]),
 ("Calculate", CALC),
 ("Deals", [("Verified deals", U["deals"], "Real discounts, and what stacks"), ("Promo codes: what exists", U["01-promo"], "The 10% referral offer explained"), ("Grants", U["10-grants"], "What replaced PSG")]),
 ("Guides", [("Prices in Singapore", U["02-price"], "Every plan in SGD"), ("Set up business email", U["04-setup"], "MX, SPF, DKIM, DMARC"), ("Admin setup checklist", U["12-admin"], "30 minutes, small company"), ("Migrate from Microsoft 365", U["06-migrate"], "Order of steps and costs"), ("Invoices, GST and UEN", U["11-invoices"], "Tax invoices for IRAS"), ("Cancel, downgrade or renew", U["13-cancel"], "Exit rules before you commit")]),
 ("About", U["about"])]

OLD_DISC = "Disclosure: that is my referral link. If you go on to pay for Workspace, Google pays me a referral reward. It costs you nothing and does not change your price."
NEW_DISC = "Referral disclosure: this page contains my Google Workspace referral link. If you sign up through it and meet Google's eligibility requirements, Google pays me a referral reward. There is no extra fee for using the link; the 10% offer and your final subscription price are subject to Google's offer and checkout terms."
DISCLOSURE = "Referral disclosure: this is our Google Workspace referral link. If you sign up through it and meet Google's eligibility requirements, Google pays Workspace SG a referral reward. There is no extra fee for using the link; the 10% offer and your final price are subject to Google's offer and checkout terms."

def e(s): return html.escape(s, quote=True)
def strip_tags(s): return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()
def slug(s): return re.sub(r"[^a-z0-9]+", "-", strip_tags(s).lower()).strip("-")[:60]
def fmt(d): return datetime.datetime.fromisoformat(d).strftime("%-d %B %Y")
def ref_link(text, pos): return f'<a href="{REF}" rel="sponsored nofollow" data-ev="ref_click" data-k="google-workspace" data-pos="{pos}">{text}</a>'

def _disc(m):
    inner = strip_tags(m.group(0))
    for std in (OLD_DISC, NEW_DISC): inner = inner.replace(std, "")
    inner = inner.strip()
    return f"<p><em>{e(inner)}</em></p>" if inner else ""

def normalise(body):
    b = body.replace("https://workspacesg.blogspot.com", "").replace("https://www.workspace-sg.com", "")
    b = b.replace(CALC_ART, CALC)
    # referral CTAs leave the top of the article; one disclosed referral link sits in the next-step box at the decision point
    b = re.sub(r'<p[^>]*>\s*(?:<strong>)?\s*(?:&rarr;|→)\s*(?:<strong>)?\s*<a href="https://referworkspace[^>]*>.*?</p>\s*', "", b, flags=re.S)
    b = re.sub(r'<p style="font-size:0\.95em;color:#5f6b7a;">The final price.*?</p>\s*', "", b, flags=re.S)
    b = re.sub(r"<p><em>(?:Referral disclosure|Disclosure):.*?</p>\s*", _disc, b, flags=re.S)
    # byline is the Editorial Team: no first-person claims
    b = re.sub(r"I am an independent Workspace user in Singapore, not affiliated with Google( or Microsoft)?\.", r"Workspace SG is independent and not affiliated with Google\1.", b)
    b = b.replace("I am not an accountant or tax agent;", "This guide is not accounting or tax advice;").replace(">tell me</a>", ">tell us</a>")
    b = b.replace("I have no", "Workspace SG has no").replace("my referral link", "our referral link").replace("Google pays me", "Google pays Workspace SG")
    b = b.replace("The link gives you 10% off the first year of a Business plan; it never costs you anything extra and never changes your price.",
                  "The link gives you 10% off the first year of a Business plan; there is no extra fee for using it, and your final price is set by Google's checkout.")
    b = b.replace("Google Workspace promo code Singapore: the only real discount", "Google Workspace promo code Singapore: what really exists")
    b = re.sub(r'<a href="(https://referworkspace[^"]*)"[^>]*>', lambda m: f'<a href="{m.group(1)}" rel="sponsored nofollow" data-ev="ref_click" data-k="google-workspace" data-pos="inline">', b)
    first = re.search(r'<a href="https://referworkspace[^>]*>.*?</a>', b, re.S)
    if first:  # disclosure sits in the same paragraph as the first in-body referral link
        end = b.find("</p>", first.end()); end2 = b.find("</li>", first.end())
        cut = min(x for x in (end, end2) if x != -1) if (end != -1 or end2 != -1) else -1
        if cut != -1: b = b[:cut] + f' <span class="refnote">(Referral link: if you sign up through it and qualify, Google pays Workspace SG a referral reward, at no extra cost to you. <a href="{U["about"]}#how-this-site-earns-money-commercial-disclosure">Full disclosure</a>.)</span>' + b[cut:]
    b = re.sub(r'<table border="1" cellpadding="6" style="border-collapse:\s*collapse;">', "<table>", b)
    n = [0]
    def _tbl(m):
        n[0] += 1; return f'<div class="tscroll" tabindex="0" role="region" aria-label="Table {n[0]}, scrolls sideways on small screens">{m.group(1)}</div>'
    b = re.sub(r"(<table>.*?</table>)", _tbl, b, flags=re.S)
    b = b.replace("<th></th>", '<th><span class="sr">Item</span></th>')
    return b

def wordmark():
    return ('<a class="brand" href="/" aria-label="Workspace SG home"><svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true">'
            '<rect width="30" height="30" rx="7" fill="#0E1A30"/><path d="M7 9l4 12 4-8 4 8 4-12" fill="none" stroke="#fff" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/></svg>'
            '<span>Workspace SG</span></a>')

def head(title, desc, url, extra="", article=False):
    return f"""<!doctype html><html lang="en-SG"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{SITE}{url}">
<meta property="og:site_name" content="{NAME}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{SITE}{url}"><meta property="og:type" content="{'article' if article else 'website'}">
<meta name="twitter:card" content="summary"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">
<link rel="preload" href="/fonts/inter-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/fonts/schibsted-grotesk-latin-700-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/site.css">{'<meta name="robots" content="noindex,nofollow">' if PREVIEW else ''}{extra}</head><body><a class="skip" href="#main">Skip to content</a>"""

def header():
    items = []
    for label, target in NAV:
        if isinstance(target, str): items.append(f'<a href="{target}">{label}</a>')
        else:
            links = "".join(f'<a href="{u}">{t}<span>{s}</span></a>' for t, u, s in target)
            items.append(f'<details class="dd"><summary>{label}</summary><div class="ddm">{links}</div></details>')
    return (f'<header class="top"><div class="wrap bar">{wordmark()}<nav class="nav" id="nav" aria-label="Main">{"".join(items)}<a class="nav-trial" href="{REF}" rel="sponsored nofollow" data-ev="ref_click" data-k="google-workspace" data-pos="menu">Start the 14-day free trial <span>Referral link: Google pays Workspace SG a reward if you subscribe; no extra cost to you</span></a></nav>'
            f'<a class="btn nav-cta" href="{REF}" rel="sponsored nofollow" data-ev="ref_click" data-k="google-workspace" data-pos="header" title="Referral link: if you subscribe, Google pays Workspace SG a referral reward at no extra cost to you">Start free trial</a>'
            '<button class="menu" type="button" aria-expanded="false" aria-controls="nav">Menu</button></div></header>')

def footer():
    return f"""<footer class="foot"><div class="wrap"><div class="fgrid"><div><strong>{NAME}</strong><p>{TAGLINE}</p></div>
<div><h2>Explore</h2><ul><li><a href="{U['start']}">Start here</a></li><li><a href="{U['04-setup']}">Business email</a></li><li><a href="{U['02-price']}">Google Workspace pricing</a></li></ul></div>
<div><h2>Decide</h2><ul><li><a href="{U['03-m365']}">Compare</a></li><li><a href="{CALC}">Cost calculator</a></li><li><a href="{EC}">Email security check</a></li><li><a href="{U['deals']}">Verified deals</a></li></ul></div>
<div><h2>Site</h2><ul><li><a href="{U['about']}">About, method and disclosure</a></li><li><a href="/sitemap.xml">Sitemap</a></li><li><a href="/feed.xml">RSS</a></li></ul></div></div>
<p class="fine">© {datetime.date.today().year} Workspace SG. Independent; not affiliated with Google LLC or Microsoft. Google Workspace is a trademark of Google LLC. Some links are referral links, disclosed on each page; the &lsquo;Start free trial&rsquo; button in the header and menu is one of them.</p></div></footer>
<script src="/site.js" defer></script></body></html>"""

def jsonld(obj): return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>"
ORG = {"@context": "https://schema.org", "@type": "Organization", "name": NAME, "url": SITE + "/", "logo": SITE + "/favicon.svg", "sameAs": ["https://dev.to/codex_moneya_6ea83ca96f3"], "areaServed": "SG"}
WEB = {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": SITE + "/", "description": DESC, "inLanguage": "en-SG"}
def author_ld(): return {"@type": AUTHOR["type"], "name": AUTHOR["name"], "url": SITE + AUTHOR["url"]}

def faq_ld(body):
    m = re.search(r"<h2[^>]*>FAQ</h2>\s*(.*?)(?=<h2|<p><em>Prices|<p><em>Steps|<p><em>Google prices|$)", body, re.S)
    if not m: return None
    qa = re.findall(r"<strong>([^<]+\?)</strong>\s*(.*?)(?=<br>|<strong>|</p>|<p>)", m.group(1), re.S)
    items = [{"@type": "Question", "name": html.unescape(q.strip()), "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}} for q, a in qa if strip_tags(a)]
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": items} if items else None

def offer_cards(offers):
    out = []
    for kind, tag, title, rows in offers:
        dl = "".join(f"<div><dt>{k}:</dt> <dd>{v}</dd></div>" for k, v in rows)
        out.append(f'<div class="offer"><span class="pill {"pill-ref" if kind == "ref" else "pill-pub"}">{tag}</span><h3>{title}</h3><dl>{dl}</dl></div>')
    return '<div class="grid3">' + "".join(out) + "</div>"

def author_box():
    return f'<aside class="author" aria-label="About the author"><p><strong>{AUTHOR["name"]}.</strong> {AUTHOR["blurb"]} <a href="{U["about"]}">Editorial policy, method and corrections</a>.</p></aside>'

def next_box(key, heading="Your next step", with_ref=True):
    here = U.get(key)
    keys = [k for k in NEXT.get(key, ["calc", "compare", "qualify"]) if CTA[k][1] != here]
    btns = "".join(f'<a class="btn{" btn-primary" if i == 0 else ""}" href="{CTA[k][1]}" data-ev="cta_click" data-k="{k}" data-pos="next">{CTA[k][0]}</a>' for i, k in enumerate(keys))
    alt = f'Not sure Google Workspace fits? See when <a href="{U["03-m365"]}">Microsoft 365</a> or <a href="{U["08-zoho"]}">Zoho Mail</a> is the better choice.'
    if not with_ref: return f'<section class="next" aria-labelledby="next-h"><h2 id="next-h">{heading}</h2><div class="next-actions">{btns}</div><p>{alt}</p></section>'
    return (f'<section class="next" aria-labelledby="next-h"><h2 id="next-h">{heading}</h2><div class="next-actions">{btns}</div><p>{alt}</p>'
            f'<p class="next-ref">Decided on Google Workspace? {ref_link("Start the 14-day trial with the referral offer", "next")}: 10% off the first year for eligible new customers.'
            f'<span class="small">{DISCLOSURE}</span></p></section>')

HOSTS = {"knowledge.workspace.google.com": "Google Workspace Help", "workspace.google.com": "Google Workspace, Singapore pricing page", "support.google.com": "Google Workspace Admin Help", "microsoft.com": "Microsoft 365 business plans, Singapore",
 "zoho.com": "Zoho, Singapore pricing", "iras.gov.sg": "IRAS", "gobusiness.gov.sg": "GoBusiness", "enterprisesg.gov.sg": "Enterprise Singapore", "uob.com.sg": "UOB", "dbs.com.sg": "DBS", "exabytes.sg": "Exabytes Singapore", "visa.com.sg": "Visa Singapore, Google Workspace offer"}

def scope_css(css, scope=".calcw"):
    """Prefix every selector of the embedded calculator's stylesheet so it cannot restyle the site shell."""
    out, i = [], 0
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    def block(text):
        res, pos = [], 0
        while pos < len(text):
            m = re.compile(r"\s*([^{}]+)\{").match(text, pos)
            if not m: break
            sel = m.group(1).strip(); depth, j = 1, m.end()
            while depth and j < len(text):
                depth += {"{": 1, "}": -1}.get(text[j], 0); j += 1
            inner = text[m.end():j - 1]
            if sel.startswith("@media") or sel.startswith("@supports"): res.append(f"{sel}{{{block(inner)}}}")
            elif sel.startswith("@"): res.append(f"{sel}{{{inner}}}")
            else:
                parts = []
                for one in sel.split(","):
                    one = one.strip()
                    one = re.sub(r"^:root(?::not\(\[data-theme=\"light\"\]\))?(?:\[data-theme=\"dark\"\])?$", scope, one)
                    parts.append(scope if one in ("body", "html", scope) else (one if one.startswith(scope) else f"{scope} {one}"))
                res.append(f"{','.join(parts)}{{{inner}}}")
            pos = j
        return "".join(res)
    return block(css)

def sources_box(body):
    seen, items = set(), []
    for href, text in re.findall(r'<a href="(https?://[^"]+)"[^>]*>(.*?)</a>', body, re.S):
        if "referworkspace" in href or "claude.ai" in href or "gumroad.com" in href or href in seen: continue
        seen.add(href); host = urlparse(href).netloc.replace("www.", "")
        name = next((v for k, v in HOSTS.items() if host.endswith(k)), host)
        items.append(f'<li><a href="{href}" rel="nofollow">{e(name)}</a> <span>({e(host)})</span></li>')
    if not items: return ""
    return ('<section class="sources" aria-labelledby="src-h"><h2 id="src-h">Sources</h2><ul>' + "".join(items) +
            "</ul><p>Read on the dates stated in this guide. Where a source and this guide disagree, the source is right.</p></section>")

def picker(key):
    """'Which plan?' picker: 4 questions -> plan, billing, monthly cost in SGD. Logic in static/site.js (#wsg-pick)."""
    def q(name, legend, opts):
        o = "".join(f'<label><input type="radio" name="{name}" value="{v}"{" checked" if i == 0 else ""}> {t}</label>' for i, (v, t) in enumerate(opts))
        return f'<fieldset><legend>{legend}</legend><div class="pk-opts">{o}</div></fieldset>'
    return (f'<section class="pick" id="which-plan" aria-labelledby="pick-h"><h2 id="pick-h">Which plan? Answer four questions</h2>'
            f'<form id="wsg-pick" data-pos="{key}"><div class="pk-q"><label class="pk-n" for="pk-users">People who need their own mailbox</label>'
            f'<input id="pk-users" type="number" min="1" max="300" value="3" inputmode="numeric"></div>'
            + q("pk-files", "Will the team keep and share its files in Google Drive?", [("no", "No, mainly email and calendar"), ("yes", "Yes")])
            + q("pk-meet", "Do you need to record meetings or host large video calls?", [("no", "No"), ("yes", "Record, or calls of up to 150"), ("big", "Calls of more than 150")])
            + q("pk-keep", "Must you keep and search staff email for regulators, lawyers or auditors?", [("no", "No"), ("yes", "Yes")])
            + q("pk-change", "Will your head-count change in the next 12 months?", [("no", "Probably not"), ("yes", "Yes, people may join or leave")])
            + '</form><div class="pk-out" id="pk-out" aria-live="polite"><noscript>The picker needs JavaScript. The plan table below gives the same answer.</noscript></div>'
            f'<p class="pk-cta"><a class="btn btn-primary" href="{REF}" rel="sponsored nofollow" data-ev="ref_click" data-k="google-workspace" data-pos="picker">Start the 14-day free trial</a>'
            f'<a class="tlink" href="{CALC}" data-ev="cta_click" data-k="calc" data-pos="picker">Work out the exact bill, with GST</a></p>'
            f'<p class="small">{DISCLOSURE} Offers may not combine; Google&rsquo;s checkout decides which applies. The picker follows Google&rsquo;s published plan features and Singapore prices (checked 12 December 2026); you can change plan later in the Admin console.</p></section>')

KIT_URL = "https://sheetdiff.gumroad.com/l/workspace-setup-kit-sg"
KIT_LEAD = {
 "04-setup": "This guide as a working checklist: every step in order, with the DNS records written for you.",
 "06-migrate": "Moving a team? The kit has a per-mailbox migration tracker and the cutover runbook from this guide.",
 "12-admin": "The security steps from this guide as a workbook, plus joiner and leaver checklists for every staff change.",
 "start": "Setting up Google Workspace yourself? The kit turns the setup steps into one checklist you can tick off.",
}
def kit_box(key):
    """Own-product box (Workspace SG's Setup Kit, sold on Gumroad). Shown only on the pages in KIT_LEAD."""
    if key not in KIT_LEAD: return ""
    return (f'<aside class="kit" aria-labelledby="kit-h"><div class="kit-txt"><span class="lab">Our own product</span><h2 id="kit-h">Google Workspace Setup Kit, S$9.90</h2>'
            f'<p>{KIT_LEAD[key]}</p><ul><li>36-step setup plan with Admin console paths</li><li>DNS records, with SPF and DMARC builders</li>'
            f'<li>SGD cost calculator with GST</li><li>Microsoft 365 migration tracker</li><li>Joiner and leaver checklists, plus a 3-page PDF guide</li></ul>'
            f'<p class="small">Excel and Google Sheets, instant download through Gumroad. Made by Workspace SG; independent, not affiliated with Google. The setup steps, DNS records and prices are all free in our guides; the kit adds fill-in builders, trackers and joiner/leaver checklists in one workbook.</p></div>'
            f'<a class="btn btn-primary" href="{KIT_URL}" rel="noopener" data-ev="cta_click" data-k="setup-kit" data-pos="{key}">Get the Setup Kit</a></aside>')

def article(key):
    url = U[key]; m = SRC[url]; kind = TYPE.get(key, "guide")
    body = normalise(open(ROOT / f"content/raw/{RAWFILE.get(key, key)}.html").read())
    is_post = key in POSTS
    lead = re.match(r"\s*<p>(.*?)</p>\s*", body, re.S)  # direct answer: first paragraph, lifted into the answer box
    answer = ""
    if lead and key != "about":
        text = lead.group(1); label = "In brief"
        if text.startswith("<strong>Short version:</strong>"): text = text[len("<strong>Short version:</strong>"):].strip(); text = text[:1].upper() + text[1:]; label = "Short answer"
        answer = f'<div class="answer"><span class="lab">{label}</span><p>{text}</p></div>'; body = body[lead.end():]
    heads = []
    def _h2(mm):
        t = mm.group(1); i = slug(t); heads.append((i, strip_tags(t))); return f'<h2 id="{i}">{t}</h2>'
    body = re.sub(r"<h2>(.*?)</h2>", _h2, body, flags=re.S)
    toc = ('<nav class="toc" aria-labelledby="toc-h"><h2 id="toc-h">On this page</h2><ol>' + "".join(f'<li><a href="#{i}">{e(t)}</a></li>' for i, t in heads) + "</ol></nav>") if len(heads) >= 4 else ""
    extra_top = ""
    if key in GLANCE: extra_top += '<div class="glance">' + "".join(f"<div><b>{a}</b>{b}</div>" for a, b in GLANCE[key]) + "</div>"
    if key in ("07-plans", "02-price"): extra_top += picker(key)
    if kind == "compare": extra_top += '<p class="assume">Pricing assumptions: SGD per user per month, before 9% GST, on annual commitment unless a row says otherwise. Each figure is read from the vendor\'s own Singapore pricing page on the date stated in the guide.</p>'
    if kind == "deals": extra_top += '<div class="offers"><h2 class="offers-h">Verified offers at a glance</h2>' + offer_cards(OFFERS if key == "deals" else OFFERS[:3]) + '<p class="note" style="margin-top:14px">Public promotions are open to anyone who meets the terms. The referral benefit is applied by a link, not a code; referral codes are never published here.</p></div>'
    title = TITLE[key]; desc = METADESC.get(key, m["desc"])
    lds = [jsonld(ORG), jsonld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"}, {"@type": "ListItem", "position": 2, "name": SHORT[key], "item": SITE + url}]})]
    if is_post: lds.append(jsonld({"@context": "https://schema.org", "@type": "BlogPosting", "headline": title, "description": desc, "datePublished": m["published"], "dateModified": m["updated"],
        "author": author_ld(), "publisher": {"@type": "Organization", "name": NAME, "logo": {"@type": "ImageObject", "url": SITE + "/favicon.svg"}}, "mainEntityOfPage": SITE + url, "inLanguage": "en-SG"}))
    f = faq_ld(body)
    if f: lds.append(jsonld(f))
    crumbs = f'<nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="/">Home</a></li><li><a href="/#guides">{CLUSTER[key]}</a></li><li aria-current="page">{e(SHORT[key])}</li></ol></nav>'
    metaline = f'<p class="meta"><span>By <a href="{AUTHOR["url"]}">{AUTHOR["name"]}</a></span><span>Published {fmt(m["published"])}</span><span>Last reviewed {fmt(m["updated"])}</span><span>Independent; not affiliated with Google</span></p>'
    related = ""
    sib = [k for k in POSTS if CLUSTER.get(k) == CLUSTER[key] and k != key] if is_post else []
    if sib: related = '<aside class="related" aria-labelledby="rel-h"><h2 id="rel-h">More in ' + CLUSTER[key] + "</h2><ul>" + "".join(f'<li><a href="{U[k]}">{e(SHORT[k])}</a></li>' for k in sib) + "</ul></aside>"
    nxt = next_box(key) if key != "about" else ""
    nxt = kit_box(key) + nxt
    out = head(title + " | " + NAME, desc, url, "".join(lds), article=is_post) + header()
    out += (f'<main id="main" class="wrap article{" wide" if kind != "guide" else ""}"{" data-track-compare" if kind == "compare" else ""}><article>{crumbs}<h1>{e(title)}</h1><p class="dek">{e(DEK[key])}</p>{metaline}'
            f'{answer}{extra_top}{toc}<div class="body">{body}</div>{nxt}{sources_box(body)}{author_box()}</article>{related}</main>') + footer()
    return out, len(re.findall(r"referworkspace", body))

def need(key, title, text, cta, k):
    return f'<a class="need" href="{U[key]}" data-ev="cta_click" data-k="{k}" data-pos="needs"><b>{title}</b><span>{text}</span><em>{cta}</em></a>'

def home():
    index = [{"u": U[k], "t": SHORT[k], "k": TITLE[k] + " " + DEK[k]} for k in POSTS[::-1] + ["start", "deals", "about", "tools"]] + [{"u": CALC, "t": "Google Workspace cost calculator (SGD, with GST)", "k": "calculator cost price how much team users monthly yearly"}]
    asked = [("How much is Google Workspace for my team?", CALC), ("Is there a Google Workspace promo code?", U["01-promo"]), ("Google Workspace or Microsoft 365?", U["03-m365"]),
             ("Is free Gmail enough for a sole proprietor?", U["05-freegmail"]), ("How do I set up email on my own domain?", U["04-setup"])]
    plans = [("Business Starter", "S$9.40", "S$11.20", ["Email on your own domain", "30 GB pooled storage per user", "Meet for 100 participants"], "sole proprietors and teams that mainly need email.", ""),
             ("Business Standard", "S$18.80", "S$22.40", ["2 TB pooled storage per user", "Meet recordings, 150 participants", "Gemini in Gmail, Docs and Sheets"], "offices that share files and meet clients on video.", "Usual pick for 3 to 20 people"),
             ("Business Plus", "S$29.40", "S$35.20", ["5 TB pooled storage per user", "Vault retention", "Advanced controls"], "firms with retention or compliance duties.", "")]
    plan_html = ""
    for n, p, fx, fs, s, tag in plans:
        pill = f'<span class="pill">{tag}</span>' if tag else ""
        plan_html += (f'<div class="plan{" plan-pick" if tag else ""}"><div class="plan-head"><h3>{n}</h3>{pill}</div><div class="price"><b>{p}</b><span>per user / month</span></div>'
                      f'<small>{fx} on the flexible monthly plan</small><ul>{"".join(f"<li>{x}</li>" for x in fs)}</ul><p><b>Suits:</b> {s}</p></div>')
    groups = [("Pricing and plans", ["02-price", "07-plans", "01-promo", "11-invoices", "13-cancel"]), ("Business email and setup", ["04-setup", "05-freegmail", "12-admin"]), ("Comparisons", ["03-m365", "08-zoho", "09-reseller"]), ("Migration and grants", ["06-migrate", "10-grants"])]
    coll = ""
    for g, ks in groups:
        lis = "".join(f'<li><a href="{U[k]}">{e(SHORT[k])}</a></li>' for k in ks)
        coll += f'<div class="coll"><h3>{g}</h3><ul>{lis}</ul></div>'
    asked_html = "".join(f'<li><a href="{u}" data-ev="cta_click" data-k="asked" data-pos="finder">{q}</a></li>' for q, u in asked)
    out = head("Workspace SG: Google Workspace and business software guides for Singapore SMEs", DESC, "/", jsonld(ORG) + jsonld(WEB)) + header()
    out += f"""<main id="main">
<section class="hero"><div class="wrap"><div class="hero-copy"><div class="eyebrow">Independent guides for Singapore SMEs</div>
<h1>Choose the right tools for your business.</h1>
<p class="hero-sub">Independent business software guides, comparisons and cost calculators for Singapore SMEs, starting with Google Workspace: what it costs in SGD, how it compares, and how to set it up.</p>
<div class="hero-actions"><a class="btn btn-primary" href="#calculate" data-ev="cta_click" data-k="calc" data-pos="hero">Calculate your business cost</a><a class="tlink" href="{U['start']}" data-ev="cta_click" data-k="start" data-pos="hero">Start with the setup checklist</a></div></div>
<form class="finder" id="wsg-finder" role="search" aria-label="Find a guide"><label for="wsg-q">What are you trying to decide?</label>
<div class="finder-row"><input id="wsg-q" type="search" placeholder="Try: business email for 5 people" autocomplete="off"><button class="btn" type="submit">Search</button></div>
<div class="finder-label" id="wsg-results-label" aria-live="polite">Most asked</div>
<ul class="finder-list" id="wsg-results">{asked_html}</ul></form></div></section>
<div class="strip"><div class="wrap"><span>Not affiliated with Google or Microsoft</span><span>Prices read from each vendor's Singapore page, last checked {CHECKED}</span><span>Referral links disclosed on every page</span></div></div>
<section class="sec" id="explore"><div class="wrap"><div class="sec-head"><h2>Explore by business need</h2><p>Start from the decision in front of you. Each guide answers one question, in SGD, with the date it was checked.</p></div>
<div class="grid3">{need("04-setup", "Get email on your own domain", "Sign-up, MX, SPF, DKIM and DMARC for a .com or .com.sg, in about 20 minutes.", "Set up business email", "setup")}
{need("02-price", "Know what it will cost", "Every Google Workspace plan in SGD, annual against flexible, with worked examples for 1 to 25 people.", "Check current plans and pricing", "pricing")}
{need("07-plans", "Pick the right plan", "What Starter lacks, when Standard pays off, who needs Plus, and how to switch safely.", "Starter, Standard or Plus", "plans")}
{need("03-m365", "Choose between Google and Microsoft", "Both priced in SGD per user, what each plan includes, and a plain rule for choosing.", "Compare your options", "compare")}
{need("06-migrate", "Move from another provider", "What Google's import tool copies, the order of steps, the MX and SPF changes, and the costs.", "Plan a migration", "migrate")}
{need("11-invoices", "Keep the paperwork straight", "Who bills you, how the 9% GST appears, and where to download tax invoices for IRAS.", "Invoices, GST and your UEN", "invoices")}</div></div></section>
<section class="sec sec-alt" id="pricing"><div class="wrap"><div class="sec-head"><h2>Google Workspace prices in Singapore</h2><p>Per user per month on the annual plan, before 9% GST. Read from Google's Singapore pricing page on {CHECKED}; that page is authoritative.</p></div>
<div class="grid3">{plan_html}</div>
<div class="actions"><a class="btn btn-primary" href="{REF}" rel="sponsored nofollow" data-ev="ref_click" data-k="google-workspace" data-pos="pricing">Start the 14-day free trial</a><a class="btn" href="{U['02-price']}" data-ev="cta_click" data-k="pricing" data-pos="pricing">Check current plans and pricing</a><a class="tlink" href="{U['07-plans']}" data-ev="cta_click" data-k="plans" data-pos="pricing">Who each plan suits, and who it does not</a></div>
<p class="small refnote-home">{DISCLOSURE}</p></div></section>
<section class="sec" id="calculate"><div class="wrap calc2"><div class="calc2-copy"><div class="eyebrow">Cost calculator</div><h2>Work out what you will actually pay</h2>
<p>Google's pricing page shows a price per user. A business needs the monthly bill with GST, the first-year total, and what changes on a flexible plan.</p>
<p class="small">Method: Google's published Singapore price multiplied by users, plus 9% GST. The referral offer is 10% off the first year, as Google displayed it on its annual prices on 9 December 2026. The final price is set at Google's checkout.</p>
<a class="tlink" href="{CALC}" data-ev="cta_click" data-k="calc" data-pos="calc">Open the full calculator, with sources</a></div>
<div class="calc2-panel" id="wsg-calc"><fieldset><legend>Plan</legend><div class="opts"><button type="button" class="opt" data-g="plan" data-v="starter" aria-pressed="false">Starter</button><button type="button" class="opt" data-g="plan" data-v="standard" aria-pressed="true">Standard</button><button type="button" class="opt" data-g="plan" data-v="plus" aria-pressed="false">Plus</button></div></fieldset>
<div class="calc2-row"><div class="calc2-f"><label class="lab" for="wsg-users">Team size (users)</label><div class="step" style="margin-top:8px"><button type="button" id="wsg-dec" aria-label="One user fewer">&minus;</button><input id="wsg-users" type="number" inputmode="numeric" min="1" max="300" value="5"><button type="button" id="wsg-inc-btn" aria-label="One user more">+</button></div></div>
<fieldset><legend>Billing</legend><div class="opts"><button type="button" class="opt" data-g="billing" data-v="annual" aria-pressed="true">Annual plan</button><button type="button" class="opt" data-g="billing" data-v="flexible" aria-pressed="false">Flexible monthly</button></div></fieldset></div>
<dl class="out" aria-live="polite"><div><dt id="wsg-unit">5 × S$18.80, before GST</dt><dd id="wsg-ex">S$94.00</dd></div><div><dt>9% GST</dt><dd id="wsg-gst">S$8.46</dd></div><div class="big"><dt>Per month, with GST</dt><dd id="wsg-inc">S$102.46</dd></div><div><dt>12 months, with GST</dt><dd id="wsg-year">S$1,229.52</dd></div><div class="offer-row"><dt>First year with the 10% referral offer</dt><dd id="wsg-offer">S$1,106.57</dd></div></dl>
<a class="btn btn-primary" href="{U['deals']}" data-ev="cta_click" data-k="qualify" data-pos="calc">See whether you qualify for the offer</a></div></div></section>
<section class="sec sec-alt" id="compare" data-track-compare><div class="wrap"><div class="sec-head"><h2>Compare before you commit</h2><p>Sometimes the right answer is not Google Workspace. These comparisons say when.</p></div>
<div class="cmp"><div class="cmp-a"><h3>Google Workspace vs Microsoft 365</h3><div class="tbl" tabindex="0" role="region" aria-label="Google Workspace and Microsoft 365 comparison table"><table style="min-width:540px"><thead><tr><th scope="col" style="width:24%">Need</th><th scope="col" style="width:38%">Google Workspace</th><th scope="col" style="width:38%">Microsoft 365</th></tr></thead><tbody>
<tr><th scope="row">Email and web apps</th><td>Business Starter, S$9.40</td><td>Business Basic, about S$9.28 (USD 7.00)</td></tr>
<tr><th scope="row">Usual plan, 3 to 20 people</th><td>Business Standard, S$18.80. 2 TB pooled, Gemini included</td><td>Business Standard, about S$18.55 (USD 14.00). Desktop Word, Excel and Outlook</td></tr>
<tr><th scope="row">5 people, first year</th><td>S$1,128, or S$1,015.20 with the referral offer</td><td>About S$1,113</td></tr>
<tr><th scope="row">Choose it if</th><td>You work in the browser and share documents more than you email them</td><td>Your team lives in desktop Excel and Word, and clients send .docx and .xlsx all day</td></tr></tbody></table></div>
<p class="note">Per user per month on annual commitment, before GST. Microsoft prices its Singapore business plans in USD; the conversion is shown in the guide.</p>
<a class="tlink" href="{U['03-m365']}" data-ev="cta_click" data-k="compare" data-pos="compare">Compare your options in full</a></div>
<div class="cmp-b"><h3>Google Workspace vs Zoho Mail</h3><div class="tbl" tabindex="0" role="region" aria-label="Google Workspace and Zoho price table"><table style="min-width:360px"><thead><tr><th scope="col" style="width:46%">Plan</th><th scope="col" class="num" style="width:27%">Per user / month</th><th scope="col" class="num" style="width:27%">5 users, 1 year</th></tr></thead><tbody>
<tr><th scope="row">Zoho Mail Lite, 5 GB</th><td class="num">S$1.33</td><td class="num">S$80</td></tr><tr><th scope="row">Zoho Workplace Standard</th><td class="num">S$3.99</td><td class="num">S$239</td></tr>
<tr><th scope="row">Workspace Business Starter</th><td class="num">S$9.40</td><td class="num">S$564</td></tr><tr><th scope="row">Workspace Business Standard</th><td class="num">S$18.80</td><td class="num">S$1,128</td></tr></tbody></table></div>
<p class="note">Annual billing, before GST, from both vendors' Singapore pricing pages on 7 December 2026. For email only, Zoho Mail is the cheapest serious option. We have no referral arrangement with Zoho.</p>
<a class="tlink" href="{U['08-zoho']}" data-ev="cta_click" data-k="compare-zoho" data-pos="compare">See who should pick which</a></div></div></div></section>
<section class="sec" id="guides"><div class="wrap"><div class="sec-head"><h2>Practical guides for Singapore SMEs</h2><p>Twelve guides, grouped by the job they help with.</p></div>
<div class="grid4">{coll}</div>
<div class="callout"><p><b>New here?</b> The 7-step checklist takes a new Singapore business from domain to working email in one afternoon.</p><a class="tlink" href="{U['start']}" data-ev="cta_click" data-k="start" data-pos="guides">Start here</a></div></div></section>
<section class="sec sec-alt" id="deals"><div class="wrap"><div class="sec-head"><h2>Verified promotions and deals</h2><p>Google does not issue public promo codes for Workspace, and none are published here. These are offers that exist, each read from the official page on the date shown.</p></div>
{offer_cards(OFFERS[:3])}
<div class="actions"><a class="btn" href="{U['deals']}" data-ev="cta_click" data-k="qualify" data-pos="deals">See whether you qualify</a><span class="note" style="font-size:15px">All verified offers, what stacks, and what does not exist.</span></div></div></section>
<section class="sec" id="trust"><div class="wrap"><div class="sec-head"><h2>Why trust Workspace SG?</h2></div>
<div class="grid4 trust"><div><h3>Independent</h3><p>Not a reseller and not affiliated with Google or Microsoft. Nobody pays to appear here.</p></div>
<div><h3>Dated and sourced</h3><p>Every price is read from the vendor's own Singapore page on a stated date and re-checked each month.</p></div>
<div><h3>Honest about fit</h3><p>Each guide says who should not buy: Zoho Mail for email only, Microsoft 365 for desktop Excel teams.</p></div>
<div><h3>Disclosed income only</h3><p>A referral reward from Google when a reader signs up through the disclosed link, sales of our own products (the S$9.90 Setup Kit and the S$19 Email Security Fix Pack), a 10% Gumroad affiliate commission on the few third-party templates on our <a href="/p/recommended-tools-for-singapore-smes.html">Recommended tools</a> page, and Claude usage credits from a disclosed guest pass. Nothing from Microsoft, Zoho, banks or resellers.</p></div></div>
<div class="disc" style="margin-top:56px"><div><h3 style="margin:0 0 6px;font-size:18px">Editorial and referral disclosure</h3><p>Written and maintained by the {AUTHOR["name"]}. Some pages contain a Google Workspace referral link; if you sign up through it and meet Google's eligibility requirements, Google pays Workspace SG a referral reward. There is no extra fee for using the link, and your final price is set at Google's checkout.</p></div>
<a class="tlink" href="{U['about']}">How this site is researched and funded</a></div></div></section>
</main><script>window.WSG_INDEX={json.dumps(index, ensure_ascii=False)};</script>""" + footer()
    return out

def calculator():
    art = open(ROOT / "content/raw/calculator-artifact.html").read()
    art = art.replace("https://workspacesg.blogspot.com", "").replace("https://www.workspace-sg.com", "")
    art = re.sub(r'<meta name="claude:viewport-fit-sides"[^>]*>', "", art)
    art = re.sub(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>', "", art)
    art = art.replace("<title>Workspace Cost Calculator SG</title>", "")
    art = re.sub(r'<a ([^>]*?)href="(https://referworkspace[^"]*)"[^>]*>', lambda m: f'<a {m.group(1)}href="{m.group(2)}" rel="sponsored nofollow noopener" data-ev="ref_click" data-k="google-workspace" data-pos="calculator">', art)
    art = art.replace("Disclosure: this is a referral link. If you go on to pay for Workspace, Google pays me a referral reward. It costs you nothing extra and does not change your price.", DISCLOSURE)
    art = art.replace("Made in Singapore by an independent user of Google Workspace.", "Made in Singapore by the Workspace SG Editorial Team.")
    art = re.sub(r"<style>(.*?)</style>", lambda m: "<style>" + scope_css(m.group(1)) + "</style>", art, count=1, flags=re.S)
    art = re.sub(r"@media \(prefers-color-scheme: ?dark\)\{.*?\}\}", "", art, count=1, flags=re.S)
    art = art.replace('<div class="tablewrap">', '<div class="tablewrap" tabindex="0" role="region" aria-label="Price list table">')
    theme = ("<style>.calcw{--accent:#1D5BBF;--accent-fg:#fff;--tint:#EEF3FB;--bg:#FBFAF6;--surface:#fff;--fg:#0E1A30;--muted:#586273;--line:#E3DFD5;--warn:#7A4A00;color-scheme:light;"
             "--font-body:Inter,system-ui,-apple-system,'Segoe UI',sans-serif;--font-mono:Inter,system-ui,sans-serif;font-family:var(--font-body);color:var(--fg)}"
             ".calcw{background:var(--bg)}.calcw h1,.calcw h2{font-family:'Schibsted Grotesk','Helvetica Neue',Arial,sans-serif}</style>")
    out = head("Google Workspace cost calculator (SGD, with GST) | " + NAME, "Work out what Google Workspace costs your Singapore business per month and per year, in SGD with 9% GST, annual vs flexible, with Google's introductory offer applied.", CALC, jsonld(ORG)) + header()
    extra = f'<div class="calc-extra">{next_box("calc-page", "What to do with this number", with_ref=False)}{author_box()}</div>'
    out += '<main id="main" class="calc"><div class="calcw">' + art + theme + "</div>" + extra + "</main>" + footer()
    return out

EC_FAQ = [
 ("Is this check free?", "Yes. The check, the grade and the explanation of every finding are free and need no sign-up. The paid Fix Pack (S$19) adds the exact records for your domain, steps for your DNS host, a dated DMARC plan and a printable report."),
 ("What do SPF, DKIM and DMARC do?", "SPF lists the services allowed to send email for your domain. DKIM adds a signature that proves a message was not changed and came from your provider. DMARC tells receiving servers what to do when a message fails both, and sends you reports."),
 ("Does Cyber Essentials require DMARC?", "CSA's Cyber Essentials mark (2025 edition, clause A.4.4(d)) says email authentication protocols such as SPF, DKIM and DMARC should be implemented where email is in scope. Certification is decided by a CSA-appointed certification body; this check helps you prepare and is not an assessment."),
 ("Do you store my domain?", "No. The check runs in your browser and asks Google Public DNS for your public DNS records. Workspace SG does not receive or keep the domain you type."),
 ("Why is DKIM 'not found' when I have it?", "DKIM keys sit under a name chosen by your provider (a 'selector'). We check the common ones, including Google's and Microsoft's. If your provider uses another name, the check cannot see it."),
]
def emailcheck():
    if not PREVIEW and BRANCH and not (FIX_URL and FIX_PID):
        raise SystemExit("Email check: WSG_FIX_URL and WSG_FIX_PID must be set for a production build (buy box would be missing).")
    if not (FIX_URL and FIX_PID): print("WARNING: Fix Pack not configured (WSG_FIX_URL / WSG_FIX_PID empty): buy box hidden. Local build only.")
    title = "Free email security check for Singapore businesses (SPF, DKIM, DMARC)"
    desc = "Check your business domain's SPF, DKIM and DMARC records in seconds, free. Plain-English results for Singapore SMEs, with the fixes for Google Workspace, Microsoft 365 and Zoho."
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in EC_FAQ]}
    app = {"@context": "https://schema.org", "@type": "WebApplication", "name": "SG Business Email Security Check", "url": SITE + EC, "applicationCategory": "SecurityApplication", "operatingSystem": "Any (runs in the browser)", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "SGD"}, "publisher": {"@type": "Organization", "name": NAME}}
    out = head(title + " | " + NAME, desc, EC, jsonld(ORG) + jsonld(app) + jsonld(faq)) + header()
    faq_html = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in EC_FAQ)
    out += f"""<main id="main" class="wrap article ec-page"><div class="eyebrow">Free tool</div><h1>{e(title)}</h1>
<p class="dek">Type your business domain or email address. In a few seconds you see whether your email is protected against spoofing and set up to reach inboxes, and what to fix.</p>
<section id="ec" class="ec" data-product-id="{e(FIX_PID)}" data-buy-url="{e(FIX_URL)}" data-ref="{e(REF)}">
<form id="ec-form" class="ec-form" novalidate><label for="ec-domain">Your domain or business email</label><div class="ec-row"><input id="ec-domain" name="domain" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="yourcompany.com.sg"><button class="btn btn-primary" type="submit">Check my email security</button></div>
<p class="small">Runs in your browser using Google Public DNS. Nothing you type is sent to or stored by Workspace SG.</p></form>
<p id="ec-status" class="sr-only" aria-live="polite"></p><div id="ec-out"><noscript><p>This check needs JavaScript.</p></noscript></div></section>
<h2>What the check looks at</h2>
<ul><li><strong>MX</strong>: who receives your email (Google Workspace, Microsoft 365, Zoho or another provider).</li>
<li><strong>SPF</strong>: one record only, a safe ending, and no more than the 10 DNS lookups the standard allows.</li>
<li><strong>DKIM</strong>: whether a signing key is published on the common selectors, including Google&rsquo;s and Microsoft&rsquo;s.</li>
<li><strong>DMARC</strong>: whether a policy exists, whether it is enforced (quarantine or reject) and whether you get reports.</li>
<li><strong>DNS host</strong>: where your records are edited, so the fixes can say where to click.</li></ul>
<p>Since 2024 Gmail and Yahoo require SPF, DKIM and DMARC from bulk senders, and missing records are a common reason business email lands in spam. Our <a href="{U['04-setup']}">business email setup guide</a> walks through each record for Google Workspace.</p>
<h2>FAQ</h2>{faq_html}
<p class="small">Results are DNS configuration findings at the moment you check. They do not prove that every message passes authentication, and they are not a Cyber Essentials assessment. Source for the Cyber Essentials clause: <a href="https://www.csa.gov.sg/our-programmes/support-for-enterprises/sg-cyber-safe-programme/cybersecurity-certification-for-organisations/cyber-essentials/certification-for-the-cyber-essentials-mark/" rel="noopener">CSA, Certification for the Cyber Essentials mark</a> (Cyber Essentials 2025 document, clause A.4.4(d)).</p>
{author_box()}</main><script src="/emailcheck.js" defer></script>""" + footer()
    return out

def notfound():
    return head("Page not found | " + NAME, "Page not found.", "/404.html") + header() + f'<main id="main" class="wrap article"><h1>Page not found</h1><p>Try the <a href="{U["start"]}">Start here</a> checklist or the <a href="/">home page</a>.</p></main>' + footer()

def sitemap():
    urls = ["/", U["start"], U["about"], U["deals"], U["tools"], CALC, EC] + [U[k] for k in POSTS]
    def lm(u): return (SRC[u]["updated"][:10] if u in SRC else datetime.date.today().isoformat())
    return '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{lm(u)}</lastmod></url>" for u in urls) + "</urlset>"

def feed():
    posts = sorted([U[k] for k in POSTS], key=lambda u: SRC[u]["published"], reverse=True)
    key_of = {v: k for k, v in U.items()}
    items = "".join(f'<item><title>{e(TITLE[key_of[u]])}</title><link>{SITE}{u}</link><guid>{SITE}{u}</guid><pubDate>{datetime.datetime.fromisoformat(SRC[u]["published"]).strftime("%a, %d %b %Y %H:%M:%S %z")}</pubDate><description>{e(SRC[u]["desc"])}</description></item>' for u in posts)
    return f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{NAME}</title><link>{SITE}/</link><description>{e(DESC)}</description>{items}</channel></rss>'

def main():
    dist = ROOT / "dist"
    if dist.exists(): shutil.rmtree(dist)
    report = {}
    for key, url in U.items():
        p = dist / url.lstrip("/"); p.parent.mkdir(parents=True, exist_ok=True)
        page, inline_refs = article(key); p.write_text(page); report[key] = inline_refs
    (dist / "index.html").write_text(home())
    (dist / "calculator.html").write_text(calculator())
    (dist / "email-security-check.html").write_text(emailcheck())
    (dist / "404.html").write_text(notfound())
    (dist / "sitemap.xml").write_text(sitemap()); (dist / "feed.xml").write_text(feed())
    (dist / "robots.txt").write_text("User-agent: *\nDisallow: /\n" if PREVIEW else f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    (dist / "_headers").write_text("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n" + ("  X-Robots-Tag: noindex, nofollow\n" if PREVIEW else "") + "/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n")
    if not PREVIEW: (dist / "12513ccf55bc96342b9d5713934a141f.txt").write_text("12513ccf55bc96342b9d5713934a141f")  # IndexNow key (Bing/Yandex ping)
    (dist / "_redirects").write_text("/search /  302\n/search/* /  302\n/feeds/posts/default /feed.xml 301\n/feeds/posts/default?alt=rss /feed.xml 301\n")
    for f in ("site.css", "site.js", "favicon.svg", "emailcheck.js"): shutil.copy(ROOT / "static" / f, dist / f)
    fonts = ROOT / "static/fonts"
    if not fonts.exists():  # pinned, OFL-licensed; falls back to system fonts if the registry is unreachable
        try:
            cache = ROOT / ".fontcache"; subprocess.run(["npm", "i", "--no-save", "--silent", "--prefix", str(cache), "@fontsource/inter@5.3.1", "@fontsource/schibsted-grotesk@5.3.1"], check=True, timeout=120)
            fonts = cache / "_fonts"; fonts.mkdir(exist_ok=True)
            for pkg, ws in (("inter", (400, 500, 600)), ("schibsted-grotesk", (600, 700))):
                for w in ws: shutil.copy(cache / f"node_modules/@fontsource/{pkg}/files/{pkg}-latin-{w}-normal.woff2", fonts)
        except Exception as ex: print("fonts not fetched:", ex); fonts = None
    if fonts: shutil.copytree(fonts, dist / "fonts")
    print("mode:", "PREVIEW (noindex)" if PREVIEW else "PRODUCTION", "| branch:", BRANCH or "local")
    print("built", len(list(dist.rglob("*.html"))), "html files; inline referral links left in bodies:", {k: v for k, v in report.items() if v})

if __name__ == "__main__": main()
