#!/usr/bin/env python3
"""Bouwt bron/ om tot losse, kant-en-klare pagina's in site/.   Draaien: python3 build.py
Alleen standaard Python nodig, verder niets installeren."""
import datetime, hashlib, html, json, re, shutil, struct
from pathlib import Path
from urllib.parse import quote

HIER = Path(__file__).resolve().parent
BRON, SITE = HIER / "bron", HIER / "site"
G = json.loads((BRON / "gegevens.json").read_text("utf-8"))
DOMEIN = G["domein"]

def maat(pad):
    """Breedte en hoogte van een WebP, zodat de pagina niet verspringt tijdens het laden."""
    b = pad.read_bytes(); soort = b[12:16]
    if soort == b"VP8X":
        return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
    if soort == b"VP8L":
        n = int.from_bytes(b[21:25], "little"); return (n & 0x3FFF) + 1, ((n >> 14) & 0x3FFF) + 1
    w, h = struct.unpack("<HH", b[26:30]); return w & 0x3FFF, h & 0x3FFF

def versie(url):
    """/img/foto.webp -> /img/foto.webp?v=abc123. Nieuwe foto = nieuw adres, dus nooit een oude uit het geheugen."""
    return url + "?v=" + hashlib.sha1((BRON / url.lstrip("/")).read_bytes()).hexdigest()[:8]

def klein(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{};,>])\s*", r"\1", css)
    css = re.sub(r":\s+", ":", css).replace(";}", "}")
    return re.sub(r'url\("(/fonts/[^"]+)"\)', lambda m: f'url("{versie(m[1])}")', css).strip()

SIZES = {"vol": "100vw", "band": "(min-width: 1200px) 1120px, 100vw", "kaart": "(min-width: 1120px) 270px, (min-width: 700px) 46vw, 92vw",
         "half": "(min-width: 1200px) 520px, (min-width: 900px) 44vw, 92vw"}

def fotos(tekst):
    def doe(m):
        tag, src, alt, direct = m[0], m[1], m[2], bool(m[3])
        naam = src[5:-5]; w, h = maat(BRON / src[1:])
        voor = tekst[max(0, m.start() - 160):m.start()]
        soort = "vol" if "hero__media" in voor or "site-footer__bg" in voor else "band" if 'class="band' in voor else "kaart" if "tier__thumb" in voor else "half"
        extra = f'width="{w}" height="{h}"'
        smal = BRON / f"img/{naam}-800.webp"
        if smal.exists():
            extra += f' srcset="{versie(f"/img/{naam}-800.webp")} 800w, {versie(src)} {w}w" sizes="{SIZES[soort]}"'
        if direct or naam == "logo-liggend":
            extra += ' fetchpriority="high"' if "hero__media" in voor else ""
        else:
            extra += ' loading="lazy"'
        img = f'<img src="{versie(src)}" alt="{alt}" {extra} decoding="async">'
        if soort == "vol" and smal.exists():   # telefoon krijgt altijd de kleine versie
            klein_foto = f"/img/{naam}-mobiel.webp" if (BRON / f"img/{naam}-mobiel.webp").exists() else f"/img/{naam}-800.webp"
            img = f'<picture><source media="(max-width: 760px)" srcset="{versie(klein_foto)}">{img}</picture>'
        return img
    return re.sub(r'<img src="(/img/[^"]+\.webp)" alt="([^"]*)"( data-direct)?>', doe, tekst)

def schema(pad, kruimel, inhoud):
    graaf = list(G["structured_data"])
    if G["instagram"]:
        graaf[0] = {**graaf[0], "sameAs": [G["instagram"]]}
    if pad in ("/", "/diensten/"):
        graaf.append(G["aanbod"])
    if kruimel and pad != "/":
        graaf.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": DOMEIN + "/"},
            {"@type": "ListItem", "position": 2, "name": html.unescape(kruimel), "item": DOMEIN + pad}]})
    if pad == "/vragen/":
        plat = lambda t: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", t))).strip()
        graaf.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": plat(v), "acceptedAnswer": {"@type": "Answer", "text": plat(a)}}
            for v, a in re.findall(r'<summary>(.*?)</summary><div class="answer">(.*?)</div></details>', inhoud, re.S)]})
    return json.dumps({"@context": "https://schema.org", "@graph": graaf}, ensure_ascii=False, separators=(",", ":"))

def head(pad, titel, oms, kruimel, inhoud, css):
    url, verborgen = DOMEIN + pad, pad in ("/404.html", "/bedankt/")
    t, o = html.escape(html.unescape(titel)), html.escape(html.unescape(oms))
    r = [f"<title>{t}</title>", f'<meta name="description" content="{o}">']
    if verborgen:
        r.append('<meta name="robots" content="noindex, nofollow">')
    else:
        r += [f'<link rel="canonical" href="{url}">', f'<link rel="alternate" hreflang="nl" href="{url}">',
              f'<link rel="alternate" hreflang="x-default" href="{url}">', '<meta name="robots" content="index, follow, max-image-preview:large">']
    if G["search_console_tag"]:
        r.append(f'<meta name="google-site-verification" content="{G["search_console_tag"]}">')
    r += ['<meta name="theme-color" content="#FEF8EB">', '<meta property="og:type" content="website">', '<meta property="og:locale" content="nl_NL">',
          f'<meta property="og:site_name" content="{G["naam"]}">', f'<meta property="og:title" content="{t}">', f'<meta property="og:description" content="{o}">',
          f'<meta property="og:url" content="{url}">', f'<meta property="og:image" content="{DOMEIN}{versie("/img/og-nikola.jpg")}">',
          '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">', '<meta name="twitter:card" content="summary_large_image">',
          f'<link rel="preload" href="{versie("/fonts/fraunces.woff2")}" as="font" type="font/woff2" crossorigin>',
          f'<link rel="preload" href="{versie("/fonts/karla.woff2")}" as="font" type="font/woff2" crossorigin>',
          *([f'<link rel="preload" as="image" href="{versie("/img/zon-achtergrond-mobiel.webp")}" media="(max-width: 760px)" fetchpriority="high">'] if pad == "/" else []),
          '<link rel="icon" href="/img/favicon.svg" type="image/svg+xml">', '<link rel="manifest" href="/site.webmanifest">',
          f"<style>{css}</style>", f'<script type="application/ld+json">{schema(pad, kruimel, inhoud)}</script>']
    if G["vercel_analytics"]:
        r.append('<script defer src="/_vercel/insights/script.js"></script>')
    return "\n".join(r)

def bouw():
    bron = (BRON / "index.html").read_text("utf-8")
    sjabloon = "<!doctype html>\n" + bron.split("<!--SJABLOON-->\n")[1].split("<!--BLOK ")[0].strip() + "\n"
    blokken = dict(re.findall(r"<!--BLOK (\S+)-->\n(.*?)(?=\n<!--(?:BLOK|PAGINA))", bron, re.S))
    paginas = re.findall(r"<!--PAGINA (\S+)\ntitel: (.*?)\nomschrijving: (.*?)\nkruimel: ?(.*?)\n-->\n(.*?)(?=\n<!--PAGINA|\Z)", bron, re.S)
    css = klein((BRON / "style.css").read_text("utf-8"))
    js = re.sub(r"/\*.*?\*/", "", (BRON / "script.js").read_text("utf-8"), flags=re.S)
    js = "\n".join(l.strip() for l in js.splitlines() if l.strip())
    wa = f'https://wa.me/{G["tel_link"].lstrip("+")}'
    vast = {"tel": G["tel"], "tel_link": G["tel_link"], "mail": G["mail"], "whatsapp": wa + "?text=" + quote(G["whatsapp_tekst"]),
            "jaar": str(datetime.date.today().year), "formulier": f'method="post" action="mailto:{G["mail"]}" enctype="text/plain" data-mail="{G["mail"]}" data-app="{G["tel_link"].lstrip("+")}"'
            + (f' data-dienst="{G["formulier_url"]}"' if G["formulier_url"] else "")}
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    shutil.copytree(BRON / "img", SITE / "img"); shutil.copytree(BRON / "fonts", SITE / "fonts")
    for f in BRON.glob("google*.html"):   # bewijs voor Google Search Console, laten staan
        shutil.copy(f, SITE / f.name)
    zichtbaar, fouten = [], []
    for pad, titel, oms, kruimel, inhoud in paginas:
        for k, v in blokken.items():
            inhoud = inhoud.replace("{{blok:%s}}" % k, v)
        p = sjabloon.replace("{{inhoud}}", inhoud).replace("{{script}}", js)
        for k, v in vast.items():
            p = p.replace("{{%s}}" % k, v)
        p = fotos(p).replace("{{head}}", head(pad, titel, oms, kruimel, inhoud, css))
        p = re.sub(r'(<nav class="(?:nav|mobile-nav)".*?</nav>)', lambda m: re.sub(r'(<a href="%s")' % re.escape(pad), r'\1 aria-current="page"', m[1]), p, flags=re.S)
        doel = SITE / (pad.lstrip("/") if pad.endswith(".html") else pad.lstrip("/") + "index.html")
        doel.parent.mkdir(parents=True, exist_ok=True); doel.write_text(p, "utf-8")
        if pad not in ("/404.html", "/bedankt/"):
            zichtbaar.append(pad)
        # controles: liever hier een fout dan online
        if len(html.unescape(titel)) > 65: fouten.append(f"{pad}: titel is {len(html.unescape(titel))} tekens")
        if pad in zichtbaar and not 100 <= len(html.unescape(oms)) <= 165: fouten.append(f"{pad}: omschrijving is {len(html.unescape(oms))} tekens")
        if len(re.findall("<h1", p)) != 1: fouten.append(f"{pad}: geen of meerdere h1")
        if "{{" in p: fouten.append(f"{pad}: niet ingevuld veld {re.search(r'{{.*?}}', p)[0]}")
        kop = [int(x) for x in re.findall(r"<h([1-6])", p)]
        if any(b - a > 1 for a, b in zip(kop, kop[1:])): fouten.append(f"{pad}: kopvolgorde klopt niet")
    datum = datetime.date.today().isoformat()
    (SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "".join(f'<url><loc>{DOMEIN}{p}</loc><lastmod>{datum}</lastmod><xhtml:link rel="alternate" hreflang="nl" href="{DOMEIN}{p}"/><xhtml:link rel="alternate" hreflang="x-default" href="{DOMEIN}{p}"/></url>\n' for p in zichtbaar)
        + "</urlset>\n", "utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {DOMEIN}/sitemap.xml\n", "utf-8")
    (SITE / "site.webmanifest").write_text(json.dumps({"name": G["naam"], "short_name": G["naam"], "start_url": "/", "display": "browser", "background_color": "#FEF8EB",
        "theme_color": "#FEF8EB", "icons": [{"src": "/img/favicon.svg", "sizes": "any", "type": "image/svg+xml"}]}, ensure_ascii=False), "utf-8")
    # interne links en bestanden controleren
    for f in SITE.rglob("*.html"):
        for u in re.findall(r'(?:href|src)="(/[^"#?]*)', f.read_text("utf-8")):
            if u.startswith("/_vercel"): continue
            if not (SITE / u.lstrip("/") / ("index.html" if u.endswith("/") else "")).exists(): fouten.append(f"{f.relative_to(SITE)}: dode link {u}")
    if fouten:
        raise SystemExit("NIET GOED:\n- " + "\n- ".join(fouten))
    print(f"Klaar: {len(paginas)} pagina's in site/, geen fouten.")

bouw()
