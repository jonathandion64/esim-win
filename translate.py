#!/usr/bin/env python3
"""Translated copies of the built English pages (Python 3 standard library only).

    python3 translate.py de --extract          list every English text the German pages need
                                               → i18n/de.todo.json (only what i18n/de.json lacks)
    python3 translate.py de --check            check i18n/de.json (placeholders, tags, banned words)
    python3 translate.py de [--dir _review]    write <dir>/de/… from the English pages in <dir>

How it works: the English page is the only template. Each block of text becomes a key in which tags are
numbered (<1>…</1>), source marks are <r1/>, and phone names, dates and model codes are {p1}, {d1}, {c1}.
A translation keeps every one of them, so a fact can't change in translation. A page with one missing
text is not written: it is reported, and the English page stays the only version. build.py calls build()
for every language in data/site.json whose publish_at has come (and always in the review build).
"""
import argparse
import html
import json
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://esim.win"
SHOP = "https://esimgenius.ai"
# English only: the legal text, the open data page, the embed page and its frame, the error page
SECTIONS = ("index.html", "phones", "guides", "data-calculator", "about", "methodology")
INLINE = {"a", "b", "strong", "em", "i", "code", "span", "br", "small", "abbr", "time", "sup", "sub", "kbd", "mark", "wbr"}
ATTRS = ("alt", "aria-label", "placeholder", "title", "data-l")
META = {"description", "og:title", "og:description"}
REFTAG = re.compile(r'(?:<sup><a href="#src-[^"]+">\[\d+\]</a></sup>|<code>[^<]*</code>)')
TAG = re.compile(r"<(/?)([a-z][a-z0-9]*)([^>]*?)(/?)>")
DATE = re.compile(r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) 20\d\d\b")
CODE = re.compile(r"\b(?:SM-[A-Z]\d{3}[A-Z0-9]*(?:/[A-Z0-9]+)*…?|A\d{4}|G[A-Z0-9]{4}|G-?\d{3}[A-Z])(?![\w])")
TOKEN = re.compile(r"</?\d+/?>|<r\d+/>|\{[pdc]\d+\}")
BANNED = ["SimOptions", "Sparks", "1GLOBAL", "+1", "fair use", "daily cap", "daily limit", "Jonathan", "Dion"]
MONTHS = {"de": dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
                         "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()))}


def phone_names():
    d = json.loads((ROOT / "data/phones.json").read_text(encoding="utf-8"))
    names = set()
    for x in d["phones"] + d.get("exact", []):
        for k in ("line", "name", "short", "title"):
            if isinstance(x.get(k), str) and x[k] != "vivo":   # an exact page's "line" is a slug, here also the brand's name
                names.add(x[k])
        for m in x.get("models", []) or []:
            names.add(m["name"])
    names |= set(json.loads((ROOT / "data/model-codes.json").read_text(encoding="utf-8")).get("names", []))
    # Only real phone names: a line such as "iPhone bought in mainland China" has words to translate
    ok = re.compile(r"^(?:Phone \(|Phone 2 Pro$|iPhone|Galaxy|Pixel|Xiaomi|Redmi|POCO|vivo|Vivo|HONOR|Honor|Nothing|CMF|Oppo|OnePlus|Motorola|Sony|Huawei|Note)\b")
    # (page titles such as "iPhone 17e eSIM: yes, …" sit in the same fields: those are texts, not names)
    word = re.compile(r"\b(?:bought|older|newer|any|series|line|generation|other|or|and|models?|eSIM)\b", re.I)
    return sorted((n for n in names if ok.match(n) and not word.search(n)), key=len, reverse=True)


PHONES_OF = {"de": "{}-Handys"}   # "Honor phones" is a line name in our data
NAMES = phone_names()
MODEL = (r"(?:Samsung )?Galaxy (?:Z (?:Flip|Fold)\d?|Note ?\d+|XCover ?\w+|Tab \w+|[SAMFJ]\d+\w*\+?)(?: (?:5G|FE|Plus|Ultra|Edge|\d)\b)*"
         r"|iPhone (?:\d+e?|XS|XR|X|SE|Air|Duo)(?: (?:mini|Plus|Pro Max|Pro|Max))?|Pixel \d+a?(?: (?:Pro XL|Pro Fold|Pro|XL|Fold))?(?: 5G)?")
NAME_RX = re.compile(r"(?<![\w-])(?:" + "|".join(re.escape(html.escape(n)) for n in NAMES) + "|" + MODEL + r")(?![\w+])")


class Key:
    """English block → key with placeholders, and back."""

    def __init__(self, src, source_item=False):
        self.map = {}
        n = {"r": 0, "t": 0, "p": 0, "d": 0, "c": 0}

        def put(kind, val, fmt):
            for k, v in self.map.items():
                if v == val and kind in "pdc" and k.startswith("{" + kind):
                    return k
            n[kind] += 1
            k = fmt.format(n[kind])
            self.map[k] = val
            return k

        s = REFTAG.sub(lambda m: put("r", m.group(0), "<r{}/>"), src)
        if source_item:
            s = re.sub(r"^\[\d+\]", lambda m: put("r", m.group(0), "<r{}/>"), s)   # a source keeps its page title as published
            s = re.sub(r"<a [^>]*>.*?</a>", lambda m: put("r", m.group(0), "<r{}/>"), s)
        stack, out, pos = [], [], 0
        for m in TAG.finditer(s):
            if re.fullmatch(r"<r\d+/>", m.group(0)):
                continue
            out.append(s[pos:m.start()])
            pos = m.end()
            if m.group(1):
                i = stack.pop() if stack else 0
                k = f"</{i}>"
                self.map[k] = m.group(0)
            else:
                n["t"] += 1
                if m.group(2) in ("br", "wbr", "svg"):
                    k = f"<{n['t']}/>"
                else:
                    k = f"<{n['t']}>"
                    stack.append(n["t"])
                self.map[k] = m.group(0)
            out.append(k)
        s = "".join(out) + s[pos:]
        s = CODE.sub(lambda m: put("c", m.group(0), "{{c{}}}"), s)
        s = NAME_RX.sub(lambda m: put("p", m.group(0), "{{p{}}}"), s)
        s = DATE.sub(lambda m: put("d", m.group(0), "{{d{}}}"), s)
        self.key = s

    def words(self):
        return bool(re.search(r"[A-Za-z]{2}|\be\.g\.", html.unescape(TOKEN.sub(" ", self.key))))

    def fill(self, text, lang):
        def one(m):
            v = self.map[m.group(0)]
            if m.group(0).startswith("{d"):
                d, mon, y = v.split()
                return f"{d}. {MONTHS[lang][mon]} {y}"
            if m.group(0).startswith("{p") and v.endswith(" phones"):
                return PHONES_OF[lang].format(v[:-7])
            return v
        return TOKEN.sub(one, text)


class Reader(HTMLParser):
    """Splits a page into (start, end, text) blocks with positions in the source file."""

    def __init__(self, src):
        super().__init__(convert_charrefs=False)
        self.src = src
        self.lines = [0]
        for ln in src.split("\n"):
            self.lines.append(self.lines[-1] + len(ln) + 1)
        self.blocks, self.attrs, self.ld = [], [], []
        self.start = None
        self.skip = 0
        self.inld = False
        self.srcitem = False
        self.feed(src)
        self.close()

    def at(self):
        ln, col = self.getpos()
        return self.lines[ln - 1] + col

    def cut(self, end):
        if self.start is not None and end > self.start:
            raw = self.src[self.start:end]
            lead = len(raw) - len(raw.lstrip())
            body = raw.strip()
            if body:
                self.blocks.append((self.start + lead, self.start + lead + len(body), body, self.srcitem))
        self.start = None

    def handle_starttag(self, tag, attrs):
        pos, txt = self.at(), self.get_starttag_text()
        d = dict(attrs)
        if not self.skip:
            for a in ATTRS:
                if d.get(a):
                    self.attrs.append((pos, txt, a, d[a]))
            if tag == "meta" and (d.get("name") or d.get("property")) in META:
                self.attrs.append((pos, txt, "content", d["content"]))
        if tag in ("script", "style", "svg"):
            if tag != "svg":
                self.cut(pos)
            self.skip += 1
            self.inld = tag == "script" and d.get("type") == "application/ld+json"
            self.ldstart = pos + len(txt)
            return
        if self.skip:
            return
        if tag in INLINE:
            if self.start is None:
                self.start = pos
        else:
            self.cut(pos)
            if tag == "li":
                self.srcitem = (d.get("id") or "").startswith("src-")

    def handle_endtag(self, tag):
        pos = self.at()
        if tag in ("script", "style", "svg"):
            self.skip = max(0, self.skip - 1)
            if self.inld:
                self.ld.append((self.ldstart, pos))
                self.inld = False
            return
        if self.skip:
            return
        if tag not in INLINE:
            self.cut(pos)
            if tag == "li":
                self.srcitem = False

    def _text(self):
        if not self.skip and self.start is None:
            self.start = self.at()

    def handle_data(self, data):
        if data.strip():
            self._text()

    def handle_entityref(self, name):
        self._text()

    def handle_charref(self, name):
        self._text()


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def pages(base):
    out = []
    for s in SECTIONS:
        p = base / s
        out += [p] if p.is_file() else sorted(p.rglob("index.html"))
    return out


LD_KEYS = ("name", "text", "headline", "description", "question")


class Lang:
    def __init__(self, lang):
        self.lang = lang
        f = ROOT / f"i18n/{lang}.json"
        self.d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"text": {}, "js": {}}
        self.missing = {}   # key → example, page
        self.gaps = set()   # pages with a missing text
        # plain-text forms, so a FAQ answer in the JSON-LD reuses the translation of the same visible text
        self.plain = {}
        for k, v in self.d["text"].items():
            strip = lambda t: re.sub(r"\s+", " ", re.sub(r"</?\d+/?>|<r\d+/>", "", html.unescape(t))).strip()
            self.plain.setdefault(strip(k), strip(v))

    def text(self, src, where, source_item=False, attr=False):
        """Translate one block. A run of sibling elements with no words between them is split into its
        elements, and source marks at either end are left out of the key, so each text is asked for once."""
        src = re.sub(r"\s+", " ", src)
        if source_item:
            return self.lookup(src, where, True, attr)
        m = re.match(r"^((?:\s*%s)*\s*)(.*?)((?:\s*%s)*\s*)$" % (REFTAG.pattern, REFTAG.pattern), src, flags=re.S)
        lead, body, tail = m.group(1), m.group(2), m.group(3)
        parts = self.split(body)
        if parts:
            return lead + "".join(a + (self.text(b, where) if b else "") + c for a, b, c in parts) + tail
        return lead + self.lookup(body, where, False, attr) + tail

    @staticmethod
    def split(s):
        """[(text + opening tag, inner, closing tag), …] when the words are all inside top-level elements."""
        out, depth, pos, start, opened = [], 0, 0, 0, 0
        for m in TAG.finditer(s):
            if m.group(2) in ("br", "wbr") or m.group(4):
                continue
            if not m.group(1):
                if depth == 0:
                    pre = s[pos:m.start()]
                    start, opened = m.end(), m
                depth += 1
            else:
                depth -= 1
                if depth == 0:
                    out.append((pre + opened.group(0), s[start:m.start()], m.group(0)))
                    pos = m.end()
        if not out or depth:
            return None
        rest = s[pos:]
        between = " ".join([a[:a.rindex("<")] for a, _, _ in out] + [rest])
        if Key(between).words():
            return None
        return out + [(rest, "", "")]

    def lookup(self, src, where, source_item, attr):
        k = Key(src, source_item)
        if not k.words():
            return k.fill(k.key, self.lang)
        t = self.d["text"].get(k.key)
        if t is None and attr:
            t = self.plain.get(html.unescape(k.key))
            if t is not None:
                t = html.escape(t)
        if t is None:
            self.missing.setdefault(k.key, {"example": src[:600], "page": where})
            self.gaps.add(where)
            return src
        return k.fill(t, self.lang)

    def url(self, u, exists):
        """Internal page → its translated copy when there is one; partner link → the shop in this language."""
        if u.startswith(SHOP):
            rest = re.sub(r"^/(?=$|[?#])", "", u[len(SHOP):])   # /de, not /de/ (that one redirects)
            return u if re.match(r"/%s(?=[/?#]|$)" % self.lang, rest) else f"{SHOP}/{self.lang}{rest}"
        full = u.startswith(SITE)
        path = u[len(SITE):] if full else u
        m = re.match(r"(/[^?#]*)(.*)", path)
        if not m or not exists(m.group(1)):
            return u
        return (SITE if full else "") + f"/{self.lang}" + m.group(1) + m.group(2)


# --------------------------------------------------------------------------- #
# Scripts: the checker's data and its own sentences
# --------------------------------------------------------------------------- #
def checker_data(base):
    f = next((base / "assets").glob("checker.*.js"))
    t = f.read_text(encoding="utf-8")
    i = t.index("var D = ") + 8
    data, end = json.JSONDecoder().raw_decode(t[i:])
    return t[:i], data, t[i + end:]


def script_strings(lang, data):
    """Runs every sentence of the checker's data through the dictionary; returns the translated data."""
    w = "assets/checker.js"
    d = json.loads(json.dumps(data))
    for k, v in d["reason"].items():
        d["reason"][k] = lang.text(html.escape(v, quote=False), w) if v else v
    for k, v in d["steps"].items():
        r = Reader(v)
        d["steps"][k] = splice(v, [(a, b, lang.text(t, w)) for a, b, t, _ in r.blocks])
    for ln in d["lines"]:
        if ln.get("reason"):
            ln["reason"] = html.unescape(lang.text(html.escape(ln["reason"]), w))
        ln["name"] = html.unescape(lang.text(html.escape(ln["name"]), w, attr=True))
    for m in d["models"]:
        if len(m) > 2 and m[2]:
            m[2] = html.unescape(lang.text(html.escape(m[2]), w, attr=True))
    return d


def splice(src, edits):
    out, pos = [], 0
    for a, b, new in sorted(edits):
        out += [src[pos:a], new]
        pos = b
    return "".join(out) + src[pos:]


LD_KEEP = {"eSIM.win", "eSIM Genius", "Arty Digital Ltd"}


def ld_walk(node, lang, where, exists):
    """Structured data: names and texts go through the dictionary, page addresses to the translated page."""
    if isinstance(node, list):
        return [ld_walk(x, lang, where, exists) for x in node]
    if not isinstance(node, dict):
        return node
    out = {}
    for k, v in node.items():
        if isinstance(v, str) and k in LD_KEYS and v not in LD_KEEP:
            out[k] = html.unescape(lang.text(html.escape(v, quote=False), where, attr=True))
        elif isinstance(v, str) and k in ("item", "url", "@id", "mainEntityOfPage"):
            out[k] = lang.url(v, exists)
        elif k == "inLanguage":
            out[k] = lang.lang
        else:
            out[k] = ld_walk(v, lang, where, exists)
    return out


def translate_page(lang, src, rel, exists, scripts):
    """English page → translated page. Texts the dictionary lacks end up in lang.missing."""
    r = Reader(src)
    edits = [(a, b, lang.text(x, rel, item)) for a, b, x, item in r.blocks]
    for a, b in r.ld:
        data = ld_walk(json.loads(src[a:b]), lang, rel, exists)
        edits.append((a, b, json.dumps(data, ensure_ascii=False, separators=(",", ":"))))
    m = re.search(r"<title>(.*?)</title>", src)
    edits = [e for e in edits if not (e[0] < m.end() and e[1] > m.start())]
    edits.append((m.start(1), m.end(1), lang.text(m.group(1), rel, attr=True)))
    tags = {}
    for pos, txt, name, val in r.attrs:
        raw = re.search(r'\s%s="([^"]*)"' % re.escape(name), txt)
        new = lang.text(raw.group(1), rel, attr=True).replace('"', "&quot;")
        tags.setdefault(pos, txt)
        tags[pos] = tags[pos].replace(f'{name}="{raw.group(1)}"', f'{name}="{new}"', 1)
    # attributes of block tags are outside the text blocks; those of inline tags sit inside them
    inside = []
    for pos, new in tags.items():
        old = src[pos:pos + len(html_tag(src, pos))]
        hit = next((e for e in edits if e[0] <= pos < e[1]), None)
        if hit is None:
            edits.append((pos, pos + len(old), new))
        elif old != new:
            inside.append((hit, old, new))
    for hit, old, new in inside:
        i = edits.index(hit) if hit in edits else next(j for j, e in enumerate(edits) if e[:2] == hit[:2])
        edits[i] = (edits[i][0], edits[i][1], edits[i][2].replace(old, new))
    t = splice(src, edits)
    t = re.sub(r'(<a [^>]*?href=")([^"]*)(")', lambda x: x.group(1) + lang.url(x.group(2), exists) + x.group(3), t)
    t = re.sub(r'(<link rel="canonical" href="|<meta property="og:url" content=")([^"]*)(")',
               lambda x: x.group(1) + lang.url(x.group(2), exists) + x.group(3), t)
    t = t.replace('<html lang="en">', f'<html lang="{lang.lang}">', 1)
    for a, b in scripts.items():
        t = t.replace(a, b)
    return t


def html_tag(src, pos):
    return src[pos:src.index(">", pos) + 1]


def scripts_for(lang, base):
    """Translated copies of checker.js and calc.js. Every listed literal must be found."""
    import hashlib
    out = {}
    head, data, tail = checker_data(base)
    data = script_strings(lang, data)
    exists = lang.exists
    for ln in data["lines"]:
        label = html.unescape(lang.text(html.escape(ln["line"]), "assets/checker.js", attr=True))
        if label != ln["line"]:   # "line" itself is a lookup key and stays English
            ln["label"] = label
        if ln.get("url"):
            ln["url"] = lang.url(ln["url"], exists)
    for m in data["models"]:
        if len(m) > 3 and m[3]:
            m[3] = lang.url(m[3], exists)
    data["how"] = lang.url(data["how"], exists)
    d, mon, y = data["checked"].split()
    data["checked"] = f"{d}. {MONTHS[lang.lang][mon]} {y}"
    code = {"checker": head + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + tail,
            "calc": next((base / "assets").glob("calc.*.js")).read_text(encoding="utf-8")}
    for name, js in code.items():
        for a, b in lang.d["js"].get(name + ".js", {}).items():
            if a not in js:
                raise SystemExit(f"{name}.js no longer contains: {a}")
            js = js.replace(a, b)
        # German text is longer: comments and indentation go, so the page keeps its weight limit
        js = re.sub(r"(?m)^[ \t]+", "", re.sub(r"(?ms)^[ \t]*/\*.*?\*/[ \t]*\n", "", js))
        f = f"assets/{name}.{lang.lang}.{hashlib.sha256(js.encode()).hexdigest()[:10]}.js"
        for old in (base / "assets").glob(f"{name}.{lang.lang}.*.js"):
            if old.name != Path(f).name:
                old.unlink()
        (base / f).write_text(js, encoding="utf-8")
        en = next(p for p in (base / "assets").glob(f"{name}.*.js") if p.name.count(".") == 2)
        out[f"/assets/{en.name}"] = "/" + f
    return out


def paths_of(base):
    return {"/" + str(p.relative_to(base)).replace("index.html", ""): p for p in pages(base)}


def alternates(path, langs):
    links = [("en", path)] + [(x, f"/{x}{path}") for x in langs] + [("x-default", path)]
    return "".join(f'<link rel="alternate" hreflang="{h}" href="{SITE}{u}">' for h, u in links)


NAMES_OF = {"en": ("EN", "English"), "de": ("DE", "Deutsch")}


def switch(path, here, langs):
    """The other languages of this page, as the last entries of the header menu."""
    out = ""
    for x in ["en"] + langs:
        if x != here:
            short, name = NAMES_OF[x]
            out += f'<a class="lang" href="{path if x == "en" else "/" + x + path}" hreflang="{x}" lang="{x}" aria-label="{name}">{short}</a>'
    return out


def mark(t, path, here, langs):
    t = re.sub(r'<link rel="alternate" hreflang="[^>]*>|<a class="lang" [^>]*>[^<]*</a>', "", t)
    t = t.replace('<meta property="og:type"', alternates(path, langs) + '\n<meta property="og:type"', 1) if langs else t
    if langs:
        i = t.index("</nav>", t.index('<header class="top">'))
        t = t[:i] + switch(path, here, langs) + t[i:]
    return t


def build(code, base):
    """Writes <base>/<code>/… and links the English pages to it. A page with a missing text is left out.
    Returns {path: translated path} of what was written."""
    lang = Lang(code)
    todo = paths_of(base)
    clean = {path: re.sub(r'<link rel="alternate" hreflang="[^>]*>\n?|<a class="lang" [^>]*>[^<]*</a>', "", f.read_text(encoding="utf-8"))
             for path, f in todo.items()}
    ready = set(todo)
    lang.exists = lambda p: p in ready
    for path, src in clean.items():
        translate_page(lang, src, path, lang.exists, {})
    ready -= lang.gaps
    scripts = scripts_for(lang, base)
    out_dir = base / code
    if out_dir.exists():
        shutil.rmtree(out_dir)
    for path in sorted(ready):
        t = translate_page(lang, clean[path], path, lang.exists, scripts)
        out = out_dir / path.lstrip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(mark(t, path, code, [code]), encoding="utf-8")
        todo[path].write_text(mark(clean[path], path, "en", [code]), encoding="utf-8")
    for path in set(todo) - ready:
        todo[path].write_text(clean[path], encoding="utf-8")
        print(f"WARN {code}: {path} has untranslated text, English only")
    if lang.missing:
        (ROOT / f"i18n/{code}.todo.json").write_text(json.dumps(lang.missing, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"WARN {code}: {len(lang.missing)} texts to translate, see i18n/{code}.todo.json")
    print(f"{code}: {len(ready)} of {len(todo)} pages")
    return {p: f"/{code}{p}" for p in ready}


def dictionary_errors(code):
    """Every translation keeps the placeholders and the numbers of its English text, and no banned word."""
    f = ROOT / f"i18n/{code}.json"
    if not f.exists():
        return [f"i18n/{code}.json is missing"]
    out = []
    for k, v in json.loads(f.read_text(encoding="utf-8"))["text"].items():
        if sorted(TOKEN.findall(k)) != sorted(TOKEN.findall(v)):
            out.append(f"placeholders differ: {k[:70]!r} → {v[:70]!r}")
        a, b = (sorted(re.findall(r"\d+", re.sub(r"&#\d+;|&#x27;", "", TOKEN.sub(" ", s)))) for s in (k, v))
        if a != b:
            out.append(f"numbers differ: {k[:70]!r} → {v[:70]!r}")
        for w in BANNED:
            if w.lower() in v.lower():
                out.append(f"banned word {w!r}: {v[:70]!r}")
    return out


def collect(lang, base):
    todo = paths_of(base)
    lang.exists = lambda p: p in todo
    for path, f in todo.items():
        translate_page(lang, f.read_text(encoding="utf-8"), str(f.relative_to(base)), lang.exists, {})
    data = checker_data(base)[1]
    script_strings(lang, data)
    for ln in data["lines"]:
        lang.text(html.escape(ln["line"]), "assets/checker.js", attr=True)


def extract(lang, base):
    collect(lang, base)
    f = ROOT / f"i18n/{lang.lang}.todo.json"
    f.write_text(json.dumps(lang.missing, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(lang.missing)} texts to translate → {f.relative_to(ROOT)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lang")
    ap.add_argument("--extract", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dir", default=".")
    a = ap.parse_args()
    if a.check:
        bad = dictionary_errors(a.lang)
        print("\n".join(bad) or f"i18n/{a.lang}.json: OK")
        raise SystemExit(1 if bad else 0)
    elif a.extract:
        extract(Lang(a.lang), (ROOT / a.dir).resolve())
    else:
        build(a.lang, (ROOT / a.dir).resolve())
