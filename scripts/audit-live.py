"""Public read-only audit. No sign-in, analytics data or notification credentials."""
import concurrent.futures
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit, urldefrag
from urllib.request import build_opener, HTTPRedirectHandler, Request

SITE = 'https://prodottopeak.com'
ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {'prodottopeak.com', 'apps.apple.com', 'play.google.com'}


def allowed(url):
    p = urlsplit(url)
    return p.scheme == 'https' and p.netloc in ALLOWED


class Redirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise URLError('unexpected redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, head=False):
    if not allowed(url):
        return 0, '', ''
    for delay in (0, 1, 4):
        if delay:
            time.sleep(delay)
        try:
            request = Request(url, method='HEAD' if head else 'GET',
                              headers={'User-Agent': 'Mozilla/5.0 (compatible; ProdottoPeakSiteCheck/1)'})
            with build_opener(Redirects()).open(request, timeout=16) as response:
                return response.status, response.url, '' if head else response.read(4_000_000).decode('utf-8', 'replace')
        except HTTPError as exc:
            code = exc.code
            if head and code == 405:
                head = False
        except (URLError, OSError):
            code = 0
    return code, '', ''


class Page(HTMLParser):
    def __init__(self, src):
        super().__init__()
        self.canon = []
        self.description = []
        self.noindex = False
        self.links, self.refs, self.ids = set(), set(), set()
        self.alternates = {}
        self.headings = 0
        self.feed(src)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.ids.add(a['id'])
        if tag == 'h1':
            self.headings += 1
        if tag == 'meta':
            if a.get('name') == 'description':
                self.description.append(a.get('content', '').strip())
            if a.get('name') in ('robots', 'googlebot') and 'noindex' in a.get('content', '').lower():
                self.noindex = True
            if a.get('property') == 'og:image':
                self.refs.add(a.get('content', ''))
        if tag == 'link':
            if a.get('rel') == 'canonical':
                self.canon.append(a.get('href'))
            if a.get('hreflang'):
                self.alternates[a['hreflang']] = a.get('href')
        if tag == 'a' and a.get('href'):
            self.links.add(a['href'])
        self.refs.update(a[k] for k in ('href', 'src', 'poster') if a.get(k))
        if a.get('srcset'):
            self.refs.update(item.strip().split()[0] for item in a['srcset'].split(',') if item.strip())


def locations(xml):
    return [node.text for node in ET.fromstring(xml).findall('.//{*}loc')]


def audit():
    errors = []

    def check(ok, issue):
        if not ok:
            errors.append(issue)

    def get(url):
        code, dest, src = fetch(url)
        check(code == 200 and dest == url, f'{url} HTTP {code} or unexpected redirect')
        return src

    robots = get(SITE + '/robots.txt')
    check('Sitemap: ' + SITE + '/sitemap.xml' in robots and
          not re.search(r'^Disallow:\s*/\s*$', robots, re.I | re.M), 'Check robots.txt')
    urls = locations(get(SITE + '/sitemap.xml'))
    check(set(urls) == set(locations((ROOT / 'sitemap.xml').read_text())), 'Published sitemap differs from main')
    if not urls or len(set(urls)) != len(urls) or not all(u.startswith(SITE + '/') for u in urls):
        raise ValueError('Invalid or duplicate sitemap locations')
    pages, assets, edges, titles, descs = {}, set(), {}, [], []
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        for u, src in zip(urls, pool.map(get, urls)):
            page = pages[u] = Page(src)
            title = re.findall(r'<title>(.*?)</title>', src, re.S)
            check(len(title) == 1 and title[0].strip(), u + ' title')
            check(len(page.description) == 1 and page.description[0], u + ' description')
            check(page.headings == 1, u + ' H1')
            check(page.canon == [u] and not page.noindex, u + ' canonical or noindex')
            titles.extend(title)
            descs.extend(page.description)
            for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', src, re.S):
                json.loads(block)
        for field, strings in [('title', titles), ('description', descs)]:
            check(not any(n > 1 for n in Counter(strings).values()), 'Duplicate ' + field)
        for u, page in pages.items():
            edges[u] = {urldefrag(urljoin(u, r)).url for r in page.links} & pages.keys()
            for ref in page.refs:
                target, fragment = urldefrag(urljoin(u, ref))
                if urlsplit(target).hostname != 'prodottopeak.com':
                    continue
                if target in pages:
                    check(not fragment or fragment in pages[target].ids, u + ' broken fragment ' + ref)
                else:
                    assets.add(target)
            for alt in page.alternates.values():
                check(alt in pages and pages[alt].alternates == page.alternates, u + ' alternate mismatch')
        seen, todo = set(), [SITE + '/']
        while todo:
            u = todo.pop()
            if u not in seen:
                seen.add(u)
                todo.extend(edges.get(u, set()))
        for u in pages.keys() - seen:
            errors.append(u + ' unreachable from the homepage')
        for u in list(assets):
            if u.endswith('.css'):
                for ref in re.findall(r"""url\(['"]?([^'")]+)""", get(u)):
                    target = urldefrag(urljoin(u, ref)).url
                    if target.startswith(SITE + '/'):
                        assets.add(target)
        for u, (code, dest, _) in zip(sorted(assets), pool.map(lambda x: fetch(x, True), sorted(assets))):
            check(code == 200 and dest == u, f'Asset {code} or redirect {u}')
        apps = json.loads((ROOT / 'content/studio.json').read_text())['apps']
        stores = set()
        for app in apps:
            if app['status'] != 'available':
                continue
            for key in ('url', 'privacy', 'support'):
                check(SITE + app[key] in pages, app['name'] + ' missing ' + key)
            for key in ('app_store_url', 'google_play_url'):
                if not app.get(key):
                    continue
                store = app[key]
                stores.add(store)
                for path in (app['url'], '/apps/'):
                    check(store in pages[SITE + path].links, path + ' missing ' + store)
        for u, (code, dest, _) in zip(sorted(stores), pool.map(fetch, sorted(stores))):
            identifier = u.split('/id')[-1] if 'apps.apple.com' in u else u.split('?id=')[-1]
            check(code == 200 and identifier in dest and urlsplit(dest).hostname == urlsplit(u).hostname,
                  f'Store destination needs verification ({code}) {u}')
    print(f'{len(pages)} sitemap pages, {len(assets)} assets, {len(stores)} store destinations')
    for error in sorted(errors):
        print('Check', error)
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(audit())
