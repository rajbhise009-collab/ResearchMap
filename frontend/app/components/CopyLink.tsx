"use client";
// "Copy link" for one finding: a real link to its permanent page (works
// without JavaScript: open or long-press it), which copies the full URL
// when JavaScript runs.
import { useState } from "react";
import { absUrl } from "../../lib/site";
import { toast } from "../../lib/toast";

export default function CopyLink({ path, label = "Share" }: { path: string; label?: string }) {
  const [msg, setMsg] = useState("");
  const url = absUrl(path);
  return (
    <span className="copy-link-wrap">
      <a
        href={path}
        className="cite-btn copy-link"
        onClick={async (e) => {
          e.preventDefault();
          toast("Link copied");
          let ok = false;
          try { if (navigator.clipboard) { await navigator.clipboard.writeText(url); ok = true; } } catch { /* blocked */ }
          setMsg(ok ? "Link copied." : `Copy this link: ${url}`);
          setTimeout(() => setMsg(""), 4000);
        }}
      >
        {label}
      </a>
      <span className="small muted" role="status" aria-live="polite">{msg}</span>
    </span>
  );
}
