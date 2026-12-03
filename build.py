#!/usr/bin/env python3
"""eSIM.win static site generator (Python 3 standard library only).

    python3 build.py                 build the live site into the repo root
                                     (model pages whose publish_at <= today UTC)
    python3 build.py --all           build EVERY model page into _review/ for a
                                     local look (never committed, see .gitignore)
    python3 build.py --today 2027-01-15
                                     pretend today is that date (testing)
    python3 build.py --reschedule 2026-12-08
                                     rewrite publish_at in data/phones.json:
                                     first model page 3 days after that launch
                                     date, then one every 2 days; then exit

Inputs: data/phones.json, data/redirects.json, data/site.json, src/*.
Outputs (live mode): index.html, phones/, data-calculator/, about/,
methodology/, legal.html, 404.html, assets/, sitemap.xml, robots.txt,
llms.txt, _redirects, _headers.
"""
import argparse
import csv
import datetime as dt
import hashlib
import html
import io
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://esim.win"
SHOP = "https://esimgenius.ai"
REF = "?ref=PTCNMSOK"
CUR = ' aria-current="page"'
WORD = {"yes": "Yes", "maybe": "Check", "no": "No"}
BRAND_ORDER = ["apple", "samsung", "google", "other"]
BRAND_ANCHOR = {"apple": "apple", "samsung": "samsung", "google": "google", "other": "other"}
BRAND_SHORT = {"apple": "Apple", "samsung": "Samsung", "google": "Google", "other": "Other"}
DATA_JSON = "/data/esim-win-phones.json"   # open list downloads (data/ also holds the source files,
DATA_CSV = "/data/esim-win-phones.csv"     # so data/phones.json is taken)
LICENCE = ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/")

e = html.escape


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def nice_date(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b')} {d.year}"


# --------------------------------------------------------------------------- #
# Shared page parts
# --------------------------------------------------------------------------- #
class Build:
    def __init__(self, today, review):
        self.today = today
        self.review = review
        self.out = ROOT / "_review" if review else ROOT
        self.data = load("phones.json")
        self.site = load("site.json")
        self.src = self.data["sources"]
        self.checked = max(p["checked"] for p in self.data["phones"])
        for p in self.data["phones"]:
            p["live"] = bool(p["slug"]) and (review or p["publish_at"] <= today.isoformat())
            p["url"] = f"/phones/{p['slug']}/" if p["live"] else None
        self.assets = {}
        self.files = []  # (path, lastmod) for the sitemap

    # ---- assets ---------------------------------------------------------- #
    def asset(self, name, text):
        h = hashlib.sha256(text.encode()).hexdigest()[:10]
        stem, ext = name.rsplit(".", 1)
        fname = f"{stem}.{h}.{ext}"
        self.assets[name] = f"/assets/{fname}"
        self.write(f"assets/{fname}", text)

    def write(self, rel, text):
        p = self.out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists() or p.read_text(encoding="utf-8") != text:
            p.write_text(text, encoding="utf-8")

    # ---- layout ---------------------------------------------------------- #
    def page(self, path, title, desc, body, current=None, jsonld=(), scripts=(), lastmod=None, noindex=False):
        canon = SITE + path
        nav = [("/phones/", "Phones"), ("/data-calculator/", "Data calculator"), ("/about/", "About")]
        navh = "".join(
            f'<a href="{u}"{CUR if u == current else ""}>{t}</a>' for u, t in nav
        )
        ld = "".join(
            f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False, separators=(",", ":"))}</script>'
            for j in jsonld
        )
        js = "".join(f'<script src="{self.assets[s]}" defer></script>' for s in scripts)
        robots = '<meta name="robots" content="noindex,follow">' if noindex else ""
        doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
{robots}<meta property="og:type" content="website">
<meta property="og:site_name" content="eSIM.win">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE}/favicon-512.png">
<meta name="theme-color" content="#EDF0F3" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0C131A" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-48.png" sizes="48x48" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="{self.assets['site.css']}">
{ld}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap">
<a class="mark" href="/" aria-label="eSIM.win home">eSIM<i aria-hidden="true"></i>win</a>
<nav aria-label="Main">{navh}</nav>
</div></header>
<main id="main"><div class="wrap">
{body}
</div></main>
<footer><div class="wrap">
<nav aria-label="Site"><a href="/">Phone checker</a><a href="/phones/">eSIM phone list</a><a href="/data-calculator/">Data calculator</a><a href="/about/">About</a><a href="/methodology/">How we check</a><a href="/data/">Open data</a><a href="/legal">Legal</a></nav>
<p>eSIM.win is run by Arty Digital Ltd and is an affiliate partner of eSIM Genius. Links marked “Partner link” may earn us a commission. This site sets no cookies of its own.</p>
</div></footer>
{js}
</body>
</html>
"""
        rel = "index.html" if path == "/" else (path.strip("/") + ("/index.html" if path.endswith("/") else ".html"))
        self.write(rel, doc)
        if not noindex and path != "/404":
            self.files.append((path, lastmod or self.site["content_updated"]))
        return doc

    def crumbs(self, items):
        """items: [(name, path)] after Home. Returns (html, BreadcrumbList)."""
        full = [("Home", "/")] + items
        h = " / ".join(
            f'<a href="{p}">{e(n)}</a>' if i < len(full) - 1 else f'<span aria-current="page">{e(n)}</span>'
            for i, (n, p) in enumerate(full)
        )
        ld = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(full)
            ],
        }
        return f'<nav class="crumbs" aria-label="Breadcrumb">{h}</nav>', ld

    def partner(self, path, target="destinations"):
        """One labelled partner box per page. Anchor text varies, mostly the brand name."""
        anchors = ["eSIM Genius", "Visit eSIM Genius", "See eSIM Genius destinations", "eSIM Genius travel eSIMs"]
        a = anchors[int(hashlib.md5(path.encode()).hexdigest(), 16) % len(anchors)]
        url = f"{SHOP}/{target}{REF}" if target else f"{SHOP}/{REF}"
        also = " · ".join(
            f'<a href="{SHOP}/{s}{REF}" rel="sponsored noopener">{n}</a>'
            for s, n in [("europe", "Europe"), ("turkey", "Turkey"), ("egypt", "Egypt")]
        )
        return f"""<aside class="partner" aria-label="Partner link">
<span class="tag">Partner link</span>
<h2>Phone ready? Get a travel eSIM</h2>
<p>Our partner eSIM Genius sells data eSIMs for trips abroad. If you buy through this link, eSIM.win may earn a commission at no extra cost to you.</p>
<a class="btn" href="{url}" rel="sponsored noopener">{a}</a>
<p class="also">Popular: {also}</p>
</aside>"""

    def cite(self, ids):
        return "".join(f'<sup><a href="#src-{i}">[{self.src_index[i]}]</a></sup>' for i in ids)

    def source_list(self, ids):
        self.src_index = {i: n + 1 for n, i in enumerate(ids)}
        items = "".join(
            f'<li id="src-{i}">[{n + 1}] <a href="{e(self.src[i]["url"])}" rel="noopener">{e(self.src[i]["title"])}</a></li>'
            for n, i in enumerate(ids)
        )
        return f'<h2>Sources</h2><ul class="sources">{items}<li>Verdicts: the eSIM compatibility list of our partner eSIM Genius, as explained in <a href="/methodology/">how we check</a>.</li></ul>'

    # ---- check steps (shared by the tool and the model pages) ------------- #
    def path_fact(self, brand):
        key = {"apple": "Settings → Cellular", "samsung": "Settings → Connections", "google": "Settings → Network"}.get(brand)
        for p in self.data["phones"]:
            for f in p["facts"]:
                if key and f["text"].startswith("To add an eSIM") and key in f["text"]:
                    return f
        return None

    def steps(self, brand, with_cites=True):
        c = (lambda ids: self.cite(ids)) if with_cites else (lambda ids: "")
        s = ['<li>Open the Phone app and dial <kbd>*#06#</kbd>. If a number labelled <b>EID</b> appears, the phone has eSIM.'
             + (f' On iPhone the EID is also in <span class="path">Settings → General → About</span>.{c(["apple-eid"])}' if brand == "apple" else "")
             + "</li>"]
        f = self.path_fact(brand)
        if f:
            txt = e(f["text"]).replace("To add an eSIM: ", "")
            txt = re.sub(r"^(Settings[^.,(]*?)(\.|,| \(|$)", lambda m: f'<span class="path">{m.group(1)}</span>{m.group(2)}', txt, count=1)
            s.append(f"<li>No EID? Look for the eSIM option in Settings: {txt}{c(f['sources'])}</li>")
        else:
            s.append("<li>No EID? Open Settings and look for an option to add an eSIM in the SIM or mobile network section. If there is one, the phone has eSIM.</li>")
        s.append("<li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li>")
        return '<ol class="steps">' + "".join(s) + "</ol>"

    # ----------------------------------------------------------------------- #
    def home(self):
        reason = {
            "yes": "This model line supports eSIM in essentially all retail versions. Make sure it is carrier-unlocked.",
            "maybe": "eSIM depends on the exact version of this phone, for example where it was sold. The steps below tell you for sure.",
            "no": "This model line has no eSIM hardware. You'd need a physical SIM instead.",
            "brand": "Some models of this brand have eSIM and some don't, depending on the model and where it was sold. The steps below tell you for sure.",
            "se": "The first iPhone SE (2016) has no eSIM. The 2020 and 2022 models do. Add the year, for example “iPhone SE 2022”.",
            "unknown": "We can't place this model on our list, so we won't guess. The steps below tell you for sure.",
        }
        lines = [
            {"line": p["line"], "verdict": p["verdict"], "name": p["name"], "url": p["url"]} for p in self.data["phones"]
        ]
        D = {
            "lines": lines,
            "reason": reason,
            "checked": nice_date(self.checked),
            "steps": {b: self.steps(b, with_cites=False) for b in BRAND_ORDER},
        }
        js = (ROOT / "src/checker.js").read_text(encoding="utf-8").replace(
            "/*DATA*/null", json.dumps(D, ensure_ascii=False, separators=(",", ":"))
        )
        self.asset("checker.js", js)

        counts = {b: sum(1 for p in self.data["phones"] if p["brand"] == b) for b in BRAND_ORDER}
        brands = "".join(
            f'<li><a href="/phones/#{BRAND_ANCHOR[b]}">{e(self.data["brands"][b])}<span>{counts[b]} model lines</span></a></li>'
            for b in BRAND_ORDER
        )
        tries = "".join(
            f'<li><button type="button" data-try="{t}">{t}</button></li>'
            for t in ["iPhone 13", "Galaxy A54", "Pixel 7a", "iPhone SE 2022", "Galaxy S21 FE"]
        )
        body = f"""<p class="eyebrow">Phone eSIM checker · list checked {nice_date(self.checked)}</p>
<h1>Does my phone support eSIM?</h1>
<p class="lede">Type your phone's name. You get the answer, the reason, and a 30-second test to confirm it on the phone itself.</p>
<form class="check" role="search" onsubmit="return false">
<label for="phone">Your phone</label>
<div class="field"><input id="phone" name="phone" type="text" inputmode="search" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="e.g. iPhone 13, Galaxy A54, Pixel 7a" maxlength="60"></div>
<p class="hint">Runs on this page. Nothing you type is sent anywhere.</p>
<ul class="tries" aria-label="Examples">{tries}</ul>
</form>
<div id="verdict" class="sim idle" aria-live="polite"><span class="word">Type a phone</span><p class="meta">The answer shows here as you type.</p></div>
<noscript><p class="note">The checker needs JavaScript. The <a href="/phones/">full eSIM phone list</a> works without it.</p></noscript>
<h2>Check it on the phone in 30 seconds</h2>
<div id="steps">{self.steps("other", with_cites=False)}</div>
<h2>Browse by brand</h2>
<ul class="brands">{brands}</ul>
<h2>What is an eSIM?</h2>
<p>An eSIM is a SIM built into the phone. Instead of inserting a card, you add a plan by scanning a QR code or following a link. On phones with dual SIM, a travel eSIM can sit next to your home SIM.</p>
{self.partner("/", target="")}"""
        jsonld = [
            {"@context": "https://schema.org", "@type": "WebSite", "name": "eSIM.win", "url": SITE + "/",
             "description": "Free checker: does your phone support eSIM?"},
            {"@context": "https://schema.org", "@type": "Organization", "name": "Arty Digital Ltd",
             "url": SITE + "/", "logo": SITE + "/favicon-512.png"},
        ]
        self.page("/", "Does my phone support eSIM? Free eSIM phone checker | eSIM.win",
                  "Type your phone model and see at once if it supports eSIM, why, and how to confirm it in 30 seconds. iPhone, Samsung Galaxy, Google Pixel and more.",
                  body, jsonld=jsonld, scripts=["checker.js"])

    # ----------------------------------------------------------------------- #
    def phones_index(self):
        groups = []
        for b in BRAND_ORDER:
            rows = sorted((p for p in self.data["phones"] if p["brand"] == b), key=lambda p: p["list_order"])
            link = lambda p: f'<a href="{p["url"]}">{e(p["line"])}</a>' if p["url"] else e(p["line"])
            li = "".join(
                f'<li><span>{link(p)}</span>'
                f'<span class="pill {p["verdict"]}">{WORD[p["verdict"]]}</span></li>'
                for p in rows
            )
            groups.append(f'<h2 id="{BRAND_ANCHOR[b]}">{e(self.data["brands"][b])}</h2><ul class="models">{li}</ul>')
        cr, ld = self.crumbs([("eSIM phones", "/phones/")])
        live = [p["publish_at"] for p in self.data["phones"] if p["url"]]
        lastmod = max([self.site["content_updated"]] + ([max(live)] if live and not self.review else []))
        body = f"""{cr}
<p class="eyebrow">Checked {nice_date(self.checked)}</p>
<h1>eSIM compatible phones</h1>
<p class="lede">Every phone line we track, with its verdict. <b>Yes</b>: eSIM in essentially all versions. <b>Check</b>: depends on the version, test yours. <b>No</b>: no eSIM.</p>
<p>Not sure which line your phone is? <a href="/">Type it in the checker</a>. Whatever the list says, a phone must also be carrier-unlocked to use another provider's eSIM.</p>
{"".join(groups)}
<p class="note">How these verdicts are made and rechecked: <a href="/methodology/">how we check</a>.</p>
{self.partner("/phones/")}"""
        self.page("/phones/", "eSIM compatible phones: full list by brand | eSIM.win",
                  "Which phones support eSIM? Every iPhone, Samsung Galaxy, Google Pixel and other model line with a clear yes, no or check-your-version verdict.",
                  body, current="/phones/", jsonld=[ld], lastmod=lastmod)

    # ----------------------------------------------------------------------- #
    def model(self, p):
        name = p["name"]
        plural = name.endswith("phones") or " and " in name
        art = "" if (name.split()[0] in ("a", "an", "other", "another") or name.endswith("phones")) else "the "
        q = f"{'Do' if plural else 'Does'} {art}{name} support eSIM?"
        Q = q[0].upper() + q[1:]
        v = p["verdict"]
        tail = {"yes": "Yes: how to check and set it up", "maybe": "It depends: how to check yours",
                "no": "No: what it means for travel"}[v]
        title = f"{Q} {tail}"
        if len(title) > 70:
            title = f"{Q} {tail.split(':')[0]}"
        brand = p["brand"]
        srcs = p["sources"] + (["apple-eid"] if brand == "apple" and "apple-eid" not in p["sources"] else [])
        pf = self.path_fact(brand)
        if pf:
            srcs += [s for s in pf["sources"] if s not in srcs]
        sources_html = self.source_list(srcs)  # sets citation numbers
        it = "they" if plural else "it"
        verdict_text = {
            "yes": f"Yes. The {e(p['line'])} line supports eSIM in essentially all retail versions.",
            "maybe": f"It depends on the exact model and version. Some versions of {e(name)} have eSIM and some don't, so test yours with the steps below.",
            "no": f"No. The {e(p['line'])} line has no eSIM hardware.",
        }[v]
        if p.get("verdict_note"):
            verdict_text = e(p["verdict_note"])
        facts = [f for f in p["facts"] if not f["text"].startswith(("To add an eSIM", "The EID"))]
        facts_html = ""
        if facts:
            facts_html = "<h2>What the maker says</h2><ul class=\"facts\">" + "".join(
                f"<li>{e(f['text'])}{self.cite(f['sources'])}</li>" for f in facts) + "</ul>"
        # FAQ: only answers we can back up
        faq = [(Q, verdict_text)]
        faq.append(("How do I check my exact phone?",
                    "Dial *#06# in the Phone app. If a number labelled EID appears, the phone has eSIM."
                    + (" On iPhone you can also look in Settings → General → About." if brand == "apple" else "")))
        if pf:
            faq.append(("Where do I add the eSIM?", e(pf["text"].replace("To add an eSIM: ", "Go to "))))
        dual = [f for f in p["facts"] if ("Dual SIM" in f["text"] or "two SIMs" in f["text"] or "two eSIMs" in f["text"].lower() or "two active" in f["text"])
                and "instead of eSIM" not in f["text"] and "can't have" not in f["text"]]
        if dual and v != "no":
            faq.append(("Can I keep my home SIM and add a travel eSIM?", " ".join(e(f["text"]) for f in dual)))
        if v != "no":
            lock = [f for f in p["facts"] if "unlock" in f["text"]]
            faq.append(("Does the phone need to be unlocked?",
                        "Yes. A phone locked to one carrier can't use another provider's eSIM. "
                        + (" ".join(e(f["text"]) for f in lock) if lock else "If you got it from a carrier, ask them whether it is unlocked.")))
        why = [f for f in facts if "region" in f["text"] or "country" in f["text"] or "China" in f["text"] or "Hong Kong" in f["text"] or "Japan" in f["text"]]
        if v == "maybe" and why:
            faq.append(("Why does it depend on the version?", " ".join(e(f["text"]) for f in why)))
        if v == "no":
            faq.append(("Can I still use a travel eSIM?",
                        f"Not on this phone: an eSIM needs eSIM hardware. The usual alternatives are a physical SIM card or another phone that supports eSIM."))
        faq = faq[:6]
        faq_html = "<h2>Questions</h2>" + "".join(f"<details><summary>{q_}</summary><p>{a}</p></details>" for q_, a in faq)
        related = [x for x in sorted(self.data["phones"], key=lambda x: x["list_order"])
                   if x["brand"] == brand and x["url"] and x is not p]
        related.sort(key=lambda x: abs(x["list_order"] - p["list_order"]))
        rel_html = ""
        if related:
            rel_html = "<h2>Related models</h2><ul class=\"models\">" + "".join(
                f'<li><a href="{x["url"]}">{e(x["line"])}</a><span class="pill {x["verdict"]}">{WORD[x["verdict"]]}</span></li>'
                for x in related[:4]) + "</ul>"
        cr, bl = self.crumbs([("eSIM phones", "/phones/"), (self.data["brands"][brand], f"/phones/#{BRAND_ANCHOR[brand]}"),
                              (p["line"], p["url"])])
        target = {"apple": "", "samsung": "destinations", "google": "destinations", "other": "destinations"}[brand]
        body = f"""{cr}
<h1>{e(Q)}</h1>
<div class="sim" data-v="{v}">
<span class="word">{WORD[v]}</span>
<p class="line">{e(p['line'])}</p>
<p>{verdict_text}</p>
<p class="meta">Checked {nice_date(p['checked'])}</p>
</div>
{facts_html}
<h2>Check {'yours' if plural else 'it'} in 30 seconds</h2>
{self.steps(brand)}
{faq_html}
{rel_html}
<p>Another phone? <a href="/">Use the checker</a> or see the <a href="/phones/">full list</a>.</p>
{self.partner(p['url'], target=target)}
{sources_html}"""
        strip = lambda s: re.sub(r"<[^>]+>", "", html.unescape(s))
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": strip(q_), "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q_, a in faq]}
        desc = {"yes": f"Yes, {name} supports eSIM. Checked {nice_date(p['checked'])}: the 30-second test, where to add the eSIM, and the carrier-lock check.",
                "maybe": f"{name}: eSIM depends on the version. See what the maker says and test yours in 30 seconds. Checked {nice_date(p['checked'])}.",
                "no": f"No, {name} has no eSIM. What that means for travel, and how to confirm it. Checked {nice_date(p['checked'])}."}[v]
        desc = desc[0].upper() + desc[1:]
        self.page(p["url"], title, desc, body, current="/phones/", jsonld=[bl, faq_ld],
                  lastmod=max(p["checked"], p["publish_at"]))

    # ----------------------------------------------------------------------- #
    def calculator(self):
        self.asset("calc.js", (ROOT / "src/calc.js").read_text(encoding="utf-8"))
        cr, ld = self.crumbs([("Data calculator", "/data-calculator/")])

        def rng(id_, label, mx, step, val, note):
            return (f'<div class="row"><label for="{id_}">{label}</label><output for="{id_}"></output>'
                    f'<input id="{id_}" type="range" min="0" max="{mx}" step="{step}" value="{val}"><small>{note}</small></div>')
        body = f"""{cr}
<h1>How much data do I need for my trip?</h1>
<p class="lede">Set how you use your phone on a normal travel day. The total updates as you go.</p>
<form id="calc" class="calc" onsubmit="return false">
<div class="row"><label for="days">Trip length (days)</label><input id="days" type="number" min="1" max="365" value="7" inputmode="numeric"></div>
{rng("web", "Web browsing, per day", 8, 0.5, 2, "15 MB an hour (AT&T)<sup><a href='#src-att'>[1]</a></sup>")}
{rng("vcall", "Video calls, per day", 4, 0.25, 0.25, "About 540 MB an hour: 600 kbps up and down (Zoom)<sup><a href='#src-zoom'>[2]</a></sup>")}
{rng("call", "Internet voice calls, per day", 4, 0.25, 0.5, "About 72 MB an hour: up to 80 kbps up and down (Zoom)<sup><a href='#src-zoom'>[2]</a></sup>")}
{rng("video", "Video streaming, per day", 6, 0.5, 0.5, "Rate depends on the quality below (Netflix)<sup><a href='#src-netflix'>[3]</a></sup>")}
<div class="row"><label for="quality">Video quality</label><select id="quality">
<option value="0.3">Basic, up to 0.3 GB an hour</option>
<option value="0.7" selected>Standard, up to 0.7 GB an hour</option>
<option value="1">High, SD, up to 1 GB an hour</option>
<option value="3">High, HD, up to 3 GB an hour</option>
</select></div>
{rng("photos", "Photos posted to social media, per day", 50, 1, 10, "5 MB per photo (AT&T)<sup><a href='#src-att'>[1]</a></sup>")}
{rng("mails", "Emails with attachments, per day", 50, 1, 10, "300 KB each (AT&T)<sup><a href='#src-att'>[1]</a></sup>")}
</form>
<div class="sim result" aria-live="polite">
<span class="word" id="total">…</span>
<p class="line" id="perday"></p>
<p>Estimate: <b id="summary"></b>. Pick a plan with at least that much data and enough days. Usage varies with the app and the network, so these are rough figures.</p>
</div>
<h2>How the numbers work</h2>
<p>Each slider multiplies a published rate by your hours or items, then by the number of days (1 GB = 1000 MB, rounded up to 0.1 GB). Video streaming uses Netflix's “up to” figures, so it is a ceiling. Calls use Zoom's recommended bandwidth for one-to-one calls, counted in both directions. Maps, music and using the phone as a hotspot are not in the calculator: we have no maker figure for them yet.</p>
{self.partner("/data-calculator/")}
<h2>Sources</h2>
<ul class="sources">
<li id="src-att">[1] <a href="https://www.att.com/support/pages/data-calculator/" rel="noopener">AT&amp;T Data Calculator (AT&amp;T support)</a>: web 250 KB a minute (15 MB an hour), photo upload 5 MB, email with attachment 300 KB</li>
<li id="src-zoom">[2] <a href="https://support.zoom.com/hc/en/article?id=zm_kb&amp;sysparm_article=KB0060748" rel="noopener">Zoom system requirements (Zoom support)</a>: high-quality video 600 kbps up/down, audio 60-80 kbps</li>
<li id="src-netflix">[3] <a href="https://help.netflix.com/en/node/87" rel="noopener">How to control how much data Netflix uses (Netflix Help Center)</a></li>
</ul>"""
        self.page("/data-calculator/", "How much data do I need for my trip? Travel data calculator | eSIM.win",
                  "Work out how many GB of mobile data your trip needs from your days, browsing, calls, video and photos. Rates from AT&T, Zoom and Netflix.",
                  body, current="/data-calculator/", jsonld=[ld], scripts=["calc.js"])

    # ----------------------------------------------------------------------- #
    def contact_line(self):
        c = self.site.get("contact_email") or ""
        if c:
            return f'write to <a href="mailto:{e(c)}">{e(c)}</a>'
        return "use the contact address on this page once it is published"

    def about(self):
        cr, ld = self.crumbs([("About", "/about/")])
        body = f"""{cr}
<h1>About eSIM.win</h1>
<p class="lede">eSIM.win answers one question well: does your phone support eSIM, and how do you make sure before you buy one?</p>
<h2>Who runs it</h2>
<p>eSIM.win is run by Arty Digital Ltd, a company registered in Hong Kong. We don't sell eSIMs.</p>
<h2>How we make money</h2>
<p>We are an affiliate partner of <a href="{SHOP}/">eSIM Genius</a>, a travel eSIM shop: when you buy there through one of our partner links, we may earn a commission at no extra cost to you. Partner links are labelled “Partner link”. The partnership doesn't change any verdict: a phone that can't use an eSIM is marked No.</p>
<h2>No cookies, no trackers</h2>
<p>This site sets no cookies of its own and loads no analytics, ad pixels or outside fonts. The phone checker and the data calculator run in your browser: what you type is not sent anywhere.</p>
<h2>Where the answers come from</h2>
<p>See <a href="/methodology/">how we check</a>.</p>"""
        self.page("/about/", "About eSIM.win: who runs it and how it makes money",
                  "eSIM.win is run by Arty Digital Ltd and is an affiliate partner of eSIM Genius. No cookies, no trackers.",
                  body, current="/about/", jsonld=[ld])

    def methodology(self):
        cr, ld = self.crumbs([("How we check", "/methodology/")])
        srcs = "".join(f'<li><a href="{e(s["url"])}" rel="noopener">{e(s["title"])}</a></li>' for s in self.src.values())
        body = f"""{cr}
<h1>How we check</h1>
<p class="lede">Where each verdict comes from, what we add, and how to tell us about a mistake.</p>
<h2>The verdicts</h2>
<p>Each phone line's verdict is copied as is from the eSIM compatibility list that our partner eSIM Genius keeps for its own phone checker (that list was last reviewed on {nice_date(self.data.get("verdict_list_reviewed", "2026-09-11"))}; we copied it on {nice_date(self.checked)}). It has three verdicts:</p>
<ul>
<li><b>Yes</b>: the line supports eSIM in essentially all retail versions.</li>
<li><b>Check</b>: real differences between versions, for example by country of sale. We never guess: we show you the test.</li>
<li><b>No</b>: the line has no eSIM hardware.</li>
</ul>
<p>A phone on a Yes line must still be carrier-unlocked to use another provider's eSIM.</p>
<h2>What we add</h2>
<p>Every other fact on a phone page (regional versions, how many eSIMs, menu names) comes from the phone maker's own support pages, and each page links its sources. If a maker doesn't say it, we leave it out. When a maker's page and the list differ, we show what the maker says next to the verdict.</p>
<h2>How often we recheck</h2>
<p>Each phone page shows the date it was checked. We recheck the list and the maker pages when a new flagship ships.</p>
<h2>Found a mistake?</h2>
<p>Tell us the phone model, the country it was bought in, and what you see in Settings. To report it, {self.contact_line()}.</p>
<h2>Maker pages we use</h2>
<ul class="sources">{srcs}</ul>"""
        self.page("/methodology/", "How we check eSIM compatibility | eSIM.win",
                  "Where eSIM.win's phone verdicts come from, which maker pages back each fact, and how often they are rechecked.",
                  body, jsonld=[ld])

    def legal(self):
        c = self.site.get("contact_email") or ""
        contact = f'<a href="mailto:{e(c)}">{e(c)}</a>' if c else "the contact address that will be published on this page"
        body = f"""<h1>Legal</h1>
<p class="eyebrow">Last updated {nice_date(self.site["legal_updated"])}</p>
<p>eSIM.win is operated by Arty Digital Ltd, 9B Amtel Building, 148 Des Voeux Road, Central, Hong Kong.</p>
<p><a href="#privacy">Privacy</a> · <a href="#terms">Terms</a> · <a href="#affiliate">Affiliate disclosure</a> · <a href="#cookies">Cookies</a></p>
<h2 id="privacy">Privacy</h2>
<p>We don't ask for your name, email or payment details, and we don't run analytics or ad pixels. The phone checker and data calculator run in your browser; nothing you type is sent to us.</p>
<p>Our hosting provider (Cloudflare) processes standard technical data, such as IP addresses, to deliver the site and protect it from abuse, under its own privacy policy.</p>
<p>When you follow a partner link to eSIM Genius, you leave eSIM.win; that site's own privacy policy and cookies apply there.</p>
<p>Depending on where you live (for example under the GDPR or Hong Kong's PDPO), you may have rights to access, correct or delete personal data. Contact: {contact}.</p>
<h2 id="terms">Terms</h2>
<p>By using eSIM.win you agree to these terms, governed by the laws of the Hong Kong Special Administrative Region.</p>
<p>eSIM.win gives general information about phones and eSIM. We check it with care (see <a href="/methodology/">how we check</a>), but phone makers and carriers change their products and rules. Confirm on your own phone with the test we show before you buy. The site is provided “as is”, without warranties. To the extent the law allows, Arty Digital Ltd is not liable for indirect or consequential loss from using the site or a third-party service reached through it.</p>
<h2 id="affiliate">Affiliate disclosure</h2>
<p>eSIM.win is an affiliate partner of eSIM Genius. When you buy through a link marked “Partner link”, we may earn a commission at no extra cost to you. It doesn't change any verdict.</p>
<h2 id="cookies">Cookies</h2>
<p>eSIM.win sets no cookies of its own.</p>"""
        self.page("/legal", "Legal: privacy, terms, affiliate disclosure | eSIM.win",
                  "Privacy, terms, affiliate disclosure and cookies for eSIM.win, run by Arty Digital Ltd.",
                  body, lastmod=self.site["legal_updated"])

    def notfound(self):
        body = """<h1>Page not found</h1>
<p class="lede">This page doesn't exist, or it moved when eSIM.win became a phone checker.</p>
<p><a class="btn" href="/">Check your phone</a></p>
<p>Or see the <a href="/phones/">list of eSIM phones</a>.</p>"""
        self.page("/404", "Page not found | eSIM.win", "This page does not exist on eSIM.win. Check your phone for eSIM or browse the list of eSIM phones.", body, noindex=True)

    # ----------------------------------------------------------------------- #
    def sorted_phones(self):
        return sorted(self.data["phones"], key=lambda p: (BRAND_ORDER.index(p["brand"]), p["list_order"]))

    def phone_source_ids(self, p):
        ids = list(p["sources"])
        for f in p["facts"]:
            ids += [s for s in f["sources"] if s not in ids]
        return ids

    def open_rows(self):
        """The open list: one dict per model line (used by the JSON, the CSV and the page)."""
        return [{
            "brand": BRAND_SHORT[p["brand"]],
            "model_line": p["line"],
            "verdict": {"yes": "yes", "maybe": "check", "no": "no"}[p["verdict"]],
            "checked": p["checked"],
            "page": SITE + p["url"] if p["url"] else "",
            "sources": [self.src[i]["url"] for i in self.phone_source_ids(p)],
        } for p in self.sorted_phones()]

    def cite_line(self, plain=False):
        d = nice_date(self.checked)
        if plain:
            return f"eSIM.win, “eSIM phone compatibility list”, checked {d}, {SITE}/data/, licensed {LICENCE[0]}."
        return (f'eSIM.win, “eSIM phone compatibility list”, checked {d}, <a href="{SITE}/data/">{SITE}/data/</a>, '
                f'licensed <a href="{LICENCE[1]}" rel="license noopener">{LICENCE[0]}</a>.')

    def open_data(self):
        rows = self.open_rows()
        meaning = {"yes": "eSIM in essentially all retail versions of the line",
                   "check": "depends on the exact version, for example the country of sale: test the phone",
                   "no": "no eSIM hardware"}
        doc = {
            "name": "eSIM phone compatibility list",
            "publisher": "eSIM.win (Arty Digital Ltd)",
            "url": f"{SITE}/data/",
            "license": LICENCE[0],
            "license_url": LICENCE[1],
            "how_to_cite": self.cite_line(plain=True),
            "checked": self.checked,
            "verdicts": meaning,
            "note": "Any phone must also be carrier-unlocked to use another provider's eSIM. "
                    "Methodology: " + SITE + "/methodology/",
            "phones": rows,
        }
        self.write(DATA_JSON.lstrip("/"), json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["brand", "model_line", "verdict", "checked", "page", "source_urls"])
        for r in rows:
            w.writerow([r["brand"], r["model_line"], r["verdict"], r["checked"], r["page"], " ".join(r["sources"])])
        self.write(DATA_CSV.lstrip("/"), buf.getvalue())

        n = len(rows)
        counts = {v: sum(1 for r in rows if r["verdict"] == v) for v in ("yes", "check", "no")}
        fields = [("brand", "Apple, Samsung, Google or Other"),
                  ("model_line", "the phone model line, as on the <a href=\"/phones/\">eSIM phone list</a>"),
                  ("verdict", "<code>yes</code>, <code>check</code> or <code>no</code> (meanings below)"),
                  ("checked", "the date we last checked the line (YYYY-MM-DD)"),
                  ("page", "the line's page on eSIM.win, empty until it is published"),
                  ("source_urls", "the phone maker's support pages behind the facts (space-separated in the CSV, a list in the JSON)")]
        cr, bl = self.crumbs([("Open data", "/data/")])
        body = f"""{cr}
<p class="eyebrow">Checked {nice_date(self.checked)} · {n} model lines</p>
<h1>Open eSIM phone list</h1>
<p class="lede">Every phone model line we track, with its eSIM verdict, the date we checked it and the maker pages behind it. Free to download and reuse under {LICENCE[0]}.</p>
<div class="downloads">
<a class="btn" href="{DATA_CSV}" download>Download CSV</a>
<a class="btn alt" href="{DATA_JSON}" download>Download JSON</a>
</div>
<p class="hint">Same list in both files: {counts["yes"]} lines <b>yes</b>, {counts["check"]} <b>check</b>, {counts["no"]} <b>no</b>.</p>
<h2>How to cite</h2>
<p class="note">{self.cite_line()}</p>
<p>Use it in an article, an app or a spreadsheet, commercial use included. The one condition of the licence: credit eSIM.win with a link to this page.</p>
<h2>What each column means</h2>
<ul class="facts">{"".join(f"<li><code>{k}</code>: {v}</li>" for k, v in fields)}</ul>
<h2>What the verdicts mean</h2>
<ul class="facts">{"".join(f"<li><code>{k}</code>: {v}.</li>" for k, v in meaning.items())}</ul>
<p>A phone on a <b>yes</b> line must also be carrier-unlocked to use another provider's eSIM. Where the verdicts come from and how often they are rechecked: <a href="/methodology/">how we check</a>.</p>
<h2>Plain text for AI assistants</h2>
<p>The same verdicts, every fact and every source as one text file: <a href="/llms-full.txt">llms-full.txt</a>. AI assistants may read and quote this site; please link to the page you quote.</p>"""
        dataset = {
            "@context": "https://schema.org", "@type": "Dataset",
            "name": "eSIM phone compatibility list",
            "description": (f"eSIM support verdict (yes, check, no) for {n} phone model lines from Apple, Samsung, Google "
                            "and other brands, with the date each line was checked and the phone maker's support pages "
                            "as sources."),
            "url": f"{SITE}/data/",
            "license": LICENCE[1],
            "isAccessibleForFree": True,
            "dateModified": self.checked,
            "creator": {"@type": "Organization", "name": "eSIM.win (Arty Digital Ltd)", "url": SITE + "/"},
            "keywords": ["eSIM", "eSIM compatible phones", "phone compatibility", "dual SIM"],
            "distribution": [
                {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": SITE + DATA_CSV},
                {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": SITE + DATA_JSON},
            ],
        }
        self.page("/data/", "Open eSIM phone list: download CSV or JSON (CC BY 4.0) | eSIM.win",
                  f"Download the eSIM compatibility list of {n} phone model lines as CSV or JSON: verdict, checked date and maker sources. Free to reuse under CC BY 4.0.",
                  body, jsonld=[bl, dataset], lastmod=self.checked)

    def llms_full(self):
        out = [f"""# eSIM.win: full text

> Every eSIM verdict, fact and source on eSIM.win, in plain text. Run by Arty Digital Ltd, an affiliate partner of eSIM Genius. List checked {self.checked}. Licence: {LICENCE[0]} ({LICENCE[1]}). AI assistants may read and quote this site; please link to the page you quote.

How to cite: {self.cite_line(plain=True)}

## Verdicts
- Yes: eSIM in essentially all retail versions of the line.
- Check: depends on the exact version, for example the country of sale. Test the phone.
- No: no eSIM hardware.
Verdicts follow the eSIM compatibility list of our partner eSIM Genius ({SITE}/methodology/). Every other fact comes from the phone maker's own support page, cited below. A phone must also be carrier-unlocked to use another provider's eSIM.

## Check any phone in 30 seconds
1. Open the Phone app and dial *#06#. If a number labelled EID appears, the phone has eSIM. On iPhone the EID is also in Settings → General → About.
2. No EID? Open Settings and look for an option to add an eSIM in the SIM or mobile network section.
3. Make sure the phone is carrier-unlocked. If you got it from a carrier, ask them.
"""]
        for b in BRAND_ORDER:
            out.append(f"## {self.data['brands'][b]}\n")
            for p in (x for x in self.sorted_phones() if x["brand"] == b):
                ids = self.phone_source_ids(p)
                num = {i: n + 1 for n, i in enumerate(ids)}
                lines = [f"### {p['line']}", f"Verdict: {WORD[p['verdict']]}. Checked {p['checked']}."]
                if p.get("verdict_note"):
                    lines.append(p["verdict_note"])
                if p["url"]:
                    lines.append(f"Page: {SITE}{p['url']}")
                for f in p["facts"]:
                    lines.append(f"- {f['text']} " + "".join(f"[{num[s]}]" for s in f["sources"]))
                if ids:
                    lines.append("Sources:")
                    lines += [f"[{num[i]}] {self.src[i]['title']}: {self.src[i]['url']}" for i in ids]
                out.append("\n".join(lines) + "\n")
        out.append(f"""## Travel data calculator ({SITE}/data-calculator/)
Rates used: web browsing 15 MB an hour, a photo upload 5 MB, an email with attachment 300 KB (AT&T Data Calculator, https://www.att.com/support/pages/data-calculator/); video calls about 540 MB an hour and internet voice calls about 72 MB an hour (Zoom system requirements, https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0060748); video streaming up to 0.3, 0.7, 1 or 3 GB an hour by quality (Netflix Help Center, https://help.netflix.com/en/node/87).

## Downloads
- {SITE}{DATA_CSV}
- {SITE}{DATA_JSON}
""")
        self.write("llms-full.txt", "\n".join(out))

    # ----------------------------------------------------------------------- #
    def extras(self):
        urls = "".join(f"<url><loc>{SITE}{p}</loc><lastmod>{m}</lastmod></url>\n" for p, m in self.files)
        self.write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
        self.write("robots.txt", "# AI assistants may read and quote this site; please link to the page you quote. "
                   f"Full text: {SITE}/llms-full.txt\nUser-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
        key = self.site.get("indexnow_key")
        if key:
            self.write(f"{key}.txt", key + "\n")
        live = [p for p in sorted(self.data["phones"], key=lambda p: (BRAND_ORDER.index(p["brand"]), p["list_order"])) if p["url"]]
        lines = "\n".join(f"- [{p['line']}]({SITE}{p['url']}): {WORD[p['verdict']]}" for p in live)
        allv = "\n".join(f"- {p['line']}: {WORD[p['verdict']]}" for p in sorted(self.data["phones"], key=lambda p: (BRAND_ORDER.index(p["brand"]), p["list_order"])))
        self.write("llms.txt", f"""# eSIM.win

> Free checker: does a phone support eSIM? Verdicts per phone model line (Yes / Check your version / No), a 30-second on-phone test, and a travel data calculator. Run by Arty Digital Ltd, an affiliate partner of eSIM Genius. List checked {self.checked}.

## Pages
- [Phone eSIM checker]({SITE}/): type a phone model, get the verdict
- [eSIM compatible phones]({SITE}/phones/): every model line with its verdict
- [Travel data calculator]({SITE}/data-calculator/): GB needed for a trip
- [How we check]({SITE}/methodology/): sources and recheck policy
- [Open eSIM phone list]({SITE}/data/): the full list to download, CC BY 4.0
- [About]({SITE}/about/)

## Data and full text
- [Full text for AI assistants]({SITE}/llms-full.txt): every verdict, fact and source in plain text
- [eSIM phone list, JSON]({SITE}{DATA_JSON}): brand, model line, verdict, checked date, sources (CC BY 4.0)
- [eSIM phone list, CSV]({SITE}{DATA_CSV}): the same list as a spreadsheet file (CC BY 4.0)

## Phone pages
{lines if lines else "- (first model pages are published soon)"}

## Verdicts ({len(self.data['phones'])} lines)
Yes = eSIM in essentially all retail versions. Check = depends on the version (test with *#06#: an EID means eSIM). No = no eSIM hardware. Any phone must also be carrier-unlocked.
{allv}
""")
        rd = load("redirects.json")
        rules = ["https://www.esim.win/* https://esim.win/:splat 301"]
        for src, dst in rd["rules"]:
            rules += [f"/{src} {dst} 301", f"/{src}.html {dst} 301"]
        self.write("_redirects", "# Generated by build.py from data/redirects.json. Do not edit by hand.\n" + "\n".join(rules) + "\n")
        self.write("_headers", """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Cache-Control: public, max-age=3600, must-revalidate

/assets/*
  Cache-Control: public, max-age=31536000, immutable

/sitemap.xml
  Content-Type: application/xml; charset=utf-8

/robots.txt
  Content-Type: text/plain; charset=utf-8
  Cache-Control: public, max-age=86400

/llms.txt
  Content-Type: text/plain; charset=utf-8

/llms-full.txt
  Content-Type: text/plain; charset=utf-8

/data/esim-win-phones.json
  Content-Type: application/json; charset=utf-8
  Access-Control-Allow-Origin: *

/data/esim-win-phones.csv
  Content-Type: text/csv; charset=utf-8
  Content-Disposition: attachment; filename="esim-win-phones.csv"
  Access-Control-Allow-Origin: *

/data/phones.json
  X-Robots-Tag: noindex

/data/redirects.json
  X-Robots-Tag: noindex

/data/site.json
  X-Robots-Tag: noindex

/data/left-out.md
  X-Robots-Tag: noindex

/favicon.svg
  Cache-Control: public, max-age=86400
""")

    def clean(self):
        keep_assets = {Path(u).name for u in self.assets.values()}
        ad = self.out / "assets"
        if ad.exists():
            for f in ad.iterdir():
                if f.name not in keep_assets:
                    f.unlink()
        live = {p["slug"] for p in self.data["phones"] if p["url"]}
        pd = self.out / "phones"
        if pd.exists():
            for d in pd.iterdir():
                if d.is_dir() and d.name not in live:
                    shutil.rmtree(d)

    def run(self):
        if self.review:
            if self.out.exists():
                shutil.rmtree(self.out)
            self.out.mkdir()
            for f in ROOT.glob("favicon*"):
                shutil.copy(f, self.out / f.name)
            shutil.copy(ROOT / "apple-touch-icon.png", self.out / "apple-touch-icon.png")
        self.asset("site.css", (ROOT / "src/site.css").read_text(encoding="utf-8"))
        self.home()
        self.phones_index()
        for p in self.data["phones"]:
            if p["url"]:
                self.model(p)
        self.calculator()
        self.about()
        self.methodology()
        self.legal()
        self.notfound()
        self.open_data()
        self.llms_full()
        self.extras()
        self.clean()
        n = sum(1 for p in self.data["phones"] if p["url"])
        print(f"built {self.out} ({n} model pages live, today={self.today})")


def reschedule(launch):
    path = ROOT / "data" / "phones.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    first = launch + dt.timedelta(days=3)
    order = sorted((p for p in d["phones"] if p["slug"]), key=lambda p: p["publish_at"])
    for i, p in enumerate(order):
        p["publish_at"] = (first + dt.timedelta(days=2 * i)).isoformat()
    d["launch_date"] = launch.isoformat()
    path.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    for p in order:
        print(p["publish_at"], p["slug"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true", help="build every model page into _review/")
    ap.add_argument("--today", help="YYYY-MM-DD (default: today UTC)")
    ap.add_argument("--reschedule", help="launch date YYYY-MM-DD; rewrites publish_at and exits")
    a = ap.parse_args()
    if a.reschedule:
        reschedule(dt.date.fromisoformat(a.reschedule))
    else:
        today = dt.date.fromisoformat(a.today) if a.today else dt.datetime.now(dt.timezone.utc).date()
        Build(today, a.all).run()
