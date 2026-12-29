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

Inputs: data/phones.json, data/guides.json, data/redirects.json, data/site.json, src/*.
Translated copies (de/, …) come from translate.py + i18n/<language>.json.
Outputs (live mode): index.html, phones/, guides/, data-calculator/, about/,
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

import translate

ROOT = Path(__file__).resolve().parent
SITE = "https://esim.win"
SHOP = "https://esimgenius.ai"
REF = "?ref=PTCNMSOK"
CUR = ' aria-current="page"'
WORD = {"yes": "Yes", "maybe": "Check", "no": "No"}
BRAND_ORDER = ["apple", "samsung", "google", "other"]
BRAND_ANCHOR = {"apple": "apple", "samsung": "samsung", "google": "google", "other": "other"}
BRAND_SHORT = {"apple": "Apple", "samsung": "Samsung", "google": "Google", "other": "Other"}
HUBS = {"apple": "apple", "samsung": "samsung", "google": "google"}  # brand hub slugs: /phones/<slug>/
DATA_JSON = "/data/esim-win-phones.json"   # open list downloads (data/ also holds the source files,
DATA_CSV = "/data/esim-win-phones.csv"     # so data/phones.json is taken)
EMBED_URL = SITE + "/embed/checker"        # what other sites put in their iframe (Cloudflare serves
EMBED_FILE = "embed/checker.html"          # embed/checker.html at /embed/checker)
EMBED_H = 640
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
            # publish_at null = listed on /phones/ only, never built (not even in the review build)
            p["live"] = bool(p["slug"]) and bool(p["publish_at"]) and (review or p["publish_at"] <= today.isoformat())
            p["url"] = f"/phones/{p['slug']}/" if p["live"] else None
        self.line_by_slug = {p["slug"]: p for p in self.data["phones"] if p["slug"]}
        # Exact-model pages (kind "model", plan W2): live once their date has come AND their line page is live
        self.exact = self.data.get("exact", [])
        for x in self.exact:
            parent = self.line_by_slug.get(x["line"])
            x["live"] = bool(parent and parent["url"]) and (review or x["publish_at"] <= today.isoformat())
            x["url"] = f"/phones/{x['slug']}/" if x["live"] else None
        self.guides = load("guides.json")["guides"]
        self.codes = load("model-codes.json")
        for g in self.guides:
            g["live"] = review or g["publish_at"] <= today.isoformat()
            g["url"] = f"/guides/{g['slug']}/" if g["live"] else None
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
    def page(self, path, title, desc, body, current=None, jsonld=(), scripts=(), lastmod=None, noindex=False, css=()):
        canon = SITE + path
        nav = [("/phones/", "Phones"), ("/guides/", "Guides"), ("/data-calculator/", "Data calculator"), ("/about/", "About")]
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
<link rel="stylesheet" href="{self.assets['site.css']}">{"".join(f'<link rel="stylesheet" href="{self.assets[c]}">' for c in css)}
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
<nav aria-label="Site"><a href="/">Phone checker</a><a href="/phones/">eSIM phone list</a><a href="/guides/">Guides</a><a href="/data-calculator/">Data calculator</a><a href="/about/">About</a><a href="/methodology/">How we check</a><a href="/data/">Open data</a><a href="/embed/">Embed the checker</a><a href="/legal">Legal</a></nav>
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

    POPULAR = {"europe": "Europe", "turkey": "Turkey", "egypt": "Egypt"}
    # Pages first published in this window add no new link to the Turkey and Egypt pages
    # (a measurement on them ends 14 Dec); check.py FREEZE holds the same dates.
    FREEZE = ("2026-12-04", "2026-12-15")

    def popular_for(self, published):
        return ["europe"] if published and self.FREEZE[0] <= published < self.FREEZE[1] else None

    def partner(self, path, target="destinations", also=None):
        """One labelled partner box per page. Anchor text varies, mostly the brand name.
        also: slugs for the "Popular" line (default Europe, Turkey, Egypt; [] = no line). Guides
        published from 4 Dec give ["europe"]: no new links to the Turkey and Egypt pages before
        15 Dec (a measurement on those pages ends 14 Dec; see check.py)."""
        anchors = ["eSIM Genius", "Visit eSIM Genius", "See eSIM Genius destinations", "eSIM Genius travel eSIMs"]
        a = anchors[int(hashlib.md5(path.encode()).hexdigest(), 16) % len(anchors)]
        url = f"{SHOP}/{target}{REF}" if target else f"{SHOP}/{REF}"
        also = " · ".join(
            f'<a href="{SHOP}/{s}{REF}" rel="sponsored noopener">{self.POPULAR[s]}</a>'
            for s in (["europe", "turkey", "egypt"] if also is None else also)
        )
        return f"""<aside class="partner" aria-label="Partner link">
<span class="tag">Partner link</span>
<h2>Phone ready? Get a travel eSIM</h2>
<p>Our partner eSIM Genius sells data eSIMs for trips abroad. If you buy through this link, eSIM.win may earn a commission at no extra cost to you.</p>
<a class="btn" href="{url}" rel="sponsored noopener">{a}</a>
{f'<p class="also">Popular: {also}</p>' if also else ""}
</aside>"""

    def cite(self, ids):
        return "".join(f'<sup><a href="#src-{i}">[{self.src_index[i]}]</a></sup>' for i in ids)

    def source_list(self, ids, verdicts=True):
        self.src_index = {i: n + 1 for n, i in enumerate(ids)}
        items = "".join(
            f'<li id="src-{i}">[{n + 1}] <a href="{e(self.src[i]["url"])}" rel="noopener">{e(self.src[i]["title"])}</a>'
            + (f', read {nice_date(self.src[i]["read"])}' if self.src[i].get("read") else "") + "</li>"
            for n, i in enumerate(ids)
        )
        tail = ('<li>Verdicts: the eSIM compatibility list of our partner eSIM Genius, as explained in <a href="/methodology/">how we check</a>.</li>'
                if verdicts else "")
        return f'<h2>Sources</h2><ul class="sources">{items}{tail}</ul>'

    # ---- check steps (shared by the tool and the model pages) ------------- #
    def path_fact(self, brand):
        key = {"apple": "Settings → Cellular", "samsung": "Settings → Connections", "google": "Settings → Network"}.get(brand)
        for p in self.data["phones"]:
            for f in p["facts"]:
                if key and f["text"].startswith("To add an eSIM") and key in f["text"]:
                    return f
        return None

    def maker_info(self, p):
        """brand_info for a line: its maker's entry for a one-brand line of Other brands
        (p["maker"], e.g. "xiaomi"), else the brand's (apple, samsung, google)."""
        return self.data["brand_info"].get(p.get("maker") or p["brand"], {})

    def maker_steps(self, bi):
        """The 30-second check with the maker's own menu names (one-brand lines of Other brands)."""
        c = self.cite
        s = []
        if bi.get("eid"):
            s.append(f'<li>Look for the <b>EID</b>: {self.pathify(bi["eid"]["text"])}. If an EID is listed, the phone has eSIM.{c(bi["eid"]["sources"])}</li>')
        if bi.get("add"):
            lead = "No EID? Look for the eSIM option" if bi.get("eid") else "Look for the eSIM option"
            s.append(f'<li>{lead}: {self.pathify(bi["add"]["text"])}. If the option is there, the phone has eSIM.{c(bi["add"]["sources"])}</li>')
        if not s:
            s.append("<li>Find your model in the table above. Then open Settings and look for an option to add an eSIM in the "
                     "SIM or mobile network section. If there is one, the phone has eSIM.</li>")
        s.append("<li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li>")
        return '<ol class="steps">' + "".join(s) + "</ol>"

    def steps(self, brand, with_cites=True):
        c = (lambda ids: self.cite(ids)) if with_cites else (lambda ids: "")
        eid = {
            "apple": ('Settings → General → About', ' and scroll down', ["apple-eid"]),
            "samsung": ('Settings → About phone → Status', '', ["samsung-esim"]),
            "google": ('Settings → About phone → SIM status', '', ["google-ids"]),
        }.get(brand)
        if eid:
            s = [f'<li>Open <span class="path">{eid[0]}</span>{eid[1]}. If an <b>EID</b> is listed, the phone has eSIM.{c(eid[2])}</li>']
        else:
            s = ['<li>Look for an <b>EID</b> in Settings: on iPhone <span class="path">Settings → General → About</span>'
                 f'{c(["apple-eid"])}, on Samsung <span class="path">Settings → About phone → Status</span>{c(["samsung-esim"])}, '
                 f'on Pixel <span class="path">Settings → About phone → SIM status</span>{c(["google-ids"])}. '
                 'If an EID is listed, the phone has eSIM. <a href="/guides/find-eid/">Where to find the EID</a>.</li>']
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
    def model_index(self):
        """[model name, index into lines, note(, url of the model's own page or ""(, verdict))] for every row of the
        maker tables, so the checker can resolve an exact model name ("Galaxy S23 FE") to its line,
        and link the model's own page once it is live. The mainland China line is left out: its rows
        repeat the regular iPhone names. A row's check_note, if it has one, is what the checker shows in
        place of the longer note of the brand table (one shared sentence, so the home page stays light)."""
        idx = []
        for i, p in enumerate(self.data["phones"]):
            if p["slug"] == "iphone-mainland-china":
                continue
            # the page of a model, also under the page's own name ("Galaxy A17": both the 5G and the 4G phone)
            own = {k: x["url"] for x in self.exact_for(p) for k in (x["name"], x["row"])} if p["url"] else {}
            for m in p.get("models", []):
                idx.append([m["name"], i, m.get("check_note") or m.get("note", "")] + ([own[m["name"]]] if m["name"] in own else [""] if m.get("verdict") else [])
                           + ([m["verdict"]] if m.get("verdict") else []))
        return idx

    def home(self):
        reason = {
            "yes": "This model line supports eSIM in essentially all retail versions. Make sure it is carrier-unlocked.",
            "maybe": "eSIM depends on the exact version of this phone, for example where it was sold. The steps below tell you for sure.",
            "no": "This model line has no eSIM hardware. You'd need a physical SIM instead.",
            "brand": "Some models of this brand have eSIM and some don't, depending on the model and where it was sold. The steps below tell you for sure.",
            "se": "The first iPhone SE (2016) has no eSIM. The 2020 and 2022 models do. Add the year, for example “iPhone SE 2022”.",
            "unknown": "We can't place this model on our list, so we won't guess. The steps below tell you for sure.",
            "model_yes": "The maker's own pages list eSIM for this model. Make sure it is carrier-unlocked.",
            "model_no": "The maker lists no eSIM for this model. You'd need a physical SIM instead.",
        }
        lines = [
            {"line": p["line"], "verdict": p["verdict"], "name": p["name"], "url": p["url"],
             **({"reason": p["reason"]} if p.get("reason") else {})} for p in self.data["phones"]
        ]
        # Many rows share a note: each sentence is written once, a row holds its number (0 = no note)
        models = self.model_index()
        notes = list(dict.fromkeys([""] + [m[2] for m in models]))
        for m in models:
            m[2] = notes.index(m[2])
        D = {
            "lines": lines,
            "reason": reason,
            "checked": nice_date(self.checked),
            "steps": {b: self.steps(b, with_cites=False) for b in BRAND_ORDER},
            "models": models,
            "notes": notes,
            "codes": {c["stem"]: c["name"] for c in self.codes["samsung"]},
            "how": "/methodology/samsung-model-numbers/",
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
<div id="thisphone" class="tp" aria-live="polite" hidden></div>
<form class="check" role="search">
<label for="phone">Your phone</label>
<div class="field"><input id="phone" name="phone" type="text" inputmode="search" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="e.g. iPhone 13, Galaxy A54, Pixel 7a" maxlength="60"></div>
<p class="hint">Runs on this page. Nothing you type is sent anywhere.</p>
<ul class="tries" aria-label="Examples">{tries}</ul>
</form>
<div id="verdict" class="sim idle" aria-live="polite"><span class="word">Type a phone</span><p class="meta">The answer shows here as you type.</p></div>
<noscript><p class="note">The checker needs JavaScript. The <a href="/phones/">full eSIM phone list</a> works without it.</p></noscript>
<h2 id="test">Check it on the phone in 30 seconds</h2>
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
            hub = (f'<p class="hint"><a href="/phones/{HUBS[b]}/">Every {BRAND_SHORT[b]} model with model numbers</a></p>'
                   if b in HUBS else "")
            singles = [x for p in rows for x in self.exact_for(p)]
            one = ('<p class="singles"><span>One page per model</span>'
                   + "".join(f'<a href="{x["url"]}">{e(x["name"])}</a>' for x in singles) + "</p>") if singles else ""
            groups.append(f'<h2 id="{BRAND_ANCHOR[b]}">{e(self.data["brands"][b])}</h2>{hub}<ul class="models">{li}</ul>{one}')
        cr, ld = self.crumbs([("eSIM phones", "/phones/")])
        live = [p["publish_at"] for p in self.data["phones"] if p["url"]] + [x["publish_at"] for x in self.exact if x["url"]]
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
                  body, current="/phones/", jsonld=[ld], lastmod=lastmod, css=["phones.css"])

    # ----------------------------------------------------------------------- #
    # Model pages, version 2: verdict, model-by-model table, 30-second check,
    # use it abroad, known limits, questions, dated sources.
    # ----------------------------------------------------------------------- #
    ESIM_WORD = {"yes": ("Yes", "yes"), "no": ("No", "no"), "depends": ("Depends", "maybe"),
                 "unlisted": ("Not listed", "maybe"), "listed": ("Listed", "maybe")}

    def model_ids(self, p):
        """Every source id a line's page cites, in a stable order."""
        ids = list(p["sources"])
        bi = self.maker_info(p)
        groups = [p.get("models", [])] + [[x] for x in p["facts"]] + [p.get("limits", [])]
        groups += [bi.get("abroad", []), bi.get("limits", []),
                   [bi[k] for k in ("codes_note", "eid", "add", "dual", "store", "find", "first") if k in bi]]
        for g in groups:
            for x in g:
                ids += [s for s in x["sources"] if s not in ids]
        return ids

    def model_table(self, models, link=None):
        """The model-by-model table. Stacks into cards on narrow screens (see site.css)."""
        has_codes = any(m["codes"] for m in models)
        has_dual = any(m.get("dual") for m in models)
        head = "<th scope=\"col\">Model</th>" + ("<th scope=\"col\">Model numbers</th>" if has_codes else "") \
            + "<th scope=\"col\">eSIM</th>" + ("<th scope=\"col\">At once</th>" if has_dual else "")
        rows = []
        for m in models:
            nm = e(m["name"])
            if link and link.get(m["name"]):
                nm = f'<a href="{link[m["name"]]}">{nm}</a>'
            note = f'<small>{e(m["note"])}</small>' if m.get("note") else ""
            cells = f'<th scope="row" data-l="Model">{nm}{note}</th>'
            if has_codes:
                li = "".join(
                    ('<li class="x">' if cd.get("esim") == "no" and m["esim"] != "no" else "<li>") + f'<code>{e(cd["code"])}</code>'
                    + (f' {e(cd["region"])}' if cd["region"] else "")
                    + (' <b>no eSIM</b>' if cd.get("esim") == "no" and m["esim"] != "no" else "") + "</li>"
                    for cd in m["codes"])
                cells += f'<td data-l="Model numbers">' + (f'<ul class="codes">{li}</ul>' if li else '<span class="soon">Not published</span>') + "</td>"
            w, cls = self.ESIM_WORD[m["esim"]]
            cells += f'<td data-l="eSIM"><span class="pill {cls}">{w}</span></td>'
            if has_dual:
                cells += f'<td data-l="At once">{e(m["dual"]) if m.get("dual") else "<span class=soon>Not stated</span>"}</td>'
            rows.append(f"<tr>{cells}</tr>")
        return f'<div class="mt"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'

    def model(self, p):
        name = p["name"]
        plural = name.endswith("phones") or " and " in name
        art = "" if (name.split()[0] in ("a", "an", "other", "another") or name.endswith("phones")) else "the "
        q = f"{'Do' if plural else 'Does'} {art}{name} support eSIM?"
        Q = q[0].upper() + q[1:]
        v = p["verdict"]
        tail = {"yes": "Yes: model list and how to check", "maybe": "It depends: model list and how to check",
                "no": "No: model list and what it means"}[v]
        title = f"{Q} {tail}"
        if len(title) > 70:
            title = f"{Q} {tail.split(':')[0]}"
        brand = p["brand"]
        bi = self.maker_info(p)
        # A one-brand line of Other brands with the maker's own list: the page is that brand's list
        maker = bi.get("name") if p.get("maker") and p.get("models") else None
        if maker:
            Q = f"Which {maker} phones support eSIM?"
            title = f"{Q} Full model list"
            title = f"{title} | eSIM.win" if len(title) < 58 else title
        srcs = self.model_ids(p)
        # Sources the 30-second steps cite: the brand's EID page, or all three makers' for other brands
        # (a maker's own pages for a one-brand line: already in model_ids through brand_info)
        step_ids = [] if maker else {"apple": ["apple-eid"], "samsung": ["samsung-esim"], "google": ["google-ids"]}.get(
            brand, ["apple-eid", "samsung-esim", "google-ids"])
        srcs += [s for s in step_ids if s not in srcs]
        pf = self.path_fact(brand)
        if pf:
            srcs += [s for s in pf["sources"] if s not in srcs]
        sources_html = self.source_list(srcs)  # sets citation numbers
        verdict_text = {
            "yes": f"Yes. The {e(p['line'])} line supports eSIM in essentially all retail versions.",
            "maybe": f"It depends on the exact model and version. Some versions of {e(name)} have eSIM and some don't, so find yours in the table and test it with the steps below.",
            "no": f"No. The {e(p['line'])} line has no eSIM hardware.",
        }[v]
        models = p.get("models", [])
        if v == "yes" and any(m["esim"] != "yes" for m in models):
            # The maker's own pages limit eSIM on some models of a Yes line: say so next to the verdict.
            verdict_text = (f"Yes for most versions of the {e(p['line'])} line. The maker limits eSIM on some models "
                            "or regions: find yours in the table below.")
        if p.get("verdict_note"):
            verdict_text = e(p["verdict_note"])
        counts = {}
        for m in models:
            counts[m["esim"]] = counts.get(m["esim"], 0) + 1
        items = list(counts.items())
        if maker:  # yes first, no last
            items.sort(key=lambda kv: ["yes", "depends", "listed", "unlisted", "no"].index(kv[0]))
        summary = ", ".join(f"{n} {self.ESIM_WORD[k][0].lower()}" for k, n in items)
        cn = bi.get("codes_note")
        table_html = ""
        singles = self.exact_for(p)
        if models:
            msrc = list(dict.fromkeys(s for m in models for s in m["sources"]))
            table_html = (f'<h2 id="models">Model by model</h2><p class="hint">{len(models)} model{"s" if len(models) > 1 else ""}: {e(summary)}.{self.cite(msrc)}'
                          + (f" {e(cn['text'])}{self.cite([s for s in cn['sources'] if s not in msrc])}" if cn else "") + "</p>"
                          + self.model_table(models, link={k: x["url"] for x in singles for k in (x["name"], x["row"])}))
            if singles:
                table_html += ('<p class="singles"><span>One page per model</span>'
                               + "".join(f'<a href="{x["url"]}">{e(x["name"])}</a>' for x in singles) + "</p>")
        facts = [f for f in p["facts"] if not f["text"].startswith(("To add an eSIM", "The EID"))]
        abroad_html = ""
        if v != "no" and bi.get("abroad"):
            abroad_html = "<h2>Use it abroad</h2><ol class=\"steps\">" + "".join(
                f"<li>{self.pathify(x['text'])}{self.cite(x['sources'])}</li>" for x in bi["abroad"]) + "</ol>"
        limits = []
        if v != "no":
            limits = list(p.get("limits", [])) + [x for x in bi.get("limits", [])]
            seen = {x["text"] for x in limits}
            # With a model table, the per-model notes carry the line facts; the limits are the line's and the brand's.
            for f in ([] if models else facts):
                if any(w in f["text"] for w in ("region", "country", "China", "Hong Kong", "Japan", "not name", "does not", "isn't", "only")) \
                        and f["text"] not in seen and "Dual SIM works" not in f["text"]:
                    limits.append(f)
                    seen.add(f["text"])
        else:
            limits = facts
        limits_html = ("<h2>Known limits</h2><p class=\"hint\">Only what the maker's own pages say.</p><ul class=\"facts\">"
                       + "".join(f"<li>{e(x['text'])}{self.cite(x['sources'])}</li>" for x in limits) + "</ul>") if limits else ""
        # Questions: only answers a maker page or the verdict backs up
        faq = [(Q, verdict_text, [])]
        if bi.get("find") and models:
            faq.append((bi["find"].get("q", "How do I find which model I have?"), e(bi["find"]["text"]), bi["find"]["sources"]))
        if maker:
            if bi.get("eid"):
                chk = (f"Look for the EID: {e(bi['eid']['text'])}. If an EID is listed, the phone has eSIM.", bi["eid"]["sources"])
            elif bi.get("add"):
                chk = (f"Look for the eSIM option: {e(bi['add']['text'])}. If the option is there, the phone has eSIM.", bi["add"]["sources"])
            else:
                chk = (f"Find your model in the table, from {e(maker)}'s own pages. Then open Settings and look for an option "
                       "to add an eSIM in the SIM or mobile network section: if there is one, the phone has eSIM.", [])
            faq.append(("How do I check my exact phone for eSIM?",) + chk)
        else:
            faq.append(("How do I check my exact phone for eSIM?",
                        {"apple": "Open Settings → General → About and scroll down. If an EID is listed, the phone has eSIM.",
                         "samsung": "Open Settings → About phone → Status. If an EID is listed, the phone has eSIM.",
                         "google": "Open Settings → About phone → SIM status. If an EID is listed, the phone has eSIM."}.get(
                            brand, "Look for an EID in Settings → About phone. If an EID is listed, the phone has eSIM."),
                        {"apple": ["apple-eid"], "samsung": ["samsung-esim"], "google": ["google-ids"]}.get(brand, [])))
        if v != "no":
            if bi.get("dual"):
                faq.append(("Can I keep my home SIM and add a travel eSIM?", e(bi["dual"]["text"]), bi["dual"]["sources"]))
            if bi.get("store"):
                faq.append(("How many eSIMs can it hold?", e(bi["store"]["text"]), bi["store"]["sources"]))
            lock = [f for f in p["facts"] if "unlock" in f["text"]]
            faq.append(("Does the phone need to be unlocked?",
                        "Yes. A phone locked to one carrier can't use another provider's eSIM. "
                        + (" ".join(e(f["text"]) for f in lock) if lock else "If you got it from a carrier, ask them whether it is unlocked."),
                        sum((f["sources"] for f in lock), [])))
            dep = [m for m in models if m["esim"] != "yes" and m.get("note")]
            if v == "maybe" and dep and maker:
                # One sentence per note, all the models it applies to (a maker's own list)
                by = {}
                for m in dep:
                    by.setdefault(m["note"], []).append(m)
                parts = []
                for note, ms in by.items():
                    names = [x["name"] for x in ms]
                    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
                    parts.append(e(f"{who}: {note}"))
                faq.append(("Why does it depend on the version?", " ".join(parts),
                            list(dict.fromkeys(s for m in dep for s in m["sources"]))))
            elif v == "maybe" and dep:
                faq.append(("Why does it depend on the version?",
                            " ".join(e(f"{m['name']}: {m['note']}") for m in dep[:3]), sum((m["sources"] for m in dep[:3]), [])))
        else:
            if bi.get("first"):
                faq.append((bi["first"]["q"], e(bi["first"]["text"]), bi["first"]["sources"]))
            faq.append(("Can I still use a travel eSIM?",
                        "Not on this phone: an eSIM needs eSIM hardware. The usual alternatives are a physical SIM card or another phone that supports eSIM.", []))
        faq = faq[:6]
        faq_html = "<h2>Questions</h2>" + "".join(
            f"<details><summary>{e(q_)}</summary><p>{a}{self.cite(list(dict.fromkeys(s)))}</p></details>" for q_, a, s in faq)
        related = [x for x in sorted(self.data["phones"], key=lambda x: x["list_order"])
                   if x["brand"] == brand and x["url"] and x is not p]
        related.sort(key=lambda x: abs(x["list_order"] - p["list_order"]))
        rel_html = ""
        if related:
            rel_html = f"<h2>{'Other brands' if brand == 'other' else 'Related models'}</h2><ul class=\"models\">" + "".join(
                f'<li><a href="{x["url"]}">{e(x["line"])}</a><span class="pill {x["verdict"]}">{WORD[x["verdict"]]}</span></li>'
                for x in related[:4]) + "</ul>"
        hub = HUBS.get(brand)
        crumb_b = (self.data["brands"][brand], f"/phones/{hub}/" if hub else f"/phones/#{BRAND_ANCHOR[brand]}")
        cr, bl = self.crumbs([("eSIM phones", "/phones/"), crumb_b, (p["line"], p["url"])])
        target = {"apple": "", "samsung": "destinations", "google": "destinations", "other": "destinations"}[brand]
        hub_line = f' Every {BRAND_SHORT[brand]} model on one page: <a href="/phones/{hub}/">the full {BRAND_SHORT[brand]} table</a>.' if hub else ""
        body = f"""{cr}
<h1>{e(Q)}</h1>
<div class="sim" data-v="{v}">
<span class="word">{WORD[v]}</span>
<p class="line">{e(p['line'])}</p>
<p>{verdict_text}</p>
<p class="meta">Checked {nice_date(p['checked'])}{' · <a href="#models">model list</a>' if models else ''}</p>
</div>
{table_html}
<h2>Check {'yours' if plural else 'it'} in 30 seconds</h2>
{self.maker_steps(bi) if maker else self.steps(brand)}
{abroad_html}
{limits_html}
{faq_html}
{rel_html}
<p>Another phone? <a href="/">Use the checker</a> or see the <a href="/phones/">full list</a>.{hub_line}</p>
{self.partner(p['url'], target=target, also=self.popular_for(p["publish_at"]))}
{sources_html}"""
        strip = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(s))).strip()
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": strip(q_), "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q_, a, _ in faq]}
        nm = len(models)
        desc = {"yes": f"Yes, {name} {'support' if plural else 'supports'} eSIM. Model by model with model numbers, the 30-second test and use abroad. Checked {nice_date(p['checked'])}.",
                "maybe": f"{name}: eSIM depends on the version. Model-by-model list from the maker, a 30-second test and use abroad. Checked {nice_date(p['checked'])}.",
                "no": f"No, {name} {'have' if plural else 'has'} no eSIM. The models, what it means for travel, and how to confirm it. Checked {nice_date(p['checked'])}."}[v]
        if p.get("desc"):  # a line whose No/Yes needs a qualifier the generic sentence would get wrong
            desc = f"{p['desc']} Checked {nice_date(p['checked'])}."
        if maker:
            desc = (f"Which {maker} phones support eSIM? Model by model from {maker}'s own pages, a 30-second test on the "
                    f"phone and how to use a travel eSIM abroad. Checked {nice_date(p['checked'])}.")
        desc = desc[0].upper() + desc[1:]
        self.page(p["url"], title, desc, body, current="/phones/", jsonld=[bl, faq_ld],
                  lastmod=max([p["checked"], p["publish_at"] or p["checked"]] + [x["publish_at"] for x in singles]),
                  css=["phones.css"])

    # ----------------------------------------------------------------------- #
    # Exact-model pages (plan W2): one phone, URL /phones/<slug>/, the title is
    # the answer. Verdict word = the line's verdict (eSIM Genius list); every
    # other fact (model numbers, regions, SIM setup) from the maker's pages.
    # ----------------------------------------------------------------------- #
    EXACT_ESIM = {"yes": ("Yes", "yes"), "no": ("No", "no"), "listed": ("Listed", "yes"), "unlisted": ("Not listed", "maybe")}
    FIND_STEP = {
        "apple": ('Find your model number: open <span class="path">Settings → General → About</span> and tap the part number '
                  'next to Model Number. The model number, an A and four digits, appears. Find it in the table above.', ["apple-modelnum"]),
        "samsung": ('Find your model number: open <span class="path">Settings → About phone</span>. Samsung shows it there with the '
                    'IMEI and serial number; on older software, tap Status first. Compare it with the table above.', ["samsung-model"]),
        "google": ('Check which Pixel you have: open <span class="path">Settings → About phone</span> and scroll to Model.', ["google-model"]),
    }
    MAKER_NAME = {"apple": "Apple", "samsung": "Samsung", "google": "Google"}

    def exact_for(self, p):
        """Live exact-model pages of a line, in data order."""
        return [x for x in self.exact if x["line"] == p["slug"] and x["url"]]

    def exact_ids(self, x):
        """Every source id an exact-model page cites, in reading order."""
        p = self.line_by_slug[x["line"]]
        brand = p["brand"]
        bi = self.maker_info(p)
        ids = []

        def add(lst):
            ids.extend(s for s in lst if s not in ids)
        add(x["answer"]["sources"])
        for r in x["rows"]:
            add([c["source"] for c in r["codes"] if c.get("source")])
            add(r["sources"])
        for f in x["facts"]:
            add(f["sources"])
        if p.get("maker"):
            add(bi["look_step"]["sources"])
        else:
            add(self.FIND_STEP[brand][1])
            add({"apple": ["apple-eid"], "samsung": ["samsung-esim"], "google": ["google-ids"]}[brand])
        pf = self.path_fact(brand)
        if pf:
            add(pf["sources"])
        for s in bi.get("abroad", []) if (x.get("verdict") or p["verdict"]) != "no" else []:
            add(s["sources"])
        if x.get("abroad_note"):
            add(x["abroad_note"]["sources"])
        for f in x["faq"]:
            add(f["sources"])
        add([s for f in p["facts"] if "unlock" in f["text"] for s in f["sources"]])
        return ids

    def exact_faq(self, x):
        """The page's 4 questions: the answer, two from the data, the carrier lock."""
        p = self.line_by_slug[x["line"]]
        lock = [f for f in p["facts"] if "unlock" in f["text"]]
        return ([(f"Does the {x['name']} support eSIM?", e(x["answer"]["text"]), x["answer"]["sources"])]
                + [(f["q"], e(f["a"]), f["sources"]) for f in x["faq"]]
                + [("Does the phone need to be unlocked?",
                    "Yes. A phone locked to one carrier can't use another provider's eSIM. "
                    + (" ".join(e(f["text"]) for f in lock) if lock else "If you got it from a carrier, ask them whether it is unlocked."),
                    sum((f["sources"] for f in lock), []))])

    def exact_table(self, x):
        """Model numbers and regions. Samsung's list names regions, not model numbers, so its rows are
        regions with the model numbers read on Samsung's shop there; Apple and Google rows are model numbers.
        A one-brand line (Nothing, Honor, vivo) has rows by country of sale with the words of the maker's page for it;
        so has a Galaxy whose Samsung product pages were read country by country, with the model number sold there."""
        c = self.cite
        maker = self.exact_maker(x)
        if self.by_country(x):
            rows = []
            for r in x["rows"]:
                w, cls = self.EXACT_ESIM[r["esim"]]
                codes = '<ul class="codes">' + "".join(f'<li><code>{e(cd["code"])}</code></li>' for cd in r["codes"]) + "</ul>"
                rows.append(f'<tr><th scope="row" data-l="Sold in">{e(r["region"])}</th><td data-l="Model number">{codes}</td>'
                            f'<td data-l="eSIM"><span class="pill {cls}">{w}</span></td>'
                            f'<td data-l="Samsung says">{self.exact_says(r)}{c(self.row_ids(r))}</td></tr>')
            head = "".join(f'<th scope="col">{h}</th>' for h in ("Sold in", "Model number", "eSIM", "Samsung says"))
            return f'<div class="mt x1"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
        if maker:
            rows = []
            for r in x["rows"]:
                w, cls = self.EXACT_ESIM[r["esim"]]
                rows.append(f'<tr><th scope="row" data-l="Sold in">{e(r["region"])}</th><td data-l="eSIM"><span class="pill {cls}">{w}</span></td>'
                            f'<td data-l="{maker} says">{self.exact_says(r)}{c(r["sources"])}</td></tr>')
            head = f'<th scope="col">Sold in</th><th scope="col">eSIM</th><th scope="col">{maker} says</th>'
            return f'<div class="mt x1"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
        by_region = any(cd.get("page") for r in x["rows"] for cd in r["codes"])
        where = "Version" if self.line_by_slug[x["line"]]["brand"] == "google" else "Sold in"
        rows = []
        for r in x["rows"]:
            w, cls = self.EXACT_ESIM[r["esim"]]
            pill = f'<span class="pill {cls}">{w}</span>{c(r["sources"])}'
            if by_region:
                sub = f'<small>{e(r["model"])}</small>' if r.get("model") else ""
                codes = ('<ul class="codes">' + "".join(
                    f'<li><code>{e(cd["code"])}</code> {e(cd["page"])}{c([cd["source"]])}</li>' for cd in r["codes"]) + "</ul>"
                         if r["codes"] else f'<span class="soon">{e(r.get("codes_text", "Not checked"))}</span>')
                rows.append(f'<tr><th scope="row" data-l="Sold in">{e(r["region"])}{sub}</th>'
                            f'<td data-l="Model numbers">{codes}</td><td data-l="eSIM list">{pill}</td></tr>')
            else:
                code = " ".join(f'<code>{e(cd["code"])}</code>' for cd in r["codes"])
                reg = e(r["region"]) or '<span class="soon">No region given</span>'
                rows.append(f'<tr><th scope="row" data-l="Model number">{code}</th><td data-l="{where}">{reg}</td>'
                            f'<td data-l="eSIM">{pill}</td><td data-l="SIM">{e(r["sim"])}</td></tr>')
        if by_region:
            head = ('<th scope="col">Sold in</th><th scope="col">Model numbers on Samsung\'s shops</th>'
                    '<th scope="col">Samsung\'s eSIM list</th>')
        else:
            head = f'<th scope="col">Model number</th><th scope="col">{where}</th><th scope="col">eSIM</th><th scope="col">SIM</th>'
        return f'<div class="mt x1"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'

    def by_country(self, x):
        """A Samsung page whose rows are countries of sale, each with the SIM line of Samsung's product page there."""
        return self.line_by_slug[x["line"]]["brand"] == "samsung" and any(r.get("says") for r in x["rows"])

    @staticmethod
    def row_ids(r):
        """The sources of a table row: the pages behind the words, then those behind the model numbers."""
        return list(dict.fromkeys(r["sources"] + [cd["source"] for cd in r["codes"] if cd.get("source")]))

    def exact_says(self, r):
        """The maker's words, in quotation marks unless we translated them."""
        return f'{e(r["says"])} <span class="soon">· our translation</span>' if r.get("translated") else f'“{e(r["says"])}”'

    def exact_maker(self, x):
        """The maker's name for a model of a one-brand line of Other brands, else None."""
        p = self.line_by_slug[x["line"]]
        return self.maker_info(p).get("name") if p.get("maker") else None

    def exact_plate(self, x):
        """What to look for, at a glance: the model numbers (Apple, Google), the regions Samsung lists, or
        the countries of sale (a one-brand line)."""
        if self.by_country(x):
            # many countries: count them (source ids end in the country), name a lone country or a few exceptions
            chips = ""
            for k, words in (("yes", "eSIM"), ("listed", "on Samsung's eSIM list"), ("unlisted", "no eSIM listed")):
                rows = [r for r in x["rows"] if r["esim"] == k]
                n = len({s.rsplit("-", 1)[1] for r in rows for s in self.row_ids(r) if s.startswith("ss-")})
                labels = [r["region"] for r in rows] if n <= 3 else [f"{n} countries"]
                cls = ' class="x"' if k == "unlisted" else ""
                chips += "".join(f"<li{cls}>{e(g)}: {words}</li>" for g in labels)
            return f'<div class="plate"><span>eSIM by country of sale</span><ul>{chips}</ul></div>'
        if self.exact_maker(x):
            off = {"no": "no eSIM", "unlisted": "not listed"}
            chips = "".join(f'<li class="x">{e(r["region"])}: {off[r["esim"]]}</li>' if r["esim"] in off else f'<li>{e(r["region"])}</li>'
                            for r in x["rows"] if r["esim"] != "listed")
            return f'<div class="plate"><span>eSIM by country of sale</span><ul>{chips}</ul></div>'
        if any(cd.get("page") for r in x["rows"] for cd in r["codes"]):
            regs = [r["region"] for r in x["rows"] if r["esim"] == "listed"]
            if len(regs) == len(x["rows"]):  # listed everywhere: Samsung gives no region note
                regs = ["Every region, no region note"]
            lab = "On Samsung's eSIM list"
            chips = "".join(f"<li>{e(g)}</li>" for g in regs)
        else:
            lab = "Model numbers"
            chips = "".join(
                (f'<li class="x"><code>{e(cd["code"])}</code> no eSIM</li>' if r["esim"] == "no" else f'<li><code>{e(cd["code"])}</code></li>')
                for r in x["rows"] for cd in r["codes"])
        return f'<div class="plate"><span>{lab}</span><ul>{chips}</ul></div>'

    def exact_page(self, x):
        p = self.line_by_slug[x["line"]]
        brand = p["brand"]
        bi = self.maker_info(p)
        generic = self.exact_maker(x)  # one-brand line: by country of sale, the maker's own answer
        country = generic or self.by_country(x)  # rows are countries of sale
        maker = generic or self.MAKER_NAME[brand]
        v = x.get("verdict") or p["verdict"]
        name = x["name"]
        # The answer read country by country is the maker's, not the partner's list
        sources_html = self.source_list(self.exact_ids(x), verdicts=not country)  # sets citation numbers
        c = self.cite
        intro = {"apple": f"Apple's model numbers for the {e(name)}, where Apple says each is sold, and the SIM setup Apple gives.",
                 "google": f"Google's model codes for the {e(name)}, with the version label Google gives, and the SIM setup on its spec sheet.",
                 "samsung": f"Where Samsung's eSIM list names the {e(name)}, with the model numbers we read on Samsung's own shop in that region. "
                            "Samsung's list names regions, not model numbers.",
                 "other": f"What {maker}'s product page for each country, or its {bi.get('exact_where', 'support centre')}, says about eSIM on the {e(x.get('short', name))}. "
                          "The country is where the phone was sold, not where you use it."}[brand]
        if country and not generic:
            intro = (f"The SIM line on Samsung's product page for the {e(name)} in each country, with the model number sold there. "
                     "The country is where the phone was sold, not where you use it.")
            if any(r["esim"] == "listed" for r in x["rows"]):
                intro += " “Listed” means the product page gives no SIM details and the answer comes from Samsung's eSIM list."
        if country and any(r["esim"] == "unlisted" for r in x["rows"]):
            intro += (" “Not listed” means the page names the SIM cards and doesn't mention eSIM." if generic
                      else " “Not listed” means the SIM line names SIM cards and no eSIM.")
        facts = "".join(f"<li>{e(f['text'])}{c(f['sources'])}</li>" for f in x["facts"])
        if generic:
            steps = ('<ol class="steps">' + "".join(f'<li>{self.pathify(bi[k]["text"])}{c(bi[k]["sources"])}</li>' for k in ("find_step", "look_step"))
                     + "<li>Make sure the phone is carrier-unlocked. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them.</li></ol>")
        else:
            find, find_src = self.FIND_STEP[brand]
            steps = self.steps(brand)
            steps = steps.replace('<ol class="steps">', f'<ol class="steps"><li>{find}{c(find_src)}</li>', 1)
        abroad = "".join(f"<li>{self.pathify(s['text'])}{c(s['sources'])}</li>" for s in bi.get("abroad", []) if v != "no")
        note = x.get("abroad_note")
        abroad_html = (f'<h2>Use it abroad</h2><ol class="steps">{abroad}</ol>'
                       + (f'<p class="note">{e(note["text"])}{c(note["sources"])}</p>' if note else "")) if v != "no" else ""
        faq = self.exact_faq(x)
        faq_html = "<h2>Questions</h2>" + "".join(
            f"<details><summary>{e(q_)}</summary><p>{self.pathify_plain(a)}{c(list(dict.fromkeys(s)))}</p></details>" for q_, a, s in faq)
        sib = [y for y in self.exact if y["url"] and y is not x and self.line_by_slug[y["line"]]["brand"] == brand
               and (not generic or y["line"] == x["line"])]
        word_of = lambda y: y.get("verdict") or self.line_by_slug[y["line"]]["verdict"]
        sib.sort(key=lambda y: (y["line"] != x["line"], abs(self.line_by_slug[y["line"]]["list_order"] - p["list_order"])))
        more = "".join(f'<li><a href="{y["url"]}">{e(y["name"])}</a>'
                       f'<span class="pill {word_of(y)}">{WORD[word_of(y)]}</span></li>'
                       for y in sib[:6 if generic else 5])
        hub = HUBS.get(brand)
        cr, bl = self.crumbs([("eSIM phones", "/phones/"), (self.data["brands"][brand], f"/phones/{hub}/" if hub else f"/phones/#{BRAND_ANCHOR[brand]}"),
                              (p["line"], p["url"]), (name, x["url"])])
        body = f"""{cr}
<article class="exact">
<p class="eyebrow">One model · {maker} pages read {nice_date(x["checked"])}</p>
<h1>{e(x["title"])}</h1>
<div class="sim" data-v="{v}">
<span class="word">{WORD[v]}</span>
<p class="line">{e(name)}</p>
<p>{e(x["answer"]["text"])}{c(x["answer"]["sources"])}</p>
{self.exact_plate(x)}
<p class="meta">Checked {nice_date(x["checked"])} · {f'<a href="{p["url"]}">every {generic} phone</a>' if generic else "Samsung's answer, country by country" if country else f'verdict of the <a href="{p["url"]}">{e(p["line"])}</a> line'}</p>
</div>
<h2 id="codes">{"Country by country" if country else "Model numbers and regions"}</h2>
<p class="hint">{intro}</p>
{self.exact_table(x)}
<ul class="facts">{facts}</ul>
<h2>Check yours in 30 seconds</h2>
{steps}
{abroad_html}
{faq_html}
</article>
<h2>Other models</h2>
<p>{f'Every {generic} phone on one page: <a href="{p["url"]}">which {generic} phones support eSIM</a>.' if generic else f'The whole line, model by model: <a href="{p["url"]}">{e(p["line"])}</a>.'}{f' Every {BRAND_SHORT[brand]} model on one page: <a href="/phones/{hub}/">the full {BRAND_SHORT[brand]} table</a>.' if hub else ""}</p>
{f'<ul class="models">{more}</ul>' if more else ""}
<p>Another phone? <a href="/">Use the checker</a> or see the <a href="/phones/">full list</a>.</p>
{self.partner(x["url"], target="" if brand == "apple" else "destinations", also=self.popular_for(x["publish_at"]))}
{sources_html}"""
        strip = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(s))).strip()
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": strip(q_), "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q_, a, _ in faq]}
        title = x["title"]
        desc = (f"{title}. What {maker}'s own pages say country by country, and a 30-second check." if country else
                f"{title}. {maker}'s model numbers by region, a 30-second check on the phone, and use abroad.")
        self.page(x["url"], f"{title} | eSIM.win" if len(title) <= 55 else title, desc, body, current="/phones/",
                  jsonld=[bl, faq_ld], lastmod=max(x["checked"], x["publish_at"]), css=["phones.css"])

    def pathify_plain(self, escaped):
        """Wrap 'Settings → …' runs in an already escaped answer in the path style."""
        return re.sub(r"(Settings(?: → [A-Z][^→.,:]*?)+)(?=[.,:]| \(|, then| and(?![^.,:]*→)|$)", r'<span class="path">\1</span>', escaped)

    def pathify(self, text):
        """Wrap 'Settings → … → …' runs in the path style."""
        t = e(text)
        # " and" ends a path only when no further "→" follows before the next stop, so a menu
        # name such as "Detailed info and specs" (Xiaomi) stays inside the path.
        return re.sub(r"(Settings(?: → [A-Z][^→.,:]*?)+)(?=[.,:]| \(|, then| and(?![^.,:]*→)|$)", r'<span class="path">\1</span>', t)

    # ----------------------------------------------------------------------- #
    def brand_hub(self, brand):
        slug = HUBS[brand]
        bi = self.data["brand_info"][brand]
        lines = sorted((p for p in self.data["phones"] if p["brand"] == brand and p.get("models")), key=lambda p: p["list_order"])
        if brand == "apple":
            lines = [p for p in lines if p["slug"] != "iphone-mainland-china"]
        models, link = [], {}
        singles = {}
        for p in lines:
            singles.update({x["row"]: x for x in self.exact_for(p)})
            for m in p["models"]:
                models.append(m)
                if m["name"] in singles and singles[m["name"]]["line"] == p["slug"]:
                    link[m["name"]] = singles[m["name"]]["url"]  # the model's own page
                elif p["url"]:
                    link[m["name"]] = p["url"]
        ids = []
        for m in models:
            ids += [s for s in m["sources"] if s not in ids]
        for x in [bi["codes_note"], bi["dual"], bi["find"]] + bi["limits"]:
            ids += [s for s in x["sources"] if s not in ids]
        pf = self.path_fact(brand)
        for x in (["apple-eid"] if brand == "apple" else []) + (pf["sources"] if pf else []):
            if x not in ids:
                ids.append(x)
        sources_html = self.source_list(ids)
        n = len(models)
        yes = sum(1 for m in models if m["esim"] == "yes")
        short = BRAND_SHORT[brand]
        checked = max(p["checked"] for p in lines)   # this brand's own pages, not the newest check on the site
        title = {"apple": "Which iPhones support eSIM? Full list with model numbers",
                 "samsung": "Which Samsung Galaxy phones support eSIM? Full list",
                 "google": "Which Pixel phones support eSIM? Full list with model codes"}[brand]
        h1 = title.split("?")[0] + "?"
        cn = bi["codes_note"]
        line_links = " · ".join(f'<a href="{p["url"]}">{e(p["line"])}</a>' for p in lines if p["url"])
        # The count says what each maker's rows really say: an iPhone row can be "yes" and still hold a China version without eSIM.
        part = sum(1 for m in models if m["esim"] == "yes" and any(c.get("esim") == "no" for c in m["codes"]))
        dep = sum(1 for m in models if m["esim"] in ("depends", "listed"))
        none = n - yes - dep
        count = {"apple": f"{yes} of the {n} iPhones in the table have eSIM. {part} of those also exist in a version without it, sold in China mainland and often in Hong Kong and Macao: the table marks its model number “no eSIM”. The other {none} have no eSIM in any version.",
                 "samsung": f"{yes} of the {n} Galaxy entries in the table are on Samsung's eSIM list with no region limit we know of, {dep} have eSIM only in the versions sold in certain countries, and {none} are not on the list. Samsung adds that eSIM can depend on the country the phone comes from.",
                 "google": f"{yes} of the {n} Pixel phones in the table support eSIM in every version listed. {dep} older ones depend on where or from which carrier the phone was bought, and {none} have no eSIM."}[brand]
        faq = [(h1, count, []),
               (bi["find"].get("q", "How do I find which model I have?"), e(bi["find"]["text"]), bi["find"]["sources"]),
               ("Can I keep my home SIM and add a travel eSIM?", e(bi["dual"]["text"]), bi["dual"]["sources"]),
               ("Does the phone need to be unlocked?", "Yes. A phone locked to one carrier can't use another provider's eSIM. If you got it from a carrier, ask them whether it is unlocked.", [])]
        cr, bl = self.crumbs([("eSIM phones", "/phones/"), (self.data["brands"][brand], f"/phones/{slug}/")])
        body = f"""{cr}
<p class="eyebrow">Checked {nice_date(checked)} · {n} models</p>
<h1>{e(h1)}</h1>
<p class="lede">Every {short} model we track, with the maker's model numbers and whether it has eSIM. Find yours, then confirm on the phone in 30 seconds.</p>
<p class="hint">{e(cn["text"])}{self.cite(list(dict.fromkeys(cn["sources"] + [s for m in models for s in m["sources"]])))}</p>
{self.model_table(models, link=link)}
<h2>Check yours in 30 seconds</h2>
{self.steps(brand)}
<h2>Known limits</h2>
<ul class="facts">{"".join(f"<li>{e(x['text'])}{self.cite(x['sources'])}</li>" for x in bi["limits"])}</ul>
<h2>Questions</h2>
{"".join(f"<details><summary>{e(q_)}</summary><p>{a}{self.cite(s)}</p></details>" for q_, a, s in faq)}
{f'<h2>Model pages</h2><p>{line_links}</p>' if line_links else ''}
{('<p class="singles"><span>One page per model</span>' + "".join(f'<a href="{x["url"]}">{e(x["name"])}</a>' for x in singles.values()) + '</p>') if singles else ''}
<p>Another phone? <a href="/">Use the checker</a> or see the <a href="/phones/">full list</a>.</p>
{self.partner(f"/phones/{slug}/", target="" if brand == "apple" else "destinations")}
{sources_html}"""
        strip = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(s))).strip()
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": strip(q_), "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q_, a, _ in faq]}
        self.page(f"/phones/{slug}/", f"{title} | eSIM.win" if len(title) < 58 else title,
                  f"Every {short} phone with its eSIM support, model by model{' and model number' if brand != 'samsung' else ''}, from the maker's own pages. Checked {nice_date(checked)}.",
                  body, current="/phones/", jsonld=[bl, faq_ld], lastmod=max([checked, self.site.get("hubs_updated", "")] + [x["publish_at"] for x in singles.values()]),
                  css=["phones.css"])

    # ----------------------------------------------------------------------- #
    # Guides (W3): /guides/<slug>/ and the hub /guides/. Text and sources in
    # data/guides.json; every step cites a maker page from data/phones.json.
    # ----------------------------------------------------------------------- #
    MAKER = {"apple": ("Apple", "Menus as Apple names them"), "samsung": ("Samsung", "Menus as Samsung names them"),
             "google": ("Google", "Menus as Google names them"), "microsoft": ("Microsoft", "Menus as Microsoft names them"),
             "other": ("Other", "No maker menus published here")}

    def fmt(self, text):
        """**label** = on-screen label, [text](/path) = internal link, 'Settings → …' = menu path."""
        t = e(text, quote=False)
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        live = {g["url"] for g in self.guides if g["url"]}
        # A link to a guide that is not published yet stays plain text until its date.
        t = re.sub(r"\[([^\]]+)\]\((/[^)\s]*)\)",
                   lambda m: m.group(1) if m.group(2).startswith("/guides/") and m.group(2) not in live
                   else f'<a href="{m.group(2)}">{m.group(1)}</a>', t)
        return re.sub(r"(Settings(?: → (?:[A-Z]|eSIM)[^→.,:<(]*?)+)(?=[.,:)]| \(|, then| and| or|$)", r'<span class="path">\1</span>', t)

    @staticmethod
    def plain(text):
        t = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
        return re.sub(r"\[([^\]]+)\]\((/[^)\s]*)\)", r"\1", t)

    def guide_ids(self, g):
        ids = []
        items = [g["short"]] + [x for s in g["sections"] for x in s["steps"] + s["notes"]] + g["faq"]
        for x in items:
            ids += [i for i in x["s"] if i not in ids]
        return ids

    def guide(self, g):
        sources_html = self.source_list(self.guide_ids(g), verdicts=False)  # sets citation numbers
        c = lambda x: self.cite(list(dict.fromkeys(x["s"])))
        jump = [(s["id"], s.get("jump") or (self.MAKER[s["brand"]][0] if s["brand"] in ("apple", "samsung", "google", "microsoft") else s["h2"]))
                for s in g["sections"] if s["brand"]]
        what = "device" if any(s.get("jump") for s in g["sections"]) else "phone"
        jump_html = (f'<nav class="jump" aria-label="Jump to your {what}"><span>Jump to</span>'
                     + "".join(f'<a href="#{i}">{e(n)}</a>' for i, n in jump) + "</nav>") if len(jump) > 1 else ""
        secs = []
        for s in g["sections"]:
            steps = ('<ol class="steps">' + "".join(f"<li>{self.fmt(x['t'])}{c(x)}</li>" for x in s["steps"]) + "</ol>") if s["steps"] else ""
            notes = ('<ul class="facts">' + "".join(f"<li>{self.fmt(x['t'])}{c(x)}</li>" for x in s["notes"]) + "</ul>") if s["notes"] else ""
            if s["brand"]:
                tag = self.MAKER[s["brand"]][1]
                secs.append(f'<section class="maker" id="{s["id"]}" aria-labelledby="h-{s["id"]}"><p class="mtag">{e(tag)}</p>'
                            f'<h2 id="h-{s["id"]}">{e(s["h2"])}</h2>{steps}{notes}</section>')
            else:
                secs.append(f'<h2 id="{s["id"]}">{e(s["h2"])}</h2>{steps}{notes}')
        faq_html = "<h2>Questions</h2>" + "".join(
            f"<details><summary>{e(f['q'])}</summary><p>{self.fmt(f['a'])}{c(f)}</p></details>" for f in g["faq"])
        others = [x for x in self.guides if x["url"] and x is not g]
        more = ("<h2>More guides</h2><ul class=\"models\">" + "".join(
            f'<li><a href="{x["url"]}">{e(x["h1"])}</a></li>' for x in others) + "</ul>") if others else ""
        cr, bl = self.crumbs([("Guides", "/guides/"), (g["h1"], g["url"])])
        updated = max(g["checked"], g["publish_at"])
        body = f"""{cr}
<article class="guide">
<p class="eyebrow">Guide · {nice_date(g["publish_at"])} · maker pages read {nice_date(g["checked"])}</p>
<h1>{e(g["h1"])}</h1>
<p class="lede">{self.fmt(g["lede"])}</p>
<div class="short"><p class="mtag">In short</p><p>{self.fmt(g["short"]["t"])}{c(g["short"])}</p></div>
{jump_html}
{"".join(secs)}
{faq_html}
</article>
{more}
<p>Is your phone on the list? <a href="/">Use the eSIM checker</a> or see <a href="/phones/">every eSIM phone</a>.</p>
{self.partner(g["url"], also=g.get("partner_also"))}
{sources_html}"""
        strip = lambda s: re.sub(r"\s+", " ", self.plain(s)).strip()
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": strip(f["q"]), "acceptedAnswer": {"@type": "Answer", "text": strip(f["a"])}} for f in g["faq"]]}
        art_ld = {"@context": "https://schema.org", "@type": "Article", "headline": g["h1"], "description": g["desc"],
                  "datePublished": g["publish_at"], "dateModified": updated, "url": SITE + g["url"],
                  "mainEntityOfPage": SITE + g["url"], "image": SITE + "/favicon-512.png",
                  "author": {"@type": "Organization", "name": "eSIM.win", "url": SITE + "/"},
                  "publisher": {"@type": "Organization", "name": "Arty Digital Ltd", "url": SITE + "/",
                                "logo": {"@type": "ImageObject", "url": SITE + "/favicon-512.png"}},
                  "citation": [self.src[i]["url"] for i in self.guide_ids(g)]}
        self.page(g["url"], g["title"], g["desc"], body, current="/guides/", jsonld=[bl, art_ld, faq_ld],
                  lastmod=updated, css=["guides.css"])

    def guides_hub(self):
        live = [g for g in self.guides if g["url"]]
        cr, bl = self.crumbs([("Guides", "/guides/")])
        cards = "".join(
            f'<li><a href="{g["url"]}"><b>{e(g["h1"])}</b><span>{e(g["desc"])}</span>'
            f'<small>{nice_date(g["publish_at"])}</small></a></li>' for g in sorted(live, key=lambda g: g["publish_at"]))
        body = f"""{cr}
<p class="eyebrow">{len(live)} guide{"s" if len(live) != 1 else ""} · steps from the phone makers' own pages</p>
<h1>eSIM guides</h1>
<p class="lede">Short how-tos for the phone side of a travel eSIM: does the phone take one, is it locked, what to do when setup stalls, and how it runs next to your home SIM. Each step uses the menu names the makers print, with the page we read.</p>
<ul class="glist">{cards}</ul>
<p>Looking for one phone? <a href="/">Use the eSIM checker</a> or see <a href="/phones/">every eSIM phone</a>.</p>
{self.partner("/guides/")}"""
        items = {"@context": "https://schema.org", "@type": "ItemList", "name": "eSIM guides", "itemListElement": [
            {"@type": "ListItem", "position": n + 1, "url": SITE + g["url"], "name": g["h1"]}
            for n, g in enumerate(sorted(live, key=lambda g: g["publish_at"]))]}
        lastmod = max([self.site["content_updated"]] + [max(g["checked"], g["publish_at"]) for g in live])
        self.page("/guides/", "eSIM guides: EID, carrier lock, setup, dual SIM | eSIM.win",
                  "How-tos for the phone side of a travel eSIM: find the EID, check a carrier lock, fix setup errors, use two lines and move an eSIM, with the makers' menu names.",
                  body, current="/guides/", jsonld=[bl, items], lastmod=lastmod, css=["guides.css"])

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
    # Embeddable checker (W4): /embed/ explains it and gives the code; the frame
    # itself is embed/checker.html (served at /embed/checker). Same checker.js and
    # the same verdict data as the home page. No cookies, no trackers, no partner
    # link inside the frame; every link in it opens eSIM.win in a new tab.
    # ----------------------------------------------------------------------- #
    def theme_css(self):
        """html[data-theme=light|dark] overrides, copied from the colour tokens in site.css,
        so a site can pin the frame to its own light or dark look."""
        css = (ROOT / "src/site.css").read_text(encoding="utf-8")
        dark = re.search(r"@media \(prefers-color-scheme:dark\)\{:root\{(.*?)\}\}", css, flags=re.S).group(1)
        names = re.findall(r"(--[a-z-]+):", dark)
        root = re.search(r":root\{(.*?)\}", css, flags=re.S).group(1)
        light = "".join(f"{n}:{v.strip()};" for n, v in re.findall(r"(--[a-z-]+):([^;]+);", root) if n in names)
        darkv = "".join(f"{n}:{v.strip()};" for n, v in re.findall(r"(--[a-z-]+):([^;]+);", dark))
        return f"html[data-theme=light]{{color-scheme:light;{light}}}\nhtml[data-theme=dark]{{color-scheme:dark;{darkv}}}\n"

    def snippet(self):
        """The code other sites paste. embed-page.js only swaps its src for a colour choice."""
        return (f'<iframe src="{EMBED_URL}" title="eSIM phone checker by eSIM.win" width="100%" height="{EMBED_H}" '
                'loading="lazy" sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox" '
                'style="border:0;border-radius:14px;max-width:640px"></iframe>')

    def embed_frame(self):
        tries = "".join(f'<li><button type="button" data-try="{t}">{t}</button></li>' for t in ["iPhone 13", "Galaxy A54", "Pixel 7a"])
        doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>eSIM phone checker | eSIM.win</title>
<meta name="description" content="Does this phone support eSIM? Type a phone model and get the answer, the reason and a 30-second test. A free checker by eSIM.win for any website.">
<link rel="canonical" href="{SITE}/embed/checker">
<meta name="robots" content="noindex,indexifembedded">
<meta property="og:title" content="eSIM phone checker | eSIM.win">
<base target="_blank">
<script src="{self.assets['embed-frame.js']}"></script>
<link rel="stylesheet" href="{self.assets['site.css']}"><link rel="stylesheet" href="{self.assets['embed.css']}">
</head>
<body>
<main class="w">
<h1>Does my phone support eSIM?</h1>
<form class="check" role="search">
<label class="vh" for="phone">Your phone</label>
<div class="field"><input id="phone" name="phone" type="text" inputmode="search" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Type a phone, e.g. iPhone 13" maxlength="60"></div>
<ul class="tries" aria-label="Examples">{tries}</ul>
</form>
<div id="verdict" class="sim idle" aria-live="polite"><span class="word">Type a phone</span><p class="meta">The answer shows here as you type.</p></div>
<noscript><p class="note">This checker needs JavaScript. The <a href="{SITE}/phones/">full eSIM phone list</a> works without it.</p></noscript>
<details class="wsteps"><summary>Check it on the phone in 30 seconds</summary><div id="steps">{self.steps("other", with_cites=False)}</div></details>
<p class="credit"><span>Phone check by <a href="{SITE}/">eSIM.win</a></span><span>List checked {nice_date(self.checked)} · nothing you type is sent</span></p>
</main>
<script src="{self.assets['checker.js']}" defer></script>
</body>
</html>
"""
        self.write(EMBED_FILE, doc)

    def embed_page(self):
        self.embed_frame()
        cr, bl = self.crumbs([("Embed the checker", "/embed/")])
        themes = [("", "Match the reader's device"), ("light", "Always light"), ("dark", "Always dark")]
        radios = "".join(
            f'<label><input type="radio" name="theme" value="{v}"{" checked" if not v else ""}> {t}</label>' for v, t in themes)
        body = f"""{cr}
<p class="eyebrow">Free for any website · no cookies · no sign-up</p>
<h1>Put the eSIM phone checker on your site</h1>
<p class="lede">Your readers type their phone and get the same answer as on eSIM.win: yes, check your version, or no, with the reason and a 30-second test on the phone itself.</p>
<div class="demo"><p class="eyebrow">Live preview</p>
<iframe id="demo" src="/{EMBED_FILE}" title="eSIM phone checker by eSIM.win" width="100%" height="{EMBED_H}" loading="lazy" sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox"></iframe></div>
<h2 id="code">Copy the code</h2>
<fieldset class="theme"><legend>Colours</legend>{radios}</fieldset>
<div class="snip"><pre><code id="snippet" data-base="{EMBED_URL}">{e(self.snippet())}</code></pre>
<button type="button" id="copy" class="btn">Copy code</button><span id="copied" class="hint" role="status"></span></div>
<p class="hint">Paste it where the checker should go, in your editor's HTML view or an HTML block. Change <code>height="{EMBED_H}"</code> to suit your page: if an answer is longer, the frame scrolls.</p>
<h2>What your readers get</h2>
<ul class="facts">
<li>The same verdicts as this site, with the reason and the 30-second test from the phone makers' own pages.</li>
<li>An up-to-date list: when we update eSIM.win, the checker on your page updates too. Nothing to maintain.</li>
<li>No cookies, no trackers, no ads. What a reader types stays in their browser.</li>
<li>Links inside the frame, such as the full answer for a phone, open eSIM.win in a new tab.</li>
</ul>
<h2>The few rules</h2>
<ul class="facts">
<li>Free, on personal and commercial sites alike.</li>
<li>Keep the line “Phone check by eSIM.win” visible: it is part of the frame.</li>
<li>The frame runs sandboxed: it can't read or change anything on your page.</li>
</ul>
<h2>Prefer the list itself?</h2>
<p>The <a href="/data/">open eSIM phone list</a> has every verdict as CSV or JSON, free to reuse under {LICENCE[0]} with a credit link. Where the answers come from: <a href="/methodology/">how we check</a>.</p>"""
        self.page("/embed/", "Free eSIM phone checker for your website: embed code | eSIM.win",
                  "Add a free eSIM phone checker to your site with one line of code. Same verdicts as eSIM.win, no cookies, no trackers, no sign-up.",
                  body, jsonld=[bl], scripts=["embed-page.js"], css=["embed.css"])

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
<p>This site sets no cookies of its own and loads no analytics, ad pixels or outside fonts. The phone checker and the data calculator run in your browser: what you type is not sent anywhere. On an Android phone, the checker may read the model name your browser reports, to offer “Check this phone”; that also stays on the phone (<a href="/methodology/#this-phone">how it works</a>). The <a href="/embed/">embeddable checker</a> works the same way on other sites.</p>
<h2>Where the answers come from</h2>
<p>See <a href="/methodology/">how we check</a>.</p>"""
        self.page("/about/", "About eSIM.win: who runs it and how it makes money",
                  "eSIM.win is run by Arty Digital Ltd and is an affiliate partner of eSIM Genius. No cookies, no trackers.",
                  body, current="/about/", jsonld=[ld])

    def methodology(self):
        cr, ld = self.crumbs([("How we check", "/methodology/")])
        # The product pages read country by country are too many to list here: one line per maker
        by_country = {"ss-": "Samsung", "honor-spec-": "Honor", "vivo-spec-": "vivo"}
        srcs = "".join(f'<li><a href="{e(s["url"])}" rel="noopener">{e(s["title"])}</a></li>'
                       for i, s in self.src.items() if not i.startswith(tuple(by_country)))
        for name in by_country.values():
            srcs += f"<li>{name}'s own product pages, one per phone and country, each linked on the page of its phone.</li>"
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
<p>Every other fact on a phone page (regional versions, how many eSIMs, menu names) comes from the phone maker's own support and product pages, and each page links its sources. If a maker doesn't say it, we leave it out. When a maker's page and the list differ, we show what the maker says next to the verdict. A page about one exact Nothing, CMF, Honor or vivo phone gives the maker's own answer, country by country. “Not listed” there means the maker's page for that country lists the SIM cards and doesn't mention eSIM.</p>
<h2>How often we recheck</h2>
<p>Each phone page shows the date it was checked. We recheck the list and the maker pages when a new flagship ships.</p>
{self.this_phone_section()}
<h2>Found a mistake?</h2>
<p>Tell us the phone model, the country it was bought in, and what you see in Settings. To report it, {self.contact_line()}.</p>
<h2>Maker pages we use</h2>
<ul class="sources">{srcs}</ul>"""
        self.page("/methodology/", "How we check eSIM compatibility | eSIM.win",
                  "Where eSIM.win's phone verdicts come from, which maker pages back each fact, and how often they are rechecked.",
                  body, jsonld=[ld])
        self.samsung_codes_page()

    def this_phone_section(self):
        """How "Check this phone" on the home page reads the model. The Samsung table is its own page."""
        n = len(self.codes["samsung"])
        return f"""<h2 id="this-phone">“Check this phone”: how we read the model</h2>
<p>On an Android phone, the home page asks the browser which model it is running on, using the browser's own model hint or, in older browsers, its User-Agent text. This happens on the phone: nothing is sent to us or anyone else. Many browsers share no model at all; then you type it.</p>
<p>A Google Pixel reports its name, for example “Pixel 7a”, and we look it up like a typed name. A Samsung Galaxy reports a model number, for example SM-A546B. We match the first letter and three digits after “SM-” with the phone name Samsung gives them on its own shop pages: <a href="/methodology/samsung-model-numbers/">the {n} Samsung model numbers we read</a>, each with its Samsung page. You can also type a model number into the checker. iPhones don't tell websites their model, so on an iPhone we show the 30-second test instead.</p>"""

    def samsung_codes_page(self):
        """The Samsung model numbers behind "Check this phone", one Samsung page per row (noindex: a source list)."""
        codes = sorted(self.codes["samsung"], key=lambda c: (c["stem"][0], c["stem"]))
        reads = sorted({c["read"] for c in codes})
        when = nice_date(reads[0]) if len(reads) == 1 else f"{nice_date(reads[0])} to {nice_date(reads[-1])}"
        rows = "".join(
            f'<tr><th scope="row" data-l="Model number"><code>SM-{e(c["stem"])}…</code></th><td data-l="Phone">{e(c["name"])}</td>'
            f'<td data-l="Samsung page"><a href="{e(c["url"])}" rel="noopener">{e(c["page"])}</a></td></tr>' for c in codes)
        cr, bl = self.crumbs([("How we check", "/methodology/"), ("Samsung model numbers", "/methodology/samsung-model-numbers/")])
        body = f"""{cr}
<p class="eyebrow">{len(codes)} model numbers · Samsung pages read {when}</p>
<h1>Samsung model numbers we read</h1>
<p class="lede">A Galaxy phone tells the browser its model number, such as SM-A546B, not its name. These are the numbers “Check this phone” and the checker recognise, each paired with the name on one of Samsung's own shop pages.</p>
<p>We match the first letter and three digits after “SM-”. A version sold in another country can end in other letters (for example SM-A546U); we read it as the same phone. Samsung's pages don't say that in words, so the 30-second test on the phone stays the final check. To get a verdict, <a href="/">type the model number into the checker</a>.</p>
<div class="mt"><table><thead><tr><th scope="col">Model number</th><th scope="col">Phone</th><th scope="col">Samsung page</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="note">Not here: phones whose model number we found on no live Samsung page, for example the first Galaxy Fold (2019). See <a href="/methodology/">how we check</a>.</p>"""
        self.page("/methodology/samsung-model-numbers/", "Samsung model numbers we read (SM-…) | eSIM.win",
                  "The Samsung Galaxy model numbers the eSIM.win checker recognises, each paired with the phone name on Samsung's own shop page.",
                  body, jsonld=[bl], noindex=True, css=["phones.css"])

    def legal(self):
        c = self.site.get("contact_email") or ""
        contact = f'<a href="mailto:{e(c)}">{e(c)}</a>' if c else "the contact address that will be published on this page"
        body = f"""<h1>Legal</h1>
<p class="eyebrow">Last updated {nice_date(self.site["legal_updated"])}</p>
<p>eSIM.win is operated by Arty Digital Ltd, 9B Amtel Building, 148 Des Voeux Road, Central, Hong Kong.</p>
<p><a href="#privacy">Privacy</a> · <a href="#terms">Terms</a> · <a href="#affiliate">Affiliate disclosure</a> · <a href="#cookies">Cookies</a></p>
<h2 id="privacy">Privacy</h2>
<p>We don't ask for your name, email or payment details, and we don't run analytics or ad pixels. The phone checker and data calculator run in your browser; nothing you type is sent to us. On Android, the checker may read the phone model your browser reports, to offer “Check this phone”; it is used on the phone only and not sent to us. The same applies to the checker when another site embeds it.</p>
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
        for f in p["facts"] + p.get("limits", []) + p.get("models", []):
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
1. Look for an EID in Settings: iPhone Settings → General → About; Samsung Settings → About phone → Status; Pixel Settings → About phone → SIM status. If an EID is listed, the phone has eSIM.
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
                for f in p.get("limits", []):
                    lines.append(f"- {f['text']} " + "".join(f"[{num[s]}]" for s in f["sources"]))
                if p.get("models"):
                    lines.append("Models (name | model numbers | eSIM | at once):")
                    for m in p["models"]:
                        cs = "; ".join(c["code"] + (f" ({c['region']})" if c["region"] else "") + (" no eSIM" if c.get("esim") == "no" and m["esim"] != "no" else "")
                                       for c in m["codes"]) or "-"
                        lines.append(f"- {m['name']} | {cs} | {self.ESIM_WORD[m['esim']][0]} | {m.get('dual') or '-'}"
                                     + (f" | {m['note']}" if m.get("note") else "") + " " + "".join(f"[{num[s]}]" for s in m["sources"]))
                if ids:
                    lines.append("Sources:")
                    lines += [f"[{num[i]}] {self.src[i]['title']}: {self.src[i]['url']}" + (f" (read {self.src[i]['read']})" if self.src[i].get("read") else "") for i in ids]
                out.append("\n".join(lines) + "\n")
        if self.exact_text():
            out.append(self.exact_text())
        out.append(self.guides_text())
        out.append(f"""## Travel data calculator ({SITE}/data-calculator/)
Rates used: web browsing 15 MB an hour, a photo upload 5 MB, an email with attachment 300 KB (AT&T Data Calculator, https://www.att.com/support/pages/data-calculator/); video calls about 540 MB an hour and internet voice calls about 72 MB an hour (Zoom system requirements, https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0060748); video streaming up to 0.3, 0.7, 1 or 3 GB an hour by quality (Netflix Help Center, https://help.netflix.com/en/node/87).

## Downloads
- {SITE}{DATA_CSV}
- {SITE}{DATA_JSON}
""")
        self.write("llms-full.txt", "\n".join(out))

    def exact_text(self):
        xs = [x for x in self.exact if x["url"]]
        if not xs:
            return ""
        out = ["## Single models\n"]
        for x in xs:
            p = self.line_by_slug[x["line"]]
            ids = self.exact_ids(x)
            num = {i: n + 1 for n, i in enumerate(ids)}
            ref = lambda s_: " " + "".join(f"[{num[i]}]" for i in s_) if s_ else ""
            maker = self.exact_maker(x)
            L = [f"### {x['name']}", f"Page: {SITE}{x['url']}. "
                 + (f"Verdict: {WORD[x['verdict']]}." if x.get("verdict") else f"Verdict of the {p['line']} line: {WORD[p['verdict']]}.") + f" Checked {x['checked']}.",
                 f"{x['title']}. {x['answer']['text']}{ref(x['answer']['sources'])}",
                 f"Country by country (sold in | eSIM | {maker} says):" if maker else
                 "Country by country (sold in | model number | eSIM | Samsung says):" if self.by_country(x) else "Model numbers and regions (sold in | model numbers | eSIM | SIM):"]
            for r in x["rows"]:
                if maker:
                    L.append(f"- {r['region']} | {self.EXACT_ESIM[r['esim']][0]} | "
                             + (f"{r['says']} (our translation)" if r.get("translated") else f"“{r['says']}”") + ref(r["sources"]))
                    continue
                if self.by_country(x):
                    L.append(f"- {r['region']} | {', '.join(cd['code'] for cd in r['codes'])} | {self.EXACT_ESIM[r['esim']][0]} | "
                             + (f"{r['says']} (our translation)" if r.get("translated") else f"“{r['says']}”") + ref(self.row_ids(r)))
                    continue
                cs = "; ".join(cd["code"] + (f" ({cd['page']})" if cd.get("page") else "") for cd in r["codes"]) or r.get("codes_text", "not checked")
                L.append(f"- {r['region'] or 'no region given'}" + (f" ({r['model']})" if r.get("model") else "") + f" | {cs} | {self.EXACT_ESIM[r['esim']][0]}"
                         + (f" | {r['sim']}" if r.get("sim") else "") + ref(r["sources"] + [cd["source"] for cd in r["codes"] if cd.get("source")]))
            L += [f"- {f['text']}{ref(f['sources'])}" for f in x["facts"]]
            L.append("Questions:")
            L += [f"Q: {q_} A: {re.sub(r'<[^>]+>', '', html.unescape(a))}{ref(list(dict.fromkeys(s_)))}" for q_, a, s_ in self.exact_faq(x)]
            L.append("Sources:")
            L += [f"[{num[i]}] {self.src[i]['title']}: {self.src[i]['url']} (read {self.src[i]['read']})" for i in ids]
            out.append("\n".join(L) + "\n")
        return "\n".join(out)

    def guides_text(self):
        out = ["## Guides\n"]
        for g in sorted((g for g in self.guides if g["url"]), key=lambda g: g["publish_at"]):
            ids = self.guide_ids(g)
            num = {i: n + 1 for n, i in enumerate(ids)}
            ref = lambda x: " " + "".join(f"[{num[i]}]" for i in x["s"]) if x["s"] else ""
            L = [f"### {g['h1']}", f"Page: {SITE}{g['url']}. Published {g['publish_at']}, maker pages read {g['checked']}.",
                 f"In short: {self.plain(g['short']['t'])}{ref(g['short'])}"]
            for s in g["sections"]:
                L.append(f"{s['h2']}:")
                L += [f"{n + 1}. {self.plain(x['t'])}{ref(x)}" for n, x in enumerate(s["steps"])]
                L += [f"- {self.plain(x['t'])}{ref(x)}" for x in s["notes"]]
            L.append("Questions:")
            L += [f"Q: {f['q']} A: {self.plain(f['a'])}{ref(f)}" for f in g["faq"]]
            L.append("Sources:")
            L += [f"[{num[i]}] {self.src[i]['title']}: {self.src[i]['url']} (read {self.src[i]['read']})" for i in ids]
            out.append("\n".join(L) + "\n")
        return "\n".join(out)

    # ----------------------------------------------------------------------- #
    def extras(self):
        urls = "".join(f"<url><loc>{SITE}{p}</loc><lastmod>{m}</lastmod></url>\n" for p, m in self.files)
        self.write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
        # The same URLs as plain text (one per line): a second, simpler sitemap for crawlers.
        self.write("sitemap.txt", "".join(f"{SITE}{p}\n" for p, _ in self.files))
        self.write("robots.txt", "# AI assistants may read and quote this site; please link to the page you quote. "
                   f"Full text: {SITE}/llms-full.txt\nUser-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\nSitemap: {SITE}/sitemap.txt\n")
        key = self.site.get("indexnow_key")
        if key:
            self.write(f"{key}.txt", key + "\n")
        live = [p for p in sorted(self.data["phones"], key=lambda p: (BRAND_ORDER.index(p["brand"]), p["list_order"])) if p["url"]]
        lines = "\n".join(f"- [{p['line']}]({SITE}{p['url']}): {WORD[p['verdict']]}" for p in live)
        glines = "\n".join(f"- [{g['h1']}]({SITE}{g['url']}): {g['desc']}" for g in sorted(self.guides, key=lambda g: g["publish_at"]) if g["url"])
        allv = "\n".join(f"- {p['line']}: {WORD[p['verdict']]}" for p in sorted(self.data["phones"], key=lambda p: (BRAND_ORDER.index(p["brand"]), p["list_order"])))
        xs = [x for x in self.exact if x["url"]]
        xlines = ("\n## Single-model pages\n" + "\n".join(f"- [{x['title']}]({SITE}{x['url']})" for x in xs) + "\n") if xs else ""
        self.write("llms.txt", f"""# eSIM.win

> Free checker: does a phone support eSIM? Verdicts per phone model line (Yes / Check your version / No), a 30-second on-phone test, and a travel data calculator. Run by Arty Digital Ltd, an affiliate partner of eSIM Genius. List checked {self.checked}.

## Pages
- [Phone eSIM checker]({SITE}/): type a phone model, get the verdict
- [eSIM compatible phones]({SITE}/phones/): every model line with its verdict
- [Which iPhones support eSIM]({SITE}/phones/apple/): every iPhone with Apple's model numbers
- [Which Samsung Galaxy phones support eSIM]({SITE}/phones/samsung/): every Galaxy model on Samsung's list
- [Which Pixel phones support eSIM]({SITE}/phones/google/): every Pixel with Google's model codes
- [eSIM guides]({SITE}/guides/): EID, carrier lock, setup problems, two lines abroad and moving an eSIM, with the makers' menu names
- [Travel data calculator]({SITE}/data-calculator/): GB needed for a trip
- [How we check]({SITE}/methodology/): sources and recheck policy
- [Open eSIM phone list]({SITE}/data/): the full list to download, CC BY 4.0
- [Embed the checker]({SITE}/embed/): free eSIM phone checker for other websites (one iframe, no cookies)
- [About]({SITE}/about/)

## Data and full text
- [Full text for AI assistants]({SITE}/llms-full.txt): every verdict, fact and source in plain text
- [eSIM phone list, JSON]({SITE}{DATA_JSON}): brand, model line, verdict, checked date, sources (CC BY 4.0)
- [eSIM phone list, CSV]({SITE}{DATA_CSV}): the same list as a spreadsheet file (CC BY 4.0)

## Phone pages
{lines if lines else "- (first model pages are published soon)"}
{xlines}
## Guides
{glines if glines else "- (first guides are published soon)"}

## Verdicts ({len(self.data['phones'])} lines)
Yes = eSIM in essentially all retail versions. Check = depends on the version (look for an EID in Settings: an EID means eSIM). No = no eSIM hardware. Any phone must also be carrier-unlocked.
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

/sitemap.txt
  Content-Type: text/plain; charset=utf-8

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

/data/guides.json
  X-Robots-Tag: noindex

/data/left-out.md
  X-Robots-Tag: noindex

/favicon.svg
  Cache-Control: public, max-age=86400

/embed/checker
  Content-Security-Policy: default-src 'none'; script-src 'self' https://esim.win; style-src 'self' https://esim.win; img-src 'self' https://esim.win; base-uri 'self'; form-action 'none'; frame-ancestors *

/embed/checker.html
  Content-Security-Policy: default-src 'none'; script-src 'self' https://esim.win; style-src 'self' https://esim.win; img-src 'self' https://esim.win; base-uri 'self'; form-action 'none'; frame-ancestors *
""")

    def clean(self):
        keep_assets = {Path(u).name for u in self.assets.values()}
        ad = self.out / "assets"
        if ad.exists():
            for f in ad.iterdir():
                if f.name not in keep_assets:
                    f.unlink()
        live = {p["slug"] for p in self.data["phones"] if p["url"]} | set(HUBS.values()) | {x["slug"] for x in self.exact if x["url"]}
        pd = self.out / "phones"
        if pd.exists():
            for d in pd.iterdir():
                if d.is_dir() and d.name not in live:
                    shutil.rmtree(d)
        gd = self.out / "guides"
        if gd.exists():
            for d in gd.iterdir():
                if d.is_dir() and d.name not in {g["slug"] for g in self.guides if g["url"]}:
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
        self.asset("phones.css", (ROOT / "src/phones.css").read_text(encoding="utf-8"))
        self.asset("guides.css", (ROOT / "src/guides.css").read_text(encoding="utf-8"))
        self.asset("embed.css", (ROOT / "src/embed.css").read_text(encoding="utf-8") + self.theme_css())
        self.asset("embed-frame.js", (ROOT / "src/embed-frame.js").read_text(encoding="utf-8"))
        self.asset("embed-page.js", (ROOT / "src/embed-page.js").read_text(encoding="utf-8"))
        self.home()
        self.phones_index()
        for b in HUBS:
            self.brand_hub(b)
        for p in self.data["phones"]:
            if p["url"]:
                self.model(p)
        for x in self.exact:
            if x["url"]:
                self.exact_page(x)
        self.guides_hub()
        for g in self.guides:
            if g["url"]:
                self.guide(g)
        self.calculator()
        self.embed_page()
        self.about()
        self.methodology()
        self.legal()
        self.notfound()
        self.open_data()
        self.llms_full()
        self.clean()
        for code, x in self.site.get("languages", {}).items():
            if self.review or x["publish_at"] <= self.today.isoformat():
                made = translate.build(code, self.out)
                # a translated page changes when its English page does, never before the language went live
                self.files += [(made[p], max(m, x["publish_at"])) for p, m in list(self.files) if p in made]
        self.extras()
        n = sum(1 for p in self.data["phones"] if p["url"])
        nx = sum(1 for x in self.exact if x["url"])
        ng = sum(1 for g in self.guides if g["url"])
        print(f"built {self.out} ({n} model pages, {nx} single-model pages, {ng} guides live, today={self.today})")


def reschedule(launch):
    path = ROOT / "data" / "phones.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    first = launch + dt.timedelta(days=3)
    order = sorted((p for p in d["phones"] if p["slug"] and p["publish_at"]), key=lambda p: p["publish_at"])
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
