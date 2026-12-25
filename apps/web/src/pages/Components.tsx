import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ComponentCard } from "@/components/Cards";
import { Button, Empty, Input, Select, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { useDebounced, useMe, usePageMeta, plural } from "@/lib/hooks";

const PAGE = 24;

export default function Components() {
  usePageMeta("Community components", "Animated, accessible portfolio sections shared by the community. Free to use, fork and remix.");
  const { data: me } = useMe();
  const [params, setParams] = useSearchParams();
  const [q, setQ] = useState(params.get("q") ?? "");
  const query = useDebounced(q, 300);
  const sort = params.get("sort") ?? "popular";
  const framework = params.get("framework") ?? "";
  const mine = params.get("mine") === "1" && Boolean(me);
  const [page, setPage] = useState(0);

  const list = useQuery({
    queryKey: ["components", query, sort, framework, page, mine],
    queryFn: () => api.components({ q: query, sort, framework, mine: mine || undefined, limit: PAGE, offset: page * PAGE }),
    placeholderData: (prev) => prev,
  });

  const setParam = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true });
    setPage(0);
  };

  return (
    <div className="container">
      <div className="page-head">
        <div>
          <h1>Components</h1>
          <p className="muted">Sections and effects anyone can use in their portfolio. Every version is permanent, so nothing breaks under you.</p>
        </div>
        {me && <Link className="btn btn--primary" to="/components/new">+ Share a component</Link>}
      </div>
      <div className="row" style={{ marginBottom: "1.25rem" }}>
        <div className="grow" style={{ minWidth: 220 }}>
          <label className="sr-only" htmlFor="search">Search components</label>
          <Input id="search" type="search" placeholder="Search hero, timeline, cards…" value={q} onChange={(e) => { setQ(e.target.value); setPage(0); }} />
        </div>
        {me && (
          <>
            <label className="sr-only" htmlFor="whose">Whose components</label>
            <Select id="whose" value={mine ? "1" : ""} onChange={(e) => setParam("mine", e.target.value)} style={{ width: "auto" }}>
              <option value="">Everyone's</option><option value="1">Mine, including private</option>
            </Select>
          </>
        )}
        <label className="sr-only" htmlFor="fw">Framework</label>
        <Select id="fw" value={framework} onChange={(e) => setParam("framework", e.target.value)} style={{ width: "auto" }}>
          <option value="">All frameworks</option><option value="react">React</option><option value="vue">Vue</option>
        </Select>
        <label className="sr-only" htmlFor="sort">Sort</label>
        <Select id="sort" value={sort} onChange={(e) => setParam("sort", e.target.value)} style={{ width: "auto" }}>
          <option value="popular">Most used</option><option value="stars">Most starred</option><option value="new">Newest</option><option value="name">Name</option>
        </Select>
      </div>
      {list.isLoading ? (
        <Spinner />
      ) : list.data?.items.length ? (
        <>
          <h2 className="faint" style={{ fontSize: "0.85rem", fontFamily: "inherit", fontWeight: 400, letterSpacing: 0 }}>{plural(list.data.total, "component")}</h2>
          <div className="grid">{list.data.items.map((c) => <ComponentCard key={c.slug} component={c} />)}</div>
          {list.data.total > PAGE && (
            <div className="row" style={{ justifyContent: "center", marginTop: "1.5rem" }}>
              <Button disabled={page === 0} onClick={() => setPage(page - 1)}>← Previous</Button>
              <span className="faint">Page {page + 1} of {Math.ceil(list.data.total / PAGE)}</span>
              <Button disabled={(page + 1) * PAGE >= list.data.total} onClick={() => setPage(page + 1)}>Next →</Button>
            </div>
          )}
        </>
      ) : (
        <Empty>No components match. {me ? <Link to="/components/new">Share the first one</Link> : null}</Empty>
      )}
    </div>
  );
}
