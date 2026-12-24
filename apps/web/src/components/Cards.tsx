import { Link } from "react-router-dom";
import type { ComponentSummary, Template } from "@/lib/types";
import { plural } from "@/lib/hooks";
import { Badge } from "./ui";

export function TemplateSwatch({ template, height = 150 }: { template: Template; height?: number }) {
  const c = template.latest?.tokens.colors ?? {};
  return (
    <div className="tpl-card__swatch" style={{ height, background: c.bg ?? "#0b0d12", color: c.text ?? "#fff" }} aria-hidden="true">
      <span style={{ width: 160, height: 160, background: c.accent ?? "#7c5cff", top: -40, left: -20 }} />
      <span style={{ width: 140, height: 140, background: c["accent-2"] ?? "#22d3ee", bottom: -50, right: 10 }} />
      <span className="tpl-card__swatch-text" style={{ fontFamily: template.latest?.tokens.fonts?.heading }}>{template.name}</span>
    </div>
  );
}

export function TemplateCard({ template, selected, onSelect, to }: { template: Template; selected?: boolean; onSelect?: () => void; to?: string }) {
  const body = (
    <>
      <TemplateSwatch template={template} />
      <div className="tpl-card__body">
        <div className="row row--between">
          <h3 style={{ margin: 0 }}>{template.name}</h3>
          {template.status === "official" && <Badge tone="accent">Official</Badge>}
        </div>
        <p className="muted">{template.description}</p>
        <span className="faint" style={{ fontSize: "0.8rem" }}>{plural(template.latest?.sections.length ?? 0, "section")} · v{template.latest?.version}</span>
      </div>
    </>
  );
  if (onSelect) {
    return (
      <button type="button" onClick={onSelect} aria-pressed={selected}
        className={`card card--link tpl-card${selected ? " tpl-card--selected" : ""}`} style={{ textAlign: "left", font: "inherit", color: "inherit", padding: 0, cursor: "pointer" }}>
        {body}
      </button>
    );
  }
  return <Link to={to ?? `/templates/${template.slug}`} className="card card--link tpl-card">{body}</Link>;
}

export function ComponentCard({ component }: { component: ComponentSummary }) {
  return (
    <Link to={`/components/${component.slug}`} className="card card--link comp-card">
      <div className="comp-card__title">
        <h3>{component.name}</h3>
        {component.status === "official" && <Badge tone="accent">Official</Badge>}
        {component.visibility === "private" && <Badge>Private</Badge>}
      </div>
      <p>{component.description || "No description yet."}</p>
      <div className="row" style={{ gap: "0.35rem" }}>
        {component.frameworks.map((f) => <Badge key={f}>{f === "react" ? "React" : "Vue"}</Badge>)}
        {component.tags.slice(0, 3).map((t) => <Badge key={t}>#{t}</Badge>)}
      </div>
      <div className="comp-card__meta">
        <span>@{component.author.username}</span>
        <span title="Used in published portfolios">▲ {plural(component.uses, "use")}</span>
        <span>★ {component.stars}</span>
        {component.latest_version && <span className="mono">v{component.latest_version}</span>}
      </div>
    </Link>
  );
}
