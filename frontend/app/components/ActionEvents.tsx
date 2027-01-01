"use client";
// Counts a few actions (lib/action-events.ts). Loaded only when site.config.json "actionEvents" is true.
import { useEffect } from "react";
import { track } from "@vercel/analytics";
import { listen } from "../../lib/action-events";

export default function ActionEvents() {
  useEffect(() => listen((name, facts) => track(name, { ...facts })), []);
  return null;
}
