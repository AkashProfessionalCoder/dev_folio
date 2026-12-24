import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { LivePreview } from "@/components/Preview";
import { ReportForm } from "@/components/ReportForm";
import { Badge, Button, ErrorNote, Spinner, Tabs } from "@/components/ui";
import { api } from "@/lib/api";
import { useMe, usePageMeta, useToast } from "@/lib/hooks";
import type { Framework } from "@/lib/types";
import { Toast } from "@/components/ui";

export default function ComponentDetail() {
  const { slug = "" } = useParams();
  const { data: me } = useMe();
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [toast, setToast] = useToast();
  const detail = useQuery({ queryKey: ["component", slug], queryFn: () => api.component(slug) });
  const [framework, setFramework] = useState<Framework>("react");
  const [file, setFile] = useState(0);
  const [reporting, setReporting] = useState(false);
  const preview = useQuery({
    queryKey: ["component-preview", slug, framework, detail.data?.latest_version],
    queryFn: () => api.componentPreview(slug, framework, detail.data?.latest_version ?? undefined),
    enabled: Boolean(detail.data?.frameworks.includes(framework)),
  });
  usePageMeta(detail.data ? `${detail.data.name} component` : "Component", detail.data?.description);

  const star = useMutation({
    mutationFn: (on: boolean) => api.star(slug, on),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["component", slug] }),
  });
  const fork = useMutation({
    mutationFn: () => api.fork(slug, `${slug}-${me!.username}`.slice(0, 80)),
    onSuccess: (c) => {
      setToast("Forked. It's yours to change.");
      navigate(`/components/${c.slug}`);
    },
  });

  if (detail.isLoading) return <Spinner />;
  if (detail.error) return <div className="container"><ErrorNote error={detail.error} /></div>;
  const c = detail.data!;
  const v = c.latest;
  const impl = v?.implementations[framework];
  const isAuthor = me?.username === c.author.username;

  return (
    <div className="container">
      <div className="page-head">
        <div>
          <div className="row">
            <h1 style={{ margin: 0 }}>{c.name}</h1>
            {c.status === "official" && <Badge tone="accent">Official</Badge>}
            {c.visibility === "private" && <Badge>Private: only you can see it</Badge>}
            <Badge>v{c.latest_version}</Badge>
            <Badge>{c.license}</Badge>
          </div>
          <p className="muted" style={{ margin: "0.5rem 0 0", maxWidth: "46rem" }}>{c.description}</p>
          <p className="faint" style={{ margin: "0.35rem 0 0", fontSize: "0.88rem" }}>
            by @{c.author.username} · {c.uses === 1 ? "1 portfolio uses it" : `${c.uses} portfolios use it`} · ★ {c.stars}
            {c.forked_from && <> · forked from <Link to={`/components/${c.forked_from}`}>{c.forked_from}</Link></>}
          </p>
        </div>
        <div className="row">
          {me && !isAuthor && <Button onClick={() => star.mutate(!c.starred_by_me)} loading={star.isPending}>{c.starred_by_me ? "★ Starred" : "☆ Star"}</Button>}
          {me && !isAuthor && <Button onClick={() => fork.mutate()} loading={fork.isPending}>Fork</Button>}
          {isAuthor && <Link className="btn btn--primary" to={`/components/${slug}/new-version`}>Publish a new version</Link>}
          {me && !isAuthor && <Button variant="ghost" onClick={() => setReporting(!reporting)} aria-expanded={reporting}>Report</Button>}
        </div>
      </div>
      <ErrorNote error={fork.error} />
      {reporting && <ReportForm slug={slug} onDone={(msg) => { setReporting(false); setToast(msg); }} />}

      {v && v.warnings.length > 0 && (
        <div className="alert alert--warn" style={{ marginBottom: "1rem" }}>
          <strong>Read the code before you use it.</strong> An automatic check found that this component{" "}
          {[...new Set(v.warnings.map((w) => w.message))].join("; ")}.
          {c.status !== "official" && " It hasn't been reviewed by maintainers yet."}
        </div>
      )}

      {c.frameworks.length > 1 && (
        <div style={{ marginBottom: "0.75rem" }}>
          <Tabs label="Framework" value={framework} onChange={(f) => { setFramework(f); setFile(0); }} options={c.frameworks.map((f) => ({ value: f, label: f === "react" ? "React" : "Vue" }))} />
        </div>
      )}
      <div style={{ height: 520, marginBottom: "2rem" }}>
        {preview.data ? <LivePreview preview={preview.data} /> : <div className="skeleton" style={{ height: "100%" }} />}
      </div>

      <div className="grid grid--wide" style={{ alignItems: "start" }}>
        <section className="card card--pad" aria-labelledby="props-h">
          <h2 id="props-h">Settings (props)</h2>
          {v?.props_schema.props.length ? (
            <table className="table">
              <thead><tr><th>Prop</th><th>Type</th><th>Filled from</th></tr></thead>
              <tbody>
                {v.props_schema.props.map((p) => (
                  <tr key={p.name}>
                    <td><code>{p.name}</code><div className="faint" style={{ fontSize: "0.8rem" }}>{p.label}</div></td>
                    <td className="mono">{p.type}</td>
                    <td className="mono faint">{p.bind ?? (p.default !== undefined ? `default: ${JSON.stringify(p.default).slice(0, 30)}` : "—")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : <p className="faint">No settings.</p>}
        </section>
        <section className="card card--pad" aria-labelledby="code-h">
          <div className="row row--between">
            <h2 id="code-h" style={{ margin: 0 }}>Code</h2>
            {impl && Object.keys(impl.dependencies).length > 0 && <span className="faint mono" style={{ fontSize: "0.8rem" }}>needs {Object.keys(impl.dependencies).join(", ")}</span>}
          </div>
          {impl && (
            <>
              <div className="row" style={{ margin: "0.75rem 0", gap: "0.3rem" }}>
                {impl.files.map((f, i) => (
                  <button key={f.path} type="button" className={`btn btn--sm${i === file ? "" : " btn--ghost"}`} onClick={() => setFile(i)}>{f.path}</button>
                ))}
              </div>
              <pre tabIndex={0} aria-label="Source code" style={{ maxHeight: 420, overflow: "auto", background: "var(--bg-raised)", padding: "1rem", borderRadius: "var(--radius)", border: "1px solid var(--border)", fontSize: "0.8rem" }}>
                <code>{impl.files[file]?.content}</code>
              </pre>
            </>
          )}
        </section>
      </div>
      <p className="faint" style={{ marginTop: "1.5rem", fontSize: "0.85rem" }}>All versions: {c.versions.join(", ")}. Versions are permanent, so portfolios that use an older one keep working.</p>
      <Toast message={toast} />
    </div>
  );
}
