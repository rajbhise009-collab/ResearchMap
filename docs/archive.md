# Archived captures of research-map.com

Submitted to the Internet Archive's Save Page Now on 7 December 2026 (UTC times below), one request
per page, retried once on a refusal. These are public, third-party copies of the live site as it was
that day. The frozen copy of the same state is tag `application-snapshot-2026-12` (served from branch
`snapshot/2026-12`).

`/findings/` itself does not exist on the site (404): findings live at `/findings/<slug>/`, so the
main findings note and the two validation pages were archived instead. Library pages are
`/library/?lib=<slug>`.

| page | capture | submitted (UTC) |
|---|---|---|
| https://www.research-map.com/ | https://web.archive.org/web/20261207174912/https://www.research-map.com/ | 2026-12-07 17:49:28 |
| https://www.research-map.com/about/ | https://web.archive.org/web/20261207174943/https://www.research-map.com/about/ | 2026-12-07 17:49:59 |
| https://www.research-map.com/method/ | https://web.archive.org/web/20261207175022/https://www.research-map.com/method/ | 2026-12-07 17:50:33 |
| https://www.research-map.com/gaps/ | https://web.archive.org/web/20261207175048/https://www.research-map.com/gaps/ | 2026-12-07 17:51:04 |
| https://www.research-map.com/findings/RESEARCHMAP-FINDINGS/ | https://web.archive.org/web/20261207175120/https://www.research-map.com/findings/RESEARCHMAP-FINDINGS/ | 2026-12-07 17:51:35 |
| https://www.research-map.com/findings/validation-v1/ | https://web.archive.org/web/20261207175151/https://www.research-map.com/findings/validation-v1/ | 2026-12-07 17:52:07 |
| https://www.research-map.com/findings/validation-protocol-v1/ | https://web.archive.org/web/20261207175223/https://www.research-map.com/findings/validation-protocol-v1/ | 2026-12-07 17:52:38 |
| https://www.research-map.com/library/?lib=llm-calibration | https://web.archive.org/web/20261207175254/https://www.research-map.com/library/?lib=llm-calibration | 2026-12-07 17:53:09 |
| https://www.research-map.com/library/?lib=diet-and-mortality | https://web.archive.org/web/20261207175325/https://www.research-map.com/library/?lib=diet-and-mortality | 2026-12-07 17:53:41 |
| https://www.research-map.com/library/?lib=ml-fairness | https://web.archive.org/web/20261207175359/https://www.research-map.com/library/?lib=ml-fairness | 2026-12-07 17:54:15 |
| https://www.research-map.com/library/?lib=nudge-effectiveness | https://web.archive.org/web/20261207175430/https://www.research-map.com/library/?lib=nudge-effectiveness | 2026-12-07 17:54:46 |
| https://www.research-map.com/library/?lib=social-media-teen-mental-health | https://web.archive.org/web/20261207175502/https://www.research-map.com/library/?lib=social-media-teen-mental-health | 2026-12-07 17:55:17 |

## Frozen copy at v1.research-map.com: the owner's steps

Vercel (a NEW project; the live site's project is not touched):

1. vercel.com → **Add New… → Project** → Import Git Repository → `ResearchMap` → **Import**.
2. Project Name: `researchmap-v1`. Framework Preset: **Next.js**. Root Directory: **`frontend`**
   (the same as the live project). Leave Build and Output settings as they are (vercel.json sets
   them). Environment Variables: none. **Deploy** (this first build is from `main`; step 4 replaces it).
3. The new project → **Settings → Git → Production Branch** → `snapshot/2026-12` → **Save**.
   (Optional, same page: **Ignored Build Step** → "Only build production", so pushes to `main` never
   build here.)
4. **Deployments** → **Create Deployment** (or ⋯ → Redeploy) → branch `snapshot/2026-12` → Deploy.
   Check the deployment shows "Frozen copy of research-map.com as it was on 7 December 2026".
5. **Settings → Domains** → Add `v1.research-map.com` → **Add**. Vercel shows a CNAME target for
   `v1` (e.g. `cname.vercel-dns.com`, or a project-specific `….vercel-dns-0xx.com`). Copy it exactly.

GoDaddy (research-map.com is on GoDaddy DNS):

1. godaddy.com → **My Products** → research-map.com → **DNS** (Manage DNS).
2. **Add New Record** → Type **CNAME**, Name **`v1`**, Value: the target Vercel showed, TTL 1 hour → **Save**.
   (Do not change the existing `@` A record or the `www` CNAME: they serve the live site.)
3. Back in Vercel → Settings → Domains: wait for `v1.research-map.com` to show **Valid Configuration**
   (minutes to an hour); Vercel issues the HTTPS certificate itself.
4. Check: `curl -sI https://v1.research-map.com/ | grep -i x-robots-tag` prints `noindex, nofollow`.
