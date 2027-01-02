"use client";
// "Send this to someone who disagrees": the phone's own share sheet. Shown on phones only (topics.css .phone-send). Where a
// browser has no share sheet, it copies the link. Nothing is added to the link and we learn only that the button was used.
import { useState } from "react";
import { absUrl } from "../../lib/site";
import { toast } from "../../lib/toast";

export default function SendThis({ path, title }: { path: string; title: string }) {
  const [msg, setMsg] = useState("");
  const url = absUrl(path);
  const send = async () => {
    if (navigator.share) {
      try { await navigator.share({ title, text: title, url }); return; } catch (e) { if ((e as Error).name === "AbortError") return; }   // closed without sending
    }
    try { await navigator.clipboard.writeText(url); toast("Link copied"); setMsg("Link copied."); } catch { setMsg(`Copy this link: ${url}`); }
  };
  return (
    <p className="phone-send">
      <button type="button" className="cite-btn" data-act="shared" onClick={send}>Send this to someone who disagrees</button>
      <span className="small muted" role="status">{msg}</span>
    </p>
  );
}
