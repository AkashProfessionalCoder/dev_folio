/** Reorder, hide and fine-tune the template's sections. */
import { useState } from "react";
import { PropsForm } from "@/components/PropsForm";
import { Button } from "@/components/ui";
import type { ComponentVersion, Overrides, SectionRef } from "@/lib/types";

interface Props {
  sections: SectionRef[];
  schemas: Record<string, ComponentVersion | undefined>;
  overrides: Overrides;
  onChange: (o: Overrides) => void;
}

/** The same ordering rule as the API's resolver: listed ids first, then the rest in template order. */
/**
 * The template's sections in the portfolio's order. Same rules as order_sections() in the
 * API's resolver: a section the saved order doesn't mention (after a template switch) goes
 * right after its neighbour in the template, and the template's footer stays last.
 */
export function orderedSections(sections: SectionRef[], order: string[] = []): SectionRef[] {
  const byId = new Map(sections.map((s) => [s.id, s]));
  const result = [...new Set(order)].filter((id) => byId.has(id)).map((id) => byId.get(id)!);
  const placed = new Set(result.map((s) => s.id));
  sections.forEach((section, index) => {
    if (placed.has(section.id)) return;
    let before: string | undefined;
    for (let j = index - 1; j >= 0; j--) if (placed.has(sections[j].id)) { before = sections[j].id; break; }
    const at = before === undefined ? 0 : result.findIndex((s) => s.id === before) + 1;
    result.splice(at, 0, section);
    placed.add(section.id);
  });
  const last = sections[sections.length - 1];
  if (last && (last.id === "footer" || last.component.includes("footer"))) {
    return [...result.filter((s) => s.id !== last.id), last];
  }
  return result;
}

export function SectionsPanel({ sections, schemas, overrides, onChange }: Props) {
  const [open, setOpen] = useState<string | null>(null);
  const list = orderedSections(sections, overrides.order);
  const hidden = new Set(overrides.hidden ?? []);

  const move = (index: number, delta: number) => {
    const ids = list.map((s) => s.id);
    const [id] = ids.splice(index, 1);
    ids.splice(index + delta, 0, id);
    onChange({ ...overrides, order: ids });
  };
  const toggle = (id: string) => {
    const next = new Set(hidden);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    onChange({ ...overrides, hidden: [...next] });
  };

  return (
    <div className="stack stack--sm">
      <p className="faint" style={{ margin: 0, fontSize: "0.85rem" }}>Sections fill themselves from your profile. Open one to change its text just for this site.</p>
      {list.map((s, i) => {
        const schema = schemas[s.id];
        const isOpen = open === s.id;
        return (
          <div key={s.id} className="stack stack--sm">
            <div className={`section-item${hidden.has(s.id) ? " section-item--hidden" : ""}${isOpen ? " section-item--open" : ""}`}>
              <div className="row" style={{ gap: "0.1rem", flexDirection: "column" }}>
                <Button variant="ghost" size="sm" className="btn--icon" style={{ height: 20 }} disabled={i === 0} onClick={() => move(i, -1)} aria-label={`Move ${s.id} up`}>▲</Button>
                <Button variant="ghost" size="sm" className="btn--icon" style={{ height: 20 }} disabled={i === list.length - 1} onClick={() => move(i, 1)} aria-label={`Move ${s.id} down`}>▼</Button>
              </div>
              <button type="button" className="section-item__name" onClick={() => setOpen(isOpen ? null : s.id)} aria-expanded={isOpen}
                style={{ background: "none", border: 0, color: "inherit", textAlign: "left", cursor: "pointer", padding: 0 }}>
                <strong>{s.id}</strong>
                <span>{s.component} v{s.version}{overrides.props?.[s.id] ? " · edited" : ""}</span>
              </button>
              <Button variant="ghost" size="sm" onClick={() => toggle(s.id)} aria-pressed={hidden.has(s.id)}>{hidden.has(s.id) ? "Show" : "Hide"}</Button>
            </div>
            {isOpen && (
              <div className="card card--pad">
                {schema ? (
                  <PropsForm props={schema.props_schema.props} values={overrides.props?.[s.id] ?? {}}
                    onChange={(values) => {
                      const props = { ...(overrides.props ?? {}) };
                      if (Object.keys(values).length) props[s.id] = values;
                      else delete props[s.id];
                      onChange({ ...overrides, props });
                    }} />
                ) : <span className="faint">Loading settings…</span>}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
