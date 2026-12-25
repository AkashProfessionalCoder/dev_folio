/** Reorder, hide, add, swap and fine-tune the portfolio's sections. */
import { useState } from "react";
import { ComponentPicker } from "@/components/ComponentPicker";
import { PropsForm } from "@/components/PropsForm";
import { Badge, Button } from "@/components/ui";
import { slugify } from "@/lib/hooks";
import type { ComponentSummary, ComponentVersion, Framework, Overrides, SectionRef } from "@/lib/types";

interface Props {
  /** The template's own sections (before swaps and additions). */
  sections: SectionRef[];
  schemas: Record<string, ComponentVersion | undefined>;
  overrides: Overrides;
  onChange: (o: Overrides) => void;
  framework: Framework;
}

const isFooter = (s: SectionRef) => s.id === "footer" || s.component.includes("footer");

/**
 * The template's sections with the portfolio's swaps and added sections applied.
 * Mirrors effective_sections() in the API's resolver.
 */
export function effectiveSections(template: SectionRef[], overrides: Overrides): SectionRef[] {
  const swaps = overrides.swaps ?? {};
  const out = template.map((s) => (swaps[s.id] ? { ...s, ...swaps[s.id], props: {}, bindings: {} } : s));
  const taken = new Set(out.map((s) => s.id));
  const added = (overrides.added ?? []).filter((a) => !taken.has(a.id)).map((a) => ({ ...a, props: {}, bindings: {} }));
  const at = out.length && isFooter(out[out.length - 1]) ? out.length - 1 : out.length;
  return [...out.slice(0, at), ...added, ...out.slice(at)];
}

/** A section id for a newly added component that no other section uses. */
export function newSectionId(slug: string, taken: Iterable<string>): string {
  const used = new Set(taken);
  const base = slugify(slug).replace(/^[^a-z]+/, "").slice(0, 32) || "section";
  let id = base;
  for (let n = 2; used.has(id); n++) id = `${base}-${n}`;
  return id;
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

export function SectionsPanel({ sections, schemas, overrides, onChange, framework }: Props) {
  const [open, setOpen] = useState<string | null>(null);
  const [picking, setPicking] = useState<{ mode: "add" } | { mode: "swap"; id: string } | null>(null);
  const list = orderedSections(effectiveSections(sections, overrides), overrides.order);
  const hidden = new Set(overrides.hidden ?? []);
  const addedIds = new Set((overrides.added ?? []).map((a) => a.id));
  const templateById = new Map(sections.map((s) => [s.id, s]));

  const pick = (c: ComponentSummary) => {
    if (!picking || !c.latest_version) return;
    const pin = { component: c.slug, version: c.latest_version };
    const props = { ...(overrides.props ?? {}) };
    if (picking.mode === "add") {
      const id = newSectionId(c.slug, list.map((s) => s.id));
      onChange({ ...overrides, added: [...(overrides.added ?? []), { id, ...pin }] });
      setOpen(id);
    } else {
      delete props[picking.id]; // settings written for the old component don't fit the new one
      onChange({ ...overrides, props, swaps: { ...(overrides.swaps ?? {}), [picking.id]: pin } });
    }
    setPicking(null);
  };
  const undoSwap = (id: string) => {
    const swaps = { ...(overrides.swaps ?? {}) };
    delete swaps[id];
    const props = { ...(overrides.props ?? {}) };
    delete props[id];
    onChange({ ...overrides, swaps, props });
  };
  const remove = (id: string) => {
    const props = { ...(overrides.props ?? {}) };
    delete props[id];
    onChange({
      ...overrides, props,
      added: (overrides.added ?? []).filter((a) => a.id !== id),
      order: (overrides.order ?? []).filter((x) => x !== id),
      hidden: (overrides.hidden ?? []).filter((x) => x !== id),
    });
  };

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
      <p className="faint" style={{ margin: 0, fontSize: "0.85rem" }}>Sections fill themselves from your profile. Open one to change its text just for this site, or swap in another component.</p>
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
                <strong>{s.id} {addedIds.has(s.id) && <Badge>Added</Badge>} {overrides.swaps?.[s.id] && <Badge>Swapped</Badge>}</strong>
                <span>{s.component} v{s.version}{overrides.props?.[s.id] ? " · edited" : ""}</span>
              </button>
              {addedIds.has(s.id)
                ? <Button variant="ghost" size="sm" onClick={() => remove(s.id)} aria-label={`Remove ${s.id}`}>Remove</Button>
                : <Button variant="ghost" size="sm" onClick={() => toggle(s.id)} aria-pressed={hidden.has(s.id)}>{hidden.has(s.id) ? "Show" : "Hide"}</Button>}
            </div>
            {isOpen && (
              <div className="card card--pad stack stack--sm">
                {templateById.has(s.id) && (
                  <div className="row">
                    <Button size="sm" onClick={() => setPicking({ mode: "swap", id: s.id })}>Swap component</Button>
                    {overrides.swaps?.[s.id] && <Button size="sm" variant="ghost" onClick={() => undoSwap(s.id)}>Use the template's again</Button>}
                  </div>
                )}
                {picking?.mode === "swap" && picking.id === s.id && (
                  <ComponentPicker title={`Swap the ${s.id} section`} framework={framework} onPick={pick} onCancel={() => setPicking(null)} />
                )}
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
      {picking?.mode === "add"
        ? <ComponentPicker title="Add a section" framework={framework} onPick={pick} onCancel={() => setPicking(null)} />
        : <Button onClick={() => setPicking({ mode: "add" })}>+ Add a section</Button>}
    </div>
  );
}
