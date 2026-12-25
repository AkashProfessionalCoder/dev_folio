/** Pick a component for a section: community components, or your own (private ones included). */
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/lib/api";
import { useDebounced } from "@/lib/hooks";
import type { ComponentSummary, Framework } from "@/lib/types";
import { Badge, Button, Empty, Input, Spinner, Tabs } from "./ui";

export function ComponentPicker({ title, framework, onPick, onCancel }: {
  title: string;
  /** Only components with an implementation for the portfolio's framework can be used. */
  framework: Framework;
  onPick: (component: ComponentSummary) => void;
  onCancel: () => void;
}) {
  const [q, setQ] = useState("");
  const [source, setSource] = useState<"all" | "mine">("all");
  const query = useDebounced(q, 250);
  const list = useQuery({
    queryKey: ["component-picker", source, query, framework],
    queryFn: () => api.components({ q: query || undefined, mine: source === "mine" || undefined, framework, sort: "popular", limit: 24 }),
  });
  return (
    <div className="card card--pad stack stack--sm" role="dialog" aria-label={title}>
      <div className="row row--between">
        <strong>{title}</strong>
        <Button size="sm" variant="ghost" onClick={onCancel}>Cancel</Button>
      </div>
      <Tabs label="Which components" value={source} onChange={setSource} options={[{ value: "all", label: "Community" }, { value: "mine", label: "Mine" }]} />
      <Input aria-label="Search components" placeholder="Search by name" value={q} onChange={(e) => setQ(e.target.value)} />
      {list.isLoading ? <Spinner /> : list.data?.items.length ? (
        <ul className="stack stack--sm" style={{ listStyle: "none", margin: 0, padding: 0, maxHeight: 320, overflow: "auto" }}>
          {list.data.items.filter((c) => c.latest_version).map((c) => (
            <li key={c.slug}>
              <button type="button" className="picker-item" onClick={() => onPick(c)}>
                <span><strong>{c.name}</strong> <span className="faint">v{c.latest_version} · @{c.author.username}</span></span>
                <span className="row" style={{ gap: "0.3rem" }}>
                  {c.status === "official" && <Badge tone="accent">Official</Badge>}
                  {c.visibility === "private" && <Badge>Private</Badge>}
                </span>
              </button>
            </li>
          ))}
        </ul>
      ) : <Empty>No components match{framework === "vue" ? " that have a Vue version" : ""}.</Empty>}
    </div>
  );
}
