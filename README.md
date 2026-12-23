# Passlyte marketing site

The public site for Passlyte, a wallet-loyalty product for Indian shops:
a loyalty card that lives in Apple Wallet and Google Wallet, with no app for
the customer to install. Live at **https://cards.passlyte.com**.

This repository holds the website only. The product itself — the API, the
merchant portal, the pass-signing service — is not here.

## How it is built

A single Python script, `build.py`, renders 34 static pages. There is no
framework, no build step beyond that script, and no JavaScript needed to read
any page.

```bash
python3 build.py        # writes the HTML in place
python3 -m http.server 8787   # then open http://127.0.0.1:8787/
```

Everything the pages assert about the product lives at the top of `build.py`
as a constant — the price, the trial length, the push cap, the Apple location
limit. Change it once and all 34 pages follow.

- `build.py` — pages, copy, and the per-trade and per-feature content
- `assets/site.css` — one stylesheet
- `assets/site.js` — progressive enhancement only; every page is readable
  with it blocked
- `assets/art/` — illustrated card art and explainer scenes
- `research/india-stats-source.md` — the evidence base behind the statistics
  page: 79 figures, each with the quote, the source and the sampling basis,
  plus the claims that were checked and deliberately excluded

## A note on the numbers

The statistics page is sourced rather than asserted. Every figure carries the
quote it came from, a link to the primary document, and what was actually
sampled. Figures that could not be verified against a primary source are
listed as excluded, with the reason. Vendor surveys are tagged as such.

## Deploying

S3 behind CloudFront. `deploy.sh` builds, uploads with cache headers matched
to how often each kind of file changes, and invalidates. It reads the bucket
and distribution from `.deploy.env`, which is not committed; copy
`.deploy.env.example`.

## Licence

Copyright © Passlyte. All rights reserved.

The source is public so the site can be read, audited and corrected — not so
that the brand, copy or artwork can be reused. The research file is the part
most worth reading: if a figure here is wrong, please open an issue.
