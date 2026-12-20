#!/usr/bin/env python3
"""Guides build for appsrankapp.com.   python3 _tools/build_guides.py

Sources
  _tools/guides/en/<slug>.html          English body fragment of each guide
  _tools/guides/<lang>/<slug>.html      the same guide in <lang> (file named by the English slug)
  _tools/guides/i18n/<lang>.json        per language: ui strings, guides index, guide metadata
                                        (slug, title, desc, h1, card), home teaser (ro), chrome
                                        labels (languages other than en and ro)

Output
  guides/<slug>/index.html, ro/ghiduri/<ro-slug>/index.html, <lang>/guides/<slug>/index.html,
  the guides index of each language, the Guides link in the header and footer of every page,
  the guides teaser on / and /ro/, the guide URLs in sitemap.xml and the Guides block of llms.txt.

The Romanian pages of this site are hand-written files (no ro_static.py step). The script is
idempotent: run it after any change to the fragments, the i18n files or the site pages.
Same recipe as topoxyapp.com/_tools/build_guides.py.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_tools" / "guides"
BASE = "https://appsrankapp.com"
APP_ID = "6762045370"
STORE = f"https://apps.apple.com/app/id{APP_ID}"
CSS_V = "20261221a"
JS_V = "20261206b"
LASTMOD = "2026-12-13"
ORG_ID = "https://vistoapps.com/#org"
ORG = {"@type": "Organization", "@id": ORG_ID, "name": "Visto Apps", "url": "https://vistoapps.com"}

LANG_ORDER = ["en", "ro", "ja", "ko"]
LANG_NAME = {"en": "English", "ro": "Română", "ja": "日本語", "ko": "한국어"}
LOCALE = {"en": "en_US", "ro": "ro_RO", "ja": "ja_JP", "ko": "ko_KR"}
CJK = ("ja", "ko")
EN_RO_ONLY = set()

GUIDES_INDEX = {
    "title": "AppsRank Guides: App Store Charts and Rankings",
    "desc": "Step by step guides to App Store top charts by country, checking an app's ranking, ranking history, top grossing, most downloaded and category charts.",
    "h1": "App Store ranking guides",
    "lede": "Plain, step by step answers to the App Store chart questions people search for most. Each guide starts with what Apple already shows for free, then how AppsRank does it on iPhone.",
}
# order = order on the guides index and the home teaser
GUIDES = {
    "app-store-top-charts-by-country": {
        "title": "App Store Top Charts by Country: How to See Them",
        "desc": "See the App Store top charts of any country for free on Apple's website, the country codes to use, and how to browse every country's charts on iPhone.",
        "h1": "How to see App Store top charts by country",
        "card": "Apple's own chart pages work for any country once you know the code. Here is how, plus the iPhone way.",
        "ct": "g-charts-country",
    },
    "check-app-store-ranking": {
        "title": "How to Check an App's App Store Ranking",
        "desc": "Check where an app ranks on the App Store: find it in the right chart and category for free, or track its overall and category rank on iPhone.",
        "h1": "How to check an app's App Store ranking",
        "card": "Which chart to look in, why an app seems missing, and how to read its rank in seconds.",
        "ct": "g-check-rank",
    },
    "app-store-ranking-history": {
        "title": "App Store Ranking History: How to Track It",
        "desc": "Apple shows only today's charts. Learn how to build an App Store ranking history for any app, by hand or on iPhone, and how to read the chart.",
        "h1": "How to get an app's App Store ranking history",
        "card": "Apple keeps no past charts. How to record an app's rank over time and read the trend.",
        "ct": "g-rank-history",
    },
    "top-grossing-apps-app-store": {
        "title": "Top Grossing Apps on the App Store: How to See Them",
        "desc": "See the top grossing apps and games on the App Store in any country, learn what the Top Grossing chart measures, and what it does not tell you.",
        "h1": "How to see the top grossing apps on the App Store",
        "card": "Apple's web charts stop at Top Free and Top Paid. Here is where Top Grossing lives and what it means.",
        "ct": "g-top-grossing",
    },
    "most-downloaded-apps-app-store": {
        "title": "Most Downloaded Apps on the App Store Right Now",
        "desc": "Find the number 1 and the most downloaded apps on the App Store right now in any country, and why no one can show you exact download numbers.",
        "h1": "How to find the most downloaded apps on the App Store",
        "card": "The number 1 app in any country right now, and what the Top Free chart can and cannot tell you.",
        "ct": "g-most-downloaded",
    },
    "app-store-category-rankings": {
        "title": "App Store Category Rankings: Top Charts by Category",
        "desc": "See App Store rankings by category, from Games to Productivity, find an app's category rank, and learn why it often matters more than the overall chart.",
        "h1": "How to see App Store rankings by category",
        "card": "Every category has its own charts. How to open them and find an app's category rank.",
        "ct": "g-category-rank",
    },
}
EN_UI = {
    "skip": "Skip to main content",
    "updated": "Updated",
    "date": "December 13, 2026",
    "cta_h2": "App Store charts, <em>on your iPhone.</em>",
    "cta_lede": "AppsRank shows Top Free, Top Paid and Top Grossing in 164 countries, with no account. Free to download.",
    "download": "Download on the App Store",
    "more_guides": "More guides",
    "read_guide": "Read the guide",
    "crumb_guides": "Guides",
    "crumb_aria": "Breadcrumb",
    "langs_label": "Also in",
    "langs_aria": "Languages",
    "nav": "Guides",
    "og_alt": "AppsRank app icon and the App Store charts screen on an iPhone",
}
EN_HOME = {"eyebrow": "Guides", "h2": "App Store chart questions, <em>answered.</em>",
           "lede": "Step by step help for the ranking questions people search for most, with Apple's free way first.",
           "all": "All guides"}


# ---------- helpers ----------
def esc(s):
    return html.escape(s, quote=True)


def load_i18n():
    out = {}
    for lang in LANG_ORDER[1:]:
        f = SRC / "i18n" / f"{lang}.json"
        if f.exists():
            out[lang] = json.loads(f.read_text())
    return out


I18N = load_i18n()


def lang_dir(lang):
    return "" if lang == "en" else "/" + lang.lower()


def index_seg(lang):
    return "ghiduri" if lang == "ro" else "guides"


def has_guide(slug, lang):
    if lang == "en":
        return True
    if slug in EN_RO_ONLY and lang != "ro":
        return False
    return slug in I18N.get(lang, {}).get("guides", {}) and (SRC / lang / f"{slug}.html").exists()


def guide_langs(slug=None):
    langs = [l for l in LANG_ORDER if l == "en" or l in I18N]
    if slug is None:
        return [l for l in langs if l == "en" or any(has_guide(s, l) for s in GUIDES)]
    return [l for l in langs if has_guide(slug, l)]


def ordered(lang):
    """The guides of a language in its own order (i18n "order"), else the English order."""
    order = I18N.get(lang, {}).get("order") or list(GUIDES)
    return [s for s in order if has_guide(s, lang)]


def gmeta(slug, lang):
    return GUIDES[slug] if lang == "en" else I18N[lang]["guides"][slug]


def gslug(slug, lang):
    return slug if lang == "en" else gmeta(slug, lang)["slug"]


def guide_path(slug=None, lang="en"):
    return f"{lang_dir(lang)}/{index_seg(lang)}/" + (f"{gslug(slug, lang)}/" if slug else "")


def guide_url(slug=None, lang="en"):
    return BASE + guide_path(slug, lang)


def ui(lang):
    return EN_UI if lang == "en" else {**EN_UI, **I18N[lang]["ui"]}


def home_path(lang):
    return "/ro/" if lang == "ro" else "/"


def alternates(slug):
    alts = [(l, guide_url(slug, l)) for l in guide_langs(slug)]
    return alts + [("x-default", guide_url(slug, "en"))]


def store_link(ct):
    assert len(ct) <= 40, ct
    return f"https://apps.apple.com/app/apple-store/id{APP_ID}?pt=127986706&amp;ct={ct}&amp;mt=8"


def check_meta(title, desc, lang):
    if lang in CJK:
        assert len(title) <= 40, (lang, title, len(title))
        assert 45 <= len(desc) <= 125, (lang, title, len(desc))
    else:
        assert len(title) <= 60, (lang, title, len(title))
        assert 100 <= len(desc) <= 154, (lang, title, len(desc))


def plain(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


# ---------- the Guides link on every existing page ----------
# Anchored on the Features link of the header nav and of the footer Explore list.
NAV_RE = re.compile(r'(<li><a href="/(?:ro/)?#features">[^<]*</a></li>)(?=<li>)')
FOOT_RE = re.compile(r'(<li><a href="/(?:ro/)?#features">[^<]*</a></li>)(?=\n)')
GUIDES_LI_RE = re.compile(r'\n?\s*<li><a href="[^"]*(?:/guides/|/ghiduri/)"[^>]*data-guides[^>]*>[^<]*</a></li>')
SITE_PAGES = ["index.html", "privacy.html", "support.html", "terms.html", "404.html"]


def guides_li(lang):
    return f'<li><a href="{guide_path(None, lang)}" data-guides>{esc(ui(lang)["nav"])}</a></li>'


def patch_site_pages():
    """Adds (or refreshes) the Guides link after Features in the nav and in the footer."""
    pages = [ROOT / n for n in SITE_PAGES] + [ROOT / "ro" / n for n in SITE_PAGES if (ROOT / "ro" / n).exists()]
    for page in pages:
        text = page.read_text()
        lang = "ro" if page.parent.name == "ro" else "en"
        li = guides_li(lang)
        new = GUIDES_LI_RE.sub("", text)
        new, n1 = NAV_RE.subn(lambda m: m.group(1) + li, new, count=1)
        new, n2 = FOOT_RE.subn(lambda m: m.group(1) + "\n                    " + li, new, count=1)
        assert n1 == 1, (page, n1)
        assert n2 == 1 or page.name == "404.html", (page, n2)
        new = re.sub(r'styles\.css\?v=[0-9a-z]+', f"styles.css?v={CSS_V}", new)
        if new != text:
            page.write_text(new)


# ---------- header and footer for guide pages ----------
def site_chrome(lang, current, slug, ct):
    """Header and footer of the support page of en or ro. The EN/RO button points to the same
    guide in the other language, the footer App Store link carries this page's own ct token.
    Other languages take the English chrome with its labels translated and the button removed."""
    src = ROOT / ("ro/support.html" if lang == "ro" else "support.html")
    page = src.read_text()
    parts = []
    for tag in ("header", "footer"):
        block = page[page.index(f"<{tag}>"):page.index(f"</{tag}>") + len(f"</{tag}>")]
        block = block.replace(' aria-current="page"', "")
        block, n = re.subn(r"([?&](?:amp;)?ct=)[^&\"]+", lambda m: m.group(1) + ct + "-ft", block)
        assert tag == "header" or n == 1, (lang, tag, n)
        if lang in ("en", "ro"):
            other = "ro" if lang == "en" else "en"
            target = guide_path(slug if slug and has_guide(slug, other) else None, other)
            block = re.sub(r'(<a class="lang-btn" href=")[^"]*(")', lambda m: m.group(1) + target + m.group(2), block)
        else:
            tr = I18N[lang].get("chrome", {})
            block = re.sub(r'<li><a class="lang-btn"[^>]*>[^<]*</a></li>', "", block)
            block = block.replace('href="/guides/"', f'href="{guide_path(None, lang)}"')

            def text(m):
                raw = m.group(1)
                t = raw.strip()
                return ">" + raw.replace(t, tr[t]) + "<" if t in tr else m.group(0)
            block = re.sub(r">([^<>]+)<", text, block)
            block = re.sub(r'\b(alt|aria-label|title)="([^"]*)"', lambda m: f'{m.group(1)}="{tr.get(m.group(2), m.group(2))}"', block)
        if current:
            gp = guide_path(None, lang)
            block = re.sub(rf'(<a href="{re.escape(gp)}")', r'\1 aria-current="page"', block, count=1)
        parts.append(block)
    return parts


# ---------- JSON-LD from the visible page ----------
def howto_from_html(body, url, lang):
    m = re.search(r'<ol class="guide-steps" data-howto="([^"]+)">(.*?)</ol>', body, re.S)
    if not m:
        return None
    steps = []
    for i, li in enumerate(re.findall(r"<li>(.*?)</li>", m.group(2), re.S), 1):
        h = re.search(r"<h3>(.*?)</h3>", li, re.S)
        steps.append({"@type": "HowToStep", "position": i, "name": plain(h.group(1)) if h else f"Step {i}",
                      "text": plain(re.sub(r"<h3>.*?</h3>", "", li, flags=re.S))})
    return {"@type": "HowTo", "@id": url + "#howto", "name": html.unescape(m.group(1)), "inLanguage": lang, "step": steps}


def faq_from_html(body):
    items = re.findall(r'<details class="faq-item">\s*<summary>(.*?)</summary>(.*?)</details>', body, re.S)
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in items]}


# ---------- page parts ----------
def guide_cards(slugs, level, lang):
    u = ui(lang)
    cards = [f'<a class="guide-card" href="{guide_path(s, lang)}"><{level}>{esc(gmeta(s, lang)["h1"])}</{level}>'
             f'<p>{esc(gmeta(s, lang)["card"])}</p><span class="guide-more" aria-hidden="true">{esc(u["read_guide"])}</span></a>'
             for s in slugs]
    return '<div class="guide-cards">\n                ' + "\n                ".join(cards) + "\n            </div>"


def lang_switcher(slug, lang):
    u = ui(lang)
    items = [f'<li><a href="{guide_path(slug, l)}" hreflang="{l}" lang="{l}">{esc(LANG_NAME[l])}</a></li>'
             for l in guide_langs(slug) if l != lang]
    if not items:
        return ""
    return (f'<nav class="guide-langs" aria-label="{esc(u["langs_aria"])}"><span>{esc(u["langs_label"])}</span>'
            f'<ul>{"".join(items)}</ul></nav>')


APPLE_SVG = ('<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M18.71 19.5C17.88 20.74 17 21.95 15.66 21.97C14.32 22 13.89 21.18 12.37 21.18C10.84 21.18 10.37 21.95 9.1 22C7.79 22.05 6.8 20.68 5.96 19.47C4.25 17 2.94 12.45 4.7 9.39C5.57 7.87 7.13 6.91 8.82 6.88C10.1 6.86 11.32 7.75 12.11 7.75C12.89 7.75 14.37 6.68 15.92 6.84C16.57 6.87 18.39 7.1 19.56 8.82C19.47 8.88 17.39 10.1 17.41 12.63C17.44 15.65 20.06 16.66 20.09 16.67C20.06 16.74 19.67 18.11 18.71 19.5ZM13 3.5C13.73 2.67 14.94 2.04 15.94 2C16.07 3.17 15.6 4.35 14.9 5.19C14.21 6.04 13.07 6.7 11.95 6.61C11.8 5.46 12.36 4.26 13 3.5Z"/></svg>')


def cta(lang, ct):
    u = ui(lang)
    return f"""
            <section class="guide-cta" aria-labelledby="cta-title">
                <h2 id="cta-title">{u["cta_h2"]}</h2>
                <p>{esc(u["cta_lede"])}</p>
                <a class="btn-glow" href="{store_link(ct)}" rel="noopener">{APPLE_SVG}<span>{esc(u["download"])}</span></a>
            </section>"""


def render(lang, title, desc, url, alts, graph, crumbs, article, og_type, current, slug, ct):
    check_meta(title, desc, lang)
    header, footer = site_chrome(lang, current, slug, ct)
    u = ui(lang)
    alt_links = "\n".join(f'    <link rel="alternate" hreflang="{h}" href="{a}">' for h, a in alts)
    others = [LOCALE[l] for l, _ in alts if l not in ("x-default", lang)]
    og_alt = "\n".join(f'    <meta property="og:locale:alternate" content="{o}">' for o in others)
    crumb_items = [{"@type": "ListItem", "position": i + 1, "name": n, "item": c} for i, (n, c) in enumerate(crumbs)]
    graph = graph + [{"@type": "BreadcrumbList", "itemListElement": crumb_items}, ORG]
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    crumb_html = "".join(
        f'<li><a href="{c.replace(BASE, "")}">{esc(n)}</a></li>' if i < len(crumbs) - 1 else f'<li aria-current="page">{esc(n)}</li>'
        for i, (n, c) in enumerate(crumbs))
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="apple-itunes-app" content="app-id={APP_ID}">
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(desc)}">
    <meta name="author" content="Visto Apps">
    <meta name="robots" content="index, follow">
    <link rel="canonical" href="{url}">
{alt_links}
    <meta property="og:type" content="{og_type}">
    <meta property="og:site_name" content="AppsRank">
    <meta property="og:title" content="{esc(title)}">
    <meta property="og:description" content="{esc(desc)}">
    <meta property="og:url" content="{url}">
    <meta property="og:image" content="{BASE}/og-image.jpg">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta property="og:image:alt" content="{esc(u["og_alt"])}">
    <meta property="og:locale" content="{LOCALE[lang]}">
{og_alt}
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{esc(title)}">
    <meta name="twitter:description" content="{esc(desc)}">
    <meta name="twitter:image" content="{BASE}/og-image.jpg">
    <meta name="theme-color" content="#301e5d" data-scrolled="#0b0716">
    <link rel="icon" type="image/webp" href="/img/icon.webp">
    <link rel="apple-touch-icon" href="/img/icon.webp">
    <link rel="preload" href="/assets/fonts/inter.woff2" as="font" type="font/woff2" crossorigin>
    <link rel="preload" href="/assets/fonts/instrument-serif.woff2" as="font" type="font/woff2" crossorigin>
    <link rel="stylesheet" href="/styles.css?v={CSS_V}">
    <script type="application/ld+json">{ld}</script>
</head>
<body>
    <div class="animated-bg" aria-hidden="true"></div>
    <a href="#main" class="skip-link">{esc(u["skip"])}</a>

    {header}

    <main id="main">
        <article class="legal-page guide">
            <nav class="crumbs" aria-label="{esc(u["crumb_aria"])}"><ol>{crumb_html}</ol></nav>
{article}
        </article>
    </main>

    {footer}
    <script src="/site.js?v={JS_V}" defer></script>
</body>
</html>
"""


def localize_links(body, lang):
    def fix(m):
        slug, rest = m.group(1), m.group(2) or ""
        if slug in GUIDES and has_guide(slug, lang):
            return f'href="{guide_path(slug, lang)}{rest}"'
        return m.group(0)
    body = re.sub(r'href="/guides/([a-z0-9-]+)/(#[^"]*)?"', fix, body)
    return body


def build_lang(lang):
    u = ui(lang)
    slugs = ordered(lang)
    home = BASE + home_path(lang)
    updated = f'<p class="last-updated">{esc(u["updated"])} <time datetime="{LASTMOD}">{esc(u["date"])}</time></p>'
    written = []
    for i, slug in enumerate(slugs):
        g = gmeta(slug, lang)
        url = guide_url(slug, lang)
        body = localize_links((SRC / lang / f"{slug}.html").read_text().strip(), lang)
        others = slugs[i + 1:] + slugs[:i]
        ct = f'{GUIDES[slug]["ct"]}-{lang.lower()}'
        article = f"""            <h1>{esc(g["h1"])}</h1>
            {updated}
            {lang_switcher(slug, lang)}
{body}
{cta(lang, ct)}
            <section class="guide-related" aria-labelledby="more-title">
                <h2 id="more-title">{esc(u["more_guides"])}</h2>
            {guide_cards(others, "h3", lang)}
            </section>"""
        graph = [{"@type": "Article", "@id": url + "#article", "headline": g["h1"], "description": g["desc"],
                  "inLanguage": lang, "datePublished": LASTMOD, "dateModified": LASTMOD, "mainEntityOfPage": url,
                  "image": BASE + "/og-image.jpg", "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
                  "about": {"@type": "MobileApplication", "name": "AppsRank", "operatingSystem": "iOS",
                            "applicationCategory": "DeveloperApplication", "installUrl": STORE, "url": BASE + "/"}}]
        howto = howto_from_html(body, url, lang)
        if howto:
            graph.append(howto)
        faq = faq_from_html(body)
        assert faq["mainEntity"], (lang, slug)
        graph.append(faq)
        crumbs = [("AppsRank", home), (u["crumb_guides"], guide_url(None, lang)), (g["h1"], url)]
        out = ROOT / guide_path(slug, lang).strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(lang, g["title"], g["desc"], url, alternates(slug), graph, crumbs, article, "article", False, slug, ct))
        written.append(out)

    gi = GUIDES_INDEX if lang == "en" else I18N[lang]["index"]
    url = guide_url(None, lang)
    article = f"""            <h1>{esc(gi["h1"])}</h1>
            {lang_switcher(None, lang)}
            <p class="guide-lede">{esc(gi["lede"])}</p>
            {guide_cards(slugs, "h2", lang)}
{cta(lang, "guides-" + lang.lower())}"""
    graph = [{"@type": "CollectionPage", "@id": url + "#page", "url": url, "name": gi["title"], "inLanguage": lang,
              "publisher": {"@id": ORG_ID},
              "mainEntity": {"@type": "ItemList", "itemListElement": [
                  {"@type": "ListItem", "position": i + 1, "url": guide_url(s, lang), "name": gmeta(s, lang)["h1"]}
                  for i, s in enumerate(slugs)]}}]
    out = ROOT / guide_path(None, lang).strip("/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(lang, gi["title"], gi["desc"], url, alternates(None), graph,
                          [("AppsRank", home), (u["crumb_guides"], url)], article, "website", True, None, "guides-" + lang.lower()))
    written.append(out)
    return written


# ---------- home teaser, sitemap, llms.txt ----------
def home_teaser(lang):
    h = EN_HOME if lang == "en" else I18N[lang]["home_section"]
    slugs = ordered(lang)
    return f"""<!--guides:start-->
        <section id="guides" class="guides-teaser" aria-labelledby="guides-title">
            <div class="container">
                <span class="section-label">{esc(h["eyebrow"])}</span>
                <h2 id="guides-title">{h["h2"]}</h2>
                <p class="section-intro">{esc(h["lede"])}</p>
            {guide_cards(slugs, "h3", lang)}
                <p class="guides-all"><a href="{guide_path(None, lang)}">{esc(h["all"])}</a></p>
            </div>
        </section>
        <!--guides:end-->
"""


def patch_home(lang):
    f = ROOT / ("ro/index.html" if lang == "ro" else "index.html")
    text = f.read_text()
    text = re.sub(r"<!--guides:start-->.*?<!--guides:end-->\n?\s*", "", text, flags=re.S)
    anchor = '</main>'
    i = text.index(anchor)
    line_start = text.rindex("\n", 0, i) + 1
    text = text[:line_start] + "    " + home_teaser(lang) + text[line_start:]
    f.write_text(text)


def patch_sitemap():
    f = ROOT / "sitemap.xml"
    text = f.read_text()
    text = re.sub(r"\s*<url>\s*<loc>[^<]*/(?:guides|ghiduri)/[^<]*</loc>.*?</url>", "", text, flags=re.S)
    rows = []
    for slug in [None] + list(GUIDES):
        alts = alternates(slug)
        for lang, url in alts[:-1]:
            rows.append("  <url>\n    <loc>" + url + "</loc>\n    <lastmod>" + LASTMOD + "</lastmod>\n" +
                        "".join(f'    <xhtml:link rel="alternate" hreflang="{h}" href="{u}"/>\n' for h, u in alts) + "  </url>")
    text = text.replace("</urlset>", "\n".join(rows) + "\n</urlset>")
    f.write_text(text)


def patch_llms():
    f = ROOT / "llms.txt"
    text = re.sub(r"\n## Guides\n.*?(?=\n## |\Z)", "", f.read_text(), flags=re.S).rstrip("\n") + "\n"
    lines = ["", "## Guides", f"- [Guides index (English)]({guide_url(None, 'en')})"]
    lines += [f"- [{GUIDES[s]['h1']}]({guide_url(s, 'en')})" for s in GUIDES]
    for lang in guide_langs()[1:]:
        gi = I18N[lang]["index"]
        lines.append(f"- [{gi['h1']} ({LANG_NAME[lang]})]({guide_url(None, lang)})")
        lines += [f"  - [{gmeta(s, lang)['h1']}]({guide_url(s, lang)})" for s in ordered(lang)]
    f.write_text(text + "\n".join(lines) + "\n")


def main():
    for slug, g in GUIDES.items():
        check_meta(g["title"], g["desc"], "en")
    cts = [g["ct"] for g in GUIDES.values()]
    assert len(set(cts)) == len(cts)
    patch_site_pages()
    written = []
    for lang in guide_langs():
        written += build_lang(lang)
    for lang in ("en", "ro"):
        if lang in guide_langs():
            patch_home(lang)
    patch_sitemap()
    patch_llms()
    print("wrote", len(written), "guide pages:", ", ".join(guide_langs()))


if __name__ == "__main__":
    main()
