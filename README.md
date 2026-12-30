# Prodotto Peak website

The studio homepage, app directory, service page and the Keli, Darts Scorekeeper and Scroll Within websites are served by GitHub Pages at https://prodottopeak.com/. Beeper, PhoneAware and Progress Pebble use sibling GitHub Pages project repositories on the same domain.

## One app catalogue

Edit `content/studio.json` to add an app, change its launch status or select the homepage features. Set `featured: true` for **at most five apps**. Every app appears in `/apps/`, including its support and privacy links. The directory is the place for the catalogue to grow; the homepage and shared footer remain bounded.

An available app needs a verified store link. List only released platforms. The homepage also links the last available unfeatured entry in one line. Update catalogue_modified when changing studio pages and last_modified for significant product or guide changes.

Each entry has an ID, name, canonical path, category, tagline, status (`available` or `coming_soon`), artwork path, website repository and directory, support and privacy paths. Artwork should come from the product. Existing apps retain their own colours; additional apps get a neutral card unless a deliberate visual treatment is added.

Run the builder without flags for studio pages. Use the optional --all-sites flag only with sibling production checkouts, since it can rewrite their shared navigation.

```sh
python3 scripts/build-studio.py
python3 -m unittest discover -s tests -v
```

The build updates homepage cards, the full directory, their structured app lists, service-page portfolio links, the sitemap, and marked studio navigation in every product website and legal-page template. It preserves each product's local support/privacy navigation and translated page copy. Generated navigation uses `lang="en"`; service and directory pages are currently English.

The fixed studio footer lives in the builder's `navigation()` function. Its shared styles live in `assets/studio-footer.css` and are loaded from the same domain by all sites. Updating those styles requires only a studio deployment. The footer links to **All apps**, **Build an app with us**, **App support & privacy**, and email; adding another app never adds another footer link. The app directory supplies the cross-product links.

HTML is generated at build time: no client-side fetch, JavaScript dependency, server, framework or package installation is needed for navigation or indexing. A second build produces no changes. Without `--all-sites`, the command updates only this checkout.

## Scorekeeper languages

`content/scorekeeper.json` maps each App Store localization to a product and help pair. Four English listings share the default pages. Preserve the regional Spanish and Portuguese variants and both Chinese scripts. The first release of these pages uses public listing copy and the menu labels in the app’s String Catalog. Check the labels again when changing purchase restoration.

Edit the long-form English, German and Dutch product pages outside the marked regions. The builder generates their language links, all other localized products and all support pages. Keep `localized_urls` in `content/studio.json` in sync. Run the standard build and tests above. The default pages offer a matching browser language locally. All links work without JavaScript and switching preserves the product or support destination.

## Publishing

Review the generated diffs and push the affected website repositories. GitHub Pages deploys each repository. Deploy the studio first when adding shared asset paths, then product repositories. Adding an app to the existing fixed navigation only changes this studio's catalogue/directory; old app repositories normally have no diff. The builder never commits or publishes implicitly.

Keep canonical URLs, Google verification files, `robots.txt` and `app-ads.txt`. Native app repositories are unrelated to this website build.

## Live website audit

[Live website audit](https://github.com/prodottopeak/prodottopeak.github.io/actions/workflows/site-health.yml) checks the published site every day at 04:17 UTC. Run it manually in Actions after a release or with `python3 -B scripts/audit-live.py`. It reads public pages, the sitemap, robots, site assets and store links without credentials. A failure identifies URLs to inspect. A successful crawl only establishes reachability and page checks. Confirm actual search coverage in Search Console.
