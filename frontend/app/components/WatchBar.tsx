"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { changesSince, WATCH_EVENT, type Change } from "../../lib/watch";

/** The home page's weekly log leads with the questions you watch that changed. */
export default function WatchBar() {
  const [state, setState] = useState<{ watching: number; changed: Change[] } | null>(null);
  useEffect(() => {
    let live = true;
    const load = () => changesSince().then((r) => { if (live) setState({ watching: r.watching.length, changed: r.changed }); });
    load();
    window.addEventListener(WATCH_EVENT, load);
    return () => { live = false; window.removeEventListener(WATCH_EVENT, load); };
  }, []);
  return (
    <div className="watch-bar" aria-live="polite">
      <div className="watch-copy">
        <strong>Questions you watch</strong>
        {!state || state.watching === 0
          ? <p className="muted">Press Watch on a question and it shows here, with what changed since. It stays in this browser; nothing is sent.</p>
          : state.changed.length === 0
            ? <p className="muted">You watch {state.watching} {state.watching === 1 ? "question" : "questions"}. Nothing has changed since you started.</p>
            : <p>{state.changed.length} {state.changed.length === 1 ? "question you watch changed" : "questions you watch changed"}.</p>}
        {state && state.watching > 0 && <p className="small"><Link prefetch={false} href="/saved/">See everything you saved</Link></p>}
      </div>
      {state && state.changed.length > 0 && (
        <ul className="watch-changes">
          {state.changed.map((c) => (
            <li key={c.qid}><Link prefetch={false} href={`/q/${c.qid}/`}>{c.title}</Link>
              <span className="muted"> · {c.events[c.events.length - 1].date}: {c.events[c.events.length - 1].event}</span></li>
          ))}
        </ul>
      )}
    </div>
  );
}
