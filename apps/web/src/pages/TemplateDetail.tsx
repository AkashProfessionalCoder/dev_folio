import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { type Device, LivePreview } from "@/components/Preview";
import { Badge, ErrorNote, Spinner, Tabs } from "@/components/ui";
import { api } from "@/lib/api";
import { useMe, usePageMeta } from "@/lib/hooks";

export default function TemplateDetail() {
  const { slug = "" } = useParams();
  const { data: me } = useMe();
  const [device, setDevice] = useState<Device>("desktop");
  const template = useQuery({ queryKey: ["template", slug], queryFn: () => api.template(slug) });
  const preview = useQuery({ queryKey: ["template-preview", slug], queryFn: () => api.templatePreview(slug) });
  usePageMeta(template.data ? `${template.data.name} template` : "Template", template.data?.description);

  if (template.isLoading) return <Spinner />;
  if (template.error) return <div className="container"><ErrorNote error={template.error} /></div>;
  const t = template.data!;
  return (
    <div className="container">
      <div className="page-head">
        <div>
          <div className="row"><h1 style={{ margin: 0 }}>{t.name}</h1>{t.status === "official" && <Badge tone="accent">Official</Badge>}</div>
          <p className="muted" style={{ marginTop: "0.5rem", maxWidth: "46rem" }}>{t.description}</p>
        </div>
        <div className="row">
          {me && me.username === t.author.username && <Link className="btn" to={`/templates/${t.slug}/new-version`}>New version</Link>}
          {me && <Link className="btn" to={`/templates/new?from=${t.slug}`}>Remix in the composer</Link>}
          <Link className="btn btn--primary" to={me ? "/dashboard" : "/register"}>Use this template</Link>
        </div>
      </div>
      <div className="row row--between" style={{ marginBottom: "0.75rem" }}>
        <span className="faint">Preview with a sample profile</span>
        <Tabs label="Device" value={device} onChange={setDevice} options={[{ value: "desktop", label: "Desktop" }, { value: "tablet", label: "Tablet" }, { value: "phone", label: "Phone" }]} />
      </div>
      <div style={{ height: "75vh" }}>
        {preview.data ? <LivePreview preview={preview.data} device={device} /> : preview.error ? <ErrorNote error={preview.error} /> : <div className="skeleton" style={{ height: "100%" }} />}
      </div>
      <h2 style={{ marginTop: "2.5rem" }}>Sections</h2>
      <div className="card" style={{ overflowX: "auto" }}>
        <table className="table">
          <thead><tr><th>Section</th><th>Component</th><th>Version</th></tr></thead>
          <tbody>
            {t.latest?.sections.map((s) => (
              <tr key={s.id}><td className="mono">{s.id}</td><td><Link to={`/components/${s.component}`}>{s.component}</Link></td><td className="mono">{s.version}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
