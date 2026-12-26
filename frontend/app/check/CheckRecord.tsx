"use client";
// The two parts of /check/ that know which record is being checked. The id is read from ?record= in the browser and used
// only if it has the exact shape of a record id; nothing else from the address reaches the page or the email. Without
// JavaScript, or without an id, both parts still work and the reader fills the id in.
import Link from "next/link";
import { useEffect, useState } from "react";
import { SITE_URL } from "../../lib/site";
import { mailto } from "../components/RequestLink";

const RECORD_ID = /^Q[A-Z2-7]{7}$/;

function useRecord(): string | null {
  const [id, setId] = useState<string | null>(null);
  useEffect(() => {
    const v = new URLSearchParams(window.location.search).get("record") ?? "";
    setId(RECORD_ID.test(v) ? v : null);
  }, []);
  return id;
}

export function checkMailto(id: string | null): string {
  return mailto(id ? `Check of record ${id}` : "Check of a record", [
    `Record: ${id ?? ""}`,
    `Page: ${id ? `${SITE_URL}/q/${id}/` : ""}`,
    "Is each claim what its paper says? (yes / no / could not tell)\nPaper A:\nPaper B:",
    "Who was studied: (same / different)",
    "What was measured: (same / different)",
    "Over how long: (same / different)",
    "Can both be true? (yes / no / could not tell)",
    "The sentence that decided it, and which paper it is from:",
    "What did you read? (abstracts / full papers)",
    "Anything else that looks wrong:",
  ]);
}

export function RecordNote() {
  const id = useRecord();
  return (
    <p className="ck-record">
      {id
        ? <>You are checking record <Link prefetch={false} className="mono" href={`/q/${id}/`}>{id}</Link>. Keep it open beside this page.</>
        : <>Pick any record from <Link prefetch={false} href="/questions/">the questions list</Link>. Its id starts with Q.</>}
    </p>
  );
}

export function ReportButton() {
  const id = useRecord();
  return <a className="btn btn-dark" href={checkMailto(id)}>Email what you found{id && <span className="mono"> {id}</span>}</a>;
}
