#!/usr/bin/env python3
"""Self-check for the built site (stdlib only).

    python3 check.py              check the live build in the repo root
    python3 check.py --dir _review   check the full review build (python3 build.py --all)
    python3 check.py --no-serve   skip the local http.server smoke run
    python3 check.py --today 2026-12-14   after python3 build.py --today 2026-12-14

Exit code 1 on any FAIL. WARN lines do not fail the run.
"""
import argparse
import csv
import html
import json
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KEPT = ("bermuda botswana cameroon central-african-republic equatorial-guinea eswatini gambia greenland guam guinea "
        "guinea-bissau kiribati lesotho liberia mozambique namibia nauru samoa seychelles tonga vanuatu").split()
BANNED = ["SimOptions", "Sparks", "1GLOBAL", "+1", "fair use", "daily cap", "daily limit", "Mobile Service",
          "Jonathan", "Dion", "same owner", "same company"]
TRACKERS = ["googletagmanager", "gtag(", "fbq(", "connect.facebook", "facebook.com/tr", "/api/meta-events", "fonts.googleapis"]
MAX_BYTES = 60 * 1024
FRAME = "embed/checker.html"   # the embeddable checker, served at /embed/checker
fails, warns = [], []


def fail(m):
    fails.append(m)


def warn(m):
    warns.append(m)


def visible(t):
    t = re.sub(r"<script(?![^>]*ld\+json).*?</script>|<style.*?</style>|<!--.*?-->", " ", t, flags=re.S)
    metas = " ".join(re.findall(r'<meta[^>]+content="([^"]*)"', t))
    title = " ".join(re.findall(r"<title>(.*?)</title>", t, flags=re.S))
    body = re.sub(r"<[^>]+>", " ", t)
    return html.unescape(" ".join([title, metas, body]))


def banned_in(text, where):
    for w in BANNED:
        if re.search(re.escape(w), text, flags=re.I):
            m = re.search(r".{0,40}" + re.escape(w) + r".{0,40}", text, flags=re.I | re.S)
            fail(f"banned word {w!r} in {where}: …{m.group(0).strip() if m else ''}…")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    ap.add_argument("--no-serve", action="store_true")
    ap.add_argument("--today", help="YYYY-MM-DD, as given to build.py --today (default: today UTC)")
    a = ap.parse_args()
    D = (ROOT / a.dir).resolve()
    review = D != ROOT

    redirects = {}
    for line in (D / "_redirects").read_text().splitlines():
        if line and not line.startswith("#"):
            src, dst, code = line.split()
            redirects[src] = (dst, code)
    nrules = len(json.loads((ROOT / "data/redirects.json").read_text())["rules"])
    if len(redirects) != 1 + 2 * nrules:
        fail(f"_redirects has {len(redirects)} rules, expected {1 + 2 * nrules}")
    for src, (dst, code) in redirects.items():
        if code != "301":
            fail(f"redirect {src} is {code}, not 301")
        if "esimgenius.ai" in dst and "ref=PTCNMSOK" not in dst:
            fail(f"redirect {src} → {dst} lacks the partner ref")
        if src.startswith("/") and ((D / src.lstrip("/")).exists() or (D / (src.lstrip("/") + ".html")).exists()):
            fail(f"redirect source {src} still exists as a file")

    pages = [p for p in D.rglob("*.html") if "_review" not in p.relative_to(D).parts or review]
    if not review:
        pages = [p for p in pages if not p.relative_to(D).parts[0].startswith("_")]
    gen = [p for p in pages if p.stem not in KEPT]
    kept = [p for p in pages if p.stem in KEPT]
    if not review and len(kept) != 21:
        fail(f"expected 21 kept country pages, found {len(kept)}")

    def resolves(href):
        u = href.split("#")[0].split("?")[0]
        if not u:
            return True
        if u in redirects:
            return True
        rel = u.lstrip("/")
        if u.endswith("/"):
            return (D / rel / "index.html").exists() or u == "/" and (D / "index.html").exists()
        return (D / rel).exists() or (D / (rel + ".html")).exists()

    sitemap = (D / "sitemap.xml").read_text()
    locs = re.findall(r"<loc>https://esim\.win(.*?)</loc>", sitemap)

    for p in gen:
        rel = p.relative_to(D).as_posix()
        t = p.read_text(encoding="utf-8")
        noindex = 'name="robots" content="noindex' in t
        for tag, rx in [("title", r"<title>.+?</title>"), ("description", r'<meta name="description" content="[^"]{50,}"'),
                        ("canonical", r'<link rel="canonical" href="https://esim\.win[^"]*"'), ("og:title", r'property="og:title"')]:
            if not re.search(rx, t):
                fail(f"{rel}: missing {tag}")
        title = re.search(r"<title>(.*?)</title>", t).group(1)
        if len(html.unescape(title)) > 75:
            warn(f"{rel}: title is {len(title)} chars")
        for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, flags=re.S):
            try:
                json.loads(m)
            except ValueError as ex:
                fail(f"{rel}: JSON-LD does not parse ({ex})")
        if "/phones/" in "/" + rel and not rel.endswith("phones/index.html") and "FAQPage" not in t:
            fail(f"{rel}: model page without FAQPage JSON-LD")
        for href in re.findall(r'(?:href|src)="(/[^"]*)"', t):
            if not resolves(href):
                fail(f"{rel}: broken internal link {href}")
        for anchor in re.findall(r'href="#([^"]+)"', t):
            if f'id="{anchor}"' not in t:
                fail(f"{rel}: missing anchor #{anchor}")
        for tag in re.findall(r'<a [^>]*href="https://esimgenius\.ai[^"]*"[^>]*>', t):
            if not re.fullmatch(r"(?:[a-z]{2}/)?about/index\.html", rel) and 'rel="sponsored' not in tag:
                fail(f"{rel}: partner link without rel=sponsored: {tag}")
            if not re.fullmatch(r"(?:[a-z]{2}/)?about/index\.html", rel) and "ref=PTCNMSOK" not in tag:
                fail(f"{rel}: partner link without ref: {tag}")
        boxes = t.count('class="partner"')
        if boxes > 1:
            fail(f"{rel}: {boxes} partner boxes (max 1)")
        for tr in TRACKERS:
            if tr in t:
                fail(f"{rel}: tracker/external font {tr!r}")
        banned_in(visible(t), rel)
        size = len(t.encode())
        for asset in re.findall(r'(?:href|src)="(/assets/[^"]+)"', t):
            size += (D / asset.lstrip("/")).stat().st_size
        if size > MAX_BYTES:
            fail(f"{rel}: page weight {size} B (HTML + CSS + JS) over {MAX_BYTES}")
        url = "/" + rel.replace("index.html", "").replace(".html", "")
        if not noindex and url not in locs:
            fail(f"{rel}: indexable page missing from sitemap ({url})")
        if noindex and url in locs:
            fail(f"{rel}: noindex page listed in sitemap")

    for p in kept:
        t = p.read_text(encoding="utf-8")
        if 'content="noindex,follow"' not in t:
            fail(f"{p.name}: kept page without noindex")
        for tr in ["googletagmanager", "fbevents", "facebook.com/tr"]:
            if tr in t:
                fail(f"{p.name}: still loads {tr}")
        banned_in(visible(t), p.name)
        if "/" + p.stem in locs:
            fail(f"{p.name}: kept page listed in sitemap")
        for href in re.findall(r'href="(/[^"]*)"', t):
            if not resolves(href):
                fail(f"{p.name}: broken internal link {href}")

    for loc in locs:
        if not resolves(loc):
            fail(f"sitemap URL does not resolve: {loc}")
    for f in ["llms.txt", "llms-full.txt", "robots.txt"]:
        banned_in((D / f).read_text(), f)
    check_open_data(D, locs, resolves)
    check_ai_files(D)
    check_indexnow(D)
    check_model_pages(D, locs)
    check_maker_lines(D, locs, review, a.today)
    check_exact(D, locs, review, a.today)
    check_guides(D, locs, review, a.today)
    check_embed(D, locs)
    check_this_phone(D)
    check_languages(D, review, a.today)
    for p in gen:
        if p.relative_to(D).as_posix() == FRAME:
            continue  # the embeddable checker has no site header or footer, see check_embed()
        if 'href="/data/"' not in p.read_text(encoding="utf-8") and p.relative_to(D).as_posix() != "data/index.html":
            fail(f"{p.relative_to(D).as_posix()}: footer lacks the Open data link")
        if 'href="/embed/"' not in p.read_text(encoding="utf-8") and p.relative_to(D).as_posix() != "embed/index.html":
            fail(f"{p.relative_to(D).as_posix()}: footer lacks the Embed the checker link")
        if not re.search(r'<nav aria-label="[^"]+">.*?<a href="(?:/[a-z]{2})?/guides/"', p.read_text(encoding="utf-8")):
            fail(f"{p.relative_to(D).as_posix()}: header lacks the Guides link")
    for f in (ROOT / "data").glob("*.json"):
        banned_in(f.read_text(), f"data/{f.name}")
    if "Sitemap: https://esim.win/sitemap.xml" not in (D / "robots.txt").read_text():
        fail("robots.txt lacks the sitemap line")
    if "Sitemap: https://esim.win/sitemap.txt" not in (D / "robots.txt").read_text():
        fail("robots.txt lacks the sitemap.txt line")
    txt = (D / "sitemap.txt").read_text().splitlines() if (D / "sitemap.txt").exists() else None
    if txt is None:
        fail("sitemap.txt is missing")
    elif txt != ["https://esim.win" + u for u in locs]:
        fail("sitemap.txt does not list the same URLs, in the same order, as sitemap.xml")
    if (ROOT / "functions").exists():
        fail("functions/ still exists (meta-events)")

    site = json.loads((ROOT / "data/site.json").read_text())
    if not site.get("contact_email"):
        warn("data/site.json contact_email is empty: methodology and legal pages show no contact address")

    if not a.no_serve:
        smoke(D, [loc for loc in locs][:60])

    for w in warns:
        print("WARN", w)
    for f in fails:
        print("FAIL", f)
    print(f"{len(gen)} generated pages, {len(kept)} kept pages, {len(redirects)} redirects, "
          f"{len(locs)} sitemap URLs: {'FAILED' if fails else 'OK'} ({len(fails)} fails, {len(warns)} warnings)")
    sys.exit(1 if fails else 0)


def check_open_data(D, locs, resolves):
    """W4 open phone list: /data/ page, JSON + CSV downloads, Dataset JSON-LD."""
    phones = json.loads((ROOT / "data/phones.json").read_text())
    known = {s["url"] for s in phones["sources"].values()}
    n = len(phones["phones"])
    page = D / "data/index.html"
    if not page.exists():
        fail("data/index.html (open phone list page) missing")
        return
    t = page.read_text(encoding="utf-8")
    if "/data/" not in locs:
        fail("/data/ missing from the sitemap")
    ds = [j for j in (json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, flags=re.S))
          if j.get("@type") == "Dataset"]
    if not ds:
        fail("data/index.html: no Dataset JSON-LD")
    else:
        d = ds[0]
        if d.get("license") != "https://creativecommons.org/licenses/by/4.0/":
            fail("Dataset JSON-LD: licence is not CC BY 4.0")
        if len(d.get("description", "")) < 50:
            fail("Dataset JSON-LD: description under 50 characters")
        for dl in d.get("distribution", []):
            u = dl.get("contentUrl", "")
            if not u.startswith("https://esim.win/") or not (D / u.replace("https://esim.win/", "")).exists():
                fail(f"Dataset JSON-LD: download {u} does not exist in the build")
    for need, what in [("CC BY 4.0", "licence"), ("How to cite", "how-to-cite line"),
                       ('href="/data/esim-win-phones.csv"', "CSV link"), ('href="/data/esim-win-phones.json"', "JSON link")]:
        if need not in t:
            fail(f"data/index.html: missing {what}")
    try:
        doc = json.loads((D / "data/esim-win-phones.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        fail(f"data/esim-win-phones.json: unreadable ({ex})")
        return
    rows = doc.get("phones", [])
    if len(rows) != n:
        fail(f"esim-win-phones.json has {len(rows)} lines, data/phones.json has {n}")
    if doc.get("license") != "CC BY 4.0" or "esim.win/data/" not in doc.get("how_to_cite", ""):
        fail("esim-win-phones.json: licence or how_to_cite missing")
    for r in rows:
        if set(r) != {"brand", "model_line", "verdict", "checked", "page", "sources"}:
            fail(f"esim-win-phones.json: unexpected fields for {r.get('model_line')}: {sorted(r)}")
        if r.get("verdict") not in ("yes", "check", "no"):
            fail(f"esim-win-phones.json: bad verdict for {r.get('model_line')}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.get("checked", "")):
            fail(f"esim-win-phones.json: bad checked date for {r.get('model_line')}")
        for u in r.get("sources", []):
            if u not in known:
                fail(f"esim-win-phones.json: source {u} is not a maker page from data/phones.json")
        if r.get("page") and not resolves(r["page"].replace("https://esim.win", "")):
            fail(f"esim-win-phones.json: page {r['page']} does not exist")
    with open(D / "data/esim-win-phones.csv", newline="", encoding="utf-8") as fh:
        csv_rows = list(csv.reader(fh))
    if csv_rows[0] != ["brand", "model_line", "verdict", "checked", "page", "source_urls"]:
        fail(f"esim-win-phones.csv: header is {csv_rows[0]}")
    if [r[:5] for r in csv_rows[1:]] != [[r["brand"], r["model_line"], r["verdict"], r["checked"], r["page"]] for r in rows]:
        fail("esim-win-phones.csv and esim-win-phones.json differ")


def check_ai_files(D):
    """W4 llms-full.txt, llms.txt links, robots.txt AI comment."""
    phones = json.loads((ROOT / "data/phones.json").read_text())
    full = (D / "llms-full.txt").read_text(encoding="utf-8") if (D / "llms-full.txt").exists() else ""
    if not full:
        fail("llms-full.txt missing or empty")
    word = {"yes": "Yes", "maybe": "Check", "no": "No"}
    for p in phones["phones"]:
        if f"### {p['line']}\nVerdict: {word[p['verdict']]}." not in full:
            fail(f"llms-full.txt: no verdict for {p['line']}")
        for f in p["facts"]:
            if f["text"] not in full:
                fail(f"llms-full.txt: fact missing for {p['line']}: {f['text'][:50]}")
    used = {i for p in phones["phones"] for i in p["sources"] + [s for f in p["facts"] for s in f["sources"]]}
    for i in sorted(used):
        if phones["sources"][i]["url"] not in full:
            fail(f"llms-full.txt: source {phones['sources'][i]['url']} missing")
    llms = (D / "llms.txt").read_text(encoding="utf-8")
    for need in ["https://esim.win/data/", "https://esim.win/llms-full.txt",
                 "https://esim.win/data/esim-win-phones.json", "https://esim.win/data/esim-win-phones.csv"]:
        if need not in llms:
            fail(f"llms.txt does not list {need}")
    robots = (D / "robots.txt").read_text()
    if not re.search(r"^Allow: /$", robots, flags=re.M):
        fail("robots.txt lost its 'Allow: /' line")
    if not re.search(r"^#.*AI assistants may read and quote", robots, flags=re.M):
        fail("robots.txt lacks the AI assistants comment line")
    if re.search(r"^Disallow:\s*/", robots, flags=re.M):
        fail("robots.txt disallows something")


def check_indexnow(D):
    """W6 IndexNow: key file at the root, ping step in the daily Action that cannot fail the publish."""
    key = json.loads((ROOT / "data/site.json").read_text()).get("indexnow_key", "")
    if not re.fullmatch(r"[a-f0-9]{32}", key):
        fail("data/site.json indexnow_key is not a 32-character hex key")
        return
    kf = D / f"{key}.txt"
    if not kf.exists() or kf.read_text().strip() != key:
        fail(f"IndexNow key file {key}.txt missing or wrong")
    others = [f.name for f in D.glob("*.txt") if re.fullmatch(r"[a-f0-9]{32}\.txt", f.name) and f.name != f"{key}.txt"]
    if others:
        fail(f"stale IndexNow key files: {others}")
    wf = (ROOT / ".github/workflows/publish.yml").read_text()
    step = re.search(r"- name: Ping IndexNow\n(.*?)(?=\n      - name:|\Z)", wf, flags=re.S)
    if not step:
        fail("publish.yml has no 'Ping IndexNow' step")
    else:
        st = step.group(1)
        if "continue-on-error: true" not in st:
            fail("publish.yml: the IndexNow step can fail the publish (no continue-on-error)")
        if "indexnow.py" not in st or "steps.push.outputs.pushed == 'true'" not in st:
            fail("publish.yml: the IndexNow step must run indexnow.py only after a push")
    if re.search(r"uses: (?!actions/checkout@|actions/setup-python@)", wf):
        fail("publish.yml uses a third-party action")
    sys.path.insert(0, str(ROOT))
    import indexnow
    old = "<url><loc>https://esim.win/a/</loc><lastmod>2026-12-01</lastmod></url><url><loc>https://esim.win/b/</loc><lastmod>2026-12-01</lastmod></url>"
    new = old.replace("b/</loc><lastmod>2026-12-01", "b/</loc><lastmod>2026-12-06") + \
        "<url><loc>https://esim.win/c/</loc><lastmod>2026-12-06</lastmod></url>"
    if indexnow.changed(old, new) != ["https://esim.win/b/", "https://esim.win/c/"]:
        fail(f"indexnow.changed() picked {indexnow.changed(old, new)}")


def check_model_pages(D, locs):
    """W1 model pages version 2 and the brand hubs (/phones/apple/, /phones/samsung/, /phones/google/)."""
    phones = json.loads((ROOT / "data/phones.json").read_text())
    src = phones["sources"]
    esims = {"yes", "no", "depends", "unlisted", "listed"}
    if not (ROOT / "data/left-out.md").exists():
        fail("data/left-out.md (facts left out for lack of a maker page) missing")
    for k, s_ in src.items():
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s_.get("read", "")):
            fail(f"source {k} has no read date")
        if not s_["url"].startswith("https://"):
            fail(f"source {k} is not https")
    bi = phones.get("brand_info", {})
    for b in ("apple", "samsung", "google"):
        info = bi.get(b)
        if not info:
            fail(f"brand_info.{b} missing")
            continue
        if len(info.get("abroad", [])) != 3:
            fail(f"brand_info.{b}.abroad must have 3 steps")
        for x in info.get("abroad", []) + info.get("limits", []) + [info[k] for k in ("codes_note", "dual", "find") if k in info]:
            for i in x["sources"]:
                if i not in src:
                    fail(f"brand_info.{b}: unknown source {i}")
    per_day = {}
    for p in phones["phones"]:
        if p["brand"] in ("apple", "samsung", "google") and p["slug"]:
            if not p.get("models"):
                fail(f"{p['slug']}: no models[] (W1 version 2)")
            if p["publish_at"]:
                per_day[p["publish_at"]] = per_day.get(p["publish_at"], 0) + 1
        # rows whose page has Samsung's answer country by country may carry a verdict of their own
        by_country = {x["row"] for x in phones.get("exact", []) if x["line"] == p["slug"] and any(r.get("says") for r in x["rows"])}
        for m in p.get("models", []):
            if set(m) - {"name", "codes", "esim", "dual", "note", "sources", "check_note"} - ({"verdict"} if p.get("maker") or m["name"] in by_country else set()):
                fail(f"{p['slug']}/{m.get('name')}: unexpected fields {sorted(set(m))}")
            # the checker's short note may only repeat a limit that the table's own note gives
            if "check_note" in m and not (m["check_note"] == "Except the version sold in mainland China."
                                          and m["esim"] == "yes" and "for the version sold in mainland China" in m.get("note", "")):
                fail(f"{p['slug']}/{m.get('name')}: check_note doesn't match the note")
            if m.get("esim") not in esims:
                fail(f"{p['slug']}/{m.get('name')}: bad esim value {m.get('esim')!r}")
            if not m.get("sources") or any(i not in src for i in m["sources"]):
                fail(f"{p['slug']}/{m.get('name')}: missing or unknown source")
            for c in m.get("codes", []):
                if not re.fullmatch(r"[A-Z0-9]{4,6}", c.get("code", "")) or c.get("esim", "yes") not in ("yes", "no"):
                    fail(f"{p['slug']}/{m['name']}: bad code entry {c}")
        for f in p.get("limits", []):
            if any(i not in src for i in f["sources"]):
                fail(f"{p['slug']}: limit with unknown source")
    # No daily cap (owner, 3 Dec 2026: "publish as many page as you want"): a page goes live when it is ready.

    def faq_count(t):
        for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, flags=re.S):
            j = json.loads(m)
            if j.get("@type") == "FAQPage":
                for q in j["mainEntity"]:
                    if not q.get("name") or not q.get("acceptedAnswer", {}).get("text"):
                        fail("FAQPage entry without question or answer")
                return len(j["mainEntity"])
        return 0

    def table_ok(rel, t, n):
        tb = re.search(r'<div class="mt"><table>(.*?)</table></div>', t, flags=re.S)
        if not tb:
            fail(f"{rel}: no model-by-model table")
            return
        rows = re.findall(r"<tr>(.*?)</tr>", tb.group(1), flags=re.S)
        if len(rows) - 1 != n:
            fail(f"{rel}: table has {len(rows) - 1} rows, data has {n} models")
        for r in rows[1:]:
            for cell in re.findall(r"<t[hd] [^>]*>", r):
                if "data-l=" not in cell:
                    fail(f"{rel}: table cell without data-l (it would not stack on a phone)")
                    return

    for p in phones["phones"]:
        if not p.get("models"):
            continue
        f = D / "phones" / p["slug"] / "index.html"
        if not f.exists():
            continue
        rel = f.relative_to(D).as_posix()
        t = f.read_text(encoding="utf-8")
        table_ok(rel, t, len(p["models"]))
        need = ["Model by model", "Check ", "in 30 seconds", "Known limits", "<h2>Sources</h2>", ", read "]
        if p["verdict"] != "no":
            need.append("<h2>Use it abroad</h2>")
        for w in need:
            if w not in t:
                fail(f"{rel}: missing section {w!r}")
        n = faq_count(t)
        if not 5 <= n <= 6:
            fail(f"{rel}: {n} questions in the FAQ data (want 5 or 6)")
        if t.count("<details>") != n:
            fail(f"{rel}: visible questions and FAQ data differ")
        for i in re.findall(r'id="src-([^"]+)"', t):
            if i not in src:
                fail(f"{rel}: cites unknown source {i}")
        for i in set(re.findall(r'href="#src-([^"]+)"', t)):
            if f'id="src-{i}"' not in t:
                fail(f"{rel}: citation #{i} has no source entry")
        if "!" in re.sub(r"<!doctype html>|<!--.*?-->|<script.*?</script>", "", t, flags=re.S | re.I).replace("<!", ""):
            fail(f"{rel}: exclamation mark in the page")
        if p["publish_at"] and FREEZE[0] <= p["publish_at"] < FREEZE[1] and FROZEN.search(t):
            fail(f"{rel}: published {p['publish_at']}, links the Turkey, Egypt or Albania page (new links frozen until {FREEZE[1]})")

    for b in ("apple", "samsung", "google"):
        f = D / "phones" / b / "index.html"
        rel = f"phones/{b}/index.html"
        if not f.exists():
            fail(f"brand hub {rel} missing")
            continue
        t = f.read_text(encoding="utf-8")
        lines = [p for p in phones["phones"] if p["brand"] == b and p.get("models") and p["slug"] != "iphone-mainland-china"]
        table_ok(rel, t, sum(len(p["models"]) for p in lines))
        if faq_count(t) < 4:
            fail(f"{rel}: fewer than 4 questions in the FAQ data")
        if f"/phones/{b}/" not in locs:
            fail(f"{rel}: brand hub not in the sitemap")
        if f'href="/phones/{b}/"' not in (D / "phones/index.html").read_text(encoding="utf-8"):
            fail(f"/phones/ does not link the {b} brand hub")


# One-brand lines of "Other brands" (W1, generic brands): the maker's own eSIM list or no page.
# maker key (data/phones.json "maker", brand_info key) -> the maker's own domain; every fact on the
# page must come from it.
MAKER_DOMAINS = {"xiaomi": ("www.mi.com",), "honor": ("www.honor.com",), "vivo": ("www.vivo.com", "www.vivo.com.cn"),
                 # the support centre, and the shop with one product page per country (nothing.tech = UK)
                 "nothing": ("support.nothing.tech",) + tuple(f"{c}nothing.tech" for c in ("", "us.", "de.", "au.", "in.", "jp.", "intl."))}


def maker_page(url, doms):
    return any(url.startswith(f"https://{d}/") for d in doms)


GENERIC = {"xiaomi": "Xiaomi", "oneplus": "OnePlus", "motorola": "Motorola", "oppo": "Oppo", "nothing-phone": "Nothing",
           "honor": "Honor", "sony-xperia": "Sony", "vivo": "vivo", "huawei": "Huawei"}  # slug -> name in data/left-out.md


def check_maker_lines(D, locs, review, today=None):
    """Generic brands: a line with a page has the maker's own model list (models[]), the maker's
    use-abroad steps and limits in brand_info[maker], and cites only the maker's own pages; a line
    whose maker publishes no list has publish_at null, no page, and a reason in data/left-out.md."""
    import datetime as dt
    phones = json.loads((ROOT / "data/phones.json").read_text())
    src, bi = phones["sources"], phones.get("brand_info", {})
    today = today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    left = (ROOT / "data/left-out.md").read_text(encoding="utf-8")
    held = left.split("## Generic brands", 1)[1] if "## Generic brands" in left else ""
    if not held:
        fail("data/left-out.md has no '## Generic brands' section (why each held brand has no page)")
    P = {p["slug"]: p for p in phones["phones"] if p["slug"]}
    for slug, label in GENERIC.items():
        p = P.get(slug)
        if not p:
            fail(f"generic brand line {slug} missing from data/phones.json")
            continue
        page = D / "phones" / slug / "index.html"
        if not p["publish_at"]:
            if p.get("models"):
                fail(f"{slug}: has models[] but publish_at is null")
            if page.exists() or f"/phones/{slug}/" in locs:
                fail(f"{slug}: held (publish_at null) but built or in the sitemap")
            if not re.search(r"^### " + re.escape(label) + r"\b", held, flags=re.M):
                fail(f"{slug}: held without a '### {label}' reason in data/left-out.md")
            continue
        mk = p.get("maker")
        if not p.get("models") or mk not in MAKER_DOMAINS:
            fail(f"{slug}: a page is scheduled ({p['publish_at']}) without the maker's own model list (models[] and maker)")
            continue
        info = bi.get(mk, {})
        if not info.get("name") or not info.get("codes_note") or not info.get("limits"):
            fail(f"brand_info.{mk}: needs name, codes_note and limits")
        if not 1 <= len(info.get("abroad", [])) <= 3:
            fail(f"brand_info.{mk}.abroad must have 1 to 3 steps from the maker's pages")
        if not any(info.get(k) for k in ("dual", "store", "find")):
            fail(f"brand_info.{mk}: needs at least one of dual, store, find (the page's questions)")
        dom = MAKER_DOMAINS[mk]
        for m in p["models"]:
            if m.get("verdict") not in (None, {"yes": "yes", "no": "no", "depends": "yes"}.get(m["esim"])):
                fail(f"{slug}: {m['name']}: verdict {m['verdict']!r} against eSIM {m['esim']!r}")
            if m["esim"] == "depends" and m.get("verdict") and "except" not in m.get("note", ""):
                fail(f"{slug}: {m['name']}: a Yes with a limit needs the exception in its note")
        ids = set(p["sources"]) | {i for m in p["models"] for i in m["sources"]} | {i for f in p["facts"] for i in f["sources"]}
        ids |= {i for x in info.get("abroad", []) + info.get("limits", []) for i in x["sources"]}
        ids |= {i for k in ("codes_note", "eid", "add", "dual", "store", "find") if k in info for i in info[k]["sources"]}
        for i in sorted(ids):
            if i not in src:
                fail(f"{slug}: unknown source {i}")
            elif not maker_page(src[i]["url"], dom):
                fail(f"{slug}: source {i} is not a {dom[0]} page ({src[i]['url']})")
        names = [m["name"] for m in p["models"]]
        if len(set(names)) != len(names):
            fail(f"{slug}: duplicate model names")
        if not p.get("verdict_note"):
            fail(f"{slug}: needs a verdict_note that sums up the maker's list")
        live = review or p["publish_at"] <= today
        if not live:
            if page.exists() or f"/phones/{slug}/" in locs:
                fail(f"{slug}: built or in the sitemap before its publish date {p['publish_at']}")
            continue
        if not page.exists():
            fail(f"{slug}: page missing (publish date {p['publish_at']})")
            continue
        t = page.read_text(encoding="utf-8")
        rel = f"phones/{slug}/index.html"
        name = info.get("name", "")
        if f"<h1>Which {name} phones support eSIM?</h1>" not in t:
            fail(f"{rel}: h1 should be 'Which {name} phones support eSIM?'")
        for i in re.findall(r'id="src-([^"]+)"', t):
            if i in src and not maker_page(src[i]["url"], dom):
                fail(f"{rel}: cites {i}, not a {dom[0]} page")
        if "<h2>Use it abroad</h2>" not in t:
            fail(f"{rel}: no 'Use it abroad' steps")


# Exact-model pages (plan W2, data/phones.json "exact", kind "model"): one phone per page.
EXACT_ESIM = {"yes", "no", "listed", "unlisted"}                      # build.py Build.EXACT_ESIM
EXACT_DOMAINS = {"apple": "https://support.apple.com/", "samsung": "https://www.samsung.com/", "google": "https://support.google.com/"}
EXACT_CODE = {"apple": r"A\d{4}", "google": r"G[A-Z0-9]{4}", "samsung": r"SM-[A-Z]\d{3}[A-Z0-9]{1,3}"}
EXACT_WORDS = (400, 700)


def check_exact(D, locs, review, today=None):
    """Exact-model pages: data rules (maker-only sources, model numbers that match the line's maker
    table, 4 questions), the built page (title is the answer, 400 to 700 words, table, FAQ data,
    dated sources, freeze), and the links both ways between a model and its line."""
    import datetime as dt
    phones = json.loads((ROOT / "data/phones.json").read_text())
    src = phones["sources"]
    today = today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    lines = {p["slug"]: p for p in phones["phones"] if p["slug"]}
    exact = phones.get("exact", [])
    slugs = [x.get("slug", "") for x in exact]
    if len(set(slugs)) != len(slugs):
        fail("exact: duplicate slugs")
    for x in exact:
        s = x.get("slug", "")
        where = f"exact {s}"
        if x.get("kind") != "model":
            fail(f"{where}: kind must be 'model'")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", s) or s in lines or s in ("apple", "samsung", "google"):
            fail(f"{where}: slug not lowercase-hyphen, or taken by a line or a brand hub")
        for k in ("publish_at", "checked"):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", x.get(k) or ""):
                fail(f"{where}: {k} is not a date")
        p = lines.get(x.get("line"))
        if not p or not p.get("publish_at"):
            fail(f"{where}: line {x.get('line')!r} missing or without a page")
            continue
        brand = p["brand"]
        mk = p.get("maker")  # one-brand line of Other brands: rows by country of sale, no model numbers
        if brand not in EXACT_DOMAINS and mk not in MAKER_DOMAINS:
            fail(f"{where}: no maker rules for brand {brand}")
            continue
        own_page = (lambda u, d=MAKER_DOMAINS[mk]: maker_page(u, d)) if mk else (lambda u, d=EXACT_DOMAINS[brand]: u.startswith(d))
        row = next((m for m in p.get("models", []) if m["name"] == x.get("row")), None)
        if not row:
            fail(f"{where}: row {x.get('row')!r} is not in the models[] table of {p['slug']}")
            continue
        t = x.get("title", "")
        if not t.startswith(x.get("name", "?") + " eSIM: ") or len(t) > 70:
            fail(f"{where}: title must start '<name> eSIM: ' (the answer) and be 70 characters or less: {t!r}")
        if len(x.get("faq", [])) != 2:
            fail(f"{where}: needs 2 questions in the data (the page adds the answer and the carrier lock: 4 in all)")
        if not x.get("facts") or not x.get("rows"):
            fail(f"{where}: needs facts and rows")
            continue
        ids = list(x["answer"]["sources"]) + [i for f in x["facts"] + x["faq"] for i in f["sources"]]
        ids += [i for r in x["rows"] for i in r["sources"] + [cd["source"] for cd in r["codes"] if cd.get("source")]]
        if x.get("abroad_note"):
            ids += x["abroad_note"]["sources"]
        for i in dict.fromkeys(ids):
            if i not in src:
                fail(f"{where}: unknown source {i}")
            elif not own_page(src[i]["url"]):
                fail(f"{where}: source {i} is not a {mk or brand} page ({src[i]['url']})")
        for r in x["rows"]:
            if not r.get("sources"):
                fail(f"{where}: row {r.get('region')} without a source")
        texts = [x["title"], x["answer"]["text"]] + [f["text"] for f in x["facts"]] + [f["q"] + " " + f["a"] for f in x["faq"]] \
            + [r.get("sim", "") + " " + r["region"] for r in x["rows"]] + ([x["abroad_note"]["text"]] if x.get("abroad_note") else [])
        for tx in texts:
            if "!" in tx:
                fail(f"{where}: exclamation mark in {tx[:50]}…")
            if brand == "apple" and re.search(r"Mobile (?:data|Service)", tx, flags=re.I):
                fail(f"{where}: iPhone text must say Cellular: {tx[:50]}…")
        pcodes = {cd["code"]: cd for cd in row.get("codes", [])}
        if mk:
            yes = [r["region"] for r in x["rows"] if r["esim"] == "yes"]
            no = [r["region"] for r in x["rows"] if r["esim"] == "no"]
            # "unlisted": the maker's page for that country lists the SIM cards and doesn't mention eSIM;
            # "listed": on the maker's eSIM list, without a country
            unl = [r["region"] for r in x["rows"] if r["esim"] == "unlisted"]
            if any(r["esim"] not in EXACT_ESIM or r["codes"] or not r.get("says") for r in x["rows"]):
                fail(f"{where}: a row by country needs yes, no, listed or unlisted, the maker's words (says) and no model numbers")
            note = row.get("note", "")
            # Honor's Chinese site lists two nano-SIM cards and no eSIM for phones that have eSIM everywhere else:
            # still a Yes, as for iPhones with a China version, if the page has the row and the table has the note
            china = unl == ["Mainland China"]
            ok = {"yes": not no and row["esim"] == "yes" and (note == "Except the version sold in mainland China." if china else not unl and not note),
                  "maybe": (yes == ["Japan"] and "only in the versions sold in Japan" in note) if mk == "nothing"
                  else bool(no + unl) and row["esim"] == "depends" and bool(note),
                  "no": not yes and row["esim"] == "no"}.get(x.get("verdict"), False)
            if x.get("verdict") == "yes" and no:
                ok = row["esim"] == "depends" and "every country except " + " and ".join(no) + "," in note
            if not ok or row.get("verdict") != (x["verdict"] if x["verdict"] in ("yes", "no") else None):
                fail(f"{where}: verdict, countries and the {p['slug']} table disagree (yes: {yes}, no: {no}, table: {note!r})")
        country = brand == "samsung" and any(r.get("says") for r in x["rows"])  # build.py Build.by_country
        if country:
            off = [r["region"] for r in x["rows"] if r["esim"] == "unlisted"]
            v = x.get("verdict")
            ok = {"yes": len(off) <= 1 and row["esim"] == ("depends" if off else "yes"),
                  "maybe": bool(off) and row["esim"] == "depends"}.get(v, False)
            if not ok or row.get("verdict") != ("yes" if v == "yes" else None) or any(o not in row.get("note", "") for o in off if v == "yes"):
                fail(f"{where}: verdict, countries and the {p['slug']} table disagree (verdict {v}, no eSIM line in: {off}, table: {row.get('note')!r})")
        for r in () if mk else x["rows"]:
            if r.get("esim") not in EXACT_ESIM:
                fail(f"{where}: bad esim value {r.get('esim')!r}")
            if not r.get("sources"):
                fail(f"{where}: row {r.get('region')} without a source")
            for cd in r["codes"]:
                if not re.fullmatch(EXACT_CODE[brand], cd.get("code", "")):
                    fail(f"{where}: {cd.get('code')!r} is not a {brand} model number")
            if brand == "samsung":
                for cd in r["codes"]:
                    u = src.get(cd.get("source"), {}).get("url", "").lower()
                    if (not cd.get("page") and not country) or cd["code"][:7].lower() not in u:
                        fail(f"{where}: {cd['code']} needs the Samsung shop page that names it")
                if country:
                    # the SIM line of Samsung's product page in that country; "listed" = only Samsung's eSIM list says so
                    if not r.get("says") or not r["codes"]:
                        fail(f"{where}: row {r['region']} needs Samsung's words (says) and the model number sold there")
                    has = bool(re.search(r"e-?sim|embedded", r.get("says", ""), flags=re.I))
                    if r["esim"] not in ("yes", "unlisted", "listed") or (r["esim"] != "listed" and has != (r["esim"] == "yes")):
                        fail(f"{where}: row {r['region']}: {r['esim']} doesn't match the words {r.get('says')!r}")
                    if r["esim"] == "listed" and "samsung-list" not in r["sources"]:
                        fail(f"{where}: row {r['region']}: listed needs Samsung's eSIM list")
                elif r["esim"] not in ("listed", "unlisted"):
                    fail(f"{where}: Samsung rows say listed or unlisted (Samsung's list names regions)")
            else:
                if not r.get("sim"):
                    fail(f"{where}: row {r['region']} has no SIM setup")
                for cd in r["codes"]:
                    pc = pcodes.get(cd["code"])
                    if not pc:
                        fail(f"{where}: {cd['code']} is not in the {p['slug']} table")
                    elif pc["region"] != r["region"] or (pc.get("esim") == "no") != (r["esim"] == "no"):
                        fail(f"{where}: {cd['code']} region or eSIM differs from the {p['slug']} table")
        if mk:
            pass
        elif brand != "samsung":
            mine = [cd["code"] for r in x["rows"] for cd in r["codes"]]
            if sorted(mine) != sorted(pcodes):
                fail(f"{where}: model numbers {sorted(mine)} differ from the {p['slug']} table {sorted(pcodes)}")
        elif row["esim"] == "depends" and row.get("note") and not country:
            for r in x["rows"]:
                if r["esim"] == "listed" and r["region"] not in row["note"] and not r.get("model"):
                    fail(f"{where}: {r['region']} listed, but the {p['slug']} table says: {row['note']}")

        live = bool(p["publish_at"]) and (review or (p["publish_at"] <= today and x["publish_at"] <= today))
        url = f"/phones/{s}/"
        f = D / "phones" / s / "index.html"
        line_page = D / "phones" / p["slug"] / "index.html"
        lt = line_page.read_text(encoding="utf-8") if line_page.exists() else ""
        llms = (D / "llms.txt").read_text(encoding="utf-8")
        full = (D / "llms-full.txt").read_text(encoding="utf-8")
        if not live:
            if f.exists() or url in locs:
                fail(f"{where}: built or in the sitemap before {x['publish_at']}")
            if f'href="{url}"' in lt or url in llms + full:
                fail(f"{where}: linked before {x['publish_at']}")
            continue
        if not f.exists():
            fail(f"{where}: page missing (publish date {x['publish_at']})")
            continue
        rel = f"phones/{s}/index.html"
        t = f.read_text(encoding="utf-8")
        if url not in locs:
            fail(f"{rel}: not in the sitemap")
        if f"<h1>{html.escape(x['title'])}</h1>" not in t:
            fail(f"{rel}: h1 is not the title (the answer)")
        if not html.unescape(re.search(r"<title>(.*?)</title>", t).group(1)).startswith(x["title"]):
            fail(f"{rel}: <title> is not the answer")
        art = re.search(r'<article class="exact">(.*?)</article>', t, flags=re.S)
        if not art:
            fail(f"{rel}: no <article class=\"exact\">")
            continue
        # The country table (a Galaxy, or a one-brand line) is data, up to 14 rows: there the limit is on the text around it
        bare = lambda h: len(html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<sup>.*?</sup>", "", h, flags=re.S))).split())
        words = bare(re.sub(r"<table>.*?</table>", "", art.group(1), flags=re.S) if country or mk else art.group(1))
        if mk and words < EXACT_WORDS[0]:  # a short text with its table still answers the question
            words = min(bare(art.group(1)), EXACT_WORDS[1])
        if (country or mk) and len(x["rows"]) > 14:
            fail(f"{rel}: {len(x['rows'])} rows, merge countries with the same words (at most 14)")
        if not EXACT_WORDS[0] <= words <= EXACT_WORDS[1]:
            fail(f"{rel}: {words} words (want {EXACT_WORDS[0]} to {EXACT_WORDS[1]})")
        tb = re.search(r'<div class="mt x1"><table>(.*?)</table></div>', t, flags=re.S)
        trs = re.findall(r"<tr>(.*?)</tr>", tb.group(1), flags=re.S) if tb else []
        if len(trs) - 1 != len(x["rows"]):
            fail(f"{rel}: table has {len(trs) - 1} rows, data has {len(x['rows'])}")
        for tr in trs[1:]:
            if any("data-l=" not in cell for cell in re.findall(r"<t[hd] [^>]*>", tr)):
                fail(f"{rel}: table cell without data-l (it would not stack on a phone)")
                break
        for r in x["rows"]:
            for cd in r["codes"]:
                if not tb or f"<code>{cd['code']}</code>" not in tb.group(1):
                    fail(f"{rel}: model number {cd['code']} not in the table")
        lds = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, flags=re.S)]
        faq = [j for j in lds if j.get("@type") == "FAQPage"]
        if not faq or len(faq[0]["mainEntity"]) != 4 or t.count("<details>") != 4:
            fail(f"{rel}: needs 4 questions, in the FAQ data and on the page")
        bc = [j for j in lds if j.get("@type") == "BreadcrumbList"]
        if not bc or [i["item"] for i in bc[0]["itemListElement"]][-2:] != [f"https://esim.win/phones/{p['slug']}/", "https://esim.win" + url]:
            fail(f"{rel}: breadcrumb must end with the line page, then this page")
        for need, why in [("<h2>Check yours in 30 seconds</h2>", "how to check"), ("<h2>Questions</h2>", "questions"),
                          ("<h2>Sources</h2>", "sources"), (", read ", "dated sources"), (f'href="/phones/{p["slug"]}/"', "link to its line page")]:
            if need not in t:
                fail(f"{rel}: missing {why}")
        if (x.get("verdict") or p["verdict"]) != "no" and "<h2>Use it abroad</h2>" not in t:
            fail(f"{rel}: missing use abroad")
        for i in set(re.findall(r'href="#src-([^"]+)"', t)):
            if f'id="src-{i}"' not in t:
                fail(f"{rel}: citation #{i} has no source entry")
        for i in re.findall(r'id="src-([^"]+)"', t):
            if i in src and not own_page(src[i]["url"]):
                fail(f"{rel}: cites {i}, not a {mk or brand} page")
        if "!" in re.sub(r"<!doctype html>|<!--.*?-->|<script.*?</script>", "", t, flags=re.S | re.I):
            fail(f"{rel}: exclamation mark in the page")
        if t.count('class="partner"') != 1:
            fail(f"{rel}: needs exactly one partner box")
        if FREEZE[0] <= x["publish_at"] < FREEZE[1] and FROZEN.search(t):
            fail(f"{rel}: published {x['publish_at']}, links the Turkey, Egypt or Albania page (new links frozen until {FREEZE[1]})")
        # links both ways
        if f'href="{url}"' not in lt:
            fail(f"phones/{p['slug']}/index.html: does not link its exact model {url}")
        hub = D / "phones" / brand / "index.html"
        if hub.exists() and f'href="{url}"' not in hub.read_text(encoding="utf-8"):
            fail(f"phones/{brand}/index.html: does not link {url}")
        if f'href="{url}"' not in (D / "phones/index.html").read_text(encoding="utf-8"):
            fail(f"phones/index.html: does not link {url}")
        if f"https://esim.win{url}" not in llms or f"### {x['name']}\nPage: https://esim.win{url}" not in full:
            fail(f"llms files: no entry for {url}")


GUIDE_BRANDS = {"apple", "samsung", "google", "microsoft", "other", None}  # build.py Build.MAKER, null = plain section
POPULAR = {"europe", "turkey", "egypt"}                                     # build.py Build.POPULAR
# No new links to these esimgenius.ai pages from pages first published 2026-12-04 to 2026-12-14
# (a measurement on them ends 14 Dec). Guides in that window set partner_also without them.
FROZEN = re.compile(r'href="https://esimgenius\.ai/(?:[a-z]{2}/)?(?:turkey|egypt|albania)(?:/unlimited)?[/?"]')
FREEZE = ("2026-12-04", "2026-12-15")
GUIDE_BANNED = [r"always work", r"always fix", r"guarantee", r"refund", r"price", r"cost", r"[$€£]\s?\d", r"\d\s?(?:USD|EUR|GBP)\b",
                r"eSIM Genius", r"support team", r"customer (?:support|service)", r"live chat"]


def check_guides(D, locs, review, today=None):
    """W3 guides: data/guides.json rules, /guides/<slug>/ pages, the /guides/ hub, llms files."""
    import datetime as dt
    phones = json.loads((ROOT / "data/phones.json").read_text())
    src = phones["sources"]
    try:
        guides = json.loads((ROOT / "data/guides.json").read_text(encoding="utf-8"))["guides"]
    except (OSError, ValueError, KeyError) as ex:
        fail(f"data/guides.json unreadable ({ex})")
        return
    today = today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    slugs = [g.get("slug", "") for g in guides]
    if len(set(slugs)) != len(slugs):
        fail("data/guides.json: duplicate slugs")
    words = lambda s: re.sub(r"\*\*|\[|\]\([^)]*\)", "", s)
    for g in guides:
        s = g.get("slug", "")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", s):
            fail(f"guide slug {s!r} is not lowercase-hyphen")
        for k in ("publish_at", "checked"):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", g.get(k) or ""):
                fail(f"guide {s}: {k} is not a date")
        if len(g.get("title", "")) > 75:
            fail(f"guide {s}: title over 75 characters")
        if not 50 <= len(g.get("desc", "")) <= 170:
            fail(f"guide {s}: description should be 50 to 170 characters")
        if not 4 <= len(g.get("faq", [])) <= 6:
            fail(f"guide {s}: {len(g.get('faq', []))} questions (want 4 to 6)")
        makers = [x for x in g["sections"] if x.get("brand") in ("apple", "samsung", "google") and x["steps"]]
        if len({x["brand"] for x in makers}) < 2:
            fail(f"guide {s}: steps for fewer than two phone makers")
        for sec in g["sections"]:
            if sec.get("brand") not in GUIDE_BRANDS:
                fail(f"guide {s}/{sec.get('id')}: unknown brand {sec.get('brand')!r} (build.py MAKER)")
            if "jump" in sec and not (isinstance(sec["jump"], str) and sec["jump"].strip() and sec.get("brand")):
                fail(f"guide {s}/{sec.get('id')}: 'jump' must be a label on a maker section")
        makers += [x for x in g["sections"] if x.get("brand") == "microsoft" and x["steps"]]
        also = g.get("partner_also")
        if also is not None and (not isinstance(also, list) or not set(also) <= POPULAR):
            fail(f"guide {s}: partner_also must be a list from {sorted(POPULAR)}")
        if FREEZE[0] <= g.get("publish_at", "") < FREEZE[1] and (also is None or set(also) & {"turkey", "egypt"}):
            fail(f"guide {s}: published {g['publish_at']}, its partner box may not link Turkey or Egypt before {FREEZE[1]}")
        items = [g["short"]] + [x for sec in g["sections"] for x in sec["steps"] + sec["notes"]] + \
                [{"t": f["q"] + " " + f["a"], "s": f["s"]} for f in g["faq"]]
        for x in items:
            for i in x["s"]:
                if i not in src:
                    fail(f"guide {s}: unknown source {i}")
        for sec in makers:
            for x in sec["steps"]:
                if not x["s"]:
                    fail(f"guide {s}/{sec['id']}: maker step without a maker source: {x['t'][:50]}")
        for x in items + [{"t": g["title"] + " " + g["h1"] + " " + g["desc"] + " " + g["lede"]}]:
            txt = words(x["t"])
            for rx in GUIDE_BANNED:
                if re.search(rx, txt, flags=re.I):
                    fail(f"guide {s}: {rx!r} in {txt[:60]}…")
            if "!" in txt:
                fail(f"guide {s}: exclamation mark in {txt[:60]}…")
            if "Mobile data" in txt and "iPhone" in txt and "Cellular" not in txt:
                fail(f"guide {s}: iPhone text without Cellular wording: {txt[:60]}…")

        live = review or g["publish_at"] <= today
        f = D / "guides" / s / "index.html"
        url = f"/guides/{s}/"
        if not live:
            if f.exists():
                fail(f"guide {s} is built before its publish date {g['publish_at']}")
            if url in locs:
                fail(f"guide {s} is in the sitemap before its publish date")
            continue
        if not f.exists():
            fail(f"guide {s}: page missing (publish date {g['publish_at']})")
            continue
        rel = f"guides/{s}/index.html"
        t = f.read_text(encoding="utf-8")
        if url not in locs:
            fail(f"{rel}: not in the sitemap")
        art = re.search(r'<article class="guide">(.*?)</article>', t, flags=re.S)
        if not art:
            fail(f"{rel}: no <article class=\"guide\">")
            continue
        body = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<sup>.*?</sup>", "", art.group(1), flags=re.S)))
        n = len(body.split())
        if not 600 <= n <= 900:
            fail(f"{rel}: {n} words in the guide (want 600 to 900)")
        lds = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, flags=re.S)]
        faq = [j for j in lds if j.get("@type") == "FAQPage"]
        artl = [j for j in lds if j.get("@type") == "Article"]
        if not faq:
            fail(f"{rel}: no FAQPage JSON-LD")
        else:
            qs = faq[0]["mainEntity"]
            if len(qs) != len(g["faq"]) or t.count("<details>") != len(qs):
                fail(f"{rel}: FAQ data, visible questions and data/guides.json differ")
            for q in qs:
                if not q.get("name") or not q.get("acceptedAnswer", {}).get("text") or "**" in q["acceptedAnswer"]["text"]:
                    fail(f"{rel}: FAQ entry empty or with raw markup")
        if not artl:
            fail(f"{rel}: no Article JSON-LD")
        elif artl[0].get("datePublished") != g["publish_at"] or not artl[0].get("dateModified"):
            fail(f"{rel}: Article JSON-LD dates wrong")
        if "BreadcrumbList" not in t:
            fail(f"{rel}: no BreadcrumbList")
        if t.count('class="partner"') != 1:
            fail(f"{rel}: needs exactly one partner box")
        box = re.search(r'<aside class="partner".*?</aside>', t, flags=re.S)
        if box and g.get("partner_also") is not None:
            slugs = re.findall(r'href="https://esimgenius\.ai/([a-z-]*)\?ref=', box.group(0))
            if not set(slugs) <= {"destinations"} | set(g["partner_also"]):
                fail(f"{rel}: partner box links {sorted(set(slugs))}, data/guides.json allows {g['partner_also']}")
        if FREEZE[0] <= g["publish_at"] < FREEZE[1] and FROZEN.search(t):
            fail(f"{rel}: links the Turkey, Egypt or Albania page (new links frozen until {FREEZE[1]})")
        if "<h2>Sources</h2>" not in t or ", read " not in t:
            fail(f"{rel}: no dated sources")
        for i in set(re.findall(r'href="#src-([^"]+)"', t)):
            if f'id="src-{i}"' not in t:
                fail(f"{rel}: citation #{i} has no source entry")
        for i in re.findall(r'id="src-([^"]+)"', t):
            if i not in src:
                fail(f"{rel}: cites unknown source {i}")
        if "**" in t or re.search(r"\]\(/", t):
            fail(f"{rel}: raw markup left in the page")
        if "!" in re.sub(r"<!doctype html>|<!--.*?-->|<script.*?</script>", "", t, flags=re.S | re.I):
            fail(f"{rel}: exclamation mark in the page")
        for rx in GUIDE_BANNED:
            if re.search(rx, body, flags=re.I):
                fail(f"{rel}: {rx!r} in the guide text")

    hub = D / "guides/index.html"
    if not hub.exists():
        fail("guides/index.html (guides hub) missing")
        return
    if "/guides/" not in locs:
        fail("/guides/ missing from the sitemap")
    ht = hub.read_text(encoding="utf-8")
    live = [g for g in guides if review or g["publish_at"] <= today]
    for g in guides:
        linked = f'href="/guides/{g["slug"]}/"' in ht
        if (g in live) != linked:
            fail(f"guides hub: {g['slug']} {'not linked' if g in live else 'linked before its publish date'}")
    il = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', ht, flags=re.S)]
    il = [j for j in il if j.get("@type") == "ItemList"]
    if not il or len(il[0]["itemListElement"]) != len(live):
        fail("guides hub: ItemList JSON-LD does not match the live guides")
    llms = (D / "llms.txt").read_text(encoding="utf-8")
    full = (D / "llms-full.txt").read_text(encoding="utf-8")
    for g in live:
        if f"https://esim.win/guides/{g['slug']}/" not in llms:
            fail(f"llms.txt does not list the guide {g['slug']}")
        if f"### {g['h1']}" not in full:
            fail(f"llms-full.txt has no text for the guide {g['slug']}")
    for g in guides:
        if g not in live and f"/guides/{g['slug']}/" in llms + full:
            fail(f"llms files name the guide {g['slug']} before its publish date")


def check_embed(D, locs):
    """W4 embeddable checker: /embed/ page with the code, the frame embed/checker.html, framing headers."""
    page, frame = D / "embed/index.html", D / FRAME
    if not page.exists() or not frame.exists():
        fail("embed/index.html or embed/checker.html missing")
        return
    t, f = page.read_text(encoding="utf-8"), frame.read_text(encoding="utf-8")
    if "/embed/" not in locs:
        fail("/embed/ missing from the sitemap")
    if "/embed/checker" in locs or "/embed/checker.html" in locs:
        fail("the embed frame is in the sitemap")
    code = re.search(r'<code id="snippet"[^>]*>(.*?)</code>', t, flags=re.S)
    if not code:
        fail("embed/index.html: no copy-paste snippet")
    else:
        snip = html.unescape(code.group(1))
        for need in ['<iframe src="https://esim.win/embed/checker"', 'sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox"',
                     'title="', 'height="', 'loading="lazy"']:
            if need not in snip:
                fail(f"embed snippet lacks {need!r}")
        if "<script" in snip or "esimgenius" in snip:
            fail("embed snippet must be a plain iframe (no script, no partner link)")
    if 'src="/embed/checker.html"' not in t or 'id="copy"' not in t:
        fail("embed/index.html: no live preview or no Copy button")
    if 'class="partner"' in t:
        fail("embed/index.html: no partner box on the embed page")
    # the frame
    if 'name="robots" content="noindex,indexifembedded"' not in f:
        fail("embed frame: needs robots noindex,indexifembedded")
    if not re.search(r'<p class="credit"><span>Phone check by <a href="https://esim\.win/">eSIM\.win</a></span>', f):
        fail("embed frame: credit line 'Phone check by eSIM.win' with a link is missing")
    if '<base target="_blank">' not in f:
        fail("embed frame: links must open in a new tab (<base target=\"_blank\">)")
    for bad, why in [("esimgenius", "partner link"), ('class="partner"', "partner box"), ("style=", "inline style (blocked by its CSP)"),
                     (" onsubmit=", "inline handler (blocked by its CSP)"), (" onclick=", "inline handler (blocked by its CSP)")]:
        if bad in f:
            fail(f"embed frame: {why}")
    for m in re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", f):
        fail(f"embed frame: inline script {m} (blocked by its CSP)")
    for u in re.findall(r'(?:href|src)="(https?://[^"]+)"', f):
        if not u.startswith("https://esim.win/"):
            fail(f"embed frame: outside URL {u}")
    for need in ['id="phone"', 'id="verdict"', 'id="steps"']:
        if need not in f:
            fail(f"embed frame: {need} missing (the checker needs it)")
    js = [D / a.lstrip("/") for a in re.findall(r'(?:src|href)="(/assets/[^"]+)"', f)]
    if not any(re.search(r"/checker\.[0-9a-f]{10}\.js$", str(x)) for x in js):
        fail("embed frame does not load the shared checker.js")
    home = (D / "index.html").read_text(encoding="utf-8")
    home_js = re.search(r'src="(/assets/checker\.[0-9a-f]{10}\.js)"', home)
    if home_js and f'src="{home_js.group(1)}"' not in f:
        fail("embed frame and home page load different checker.js files (same verdict data required)")
    for x in js:
        body = x.read_text(encoding="utf-8")
        for w in ["document.cookie", "localStorage", "sessionStorage", "indexedDB", "fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket"]:
            if w in body:
                fail(f"{x.name}: {w} (the frame promises no cookies, no tracking, nothing sent)")
    hd = (D / "_headers").read_text()
    for path in ("/embed/checker", "/embed/checker.html"):
        blk = re.search(r"^" + re.escape(path) + r"\n((?:  .*\n)+)", hd, flags=re.M)
        if not blk or "frame-ancestors *" not in blk.group(1) or "default-src 'none'" not in blk.group(1):
            fail(f"_headers: {path} needs a CSP with default-src 'none' and frame-ancestors *")
    if re.search(r"X-Frame-Options", hd, flags=re.I):
        fail("_headers sets X-Frame-Options: the embed frame could not be framed")
    if "https://esim.win/embed/" not in (D / "llms.txt").read_text(encoding="utf-8"):
        fail("llms.txt does not list the embed page")


def check_this_phone(D):
    """"Check this phone" on the home page: Samsung model-number list, the panel, methodology table, JS tests."""
    try:
        codes = json.loads((ROOT / "data/model-codes.json").read_text(encoding="utf-8"))["samsung"]
    except (OSError, ValueError, KeyError) as ex:
        fail(f"data/model-codes.json unreadable ({ex})")
        return
    stems = [c.get("stem", "") for c in codes]
    if len(set(stems)) != len(stems):
        fail("data/model-codes.json: duplicate stems")
    for c in codes:
        st = c.get("stem", "")
        if not re.fullmatch(r"[A-Z]\d{3}", st):
            fail(f"model-codes: bad stem {st!r}")
        if not c.get("name", "").startswith("Galaxy "):
            fail(f"model-codes {st}: name should start with 'Galaxy ': {c.get('name')!r}")
        u = c.get("url", "")
        if not u.startswith("https://www.samsung.com/") or f"sm-{st.lower()}" not in u:
            fail(f"model-codes {st}: source must be a samsung.com page naming the model number: {u}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", c.get("read", "")):
            fail(f"model-codes {st}: no read date")
        if not c.get("codes") or any(not x.startswith(f"SM-{st}") for x in c["codes"]):
            fail(f"model-codes {st}: codes seen on the page must start with SM-{st}")
        if not c.get("page"):
            fail(f"model-codes {st}: no page label")
    home = (D / "index.html").read_text(encoding="utf-8")
    for need in ['id="thisphone"', 'id="test"']:
        if need not in home:
            fail(f"index.html: {need} missing (Check this phone)")
    m = re.search(r'src="(/assets/checker\.[0-9a-f]{10}\.js)"', home)
    js = (D / m.group(1).lstrip("/")).read_text(encoding="utf-8") if m else ""
    for c in codes:
        if f'"{c["stem"]}":' not in js:
            fail(f"checker.js lacks the Samsung model number {c['stem']}")
    meth = (D / "methodology/index.html").read_text(encoding="utf-8")
    if 'id="this-phone"' not in meth or 'href="/methodology/samsung-model-numbers/"' not in meth:
        fail("methodology: no 'Check this phone' section (#this-phone) linking the Samsung model numbers")
    sp = D / "methodology/samsung-model-numbers/index.html"
    if not sp.exists():
        fail("methodology/samsung-model-numbers/ missing")
        return
    st = sp.read_text(encoding="utf-8")
    for c in codes:
        row = re.search(r"<tr><th scope=\"row\" data-l=\"Model number\"><code>SM-" + c["stem"] + r"…</code></th><td[^>]*>(.*?)</td><td[^>]*><a href=\"([^\"]+)\"", st)
        if not row or html.unescape(row.group(1)) != c["name"] or html.unescape(row.group(2)) != c["url"]:
            fail(f"samsung-model-numbers: row for SM-{c['stem']} missing or not matching data/model-codes.json")
    if not (ROOT / "tests/checker.test.mjs").exists():
        fail("tests/checker.test.mjs missing")
        return
    import os
    import shutil
    node = shutil.which("node")
    ver = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip() if node else ""
    vm_ = re.match(r"v(\d+)\.(\d+)", ver)
    if not vm_ or (int(vm_.group(1)), int(vm_.group(2))) < (20, 10):
        warn(f"node 20.10 or newer not found ({ver or 'none'}): tests/checker.test.mjs not run")
        return
    r = subprocess.run([node, "--test", "--test-concurrency=2", str(ROOT / "tests/checker.test.mjs")],
                       capture_output=True, text=True, env={**os.environ, "ESIMWIN_DIR": str(D)}, timeout=120)
    if r.returncode != 0:
        lines = [l for l in (r.stdout + r.stderr).splitlines() if re.search(r"not ok|error|expected|actual", l, flags=re.I)]
        fail("tests/checker.test.mjs failed:\n" + "\n".join(lines[:25]))
    else:
        print("node tests: " + (re.search(r"# pass \d+", r.stdout).group(0) if re.search(r"# pass \d+", r.stdout) else "ok"))


ENGLISH = re.compile(r"\b(?:the|your|with|and|phones?|doesn't|isn't|which|from|this|that|are|has|says|lists?|sold|read)\b", re.I)


def check_languages(D, review, today=None):
    """Translated pages: complete set, right language tags both ways, no English left, links stay in the language."""
    import datetime as dt
    import translate
    today = today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    langs = json.loads((ROOT / "data/site.json").read_text()).get("languages", {})
    for code, x in langs.items():
        for m in translate.dictionary_errors(code):
            fail(f"i18n/{code}.json: {m}")
        live = review or x["publish_at"] <= today
        if not live:
            if (D / code).exists():
                fail(f"/{code}/ exists before its launch date {x['publish_at']}")
            continue
        n = 0
        for path, f in translate.paths_of(D).items():
            en, g = f.read_text(encoding="utf-8"), D / code / path.lstrip("/") / "index.html"
            if not g.exists():
                (fail if review else warn)(f"{path}: no {code} page")
                if 'hreflang="' in en:
                    fail(f"{path}: hreflang to a {code} page that does not exist")
                continue
            n += 1
            t, w = g.read_text(encoding="utf-8"), f"/{code}{path}"
            alt = translate.alternates(path, [code])
            if alt not in en or alt not in t:
                fail(f"{w}: hreflang set missing on the {'English' if alt not in en else code} page")
            for need in (f'<html lang="{code}">', f'<link rel="canonical" href="https://esim.win{w}">',
                         f'<meta property="og:url" content="https://esim.win{w}">', f'href="{path}" hreflang="en"'):
                if need not in t:
                    fail(f"{w}: lacks {need}")
            if f'href="{w}" hreflang="{code}"' not in en:
                fail(f"{path}: header lacks the {code} link")
            for u in re.findall(r'<a (?!class="lang")[^>]*?href="(/[^"#?]*)', t):
                if not u.startswith(f"/{code}/") and (D / code / u.lstrip("/") / "index.html").exists():
                    fail(f"{w}: links the English page {u}")
            for u in re.findall(r'href="(https://esimgenius\.ai[^"]*)"', t):
                if not re.match(r"https://esimgenius\.ai/%s(?:[/?]|$)" % code, u):
                    fail(f"{w}: partner link not in {code}: {u}")
            body = re.sub(r'<li id="src-.*?</li>|<code>.*?</code>|<a class="lang".*?</a>|<a [^>]*rel="noopener"[^>]*>.*?</a>', " ", t, flags=re.S)
            left = [m.group(0) for m in re.finditer(r".{0,30}" + ENGLISH.pattern + r".{0,30}", re.sub(r"https?://\S+", " ", visible(body)), flags=re.I)]
            left = [s for s in left if "(" not in s and "„" not in s]   # an English menu name in brackets is on purpose
            if left:
                warn(f"{w}: English left? " + " | ".join(s.strip() for s in left[:4]))
        print(f"{code}: {n} translated pages checked")


def smoke(D, urls):
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    proc = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(D)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(50):
            try:
                urllib.request.urlopen(base + "/", timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        # http.server has no clean URLs: /legal is served from /legal.html
        paths = [u if (u.endswith("/") or u.endswith(".txt") or u.endswith(".xml")) else u + ".html" for u in urls]
        paths += ["/robots.txt", "/llms.txt", "/llms-full.txt", "/sitemap.xml", "/sitemap.txt", "/404.html",
                  "/data/esim-win-phones.json", "/data/esim-win-phones.csv"]
        key = json.loads((ROOT / "data/site.json").read_text()).get("indexnow_key")
        if key:
            paths.append(f"/{key}.txt")
        for u in paths:
            try:
                r = urllib.request.urlopen(base + u, timeout=5)
                if r.status != 200:
                    fail(f"smoke: {u} → {r.status}")
            except urllib.error.HTTPError as ex:
                fail(f"smoke: {u} → {ex.code}")
        try:
            urllib.request.urlopen(base + "/no-such-page/", timeout=5)
            fail("smoke: missing page did not 404")
        except urllib.error.HTTPError as ex:
            if ex.code != 404:
                fail(f"smoke: missing page → {ex.code}")
        print(f"smoke: {len(paths)} URLs fetched from a local http.server")
    finally:
        proc.terminate()
        proc.wait()


if __name__ == "__main__":
    main()
