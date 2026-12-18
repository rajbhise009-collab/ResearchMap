"use client";
// /library/ is drawn for the default library. A reader who chose another library (?lib=, or their stored choice)
// is taken to that library's own page, so the map and the details below it always show the same field.
// The page itself stays as it is (a plain link, a crawler or a page without JavaScript gets the default library).
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { libParam } from "../../lib/activeLibrary";
import { storageGet, LIBRARY_KEY } from "../../lib/storage";

export default function FollowChoice({ slugs, fallback }: { slugs: string[]; fallback: string }) {
  const router = useRouter();
  useEffect(() => {
    const want = libParam() ?? storageGet(LIBRARY_KEY);
    if (want && want !== fallback && slugs.includes(want)) router.replace(`/library/${want}/${location.hash}`);
  }, [router, slugs, fallback]);
  return null;
}
