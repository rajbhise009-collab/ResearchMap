// What the page-view counter may be told about an address. Its own script reports the whole address of the page, and an address
// can hold words somebody typed (an old ?q= link, a shared #q= link). countable() goes in front of it (beforeSend): a page view
// keeps its path and its library's name; an action, if any are ever counted, keeps no address at all.
export const SLUG = /^[a-z0-9-]{1,60}$/;

export function countable<T extends { type: string; url: string }>(event: T): T {
  const u = new URL(event.url), lib = u.searchParams.get("lib");
  const url = event.type === "event" ? `${u.origin}/` : `${u.origin}${u.pathname}${lib && SLUG.test(lib) ? `?lib=${lib}` : ""}`;
  return { ...event, url };
}
