"use client";
/** Print / save as PDF (the browser's own dialog; print styles hide the chrome). */
export default function PrintButton({ label = "Print or save as PDF" }: { label?: string }) {
  return <button type="button" className="cite-btn" onClick={() => window.print()}>{label}</button>;
}
