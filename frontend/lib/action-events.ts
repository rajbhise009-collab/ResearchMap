// The actions we count (site.config.json "actionEvents"; needs a hosting plan that takes custom events). One listener for the
// whole site sends the name of an action, the kind of page and, for a library, its name: never more than those two facts, never
// what was typed, an email address, or which paper or question (lib/page-address.ts takes the page's address off).
// Nothing here reads the text of a field. Buttons are marked with data-act; links are told apart by where they go.

import { SLUG } from "./page-address";

export const ACTIONS = ["next_step_clicked", "library_opened", "question_opened", "source_paper_clicked", "search_used",
  "idea_check_used", "exported", "shared", "updates_form_sent"] as const;
export type Action = (typeof ACTIONS)[number];
export interface ActionFacts { page: string; library?: string }

const PAGES: Record<string, string> = { "": "home", paper: "paper", q: "question", topics: "topic", library: "library", briefs: "idea check",
  questions: "questions", papers: "papers", explore: "explore", gaps: "results", saved: "saved", updates: "updates" };

/** The kind of page, from a fixed list: an address is never passed on. */
export const pageKind = (path: string): string => PAGES[path.split("/")[1] ?? ""] ?? "other";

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
