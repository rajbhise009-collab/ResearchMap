"use client";
// Page-view analytics via @vercel/analytics — ONLY loaded when the
// build is not the developer build (ENABLE_DEV=1 baked in as
// NEXT_PUBLIC_ENABLE_DEV="1"). Also skipped when ?dev=1 is on the URL.
//
// Every address is cut to its path and library before it is sent
// (lib/action-events.ts countable). Counting actions needs a plan that
// takes custom events, which Hobby does not: ActionEvents loads only
// when site.config.json "actionEvents" is true. No search query is ever
// logged; the scrubber in lib/analytics-scrub.ts stays unwired.

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { countable } from "../../lib/action-events";
import { site } from "../../lib/site";

const DEV_ENABLED = process.env.NEXT_PUBLIC_ENABLE_DEV === "1";

// Load the Analytics component only if we're not in a dev build. Even
// then, we skip it when ?dev=1 is on the URL so a Raj-visited page
// doesn't feed the aggregate numbers with maintainer traffic.
const Analytics = dynamic(
  () => import("@vercel/analytics/react").then((m) => m.Analytics),
  { ssr: false }
);

const ActionEvents = site.actionEvents ? dynamic(() => import("./ActionEvents"), { ssr: false }) : null;

export default function OptionalAnalytics() {
  const [enabled, setEnabled] = useState(false);
  useEffect(() => {
    if (DEV_ENABLED) return;
    const dev = new URLSearchParams(window.location.search).get("dev");
    if (dev === "1") return;
    setEnabled(true);
  }, []);
  if (!enabled) return null;
  return <><Analytics beforeSend={countable} />{ActionEvents && <ActionEvents />}</>;
}
