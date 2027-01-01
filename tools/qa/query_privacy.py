"""Does search text ever leave the browser? (Playwright, the built site)

  .venv/bin/python tools/qa/query_privacy.py http://127.0.0.1:8799

For every way of searching, records: every request URL and its Referer
header, the page URL, the hash and document.title, before and after the
search, and fails if the query text appears in any of them (in any common
encoding). Also checks that a query handed to another page actually
arrived there (so "no leak" cannot pass by the feature silently breaking).

Covered: type + Enter (in-domain, out-of-domain), type-ahead without Enter,
an example chip, the command palette (type; Enter on a result; Enter with no
results; "See what this library covers"), the "Maybe wrong library? Switch
and ask there" link, the out-of-domain panel's "switch and ask there" links,
and a health query. Developer mode (?dev=1, local builds only) is out of
scope by design: its build-cost panel sends the query to the local server.
Only the given base URL is reachable; every other request is aborted.

An old shared link carrying ?q= is ignored: the page opens with an empty box,
and the value reaches no request after the first navigation and no Referer
header (every request is watched, from the first one). Both vercel.json
files must send Referrer-Policy: strict-origin (referrer_policy_problems).

Opt-in shareable searches (share_link_scenarios): the "Copy link to this search"
button copies <origin>/?lib=<library>#q=<query>[&f=<filter>]. The query is only
in the copied text (read back through the clipboard, and by intercepting
writeText), never in a request URL, Referer, page URL, hash or title, and
never in a console message or sessionStorage key other than the existing
hand-off/restore keys. Opening such a link in a fresh context restores the
search (results appear), sends no request whose URL (fragment excluded: a
fragment is never sent) or Referer carries it, and leaves no q in the address
bar nor in anything the app wrote to history. ?lib= and f stay.

The developer-mode note about OpenAlex (DEV_OPENALEX_NOTE) must not appear
outside developer mode: the public build is checked with and without ?dev=1
(dev_note_visible; run it against an ENABLE_DEV=1 build to see it appear).
"""
from __future__ import annotations

import json
import sys
import urllib.parse
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
# The root copy is what tools/qa/serve.py serves; Vercel deploys frontend/.
VERCEL_CONFIGS = (REPO / "vercel.json", REPO / "frontend" / "vercel.json")
REFERRER_POLICY = "strict-origin"   # origin only: never a path or query string
DEV_OPENALEX_NOTE = ("In developer mode, opening this panel sends your question, through the local "
                     "server, to OpenAlex (api.openalex.org), a public catalogue of research papers, "
                     "to estimate how much literature exists on it.")


def _forms(q: str) -> set[str]:
    return {q, urllib.parse.quote(q), urllib.parse.quote_plus(q), urllib.parse.quote(q, safe=""),
            q.replace(" ", "%20"), q.replace(" ", "+")}


def _contains(text: str, q: str) -> bool:
    text = text or ""
    return any(f and f in text for f in _forms(q)) or any(f.lower() in text.lower() for f in _forms(q))


# --- the ways of searching -------------------------------------------------

def _type_enter(pg, q):
    pg.click("#ask-input"); pg.keyboard.type(q, delay=25); pg.keyboard.press("Enter")


def _type_only(pg, q):
    pg.click("#ask-input"); pg.keyboard.type(q, delay=25); pg.wait_for_timeout(1200)


def _chip(pg, q):
    pg.locator(".example-chip", has_text=q).first.click()


def _palette_type(pg, q):
    pg.keyboard.press("ControlOrMeta+k"); pg.wait_for_timeout(300)
    try:    # a loaded machine focuses the palette late: typing before then lost the first letter ("olcano")
        pg.wait_for_function("() => document.activeElement && document.activeElement.classList.contains('cmdk-input')",
                             timeout=5000)
    except Exception:  # noqa: BLE001  the scenario's own check reports a palette that never opened
        pass
    pg.keyboard.type(q, delay=25)
    pg.wait_for_timeout(900)


def _palette_enter(pg, q):
    _palette_type(pg, q); pg.keyboard.press("Enter")


def _palette_see_what_covers(pg, q):
    _palette_type(pg, q)
    pg.locator(".cmdk-list a", has_text="See what this library covers").first.click()


def _maybe_wrong_library(pg, q):
    _type_enter(pg, q); pg.wait_for_timeout(1500)
    pg.locator(".caveat a", has_text="Switch and ask there").first.click()


def _ood_panel_switch(pg, q):
    _type_enter(pg, q); pg.wait_for_timeout(1500)
    pg.locator("li a", has_text="switch and ask there").first.click()


SCENARIOS = [
    # (name, start library, query, action, library the query should arrive in)
    ("type + Enter, in-domain", "ml-fairness", "demographic parity", _type_enter, None),
    ("type + Enter, out-of-domain", "ml-fairness", "volcano eruption", _type_enter, None),
    ("type-ahead, no Enter", "ml-fairness", "equalized odds", _type_only, None),
    ("example chip", "ml-fairness", "what is demographic parity", _chip, None),
    ("palette: type", "ml-fairness", "risk assessment", _palette_type, None),
    ("palette: Enter on a result", "ml-fairness", "risk assessment", _palette_enter, None),
    ("palette: Enter with no results", "ml-fairness", "volcano eruption", _palette_enter,
     "ml-fairness"),
    ("palette: 'See what this library covers'", "ml-fairness", "volcano eruption",
     _palette_see_what_covers, "ml-fairness"),
    ("'Maybe wrong library? Switch and ask there'", "ml-fairness", "social media and teenage loneliness",
     _maybe_wrong_library, "social-media-teen-mental-health"),
    ("out-of-domain panel: 'switch and ask there'", "ml-fairness", "volcano eruption",
     _ood_panel_switch, "*"),
    ("health query (distress check)", "social-media-teen-mental-health", "screen time and depression",
     _type_enter, None),
]


def referrer_policy_problems(configs=VERCEL_CONFIGS) -> list[str]:
    """Each config must set Referrer-Policy to exactly strict-origin, on every
    route that sets it, and set it on at least one route."""
    out = []
    for path in configs:
        values = [h.get("value") for rule in json.loads(Path(path).read_text()).get("headers", [])
                  for h in rule.get("headers", []) if str(h.get("key", "")).lower() == "referrer-policy"]
        if not values:
            out.append(f"{path}: no Referrer-Policy header")
        out += [f"{path}: Referrer-Policy is {v!r}, expected {REFERRER_POLICY!r}"
                for v in values if v != REFERRER_POLICY]
    return out


def dev_note_visible(br, base: str, path: str) -> dict:
    """Open the out-of-domain "build a library" panel at `path` and report
    whether the developer-mode OpenAlex note is on the page. Requests leave
    only for `base` (a static server answers /api/preflight with 404)."""
    ctx = br.new_context(viewport={"width": 1440, "height": 900})
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    pg = ctx.new_page()
    pg.goto(f"{base}{path}", wait_until="networkidle")
    pg.wait_for_timeout(700)
    _type_enter(pg, "volcano eruption")
    pg.wait_for_timeout(1500)
    before = pg.locator("body").inner_text()
    pg.locator("button.cta").first.click()
    pg.wait_for_timeout(1200)
    panel = pg.locator(".panel").first.inner_text() if pg.locator(".panel").count() else ""
    after = pg.locator("body").inner_text()
    ctx.close()
    return {"path": path, "panel_opened": bool(panel), "before_click": DEV_OPENALEX_NOTE in before,
            "after_click": DEV_OPENALEX_NOTE in after}


# --- opt-in shareable searches ---------------------------------------------

SHARE_QUERY = "demographic parity"
ALLOWED_SESSION_KEYS = ("rm.handoff.query", "rm.search.restore")   # the existing hand-off / restore keys
TOAST_TEXT = "Link copied. The search text is in the part after the # and is never sent to a server."
# Records every URL the app writes to history, and every console message, in the page itself.
SPY = """
(() => {
  window.__rmHist = [];
  for (const k of ['pushState', 'replaceState']) {
    const orig = history[k].bind(history);
    history[k] = function (s, t, u) { try { window.__rmHist.push(String(u == null ? '' : u)); } catch (e) {} return orig(s, t, u); };
  }
  window.__rmCopied = [];
  try {
    const w = navigator.clipboard && navigator.clipboard.writeText;
    if (w) navigator.clipboard.writeText = function (t) { window.__rmCopied.push(String(t)); return w.call(navigator.clipboard, t); };
  } catch (e) {}
})();
"""
PAGE_STATE = """() => {
  const all = s => { try { return Object.entries(s); } catch (e) { return []; } };
  return { url: location.href, hash: location.hash, search: location.search, title: document.title,
           session: all(sessionStorage), local: all(localStorage), hist: window.__rmHist || [],
           copied: window.__rmCopied || [] };
}"""


def _no_fragment(url: str) -> str:
    return url.split("#", 1)[0]


def _watch(ctx, base: str):
    """Abort anything but `base`; record every request (URL without fragment, Referer, body)
    and every console message."""
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    seen, console = [], []
    ctx.on("request", lambda r: seen.append({"url": _no_fragment(r.url), "referer": r.headers.get("referer", ""),
                                              "body": r.post_data or "", "offsite": not r.url.startswith(base)}))
    ctx.on("console", lambda m: console.append(m.text))
    return seen, console


def _request_leaks(seen, console, q) -> list[str]:
    leaks = [f"request {r['url'][:100]}" for r in seen if _contains(r["url"], q)]
    leaks += [f"Referer of {r['url'][:80]}" for r in seen if _contains(r["referer"], q)]
    leaks += [f"request body to {r['url'][:80]}" for r in seen if _contains(r["body"], q)]
    leaks += [f"analytics/off-site request {r['url'][:80]}" for r in seen
              if (r["offsite"] or "/_vercel" in r["url"]) and (_contains(r["url"], q) or _contains(r["referer"], q)
                                                               or _contains(r["body"], q))]
    leaks += [f"console message {m[:80]}" for m in console if _contains(m, q)]
    return leaks


def _state_leaks(st, q, allow_session=True) -> list[str]:
    leaks = []
    for k in ("url", "hash", "search", "title"):
        if _contains(st[k], q):
            leaks.append(f"page {k} {st[k][:100]}")
    leaks += [f"history.{'pushState/replaceState'} URL {u[:100]}" for u in st["hist"] if _contains(u, q)]
    for store, items in (("sessionStorage", st["session"]), ("localStorage", st["local"])):
        for key, val in items:
            if allow_session and store == "sessionStorage" and key in ALLOWED_SESSION_KEYS and not val:
                continue
            if _contains(key, q) or (_contains(val, q) and not (store == "sessionStorage" and key in ALLOWED_SESSION_KEYS)):
                leaks.append(f"{store}[{key}]")
    return leaks


def share_link_scenarios(br, base: str) -> list[dict]:
    """The opt-in "Copy link to this search" flow, end to end (see the module docstring)."""
    q, lib = SHARE_QUERY, "ml-fairness"
    out = []

    # (a) copying: nothing leaves the page, nothing lands in the address bar
    ctx = br.new_context(viewport={"width": 1440, "height": 900})
    try:
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
    except Exception:
        pass                                     # writeText interception still records the text
    ctx.add_init_script(SPY)
    seen, console = _watch(ctx, base)
    pg = ctx.new_page()
    pg.goto(f"{base}/?lib={lib}", wait_until="networkidle")
    pg.wait_for_timeout(700)
    _type_enter(pg, q)
    pg.wait_for_selector(".res-share button", timeout=8000)
    problems, links = [], []
    for step in ("all results", "with a filter"):
        if step == "with a filter":
            pills = pg.locator(".res-pill")
            pick = next((i for i in range(1, pills.count())), None)
            if pick is None:
                continue
            pills.nth(pick).click(); pg.wait_for_timeout(500)
        pg.locator(".res-share button", has_text="Copy link to this search").first.click()
        pg.wait_for_timeout(700)
        st = pg.evaluate(PAGE_STATE)
        try:
            clip = pg.evaluate("navigator.clipboard.readText()")
        except Exception:
            clip = None
        text = clip or (st["copied"][-1] if st["copied"] else "")
        links.append(text)
        if text != (st["copied"][-1] if st["copied"] else text):
            problems.append(f"copy ({step}): clipboard and writeText disagree")
        head, sep, frag = text.partition("#")
        if not (sep and head == f"{base}/?lib={lib}" and frag.startswith("q=")):
            problems.append(f"copy ({step}): link is not <origin>/?lib=<lib>#q=...: {text[:120]!r}")
        elif urllib.parse.parse_qs(frag).get("q") != [q]:
            problems.append(f"copy ({step}): fragment does not decode to the query: {frag[:80]!r}")
        if _contains(head, q):
            problems.append(f"copy ({step}): the query is before the #")
        if step == "with a filter" and "&f=" not in frag:
            problems.append("copy (with a filter): the filter is not in the link")
        shown = pg.locator("body").inner_text()
        if TOAST_TEXT not in shown:
            problems.append(f"copy ({step}): the toast text is not on the page")
        problems += [f"copy ({step}): {l}" for l in _state_leaks(st, q)]
    states = [pg.evaluate(PAGE_STATE)]
    problems += [f"copy: {l}" for l in _request_leaks(seen, console, q)]
    problems += [f"copy: {l}" for l in _state_leaks(states[0], q)]
    n_a = len(seen)
    ctx.close()
    out.append({"scenario": "share link: copying puts nothing in a request, Referer, URL, hash or title",
                "query": q, "requests": n_a, "insights_requests": 0, "leaks": [], "share_problems": sorted(set(problems)),
                "expected_lib": None, "arrived": None, "left_in_session_storage": None,
                "final_url": states[0]["url"].replace(base, ""), "link": links[0] if links else None})

    # (b)(c)(d) opening a copied link in a fresh context restores the search and keeps q out of everything
    for label, link in (("plain link", links[0] if links else ""), ("link with a filter", links[-1] if len(links) > 1 else "")):
        if not link:
            continue
        ctx = br.new_context(viewport={"width": 1440, "height": 900})
        ctx.add_init_script(SPY)
        seen, console = _watch(ctx, base)
        pg = ctx.new_page()
        problems = []
        pg.goto(link, wait_until="networkidle")
        try:
            pg.wait_for_selector(".res-grid", timeout=10000)
        except Exception:
            problems.append("the search was not restored: no results appeared")
        pg.wait_for_timeout(900)
        st = pg.evaluate(PAGE_STATE)
        box = pg.locator("#ask-input")
        if (box.input_value() if box.count() else None) != q:
            problems.append("the search box does not hold the restored query")
        if pg.locator("h2.res-h", has_text=q).count() == 0 and pg.locator(".res-h").count():
            problems.append("the results heading does not show the restored query")
        if f"lib={lib}" not in st["search"]:
            problems.append(f"?lib= was lost ({st['search']!r})")
        want_f = urllib.parse.parse_qs(link.partition("#")[2]).get("f")
        got_f = urllib.parse.parse_qs(st["hash"].lstrip("#")).get("f")
        if want_f != got_f:
            problems.append(f"filter f not kept in the address bar (wanted {want_f}, got {got_f})")
        problems += [f"restore: {l}" for l in _state_leaks(st, q)]
        # keep going: leave through a result link, then look at everything again
        if pg.locator(".res-title a").count():
            pg.locator(".res-title a").first.click(); pg.wait_for_timeout(1500)
        st2 = pg.evaluate(PAGE_STATE) if pg.evaluate("!!window.__rmHist") else st
        problems += [f"after leaving: {l}" for l in _state_leaks(st2, q) if "sessionStorage[rm.search.restore]" not in l]
        problems += [f"restore: {l}" for l in _request_leaks(seen, console, q)]
        first = seen[0] if seen else {"url": ""}
        if _no_fragment(link) != first["url"]:
            problems.append(f"the first request was not the link without its fragment ({first['url'][:80]})")
        out.append({"scenario": f"share link: opening a copied link restores the search ({label})", "query": q,
                    "requests": len(seen), "insights_requests": sum("/_vercel/insights" in r["url"] for r in seen),
                    "leaks": [], "share_problems": sorted(set(problems)), "expected_lib": None, "arrived": None,
                    "left_in_session_storage": None, "final_url": st["url"].replace(base, "")})
        ctx.close()

    return out


# --- the idea check (/briefs/) ----------------------------------------------

# Words that are in no address of ours, so finding one anywhere means the text got out. Two different ideas: where both read
# a library they must ask for the same files of it, or the requests themselves would say something about the words.
IDEA = "Does a zzqbreak restore self-control after a demanding task among Kowalczyk office workers with ego depletion"
IDEA_WORDS = ("zzqbreak", "kowalczyk", "demanding task", "office workers")
IDEA_TWIN = "Ego depletion and self-control: does glucose or willpower training help people resist temptation"


def idea_check(base: str, axe: str | None = None) -> dict:
    """Use every part of the idea check and report where any of its words turned up outside the page."""
    from playwright.sync_api import sync_playwright

    base, leaks, seen_by, out = base.rstrip("/"), [], {}, {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        for name, idea in (("idea", IDEA), ("twin", IDEA_TWIN)):
            ctx = br.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
            ctx.add_init_script(SPY + "window.print = () => { window.__rmPrinted = true; };")
            seen, console = _watch(ctx, base)
            pg = ctx.new_page()
            pg.goto(f"{base}/briefs/", wait_until="networkidle")
            box = pg.locator("#idea-text")
            box.wait_for(timeout=8000)
            out["box"] = pg.evaluate("""() => { const t = document.querySelector('#idea-text');
                return { name: t.getAttribute('name'), inForm: !!t.closest('form'), spellcheck: t.spellcheck, autocomplete: t.autocomplete }; }""")
            before = len(seen)
            box.press_sequentially(idea, delay=4)
            pg.wait_for_timeout(300)
            typed = [r for r in seen[before:]]
            pg.get_by_role("button", name="Check this idea").click()
            pg.locator("[data-idea]").wait_for(timeout=30000)
            pg.wait_for_timeout(300)
            seen_by[name] = sorted({r["url"] for r in seen[before:] if "/paper/" not in r["url"]})
            if name == "idea":
                out["requests_while_typing"] = [r["url"] for r in typed]
                out["verdict"] = pg.locator("[data-idea]").get_attribute("data-idea")
                out["groups"] = {g.get_attribute("data-idea-group"): g.locator("li").count() for g in pg.locator("[data-idea-group]").all()}
                out["dead_links"] = [h for h in pg.eval_on_selector_all(".idea-list a", "as => as.map(a => a.getAttribute('href'))")
                                     if ctx.request.get(base + h).status != 200]
                pg.get_by_role("button", name="Copy the results").click()
                pg.wait_for_timeout(900)
                files = {}
                for label in ("BibTeX", "RIS"):
                    with pg.expect_download(timeout=15000) as d:
                        pg.locator(".idea-export").get_by_role("button", name=label).click()
                    files[d.value.suggested_filename] = Path(d.value.path()).read_text()
                pg.get_by_role("button", name="Print").click()
                out["files"], out["printed"] = files, pg.evaluate("!!window.__rmPrinted")
                out["width"] = pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
                if axe:
                    pg.add_script_tag(path=axe)
                    out["axe"] = pg.evaluate("axe.run('.idea-check', { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }).then(r => r.violations.map(v => v.id))")
                out["copied"] = pg.evaluate("window.__rmCopied")
                pg.locator(".idea-list a").first.click()          # and on the page after it
                pg.wait_for_timeout(1200)
            st = pg.evaluate(PAGE_STATE)
            for w in (IDEA_WORDS if name == "idea" else ("resist temptation",)):
                leaks += _request_leaks(seen, console, w) + _state_leaks(st, w, allow_session=False)
                leaks += [f"{k} holds {w!r}" for k, v in [*out.get("files", {}).items(), ("copied text", " ".join(out.get("copied") or []))] if _contains(k, w)]
            leaks += [f"off-site request {r['url'][:80]}" for r in seen[before:] if r["offsite"]]
            leaks += [f"a request with a body: {r['url'][:80]}" for r in seen[before:] if r["body"]]
            ctx.close()
        br.close()
    out["leaks"] = sorted(set(leaks))
    def by_library(urls):
        got: dict[str, set[str]] = {}
        for u in urls:
            if "/search-index/" in u:
                got.setdefault(u.split("/search-index/")[0], set()).add(u)
        return got
    one, two = by_library(seen_by["idea"]), by_library(seen_by["twin"])
    out["read_by_both"] = sorted(one.keys() & two.keys())
    out["part_read"] = sorted(u for k in out["read_by_both"] for u in one[k] ^ two[k])
    return out


def run(base: str) -> list[dict]:
    from playwright.sync_api import sync_playwright

    base = base.rstrip("/")
    results = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for name, lib, q, action, arrives_in in SCENARIOS:
            ctx = br.new_context(viewport={"width": 1440, "height": 900})
            ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            seen = []
            ctx.on("request", lambda r: seen.append({"url": r.url, "referer": r.headers.get("referer", ""),
                                                      "body": r.post_data or ""}))
            pg = ctx.new_page()
            pg.goto(f"{base}/?lib={lib}", wait_until="networkidle")
            pg.wait_for_timeout(700)
            states = []
            action(pg, q)
            for _ in range(3):                       # sample the page as it settles
                pg.wait_for_timeout(700)
                states.append({"url": pg.url, "hash": pg.evaluate("location.hash"),
                               "title": pg.evaluate("document.title")})
            leaks = [f"request {r['url'][:120]}" for r in seen if _contains(r["url"], q)]
            leaks += [f"Referer of {r['url'][:80]}" for r in seen if _contains(r["referer"], q)]
            leaks += [f"request body to {r['url'][:80]}" for r in seen if _contains(r["body"], q)]
            for s in states:
                if _contains(s["url"], q):
                    leaks.append(f"page URL {s['url'][:120]}")
                if _contains(s["hash"], q):
                    leaks.append(f"hash {s['hash'][:80]}")
                if _contains(s["title"], q):
                    leaks.append(f"document.title {s['title'][:80]}")
            left = pg.evaluate("(() => { try { return sessionStorage.getItem('rm.handoff.query'); } catch (e) { return null; } })()")
            arrived = None
            if arrives_in:
                arrived_lib = pg.evaluate("new URLSearchParams(location.search).get('lib')")
                box = pg.locator("#ask-input")
                arrived = {"lib": arrived_lib, "query_in_box": box.input_value() if box.count() else None}
            results.append({"scenario": name, "query": q, "requests": len(seen),
                            "insights_requests": sum("/_vercel/insights" in r["url"] for r in seen),
                            "leaks": sorted(set(leaks)), "arrived": arrived, "expected_lib": arrives_in,
                            "left_in_session_storage": left,
                            "final_url": states[-1]["url"].replace(base, "")})
            ctx.close()
        # An old shared link with ?q=. The app ignores q: the box stays empty
        # and the value is never read into the page. Every request is watched
        # from the first one, so scripts fetched before hydration count too.
        # The value DOES remain in this page's own address bar (the visitor
        # put it there and the app does not rewrite the URL); that is accepted.
        # With Referrer-Policy: strict-origin no Referer carries it, and the
        # only request whose URL may contain it is the first navigation.
        q = "zzqlegacy probe"
        ctx = br.new_context(viewport={"width": 1440, "height": 900})
        ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        seen = []
        ctx.on("request", lambda r: seen.append({"url": r.url, "referer": r.headers.get("referer", ""),
                                                  "body": r.post_data or ""}))
        pg = ctx.new_page()
        link = f"{base}/?lib=ml-fairness&q={urllib.parse.quote(q)}"
        pg.goto(link, wait_until="networkidle")
        pg.wait_for_timeout(1200)
        box = pg.locator("#ask-input")
        box_value = box.input_value() if box.count() else None
        page_state = pg.evaluate("""() => {
            const all = s => { try { return JSON.stringify(Object.entries(s)); } catch (e) { return ''; } };
            return { session: all(sessionStorage), local: all(localStorage), title: document.title,
                     text: document.body.innerText,
                     inputs: [...document.querySelectorAll('input,textarea')].map(e => e.value).join('\\n'),
                     url: location.href, lib: new URLSearchParams(location.search).get('lib') };
        }""")
        pg.locator("a[href*='/gaps']").first.click()       # requests made after a click count too
        pg.wait_for_timeout(1500)
        first, rest = (seen[0] if seen else {"url": ""}), seen[1:]
        leaks = [f"Referer of {r['url'][:80]}" for r in seen if _contains(r["referer"], q)]
        leaks += [f"request {r['url'][:80]}" for r in rest if _contains(r["url"], q)]
        leaks += [f"request body to {r['url'][:80]}" for r in seen if _contains(r["body"], q)]
        read = [k for k in ("session", "local", "title", "text", "inputs") if _contains(page_state[k], q)]
        if page_state["url"] != link:
            read.append(f"address bar rewritten to {page_state['url'].replace(base, '')}")
        results.append({"scenario": "old shared ?q= link (ignored)", "query": q, "legacy": True,
                        "requests": len(seen), "insights_requests": sum("/_vercel/insights" in r["url"] for r in seen),
                        "first_request_is_the_link": first["url"] == link,
                        "box_value": box_value, "q_read_into": read, "lib": page_state["lib"],
                        "expected_lib": None, "arrived": None, "left_in_session_storage": None,
                        "final_url": pg.url.replace(base, ""), "leaks": sorted(set(leaks))})
        ctx.close()
        # The developer-mode note must not show on a public (non-ENABLE_DEV)
        # build, whether or not the URL asks for ?dev=1.
        for path in ("/?lib=ml-fairness", "/?lib=ml-fairness&dev=1"):
            d = dev_note_visible(br, base, path)
            results.append({"scenario": f"developer-mode note hidden ({path})", "query": "", "dev_note": d,
                            "requests": 0, "insights_requests": 0, "expected_lib": None, "arrived": None,
                            "left_in_session_storage": None, "final_url": path, "leaks": []})
        results += share_link_scenarios(br, base)
        br.close()
    return results


def failures(results: list[dict]) -> list[str]:
    out = []
    for r in results:
        if r["leaks"]:
            out.append(f"{r['scenario']}: query text left the page via {r['leaks'][:3]}")
        if r.get("left_in_session_storage"):
            out.append(f"{r['scenario']}: the hand-off was not cleared after it was read")
        for problem in r.get("share_problems", []):
            out.append(f"{r['scenario']}: {problem}")
        if r.get("legacy"):
            if r["box_value"] != "":
                out.append(f"{r['scenario']}: the search box is not empty ({r['box_value']!r})")
            if r["q_read_into"]:
                out.append(f"{r['scenario']}: the app read q (found in {r['q_read_into']})")
            if r["lib"] != "ml-fairness":
                out.append(f"{r['scenario']}: ?lib= was not kept ({r['lib']!r})")
            if not r["first_request_is_the_link"]:
                out.append(f"{r['scenario']}: requests were not watched from the first navigation")
        if r.get("dev_note"):
            d = r["dev_note"]
            if not d["panel_opened"]:
                out.append(f"{r['scenario']}: the build panel did not open")
            if d["before_click"] or d["after_click"]:
                out.append(f"{r['scenario']}: the developer-mode OpenAlex note is visible outside developer mode")
        if r["expected_lib"]:
            a = r["arrived"] or {}
            if a.get("query_in_box") != r["query"]:
                out.append(f"{r['scenario']}: the query did not arrive on the next page ({a})")
            if r["expected_lib"] != "*" and a.get("lib") != r["expected_lib"]:
                out.append(f"{r['scenario']}: arrived in library {a.get('lib')}, expected {r['expected_lib']}")
    return out


if __name__ == "__main__":
    res = run(sys.argv[1])
    print(json.dumps(res, indent=1))
    bad = failures(res) + referrer_policy_problems()
    print("\n".join(bad) if bad else f"query privacy: OK ({len(res)} ways of searching, no leak)")
    sys.exit(1 if bad else 0)
