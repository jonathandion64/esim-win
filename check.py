#!/usr/bin/env python3
"""Self-check for the built site (stdlib only).

    python3 check.py              check the live build in the repo root
    python3 check.py --dir _review   check the full review build (python3 build.py --all)
    python3 check.py --no-serve   skip the local http.server smoke run

Exit code 1 on any FAIL. WARN lines do not fail the run.
"""
import argparse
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
    for f in ["llms.txt", "robots.txt"]:
        banned_in((D / f).read_text(), f)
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
        paths += ["/robots.txt", "/llms.txt", "/sitemap.xml", "/404.html"]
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
