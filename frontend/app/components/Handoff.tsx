// Skeleton handoff: content that replaces a skeleton fades in where the skeleton was (opacity, 180 ms), so nothing
// jumps. Pure CSS (motion.css .handoff); under reduced motion it simply appears.
import type { ReactNode } from "react";

export default function Handoff({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`handoff ${className}`.trim()}>{children}</div>;
}
