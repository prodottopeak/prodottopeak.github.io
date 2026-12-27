"""Offline publication checks for URLs, product links and indexing signals."""
import base64
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://prodottopeak.com'
APPS = json.loads((ROOT / 'content/studio.json').read_text())['apps']


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.html = path.read_text()
        self.canonicals, self.links, self.alternates = [], [], {}
        self.meta = {}
        self.headings = 0
        self.feed(self.html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta':
            key = a.get('property') or a.get('name') or a.get('http-equiv')
            self.meta[key] = a.get('content', '')
        elif tag == 'h1':
            self.headings += 1
        elif tag == 'a' and 'href' in a:
            self.links.append(a['href'])
        elif tag == 'link' and a.get('rel') == 'canonical':
            self.canonicals.append(a['href'])
        elif tag == 'link' and a.get('hreflang'):
            self.alternates[a['hreflang']] = a['href']


class DiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.urls = [node.text for node in ElementTree.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')]
        cls.pages = {}
        for file in ROOT.rglob('index.html'):
            page = Page(file)
            if 'noindex' not in page.meta.get('robots', ''):
                key = '/' + file.relative_to(ROOT).as_posix().removesuffix('index.html')
                cls.pages[key] = page

    def test_sitemap_covers_catalogue_and_public_pages(self):
        self.assertEqual(len(set(self.urls)), len(self.urls))
        for url in self.urls:
            self.assertTrue(url.startswith(ORIGIN + '/'))
            self.assertNotRegex(url, r'[?#]')
        for app in APPS:
            for field in ('url', 'support', 'privacy', 'guide'):
                if field in app:
                    self.assertIn(ORIGIN + app[field], self.urls)
        for key, page in self.pages.items():
            with self.subTest(path=key):
                self.assertIn(ORIGIN + key, self.urls)
                self.assertEqual(page.canonicals, [ORIGIN + key])
                self.assertEqual(page.headings, 1)
                self.assertTrue(page.meta.get('description'))
                self.assertEqual(page.meta.get('og:url', ORIGIN + key), ORIGIN + key)
        self.assertNotIn(ORIGIN + '/keli/demo/', self.urls)

    def test_locales_are_reciprocal(self):
        for key, page in self.pages.items():
            if page.alternates:
                self.assertIn('x-default', page.alternates)
                self.assertIn(ORIGIN + key, page.alternates.values())
                for url in set(page.alternates.values()):
                    self.assertEqual(self.pages[url.removeprefix(ORIGIN)].alternates, page.alternates)

    def test_store_destinations_and_device_banners(self):
        directory = self.pages['/apps/']
        for app in APPS:
            for field in ('url', 'support', 'privacy'):
                self.assertIn(app[field], directory.links)
            if app['status'] != 'available':
                continue
            for field in ('app_store_url', 'google_play_url'):
                if app.get(field):
                    self.assertIn(app[field], directory.links)
            if app['url'] not in self.pages:
                continue  # Projects published separately by GitHub Pages
            paths = {app['url']}
            paths.update(url.removeprefix(ORIGIN) for url in self.pages[app['url']].alternates.values())
            for key in paths:
                page = self.pages[key]
                for field in ('app_store_url', 'google_play_url'):
                    if field in app:
                        self.assertIn(app[field], page.links, key)
                if 'iPhone' in app['platforms']:
                    app_id = app['app_store_url'].split('/id')[-1]
                    self.assertEqual(page.meta.get('apple-itunes-app'), 'app-id=' + app_id, key)

    def test_structured_data_and_preview_policy(self):
        for path, page in self.pages.items():
            policy = page.meta.get('Content-Security-Policy', '')
            for data in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page.html, re.S):
                json.loads(data)
                if policy:
                    digest = base64.b64encode(hashlib.sha256(data.encode()).digest()).decode()
                    self.assertIn('sha256-' + digest, policy, path)
            if '<video ' in page.html and "default-src 'none'" in policy:
                self.assertIn("media-src 'self'", policy, path)
