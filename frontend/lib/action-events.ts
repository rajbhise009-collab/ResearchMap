// What the page-view counter may be told, and nothing more.
//
// 1. Addresses. The counter's own script reports the whole address of the page, and an address can hold words somebody typed
//    (an old ?q= link, a shared #q= link). countable() leaves the path and the library, so those words never go.
// 2. Actions (site.config.json "actionEvents"; off until the hosting plan counts them). One listener for the whole site sends
//    the name of an action, the kind of page and, for a library, its name. Never what was typed, never an email address, never
//    which paper or question: an action carries no page address.
// Nothing here reads the text of a field. Buttons are marked with data-act; links are told apart by where they go.

export const ACTIONS = ["next_step_clicked", "library_opened", "question_opened", "source_paper_clicked", "search_used",
  "idea_check_used", "exported", "shared", "updates_form_sent"] as const;
export type Action = (typeof ACTIONS)[number];
export interface ActionFacts { page: string; library?: string }

const SLUG = /^[a-z0-9-]{1,60}$/;
const PAGES: Record<string, string> = { "": "home", paper: "paper", q: "question", topics: "topic", library: "library", briefs: "idea check",
  questions: "questions", papers: "papers", explore: "explore", gaps: "results", saved: "saved", updates: "updates" };

/** The kind of page, from a fixed list: an address is never passed on. */
export const pageKind = (path: string): string => PAGES[path.split("/")[1] ?? ""] ?? "other";

/** What beforeSend hands on: a page view keeps its path and library; an action keeps no address. */
export function countable<T extends { type: string; url: string }>(event: T): T {
  const u = new URL(event.url), lib = u.searchParams.get("lib");
  const url = event.type === "event" ? `${u.origin}/` : `${u.origin}${u.pathname}${lib && SLUG.test(lib) ? `?lib=${lib}` : ""}`;
  return { ...event, url };
}

const NEXT = ".first-step, .first-line, .next-three, .keep-exploring, .next-steps";

function actionOf(link: HTMLAnchorElement, kind: string): [Action, string?] | null {
  const to = new URL(link.href, location.href);
  if (to.origin !== location.origin) {
    const paper = to.hostname === "doi.org" || (kind === "paper" && !!link.closest("main") && /^https?:$/.test(to.protocol));
    return paper ? ["source_paper_clicked"] : null;
  }
  if (link.closest(NEXT)) return ["next_step_clicked"];           // one click, one action: this one says the most
  const [, first, second] = to.pathname.split("/");
  if (first === "library" && SLUG.test(second ?? "")) return ["library_opened", second];
  return first === "q" && second ? ["question_opened"] : null;
}

/** Listen once for the whole page; returns the undo. */
export function listen(send: (name: Action, facts: ActionFacts) => void): () => void {
  const tell = (name: Action, library?: string) => send(name, { page: pageKind(location.pathname), ...(library ? { library } : {}) });
  const click = (e: Event) => {
    const el = (e.target as Element | null)?.closest?.("[data-act], a[href]");
    if (!el) return;
    const act = el.getAttribute("data-act") as Action | null;
    if (act) { if (ACTIONS.includes(act)) tell(act); return; }
    const found = actionOf(el as HTMLAnchorElement, pageKind(location.pathname));
    if (found) tell(...found);
  };
  const key = (e: KeyboardEvent) => { if (e.key === "Enter" && (e.target as Element | null)?.matches?.("#ask-input, .cmdk-input")) tell("search_used"); };
  const submit = (e: Event) => { if ((e.target as Element | null)?.matches?.(".updates-form")) tell("updates_form_sent"); };
  document.addEventListener("click", click, true);
  document.addEventListener("keydown", key, true);
  document.addEventListener("submit", submit, true);
  return () => { document.removeEventListener("click", click, true); document.removeEventListener("keydown", key, true); document.removeEventListener("submit", submit, true); };
}
