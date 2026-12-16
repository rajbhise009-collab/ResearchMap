// The shared form controls. Every select and text box on the site is one of these, so the look
// (components/controls.css, tokens --ctl-* in globals.css) and the keyboard behaviour live in one place.
// Pages choose a label and a width; they never style a control themselves.
import type { InputHTMLAttributes, SelectHTMLAttributes } from "react";

const join = (...c: (string | undefined | false)[]) => c.filter(Boolean).join(" ");

/** A native <select>: the platform's own list opens, so it works with every keyboard, screen reader and phone. */
export function Select({ className, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select {...rest} className={join("ctl-select", className)}>{children}</select>;
}

/** A single-line text box (type text or search), 16 px so phones do not zoom into it. */
export function TextInput({ className, type = "text", ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input {...rest} type={type} className={join("ctl-input", className)} />;
}
