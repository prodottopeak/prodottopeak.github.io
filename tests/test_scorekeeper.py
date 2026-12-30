"""Public Scorekeeper product and help links for every App Store locale."""
from html import escape
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = json.loads((ROOT / 'content/scorekeeper.json').read_text())
STORE = set('ar-SA de-DE en-AU en-CA en-GB en-US es-ES es-MX fr-FR id it ja ko nl-NL pt-BR pt-PT ru th tr vi zh-Hans zh-Hant'.split())


class ScorekeeperPages(unittest.TestCase):
    def test_listing_coverage(self):
        stores = [s for c in LANGUAGES.values() for s in c['stores']]
        self.assertCountEqual(stores, STORE)
        self.assertEqual(len(LANGUAGES), 19)
        self.assertEqual(LANGUAGES['en']['slug'], '')
        for lang, c in LANGUAGES.items():
            if lang != 'en':
                self.assertEqual(len(c['stores']), 1)
                self.assertTrue(c['slug'])

    def test_language_and_destination(self):
        for lang, c in LANGUAGES.items():
            base = '/scorekeeper/' + (c['slug'] + '/' if c['slug'] else '')
            for suffix in ('', 'support/'):
                with self.subTest(lang=lang, suffix=suffix):
                    html = (ROOT / (base + suffix).lstrip('/') / 'index.html').read_text()
                    self.assertIn(f'<html lang="{lang}"', html)
                    self.assertEqual('<html lang="ar" dir="rtl">' in html, lang == 'ar')
                    self.assertIn('class="locale-picker"', html)
                    self.assertEqual('language.js' in html, lang == 'en')
                    self.assertIn(escape(c['price']), html)
                    for other, dest in LANGUAGES.items():
                        path = '/scorekeeper/' + (dest['slug'] + '/' if dest['slug'] else '') + suffix
                        self.assertIn(f'hreflang="{other}" href="https://prodottopeak.com{path}"', html)
                        if other != lang:
                            self.assertIn(f'href="{path}" lang="{other}"', html)
                    if suffix:
                        self.assertIn('mailto:hello@prodottopeak.com?subject=', html)
                        self.assertIn(escape(c['settings']), html)
                        self.assertIn(escape(c['purchases']), html)
                        self.assertIn(f'href="{base}"', html)
                    else:
                        self.assertIn(f'href="{base}support/"', html)
                        self.assertIn('href="https://apps.apple.com/app/id6840920376"', html)
