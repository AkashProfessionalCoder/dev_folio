/**
 * The maintainer review queue: reported components first, then the community
 * components people use most, as candidates for the Official badge.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, Navigate } from "react-router-dom";
import { Badge, Button, Empty, ErrorNote, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { useMe, usePageMeta } from "@/lib/hooks";
import type { QueueItem } from "@/lib/types";

const REASON_LABEL: Record<string, string> = {
  malicious: "Harmful", broken: "Broken", copyright: "Copied", spam: "Spam", other: "Other",
};

export default function Moderation() {
  usePageMeta("Review queue");
  const { data: me } = useMe();
  const qc = useQueryClient();
  const queue = useQuery({ queryKey: ["moderation"], queryFn: api.moderationQueue, enabled: me?.role === "admin" });
  const refresh = () => qc.invalidateQueries({ queryKey: ["moderation"] });

  const resolve = useMutation({
    mutationFn: async ({ item, action, status }: { item: QueueItem; action: "resolve" | "dismiss"; status?: "community" | "official" | "flagged" }) => {
      // Close every open report on the component in one decision.
      for (const r of item.open_reports) await api.resolveReport(r.id, { action, component_status: status });
    },
    onSuccess: refresh,
  });
  const promote = useMutation({ mutationFn: (slug: string) => api.setComponentStatus(slug, "official"), onSuccess: refresh });

  if (me && me.role !== "admin") return <Navigate to="/" replace />;

  return (
    <div className="container" style={{ width: "min(960px, 100% - 2.5rem)" }}>
      <div className="page-head">
        <div>
          <h1>Review queue</h1>
          <p className="muted">Reported components hide from listings once enough people report them. Portfolios that use them keep working, because releases pin versions.</p>
        </div>
      </div>
      <ErrorNote error={queue.error ?? resolve.error ?? promote.error} />
      {queue.isLoading || !me ? <Spinner /> : (
        <div className="stack">
          <h2 style={{ fontSize: "1.1rem", margin: 0 }}>Reported ({queue.data?.reported.length ?? 0})</h2>
          {queue.data?.reported.length ? queue.data.reported.map((item) => (
            <article key={item.slug} className="card stack stack--sm" style={{ padding: "1rem 1.25rem" }}>
              <Header item={item} />
              <ul className="stack stack--sm" style={{ margin: 0, paddingLeft: "1.1rem" }}>
                {item.open_reports.map((r) => (
                  <li key={r.id}>
                    <strong>{REASON_LABEL[r.reason] ?? r.reason}</strong> from @{r.reporter}
                    {r.details && <span className="muted">: {r.details}</span>}
                  </li>
                ))}
              </ul>
              <div className="row">
                <Button size="sm" variant="danger" loading={resolve.isPending} onClick={() => resolve.mutate({ item, action: "resolve", status: "flagged" })}>{item.status === "flagged" ? "Keep hidden" : "Hide it"}</Button>
                <Button size="sm" loading={resolve.isPending} onClick={() => resolve.mutate({ item, action: "dismiss", status: item.status === "flagged" ? "community" : undefined })}>
                  {item.status === "flagged" ? "Dismiss and show again" : "Dismiss"}
                </Button>
              </div>
            </article>
          )) : <Empty>No open reports.</Empty>}

          <h2 style={{ fontSize: "1.1rem", margin: "1rem 0 0" }}>Candidates for Official</h2>
          <p className="faint" style={{ margin: 0, fontSize: "0.88rem" }}>Community components with the most users in the last 30 days. Read the code and its scan results before promoting.</p>
          {queue.data?.candidates.length ? queue.data.candidates.map((item) => (
            <article key={item.slug} className="card row row--between" style={{ padding: "0.9rem 1.25rem" }}>
              <Header item={item} />
              <Button size="sm" variant="primary" loading={promote.isPending} onClick={() => promote.mutate(item.slug)}>Mark official</Button>
            </article>
          )) : <Empty>No community components in use yet.</Empty>}
        </div>
      )}
    </div>
  );
}

function Header({ item }: { item: QueueItem }) {
  return (
    <div className="stack stack--sm" style={{ gap: "0.25rem" }}>
      <div className="row">
        <Link to={`/components/${item.slug}`}><strong>{item.name}</strong></Link>
        <span className="faint">@{item.author} · v{item.latest_version}</span>
        {item.status === "flagged" && <Badge tone="red">Hidden</Badge>}
        {item.status === "official" && <Badge tone="green">Official</Badge>}
      </div>
      {item.warnings.length > 0 && (
        <span className="faint" style={{ fontSize: "0.85rem" }}>Scan: {item.warnings.join("; ")}</span>
      )}
    </div>
  );
}
