/**
 * Template composer: build a template (like a WordPress theme) from community components.
 *
 * Pick components, order them, set template-level text, choose design tokens, preview with your own
 * profile, and publish. Templates hold no code, so making one needs no programming.
 */
import { useMutation, useQueries, useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { type Device, LivePreview } from "@/components/Preview";
import { PropsForm } from "@/components/PropsForm";
import { Button, ErrorNote, Field, Input, Select, Spinner, Tabs, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { slugify, useDebounced, usePageMeta } from "@/lib/hooks";
import type { SectionRef, Template, Tokens } from "@/lib/types";
import { COLOR_LABELS, FONT_PAIRS } from "./editor/DesignPanel";

const DEFAULT_TOKENS: Tokens = {
  colors: { bg: "#0b0d12", surface: "#141821", text: "#e8eaf0", muted: "#9aa3b2", accent: "#7c5cff", "accent-2": "#22d3ee", border: "#232a36" },
  radius: "14px",
  motion: "full",
};

function nextVersion(t?: Template) {
  if (!t?.latest) return "1.0.0";
  const [a, b] = t.latest.version.split(".").map(Number);
  return `${a}.${b + 1}.0`;
}

export default function TemplateComposer() {
  const { slug: editingSlug } = useParams();
  const [params] = useSearchParams();
  const sourceSlug = editingSlug ?? params.get("from") ?? undefined;
  const navigate = useNavigate();
  usePageMeta(editingSlug ? "New template version" : "Create a template");

  const source = useQuery({ queryKey: ["template", sourceSlug], queryFn: () => api.template(sourceSlug!), enabled: Boolean(sourceSlug) });
  const catalog = useQuery({ queryKey: ["components", "all"], queryFn: () => api.components({ limit: 100, sort: "name" }) });

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [sections, setSections] = useState<SectionRef[]>([]);
  const [tokens, setTokens] = useState<Tokens>(DEFAULT_TOKENS);
  const [version, setVersion] = useState("1.0.0");
  const [open, setOpen] = useState<string | null>(null);
  const [picker, setPicker] = useState("");
  const [device, setDevice] = useState<Device>("desktop");
  const [loaded, setLoaded] = useState(!sourceSlug);

  useEffect(() => {
    if (!source.data || loaded) return;
    const t = source.data;
    setName(editingSlug ? t.name : `${t.name} remix`);
    setDescription(t.description);
    setSections(t.latest?.sections ?? []);
    setTokens({ ...DEFAULT_TOKENS, ...(t.latest?.tokens ?? {}) });
    setVersion(editingSlug ? nextVersion(t) : "1.0.0");
    setLoaded(true);
  }, [source.data, loaded, editingSlug]);

  // Props schemas of the chosen component versions, for the per-section forms.
  const schemaQueries = useQueries({
    queries: sections.map((s) => ({
      queryKey: ["component-version", s.component, s.version],
      queryFn: () => api.componentVersion(s.component, s.version),
      staleTime: Infinity,
    })),
  });

  const draft = useDebounced(useMemo(() => ({ sections, tokens }), [sections, tokens]), 700);
  const preview = useQuery({
    queryKey: ["template-draft-preview", draft],
    queryFn: () => api.previewTemplate(draft),
    enabled: draft.sections.length > 0,
    placeholderData: (prev) => prev,
    retry: false,
  });

  const save = useMutation({
    mutationFn: () => {
      const v = { version, sections, tokens };
      return editingSlug ? api.addTemplateVersion(editingSlug, v) : api.createTemplate({ slug: slugify(name), name, description, version: v });
    },
    onSuccess: (t) => navigate(`/templates/${t.slug}`),
  });

  const addSection = () => {
    const comp = catalog.data?.items.find((c) => c.slug === picker);
    if (!comp?.latest_version) return;
    const base = comp.slug.split("-").pop() || "section";
    let id = base;
    for (let i = 2; sections.some((s) => s.id === id); i++) id = `${base}-${i}`;
    setSections([...sections, { id, component: comp.slug, version: comp.latest_version, props: {}, bindings: {} }]);
    setPicker("");
  };
  const move = (i: number, d: number) => {
    const next = [...sections];
    const [it] = next.splice(i, 1);
    next.splice(i + d, 0, it);
    setSections(next);
  };
  const update = (i: number, patch: Partial<SectionRef>) => setSections(sections.map((s, j) => (j === i ? { ...s, ...patch } : s)));
  const pair = FONT_PAIRS.find((f) => f.heading && f.heading === tokens.fonts?.heading) ?? FONT_PAIRS[0];

  if (sourceSlug && !loaded) return <Spinner />;

  return (
    <div className="container" style={{ width: "min(1400px, 100% - 2.5rem)" }}>
      <div className="page-head">
        <div>
          <h1>{editingSlug ? `New version of ${name}` : "Create a template"}</h1>
          <p className="muted">Pick components, put them in order and choose the look. The preview uses your own profile.</p>
        </div>
      </div>
      <div className="grid" style={{ gridTemplateColumns: "minmax(320px, 420px) minmax(0, 1fr)", alignItems: "start" }}>
        <div className="stack">
          {!editingSlug && (
            <section className="card card--pad stack" aria-label="Details">
              <Field label="Name" hint={name ? `Address: /templates/${slugify(name)}` : undefined}>{(id) => <Input id={id} value={name} onChange={(e) => setName(e.target.value)} required />}</Field>
              <Field label="Who it suits">{(id) => <Textarea id={id} value={description} onChange={(e) => setDescription(e.target.value)} style={{ minHeight: 60 }} />}</Field>
            </section>
          )}

          <section className="card card--pad stack stack--sm" aria-labelledby="sec-h">
            <h2 id="sec-h" style={{ fontSize: "1rem", margin: 0 }}>Sections</h2>
            {sections.map((s, i) => {
              const schema = schemaQueries[i]?.data;
              const isOpen = open === `${i}`;
              return (
                <div key={`${s.id}-${i}`} className="stack stack--sm">
                  <div className={`section-item${isOpen ? " section-item--open" : ""}`}>
                    <div className="row" style={{ gap: "0.1rem", flexDirection: "column" }}>
                      <Button variant="ghost" size="sm" className="btn--icon" style={{ height: 20 }} disabled={i === 0} onClick={() => move(i, -1)} aria-label="Move up">▲</Button>
                      <Button variant="ghost" size="sm" className="btn--icon" style={{ height: 20 }} disabled={i === sections.length - 1} onClick={() => move(i, 1)} aria-label="Move down">▼</Button>
                    </div>
                    <button type="button" className="section-item__name" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : `${i}`)}
                      style={{ background: "none", border: 0, color: "inherit", textAlign: "left", cursor: "pointer", padding: 0 }}>
                      <strong>#{s.id}</strong>
                      <span>{s.component} v{s.version}</span>
                    </button>
                    <Button variant="ghost" size="sm" onClick={() => setSections(sections.filter((_, j) => j !== i))}>Remove</Button>
                  </div>
                  {isOpen && (
                    <div className="card card--pad stack">
                      <Field label="Section id" hint="The page anchor, like #projects. Navigation links point here.">
                        {(id) => <Input id={id} value={s.id} pattern="[a-z0-9-]{1,40}" onChange={(e) => update(i, { id: slugify(e.target.value).slice(0, 40) || s.id })} />}
                      </Field>
                      {schema ? <PropsForm props={schema.props_schema.props} values={s.props} onChange={(props) => update(i, { props })} /> : <span className="faint">Loading settings…</span>}
                    </div>
                  )}
                </div>
              );
            })}
            <div className="row">
              <label className="sr-only" htmlFor="picker">Component to add</label>
              <Select id="picker" value={picker} onChange={(e) => setPicker(e.target.value)} style={{ flex: 1 }}>
                <option value="">Choose a component…</option>
                {catalog.data?.items.map((c) => <option key={c.slug} value={c.slug}>{c.name} · @{c.author.username}{c.status === "official" ? " · official" : ""}</option>)}
              </Select>
              <Button onClick={addSection} disabled={!picker}>Add</Button>
            </div>
          </section>

          <section className="card card--pad stack stack--sm" aria-labelledby="tok-h">
            <h2 id="tok-h" style={{ fontSize: "1rem", margin: 0 }}>Look</h2>
            {Object.entries(COLOR_LABELS).map(([key, label]) => (
              <div className="color-field" key={key}>
                <input type="color" aria-label={label} value={tokens.colors?.[key] ?? "#000000"} onChange={(e) => setTokens({ ...tokens, colors: { ...(tokens.colors ?? {}), [key]: e.target.value } })} />
                <span className="grow">{label}</span>
                <code className="faint">{tokens.colors?.[key]}</code>
              </div>
            ))}
            <Field label="Fonts">
              {(id) => (
                <Select id={id} value={pair.label} onChange={(e) => {
                  const p = FONT_PAIRS.find((f) => f.label === e.target.value)!;
                  const { fonts: _f, fonts_href: _h, ...rest } = tokens; void _f; void _h;
                  setTokens(p.heading ? { ...rest, fonts: { heading: p.heading, body: p.body }, fonts_href: p.href } : rest);
                }}>
                  {FONT_PAIRS.map((f) => <option key={f.label}>{f.label === "Template default" ? "System fonts" : f.label}</option>)}
                </Select>
              )}
            </Field>
            <Field label={`Corner radius: ${tokens.radius}`}>
              {(id) => <input id={id} type="range" min={0} max={28} step={2} value={parseInt(tokens.radius ?? "14", 10)} onChange={(e) => setTokens({ ...tokens, radius: `${e.target.value}px` })} style={{ accentColor: "var(--accent)" }} />}
            </Field>
            <Field label="Motion">
              {(id) => (
                <Select id={id} value={tokens.motion ?? "full"} onChange={(e) => setTokens({ ...tokens, motion: e.target.value as Tokens["motion"] })}>
                  <option value="full">Full animation</option><option value="reduced">Gentle</option><option value="none">None</option>
                </Select>
              )}
            </Field>
          </section>

          <section className="card card--pad stack stack--sm" aria-label="Publish">
            <Field label="Version">{(id) => <Input id={id} value={version} onChange={(e) => setVersion(e.target.value)} pattern="\d+\.\d+\.\d+" />}</Field>
            <ErrorNote error={save.error} />
            <Button variant="primary" size="lg" onClick={() => save.mutate()} loading={save.isPending} disabled={!name || !sections.length}>
              {editingSlug ? `Publish v${version}` : "Publish template"}
            </Button>
          </section>
        </div>

        <div className="stack" style={{ position: "sticky", top: "calc(var(--header-h) + 1rem)" }}>
          <div className="row row--between">
            <Tabs label="Device" value={device} onChange={setDevice} options={[{ value: "desktop", label: "Desktop" }, { value: "tablet", label: "Tablet" }, { value: "phone", label: "Phone" }]} />
            {preview.isFetching && <span className="faint" style={{ fontSize: "0.85rem" }}>Updating preview…</span>}
          </div>
          <div style={{ height: "78vh" }}>
            {preview.error ? <ErrorNote error={preview.error} /> : preview.data ? <LivePreview preview={preview.data} device={device} /> : <div className="empty">Add a section to see the preview.</div>}
          </div>
        </div>
      </div>
    </div>
  );
}
