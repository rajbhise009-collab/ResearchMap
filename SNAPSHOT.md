# Frozen copy: research-map.com as of 7 December 2026

Branch `snapshot/2026-12`, from tag `application-snapshot-2026-12` (main
`45a10f0`, the weekly grow of 30 Nov 2026), deployed as its own static site
at https://v1.research-map.com. Never move or delete the tag or this branch.

Differences from the tagged commit (this branch's one commit):

- no GitHub workflows (`.github/workflows/` removed): nothing grows, checks or
  publishes from here;
- never indexed: `IS_PRODUCTION` is always false (robots meta `noindex`,
  robots.txt `Disallow: /`), plus an `X-Robots-Tag: noindex, nofollow` header
  (vercel.json);
- canonical links still point at https://www.research-map.com (the live site);
- a one-line note at the top of every page says it is a frozen copy and links
  to the live site.

Build: `cd frontend && npm ci && npm run build` (static export in
`frontend/out/`), exactly as the live site.
