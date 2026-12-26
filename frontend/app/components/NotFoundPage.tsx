"use client";
// The 404 page's body. Next puts this page into every other page's data, so it only names a component here and takes the
// libraries from the shared wording.
import { useLang } from "../../lib/lang";
import NotFoundBody from "./NotFoundBody";

export default function NotFoundPage() {
  return <NotFoundBody libraries={useLang().libraries_note.items} />;
}
