// Runs before the app's own JavaScript (loaded async from <head> by
// app/layout.tsx; the logic is documented in lib/prefetch.ts).
//  - Starts fetching /data/libraries.json once, on the pages that use it when they open (the home page, the library
//    views, a paper, a gap). Anywhere else the app asks for it only if the reader opens the search box (lib/prefetch.ts).
//  - On the home page, just after the first paint and at low priority, starts
//    the search-index.json of the library named in the address (?lib=). With
//    none named, search covers every library and nothing is fetched early.
//  - An opened "Copy link to this search" link (#q=... in the fragment, lib/shareLink.ts): takes q out of the
//    address bar at once (history.replaceState; ?lib= and other fragment parameters stay) and keeps the text in
//    memory for the app. A fragment is never sent anywhere; the address bar still must not keep the query.
//  - Until the app takes over, stops the browser's own submit of the search
//    form (it would reload the page and lose the text) and keeps the text in
//    memory for the app to run.
// Same-origin static files only; nothing about the visitor or a query is sent.
(function () {
  try {
    var w = window, d = document;
    if (/(^|[#&])q=/.test(location.hash)) {
      var hp = new URLSearchParams(location.hash.replace(/^#/, ""));
      w.__rmLinkQ = hp.get("q") || "";
      hp.delete("q");
      var rest = hp.toString();
      try { history.replaceState(history.state, "", location.pathname + location.search + (rest ? "#" + rest : "")); } catch (e) {}
    }
    var me = d.currentScript && d.currentScript.src ? new URL(d.currentScript.src) : null;
    var B = me ? me.pathname.replace(/\/prefetch\.js$/, "") : "";
    var V = me ? me.search : "";      // "?v=<release>": the same address lib/basePath.ts asset() builds
    d.addEventListener("submit", function (e) {
      var f = e.target;
      if (f && f.classList && f.classList.contains("ask")) {
        e.preventDefault();
        if (!w.__rmHydrated) { var i = f.querySelector("#ask-input"); if (i) w.__rmEarly = i.value; }
      }
    }, true);
    var p = location.pathname.replace(B, "");
    if (!w.__rmLibs && /^\/?$|^\/(library|gaps|matrix|briefs)\/?$|^\/(paper|gap)\//.test(p)) {
      w.__rmLibs = fetch(B + "/data/libraries.json" + V)
        .then(function (r) { return r.ok ? r.json() : null; })
        .catch(function () { return null; });
    }
    if ((p === "/" || p === "") && !w.__rmIndex) {
      w.__rmIndex = new Promise(function (go) { requestAnimationFrame(function () { setTimeout(go, 0); }); })
        .then(function () { return w.__rmLibs; })
        .then(function (m) {
          if (!m) return null;
          var s = new URLSearchParams(location.search).get("lib");
          if (!s) return null;            // all fields: the word lists load when the box is used (lib/searchFields.ts)
          var L = m.libraries || [], l = null;
          for (var k = 0; k < L.length; k++) if (L[k].slug === s) l = L[k];
          l = l || L[0];
          if (!l) return null;
          w.__rmIndexPath = l.snapshot_path;
          return fetch(B + l.snapshot_path + "/search-index.json" + V, { priority: "low" })
            .then(function (r) { return r.ok ? r.json() : null; });
        })
        .catch(function () { return null; });
    }
  } catch (e) { /* the app loads everything itself if this does not run */ }
})();
