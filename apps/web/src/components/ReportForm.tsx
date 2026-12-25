/** Report a component to the maintainers. One report per person; sending again updates it. */
import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/lib/api";
import type { ReportReason } from "@/lib/types";
import { Button, ErrorNote, Field, Select, Textarea } from "./ui";

const REASONS: { value: ReportReason; label: string }[] = [
  { value: "malicious", label: "It does something harmful (tracking, hidden requests, scripts)" },
  { value: "broken", label: "It doesn't work or breaks the site" },
  { value: "copyright", label: "It copies someone else's work" },
  { value: "spam", label: "It's spam or advertising" },
  { value: "other", label: "Something else" },
];

export function ReportForm({ slug, onDone }: { slug: string; onDone: (message: string) => void }) {
  const [reason, setReason] = useState<ReportReason>("broken");
  const [details, setDetails] = useState("");
  const send = useMutation({
    mutationFn: () => api.report(slug, reason, details),
    onSuccess: () => onDone("Thanks. A maintainer will take a look."),
  });

  return (
    <form className="card stack stack--sm" style={{ padding: "1rem 1.25rem" }} onSubmit={(e) => { e.preventDefault(); send.mutate(); }}>
      <h2 style={{ fontSize: "1rem", margin: 0 }}>Report this component</h2>
      <Field label="What's wrong?">
        {(id) => (
          <Select id={id} value={reason} onChange={(e) => setReason(e.target.value as ReportReason)}>
            {REASONS.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
          </Select>
        )}
      </Field>
      <Field label="Details" hint="Optional. Which file or behavior, and how to see it.">
        {(id) => <Textarea id={id} value={details} maxLength={1000} onChange={(e) => setDetails(e.target.value)} style={{ minHeight: 80 }} />}
      </Field>
      <ErrorNote error={send.error} />
      <div className="row">
        <Button variant="primary" type="submit" loading={send.isPending}>Send report</Button>
      </div>
    </form>
  );
}
