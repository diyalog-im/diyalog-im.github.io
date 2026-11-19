#!/usr/bin/env python3
"""Build the static diyalog-im.github.io site.

    python3 _src/build.py

Reads page and doc fragments from _src/, writes the published HTML in place
(index.html, aboutus/, contactus/, 404.html, docs/**/index.html) plus the docs
search index. Folders starting with "_" are not published by GitHub Pages, so
everything under _src/ stays private.

Fragment format: an HTML file that starts with a JSON header comment
    <!--meta
    {"title": "...", "description": "...", "prev": {...}, "next": {...}}
    -->
followed by the page body.
"""
import glob
import hashlib
import html
import json
import os
import re

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)
SITE = "https://diyalog-im.github.io"
BRAND = "Diyalog - Dlg Messenger"
GITHUB = "https://github.com/diyalog-im/diyalog-platform"
WEB_APP = "https://web.dlgmessenger.com"
PLAY = "https://play.google.com/store/apps/details?id=im.diyalog.diyalogapp"
APP_STORE = "https://apps.apple.com/us/app/dlg-messenger/id1449572267?ls=1"
EXT = 'target="_blank" rel="noopener noreferrer"'

UI = {
    "en": {
        "docs_menu": "Docs menu", "search": "Search docs", "on_page": "On this page",
        "prev": "Previous", "next": "Next", "language": "Language", "other_lang": "Türkçe",
        "other_code": "tr", "docs": "Docs", "headings": None,
    },
    "tr": {
        "docs_menu": "Doküman menüsü", "search": "Dokümanlarda ara", "on_page": "Bu sayfada",
        "prev": "Önceki", "next": "Sonraki", "language": "Dil", "other_lang": "English",
        "other_code": "en", "docs": "Dokümanlar",
        "headings": {"Getting started": "Başlarken", "Clients": "İstemciler",
                     "API reference": "API referansı", "More": "Diğer"},
    },
}

TURKISH_CHARS = re.compile(r"[şğıİçöüŞĞÇÖÜ]")


# ---------------------------------------------------------------- helpers

def esc(s):
    return html.escape(s, quote=True)


def asset_url(path):
    digest = hashlib.md5(open(os.path.join(ROOT, path.lstrip("/")), "rb").read()).hexdigest()[:8]
    return "%s?v=%s" % (path, digest)


def read_fragment(path):
    raw = open(path, encoding="utf-8").read()
    if not raw.startswith("<!--meta\n"):
        raise SystemExit("%s: missing <!--meta header" % path)
    end = raw.index("-->")
    meta = json.loads(raw[len("<!--meta\n"):end])
    return meta, raw[end + 3:].strip()


def write(rel_path, content):
    dest = os.path.join(ROOT, rel_path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        f.write(content)


def plain_text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


# ---------------------------------------------------------------- chrome

ICON_SUN = ('<svg class="i-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/>'
            '<path d="M12 2.5v2.2M12 19.3v2.2M4.6 4.6l1.6 1.6M17.8 17.8l1.6 1.6M2.5 12h2.2M19.3 12h2.2'
            'M4.6 19.4l1.6-1.6M17.8 6.2l1.6-1.6"/></svg>')
ICON_MOON = ('<svg class="i-moon" viewBox="0 0 24 24" aria-hidden="true">'
             '<path d="M20.5 14.2A8.5 8.5 0 0 1 9.8 3.5a8.5 8.5 0 1 0 10.7 10.7z"/></svg>')
THEME_BTN = ('<button class="theme-btn" type="button" data-theme-toggle aria-label="Switch between dark and '
             'light mode">%s%s</button>' % (ICON_SUN, ICON_MOON))


def header(active):
    def link(href, label, key):
        cur = ' aria-current="page"' if key == active else ""
        return '<a href="%s"%s>%s</a>' % (href, cur, label)

    return """<header class="nav">
  <div class="nav-in">
    <a class="skip" href="#main">Skip to main content</a>
    <a class="brand" href="/"><img src="/img/icon_logo_400h.png" alt="" width="30" height="33">Diyalog</a>
    <nav class="nav-links" aria-label="Primary">
      %s
      %s
      %s
      <a href="%s" %s>GitHub</a>
      %s
      <a class="btn btn-fill" href="/docs/overview">Get Started</a>
    </nav>
    <div class="nav-mobile">
      %s
      <button class="menu-btn" type="button" aria-expanded="false" aria-controls="drawer" data-menu-toggle>Menu</button>
    </div>
  </div>
  <nav class="drawer" id="drawer" aria-label="Mobile">
    <a href="/">Home</a>
    <a href="/docs/overview">Docs</a>
    <a href="/aboutus">About Us</a>
    <a href="/contactus">Contact Us</a>
    <a href="%s" %s>GitHub ↗</a>
    <a href="%s" %s>Try Web App ↗</a>
  </nav>
</header>""" % (
        link("/docs/overview", "Docs", "docs"), link("/aboutus", "About Us", "about"),
        link("/contactus", "Contact Us", "contact"), GITHUB, EXT, THEME_BTN, THEME_BTN,
        GITHUB, EXT, WEB_APP, EXT)


def footer(close=""):
    """The site footer. A page with a close (its fragment's part after <!--close-->) gets one closing
    screen: the close in row 1, the links and legal line in row 2 (tasteskill footer.closing)."""
    row1 = '\n    %s' % close.strip() if close else ""
    attrs = ' aria-labelledby="close-h" style="--h: 1"' if close else ""
    return """<footer class="foot closing%(cls)s"%(attrs)s>
  <div class="wrap">%(row1)s
    <div class="closing__links">
      <div class="foot-grid">
        <div class="foot-brand">
          <a class="brand" href="/"><img src="/img/icon_logo_400h.png" alt="" width="30" height="33" loading="lazy">Diyalog</a>
          <p>The healthy way of communication between companies and their customers.</p>
        </div>
        <div class="col"><p class="foot-title">Learn</p><a class="m-link m-link--bare" href="/docs/overview">Docs</a><a class="m-link m-link--bare" href="%(gh)s" %(ext)s>GitHub</a></div>
        <div class="col"><p class="foot-title">Company</p><a class="m-link m-link--bare" href="/aboutus">About Us</a><a class="m-link m-link--bare" href="/contactus">Contact Us</a><a class="m-link m-link--bare" href="/docs/privacy">Privacy and Terms</a></div>
        <div class="col"><p class="foot-title">Downloads</p><a class="m-link m-link--bare" href="%(play)s" %(ext)s>Android</a><a class="m-link m-link--bare" href="%(ios)s" %(ext)s>iPhone</a><a class="m-link m-link--bare" href="%(web)s" %(ext)s>Web App</a></div>
      </div>
      <div class="legal"><span>Copyright © 2026 Diyalog. All rights reserved.</span><span><a class="m-link m-link--bare" href="/docs/overview" hreflang="en">English</a> · <a class="m-link m-link--bare" href="/docs/tr/overview" hreflang="tr" lang="tr">Türkçe</a></span></div>
    </div>
  </div>
</footer>""" % {"gh": GITHUB, "ext": EXT, "play": PLAY, "ios": APP_STORE, "web": WEB_APP,
                "cls": " has-close" if close else "", "attrs": attrs, "row1": row1}


def layout(*, path, title, description, body, active="", lang="en", body_class="", canonical=True):
    url = SITE + path
    main_part, _, close = body.partition("<!--close-->")
    full_title = BRAND if title is None else "%s | %s" % (title, BRAND)
    canon = ""
    if canonical:
        canon = ('<link rel="canonical" href="%s">\n<link rel="alternate" href="%s" hreflang="%s">\n'
                 '<link rel="alternate" href="%s" hreflang="x-default">\n') % (url, url, lang, url)
    return """<!doctype html>
<html lang="%(lang)s" data-type="software" data-motion>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<meta property="og:type" content="website">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(url)s">
<meta property="og:image" content="%(site)s/img/icon_logo_400h.png">
<meta name="theme-color" content="#00ADA8">
<meta name="page-type" content="software">
<meta name="site-kind" content="software">
%(canon)s<link rel="icon" href="/img/favicon.png">
<link rel="alternate" type="application/rss+xml" href="/blog/rss.xml" title="Diyalog - Dlg Messenger Blog RSS Feed">
<link rel="alternate" type="application/atom+xml" href="/blog/atom.xml" title="Diyalog - Dlg Messenger Blog Atom Feed">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&amp;display=swap">
<link rel="stylesheet" href="%(css)s">
<link rel="stylesheet" href="%(mcss)s">
%(extra)s<script>try{var t=localStorage.getItem("theme");if(t==="dark"||t==="light")document.documentElement.setAttribute("data-theme",t)}catch(e){}</script>
<script defer src="%(js)s"></script>
<script type="module" src="%(mjs)s"></script>
</head>
<body class="%(bclass)s">
%(header)s
%(body)s
%(footer)s
</body>
</html>
""" % {
        "lang": lang, "title": esc(full_title), "desc": esc(description), "url": url, "site": SITE,
        "canon": canon, "css": asset_url("/assets/site/site.css"), "js": asset_url("/assets/site/site.js"),
        "mcss": asset_url(KIT + "motion/motion.css"), "mjs": asset_url(KIT + "motion/motion.js"),
        "extra": kit_head(body),
        "bclass": body_class, "header": header(active), "body": main_part, "footer": footer(close),
    }


KIT = "/assets/site/kit/"


def kit_head(body):
    """Head lines for the motion kit parts a page uses (tasteskill: motion.md, moments.md, diagrams.md)."""
    out = []
    if "data-enter" in body:
        # the hero's words wait for motion.js instead of flashing; 700ms safety mark
        out.append("<script>document.documentElement.classList.add('m-enter');"
                   "setTimeout(()=>document.documentElement.classList.add('m-enter-done'),700)</script>")
    moments = sorted(set(re.findall(r'data-moment="([a-z-]+)"', body)))
    if moments:
        out.append("<script>document.documentElement.classList.add('mo-js');"
                   "setTimeout(()=>document.documentElement.classList.add('mo-safe'),2500)</script>")
        pre = [KIT + "moments/moments.js", KIT + "moments/lib.js"] + [KIT + "moments/%s/moment.js" % m for m in moments]
        out.append("".join('<link rel="modulepreload" href="%s">' % p for p in pre))
        out.append('<script type="module" src="%s"></script>' % asset_url(KIT + "moments/moments.js"))
    if "data-diagram" in body:
        out.append('<link rel="stylesheet" href="%s">' % asset_url(KIT + "diagrams/diagram.css"))
        out.append('<script type="module" src="%s"></script>' % asset_url(KIT + "diagrams/mount.js"))
    return "".join(line + "\n" for line in out)


# ---------------------------------------------------------------- pages

def build_pages():
    for src, path, out, active in [
        ("home.html", "/", "index.html", ""),
        ("about.html", "/aboutus", "aboutus/index.html", "about"),
        ("contact.html", "/contactus", "contactus/index.html", "contact"),
        ("404.html", "/404.html", "404.html", ""),
    ]:
        meta, body = read_fragment(os.path.join(SRC, "pages", src))
        write(out, layout(path=path, title=meta.get("title"), description=meta["description"],
                          body=body, active=active, body_class=meta.get("bodyClass", ""),
                          canonical=src != "404.html"))


# ---------------------------------------------------------------- docs

def load_docs():
    docs = {}
    base = os.path.join(SRC, "content", "docs")
    for path in sorted(glob.glob(os.path.join(base, "**", "*.html"), recursive=True)):
        rel = os.path.relpath(path, base)[:-len(".html")].replace(os.sep, "/")
        meta, body = read_fragment(path)
        section = "tr" if rel.startswith("tr/") else "en"
        text = plain_text(body)
        content_lang = "tr" if len(TURKISH_CHARS.findall(text)) > 20 else "en"
        docs[rel] = dict(meta, rel=rel, url="/docs/" + rel, body=body, section=section,
                         content_lang=content_lang, text=text)
    return docs


def localize_tree(items, docs):
    """Map the EN sidebar onto the TR pages that exist, dropping empty categories."""
    out = []
    for item in items:
        if "items" in item:
            kids = localize_tree(item["items"], docs)
            if kids:
                out.append({"label": item["label"], "items": kids})
        else:
            rel = "tr/" + item["href"][len("/docs/"):]
            if rel in docs:
                out.append({"label": item["label"], "href": "/docs/" + rel})
    return out


def sidebar_for(section, sidebar, docs):
    if section == "en":
        return sidebar
    tree = []
    for group in sidebar:
        items = localize_tree(group["items"], docs)
        if items:
            tree.append({"heading": group["heading"], "items": items})
    return tree


def trail_to(items, url, trail=()):
    for item in items:
        if item.get("href") == url:
            return list(trail) + [item["label"]]
        if "items" in item:
            found = trail_to(item["items"], url, trail + (item["label"],))
            if found:
                return found
    return None


def render_items(items, url, depth=0):
    out = []
    for item in items:
        if "items" in item:
            is_open = trail_to(item["items"], url) is not None
            out.append('<details%s><summary>%s</summary><div class="sub">%s</div></details>' % (
                " open" if is_open else "", esc(item["label"]), render_items(item["items"], url, depth + 1)))
        else:
            on = item["href"] == url
            out.append('<a href="%s"%s>%s</a>' % (
                item["href"], ' class="on" aria-current="page"' if on else "", esc(item["label"])))
    return "".join(out)


def toc_for(body):
    items = []
    for level, hid, inner in re.findall(r'<h([23]) id="([^"]+)">(.*?)<a class="hash"', body, re.S):
        items.append('<a href="#%s" class="lv%s">%s</a>' % (hid, level, esc(plain_text(inner))))
    return items


def other_language_url(doc, docs):
    if doc["section"] == "en":
        rel = "tr/" + doc["rel"]
        return "/docs/" + rel if rel in docs else "/docs/tr/overview"
    rel = doc["rel"][len("tr/"):]
    return "/docs/" + rel if rel in docs else "/docs/overview"


def render_doc(doc, docs, sidebar):
    section = doc["section"]
    ui = UI[section]
    tree = sidebar_for(section, sidebar, docs)
    url = doc["url"]

    groups = []
    crumbs = None
    for group in tree:
        heading = (ui["headings"] or {}).get(group["heading"], group["heading"])
        groups.append("<h2>%s</h2>%s" % (esc(heading), render_items(group["items"], url)))
        if crumbs is None:
            found = trail_to(group["items"], url)
            if found:
                crumbs = [heading] + found[:-1]
    other_url = other_language_url(doc, docs)
    groups.append('<h2>%s</h2><a href="%s" hreflang="%s" lang="%s">%s</a>' % (
        ui["language"], other_url, ui["other_code"], ui["other_code"], ui["other_lang"]))

    crumb_html = '<a href="%s">%s</a>' % ("/docs/tr/overview" if section == "tr" else "/docs/overview", ui["docs"])
    for c in crumbs or []:
        crumb_html += " / " + esc(c)
    crumb_html += " / <b>%s</b>" % esc(doc["title"])

    pager = []
    for key, cls in (("prev", "prev"), ("next", "next")):
        link = doc.get(key)
        if link:
            arrow_l, arrow_r = ("← ", "") if key == "prev" else ("", " →")
            pager.append('<a class="card %s" href="%s" rel="%s"><small>%s</small><b>%s%s%s</b></a>' % (
                cls, link["href"], key, ui[key], arrow_l, esc(link["label"]), arrow_r))
        else:
            pager.append('<span class="%s" aria-hidden="true"></span>' % cls)

    toc = toc_for(doc["body"])
    toc_html = ('<nav class="toc" aria-label="%s"><h2>%s</h2>%s</nav>' % (ui["on_page"], ui["on_page"], "".join(toc))
                if toc else '<div class="toc" aria-hidden="true"></div>')
    body_lang = ' lang="%s"' % doc["content_lang"] if doc["content_lang"] != section else ""

    body = """<button class="docs-menu-btn" type="button" aria-expanded="false" aria-controls="docSide" data-docs-toggle>%(menu)s <span aria-hidden="true">▾</span></button>
<div class="docs">
  <aside class="side" id="docSide" aria-label="%(docs)s">
    <button class="search" type="button" data-search-open><span aria-hidden="true">⌕</span> %(search)s <kbd>Ctrl K</kbd></button>
    %(groups)s
  </aside>
  <main class="doc-main" id="main">
    <p class="crumb">%(crumbs)s</p>
    <article%(blang)s>
      <h1>%(title)s</h1>
      <div class="prose">
%(content)s
      </div>
    </article>
    <nav class="pager" aria-label="%(docs)s">%(pager)s</nav>
  </main>
  %(toc)s
</div>
<dialog class="search-dlg" id="searchDlg" aria-label="%(search)s" data-lang="%(section)s">
  <div class="search-box">
    <input type="search" placeholder="%(search)s" aria-label="%(search)s" autocomplete="off" spellcheck="false" data-search-input>
    <kbd>Esc</kbd>
  </div>
  <ul class="search-results" role="listbox" data-search-results></ul>
</dialog>""" % {
        "menu": ui["docs_menu"], "docs": ui["docs"], "search": ui["search"], "groups": "\n    ".join(groups),
        "crumbs": crumb_html, "blang": body_lang, "title": esc(doc["title"]), "content": doc["body"],
        "pager": "".join(pager), "toc": toc_html, "section": section,
    }
    return layout(path=url, title=doc["title"], description=doc["description"], body=body,
                  active="docs", lang=section, body_class="is-docs")


def build_docs():
    sidebar = json.load(open(os.path.join(SRC, "sidebar.json"), encoding="utf-8"))
    docs = load_docs()
    for doc in docs.values():
        write(os.path.join("docs", doc["rel"], "index.html"), render_doc(doc, docs, sidebar))

    index = []
    for doc in docs.values():
        heads = [plain_text(h) for h in re.findall(r"<h[2-4] id=\"[^\"]+\">(.*?)<a class=\"hash\"", doc["body"], re.S)]
        index.append({"t": doc["title"], "u": doc["url"], "l": doc["section"], "h": heads, "x": doc["text"][:1200]})
    write("assets/site/search-index.json", json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    return len(docs)


if __name__ == "__main__":
    build_pages()
    print("pages: 4, docs: %d" % build_docs())
