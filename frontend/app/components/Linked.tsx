// Our own sentences with their links: [words](W123) leads to that paper's page, [words](https://…) to a study we do not hold.
import Link from "next/link";

const LINK = /\[([^\]]+)\]\((W\d+|https:\/\/[^\s)]+)\)/;

export default function Linked({ text }: { text: string }) {
  const m = LINK.exec(text);
  if (!m) return <>{text}</>;
  const [all, words, to] = m;
  return <>{text.slice(0, m.index)}{to[0] === "W" ? <Link prefetch={false} href={`/paper/${to}/`}>{words}</Link> : <a href={to}>{words}</a>}<Linked text={text.slice(m.index + all.length)} /></>;
}
