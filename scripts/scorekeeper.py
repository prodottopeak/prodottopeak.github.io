"""Build the two independent sets of Scorekeeper language links and pages."""
from html import escape as esc
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://prodottopeak.com'
BASE = '/scorekeeper/'
ICON = BASE + 'assets/icon-512.png'
CSS = '<link rel="stylesheet" href="/assets/studio-footer.css">'
EMAIL = 'hello@prodottopeak.com'


def url(copy, help_page=False):
    return BASE + (copy['slug'] + '/' if copy['slug'] else '') + ('support/' if help_page else '')


def languages(locales, current, help_page):
    """Keep the visitor on the same kind of page when they switch languages."""
    label = esc(locales[current]['language'])
    alts, choices = [], []
    for lang, copy in locales.items():
        path = url(copy, help_page)
        alts.append(f'<link rel="alternate" hreflang="{lang}" href="{ORIGIN}{path}">')
        name = esc(copy['native'])
        if lang == current:
            choices.append(f'<span aria-current="page" lang="{lang}" dir="auto">{name}</span>')
        else:
            hint = f' data-offer="{esc(copy["suggest"])}"' if current == 'en' else ''
            choices.append(f'<a href="{path}" lang="{lang}" hreflang="{lang}" dir="auto"{hint}>{name}</a>')
    alts.append(f'<link rel="alternate" hreflang="x-default" href="{ORIGIN}{url(locales["en"], help_page)}">')
    links = '\n      '.join(choices)
    switch = f'''<div class="wrap locale-bar">
  <details class="locale-picker">
    <summary aria-label="{label} · {esc(locales[current]['native'])}"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4" ry="10"/><path d="M2 12h20"/></svg>{esc(locales[current]['native'])}</summary>
    <nav aria-label="{label}">
      {links}
    </nav>
  </details>
</div>'''
    if current == 'en':
        switch += '\n<script src="/scorekeeper/language.js" defer></script>'
    return '\n  '.join(alts), switch


def footer(copy, studio):
    privacy = esc(copy['privacy']) + (' (EN)' if copy['slug'] else '')
    return f'''<footer class="wrap pp-footer product-footer">
  <nav aria-label="Scorekeeper"><a href="{url(copy)}">Scorekeeper</a><a href="{url(copy, True)}">{esc(copy["support"])}</a><a href="{BASE}privacy/" hreflang="en">{privacy}</a></nav>
{studio}</footer>'''


def support(copy, brand, rtl):
    title = esc(copy['support'])
    arrow = '←' if rtl else '→'
    contact = f'<a class="support-mail" dir="ltr" href="mailto:{EMAIL}?subject=Darts%20Scorekeeper%20support">{EMAIL}</a>'
    reply = '<p>We aim to reply within 24 hours.</p>' if not copy['slug'] else ''
    body = f'''<header class="wrap masthead">{brand}</header>
<main class="wrap help-body">
  <p class="label" dir="ltr">Darts Scorekeeper</p>
  <h1>{title}</h1>
  {contact}{reply}
  <section>
    <h2>{esc(copy['what'])}</h2>
    <p>{esc(copy['details'])}</p>
  </section>
  <section>
    <h2>{esc(copy['purchases'])}</h2>
    <p>{esc(copy['restore'])}</p>
    <p class="menu-path">{esc(copy['settings'])} {arrow} {esc(copy['purchases'])}</p>
    <p>{esc(copy['price'])}</p>
  </section>
</main>'''
    return 'Scorekeeper | ' + copy['support'], copy['details'], body


def product(copy, brand, store):
    p = {key: esc(value) for key, value in copy['product'].items()}
    help_link = f'<a href="{url(copy, True)}">{esc(copy["support"])}</a>'
    body = f'''<header class="wrap masthead">{brand}<nav aria-label="Scorekeeper">{help_link}</nav></header>
<main class="localized-product">
  <section class="wrap hero">
    <div class="hero-copy">
      <p class="label">{p['name']}</p>
      <h1>{p['title']}</h1>
      <p class="lede">{p['intro']}</p>
      <div class="actions"><a class="button" href="{esc(store)}">{p['cta']} <span aria-hidden="true">↗</span></a></div>
      <p class="availability">{p['offline']}</p>
    </div>
    <figure class="hero-art"><img src="{BASE}assets/501-board.jpg" width="605" height="1050" alt="501 · 170 → T20, T20, Bull" dir="ltr" fetchpriority="high"></figure>
  </section>
  <section class="chalk">
    <div class="wrap explain">
      <div>
        <h2>{p['free']}</h2>
        <p>{p['limits']}</p>
        <h2>Scorekeeper Pro</h2>
        <p>{p['pro']}</p>
        <p class="price-note">{esc(copy['price'])}</p>
      </div>
      <figure class="detail-art"><img src="{BASE}assets/board-tap.jpg" width="748" height="850" alt="T20 = 60" loading="lazy"></figure>
    </div>
  </section>
</main>'''
    return copy['product']['name'] + ' | Scorekeeper', copy['product']['intro'], body


def render(locales, lang, help_page, app, studio):
    copy = locales[lang]
    path = url(copy, help_page)
    file = ROOT / path.lstrip('/') / 'index.html'
    alts, switch = languages(locales, lang, help_page)
    old = file.read_text() if file.exists() else ''
    if not help_page and 'product' not in copy:
        # EN, DE and NL have individually written long-form pages and guides.
        from_existing = old
        for key, content in [('ALTERNATES', alts), ('LANGUAGES', switch)]:
            pattern = f'<!-- {key}:START -->.*?<!-- {key}:END -->'
            if len(re.findall(pattern, from_existing, re.S)) != 1:
                raise ValueError(f'Expected {key} marker in {path}')
            from_existing = re.sub(pattern, lambda _: f'<!-- {key}:START -->\n{content}\n<!-- {key}:END -->', from_existing, flags=re.S)
        html = from_existing
    else:
        rtl = lang == 'ar'
        direction = ' dir="rtl"' if rtl else ''
        brand = f'<a class="brand" href="{url(copy)}"><img src="{ICON}" width="36" height="36" alt="">Scorekeeper</a>'
        title, description, body = (support(copy, brand, rtl) if help_page
                                    else product(copy, brand, app['app_store_url']))
        body = body.replace('</header>', '</header>\n' + switch)
        html = f'''<!doctype html>
<html lang="{lang}"{direction}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="theme-color" content="#0d160b">
  <link rel="canonical" href="{ORIGIN}{path}">
  {alts}
  <link rel="icon" href="{ICON}">
  <link rel="stylesheet" href="{BASE}product.css">
  <link rel="stylesheet" href="{BASE}languages.css">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{ORIGIN}{path}">
  <meta property="og:image" content="{ORIGIN}{BASE}assets/social.jpg">
  {CSS}
</head>
<body class="product{' help-page' if help_page else ''}">
{body}
{footer(copy, studio)}
</body>
</html>
'''
    if old != html:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(html)
        return str(file)


def build(app, studio):
    locales = json.loads((ROOT / 'content/scorekeeper.json').read_text())
    localized = {url(c, help_page) for c in locales.values() if c['slug'] for help_page in (True, False)}
    if localized != set(app['localized_urls']) or len(localized) != 2 * (len(locales) - 1):
        raise ValueError('Scorekeeper languages and sitemap destinations disagree')
    changed = []
    for lang in locales:
        for help_page in (False, True):
            path = render(locales, lang, help_page, app, studio)
            if path:
                changed.append(path)
    return changed
