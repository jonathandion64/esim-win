#!/usr/bin/env python3
"""Tell IndexNow (Bing, Yandex, Seznam, Naver and others) which URLs just changed.

    python3 indexnow.py --old OLD_SITEMAP            ping for real (used by publish.yml)
    python3 indexnow.py --old OLD_SITEMAP --dry-run  only print the URLs it would send

Compares the sitemap from before the build (--old) with the one in the repo
root: a URL that is new, or whose <lastmod> changed, is sent. Before sending it
waits until https://esim.win/sitemap.xml serves the new sitemap, so the pages
are deployed when the search engines come to fetch them. The key comes from
data/site.json and is served at https://esim.win/<key>.txt (public by design).

Never fails the caller: every problem is printed as a GitHub warning and the
exit code stays 0. Standard library only.
"""
import argparse
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://esim.win"
HOST = "esim.win"
ENDPOINT = "https://api.indexnow.org/indexnow"
UA = "esim.win-publish (+https://esim.win/)"


def entries(xml):
    return dict(re.findall(r"<loc>(.*?)</loc><lastmod>(.*?)</lastmod>", xml))


def changed(old_xml, new_xml):
    old, new = entries(old_xml), entries(new_xml)
    return [u for u, m in new.items() if old.get(u) != m]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, r.read().decode("utf-8", "replace")


def wait_live(new_xml, wait):
    end = time.time() + wait
    while True:
        try:
            status, body = get(f"{SITE}/sitemap.xml?v={int(time.time())}")
            if status == 200 and body.strip() == new_xml.strip():
                return True
        except (OSError, urllib.error.URLError):
            pass
        if time.time() > end:
            return False
        time.sleep(20)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True, help="sitemap.xml from before the build")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--wait", type=int, default=600, help="seconds to wait for the deploy (default 600)")
    a = ap.parse_args()

    old_path = Path(a.old)
    old_xml = old_path.read_text(encoding="utf-8") if old_path.exists() else ""
    new_xml = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    urls = changed(old_xml, new_xml)[:10000]
    key = json.loads((ROOT / "data/site.json").read_text(encoding="utf-8")).get("indexnow_key", "")
    print(f"IndexNow: {len(urls)} new or updated URL(s)")
    for u in urls:
        print("  ", u)
    if not urls:
        return
    if not re.fullmatch(r"[A-Za-z0-9-]{8,128}", key or ""):
        print("::warning::IndexNow: no valid indexnow_key in data/site.json, nothing sent")
        return
    if not (ROOT / f"{key}.txt").exists():
        print(f"::warning::IndexNow: key file {key}.txt missing from the build, nothing sent")
        return
    if a.dry_run:
        print("IndexNow: dry run, nothing sent")
        return
    if not wait_live(new_xml, a.wait):
        print(f"::warning::IndexNow: the live sitemap did not match the new build after {a.wait}s; pinging anyway")
    payload = json.dumps({"host": HOST, "key": key, "keyLocation": f"{SITE}/{key}.txt", "urlList": urls}).encode()
    req = urllib.request.Request(ENDPOINT, data=payload, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"IndexNow: HTTP {r.status} (200 or 202 = accepted)")
    except urllib.error.HTTPError as ex:
        print(f"::warning::IndexNow: HTTP {ex.code} {ex.reason}")
    except OSError as ex:
        print(f"::warning::IndexNow: request failed ({ex})")


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:  # never fail the publish
        print(f"::warning::IndexNow: {type(ex).__name__}: {ex}")
