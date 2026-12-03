#!/usr/bin/env python3
"""Self-check for the built site (stdlib only).

    python3 check.py              check the live build in the repo root
    python3 check.py --dir _review   check the full review build (python3 build.py --all)
    python3 check.py --no-serve   skip the local http.server smoke run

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
        if "/phones/" in "/" + rel and rel != "phones/index.html" and "FAQPage" not in t:
            fail(f"{rel}: model page without FAQPage JSON-LD")
        for href in re.findall(r'(?:href|src)="(/[^"]*)"', t):
            if not resolves(href):
                fail(f"{rel}: broken internal link {href}")
        for anchor in re.findall(r'href="#([^"]+)"', t):
            if f'id="{anchor}"' not in t:
                fail(f"{rel}: missing anchor #{anchor}")
        for tag in re.findall(r'<a [^>]*href="https://esimgenius\.ai[^"]*"[^>]*>', t):
            if rel != "about/index.html" and 'rel="sponsored' not in tag:
                fail(f"{rel}: partner link without rel=sponsored: {tag}")
            if rel != "about/index.html" and "ref=PTCNMSOK" not in tag:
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
    for p in gen:
        if 'href="/data/"' not in p.read_text(encoding="utf-8") and p.relative_to(D).as_posix() != "data/index.html":
            fail(f"{p.relative_to(D).as_posix()}: footer lacks the Open data link")
    for f in (ROOT / "data").glob("*.json"):
        banned_in(f.read_text(), f"data/{f.name}")
    if "Sitemap: https://esim.win/sitemap.xml" not in (D / "robots.txt").read_text():
        fail("robots.txt lacks the sitemap line")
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
        for m in p.get("models", []):
            if set(m) - {"name", "codes", "esim", "dual", "note", "sources"}:
                fail(f"{p['slug']}/{m.get('name')}: unexpected fields {sorted(set(m))}")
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
    for day, n in per_day.items():
        if n > 5 and day >= phones.get("launch_date", "0"):
            fail(f"{n} Apple/Samsung/Google pages scheduled on {day} (max 5 a day)")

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
        paths += ["/robots.txt", "/llms.txt", "/llms-full.txt", "/sitemap.xml", "/404.html",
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
