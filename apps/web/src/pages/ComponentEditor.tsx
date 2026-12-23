/**
 * Share a component, or publish a new version of one you own.
 *
 * No AI anywhere: you paste code, Devfolio reads the props from it, you check
 * them, preview with sample data, and publish. Shadcn registry items can be
 * pasted as JSON too.
 */
import { useMutation, useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { LivePreview } from "@/components/Preview";
import { Button, ErrorNote, Field, Input, Select, Spinner, Tabs, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { slugify, useDebounced, usePageMeta } from "@/lib/hooks";
import type { Framework, Implementation, PropDef, PropType } from "@/lib/types";

const STARTERS: Record<Framework, Implementation> = {
  react: {
    entry: "Section.jsx",
    dependencies: {},
    styling: "css",
    files: [
      {
        path: "Section.jsx",
        content: `import "./Section.css";

export default function Section({ name = "Your Name", label = "", projects = [] }) {
  return (
    <section className="my-section">
      <h2>{name}</h2>
      {label && <p className="my-section__label">{label}</p>}
      <ul>
        {projects.map((p) => <li key={p.name}>{p.name}</li>)}
      </ul>
    </section>
  );
}
`,
      },
      {
        path: "Section.css",
        content: `.my-section { padding: 4rem 1.5rem; max-width: 60rem; margin: 0 auto; }
.my-section__label { color: var(--df-color-muted); }
/* Theme tokens you can use: --df-color-bg, --df-color-surface, --df-color-text, --df-color-muted,
   --df-color-accent, --df-color-accent-2, --df-color-border, --df-font-heading, --df-font-body, --df-radius, --df-motion */
`,
      },
    ],
  },
  vue: {
    entry: "Section.vue",
    dependencies: {},
    styling: "css",
    files: [
      {
        path: "Section.vue",
        content: `<script setup>
defineProps({
  name: { type: String, default: "Your Name" },
  label: { type: String, default: "" },
  projects: { type: Array, default: () => [] },
});
</script>

<template>
  <section class="my-section">
    <h2>{{ name }}</h2>
    <p v-if="label">{{ label }}</p>
    <ul><li v-for="p in projects" :key="p.name">{{ p.name }}</li></ul>
  </section>
</template>

<style>
.my-section { padding: 4rem 1.5rem; max-width: 60rem; margin: 0 auto; }
</style>
`,
      },
    ],
  },
};

const PROP_TYPES: PropType[] = ["string", "text", "number", "boolean", "image", "url", "color", "list", "stringList", "object"];
const SAMPLE = { name: "Ada Lovelace", label: "Engineer", projects: [{ name: "Orbit" }, { name: "Ledger" }] };

function bumpMinor(v: string | null | undefined) {
  if (!v) return "1.0.0";
  const [a, b] = v.split(".").map(Number);
  return `${a}.${b + 1}.0`;
}

export default function ComponentEditor() {
  const { slug: existingSlug } = useParams();
  const navigate = useNavigate();
  const existing = useQuery({ queryKey: ["component", existingSlug], queryFn: () => api.component(existingSlug!), enabled: Boolean(existingSlug) });
  usePageMeta(existingSlug ? "New version" : "Share a component");

  const [mode, setMode] = useState<"code" | "shadcn">("code");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [tags, setTags] = useState("");
  const [visibility, setVisibility] = useState<"public" | "private">("public");
  const [framework, setFramework] = useState<Framework>("react");
  const [impls, setImpls] = useState<Partial<Record<Framework, Implementation>>>({ react: STARTERS.react });
  const [props, setProps] = useState<PropDef[]>([]);
  const [sampleText, setSampleText] = useState(JSON.stringify(SAMPLE, null, 2));
  const [version, setVersion] = useState("1.0.0");
  const [changelog, setChangelog] = useState("");
  const [shadcnText, setShadcnText] = useState("");

  // Start a new version from the latest one.
  useEffect(() => {
    const latest = existing.data?.latest;
    if (!latest) return;
    setName(existing.data!.name);
    setImpls(latest.implementations);
    setProps(latest.props_schema.props);
    setSampleText(JSON.stringify(latest.preview_props, null, 2));
    setVersion(bumpMinor(existing.data!.latest_version));
    setFramework(latest.implementations.react ? "react" : "vue");
  }, [existing.data]);

  const impl = impls[framework];
  const sample = useMemo(() => { try { return JSON.parse(sampleText || "{}"); } catch { return null; } }, [sampleText]);
  const debouncedImpl = useDebounced(impl, 700);
  const debouncedSample = useDebounced(sample, 700);
  const preview = useQuery({
    queryKey: ["unsaved-preview", framework, debouncedImpl, debouncedSample],
    queryFn: () => api.previewUnsaved({ framework, implementation: debouncedImpl!, props: debouncedSample ?? {} }),
    enabled: Boolean(debouncedImpl && debouncedSample),
    placeholderData: (prev) => prev,
    retry: false,
  });

  const updateImpl = (patch: Partial<Implementation>) => setImpls({ ...impls, [framework]: { ...impl!, ...patch } });
  const updateFile = (i: number, patch: Partial<{ path: string; content: string }>) =>
    updateImpl({ files: impl!.files.map((f, j) => (j === i ? { ...f, ...patch } : f)) });

  const infer = useMutation({
    mutationFn: () => api.inferProps(impl!.files.find((f) => f.path === impl!.entry)?.content ?? "", framework),
    onSuccess: (res) => setProps(res.props as PropDef[]),
  });

  const versionBody = () => ({
    version,
    changelog,
    props_schema: { props },
    implementations: Object.fromEntries(Object.entries(impls).filter(([, v]) => v)) as Record<string, Implementation>,
    preview_props: sample ?? {},
  });
  const save = useMutation({
    mutationFn: () =>
      existingSlug
        ? api.addVersion(existingSlug, versionBody())
        : api.createComponent({
            slug: slugify(name),
            name,
            description,
            tags: tags.split(",").map((t) => t.trim()).filter(Boolean),
            visibility,
            version: versionBody(),
          }),
    onSuccess: (c) => navigate(`/components/${c.slug}`),
  });
  const importShadcn = useMutation({
    mutationFn: () => api.importShadcn(JSON.parse(shadcnText)),
    onSuccess: (c) => navigate(`/components/${c.slug}`),
  });

  if (existingSlug && existing.isLoading) return <Spinner />;

  return (
    <div className="container">
      <div className="page-head">
        <div>
          <h1>{existingSlug ? `New version of ${existing.data?.name}` : "Share a component"}</h1>
          <p className="muted">Paste your code, check the settings Devfolio reads from it, preview with sample data, publish. Versions are permanent once published.</p>
        </div>
        {!existingSlug && <Tabs label="How to add it" value={mode} onChange={setMode} options={[{ value: "code", label: "Paste code" }, { value: "shadcn", label: "Import shadcn JSON" }]} />}
      </div>

      {mode === "shadcn" ? (
        <div className="card card--pad stack" style={{ maxWidth: 820 }}>
          <p className="muted" style={{ margin: 0 }}>
            Paste a <a href="https://ui.shadcn.com/docs/registry" target="_blank" rel="noreferrer">shadcn registry item</a> (the JSON that <code>shadcn build</code> writes, with file contents inline). Devfolio keeps the files and npm dependencies and reads the props.
          </p>
          <Field label="Registry item JSON">{(id) => <Textarea id={id} code value={shadcnText} onChange={(e) => setShadcnText(e.target.value)} placeholder='{"name": "hero-01", "type": "registry:block", "files": [...]}' />}</Field>
          <ErrorNote error={importShadcn.error} />
          <Button variant="primary" onClick={() => importShadcn.mutate()} loading={importShadcn.isPending} disabled={!shadcnText.trim()}>Import</Button>
        </div>
      ) : (
        <div className="grid grid--wide" style={{ alignItems: "start", gridTemplateColumns: "minmax(0, 1fr) minmax(0, 1fr)" }}>
          <div className="stack">
            {!existingSlug && (
              <section className="card card--pad stack" aria-label="Details">
                <Field label="Name" hint={name ? `Address: /components/${slugify(name)}` : undefined}>{(id) => <Input id={id} value={name} onChange={(e) => setName(e.target.value)} placeholder="Neon timeline" required />}</Field>
                <Field label="What it does">{(id) => <Textarea id={id} value={description} onChange={(e) => setDescription(e.target.value)} style={{ minHeight: 60 }} />}</Field>
                <div className="row" style={{ alignItems: "flex-start" }}>
                  <div className="grow"><Field label="Tags" hint="Comma separated">{(id) => <Input id={id} value={tags} onChange={(e) => setTags(e.target.value)} placeholder="hero, animated" />}</Field></div>
                  <Field label="Who can use it">{(id) => <Select id={id} value={visibility} onChange={(e) => setVisibility(e.target.value as "public" | "private")}><option value="public">Everyone</option><option value="private">Only me</option></Select>}</Field>
                </div>
              </section>
            )}

            <section className="card card--pad stack" aria-label="Code">
              <div className="row row--between">
                <Tabs label="Framework" value={framework} onChange={setFramework} options={[{ value: "react", label: "React" }, { value: "vue", label: "Vue" }]} />
                {impl ? (
                  <Button variant="ghost" size="sm" onClick={() => { const next = { ...impls }; delete next[framework]; setImpls(next); }} disabled={Object.keys(impls).length < 2}>Remove {framework}</Button>
                ) : (
                  <Button size="sm" onClick={() => setImpls({ ...impls, [framework]: STARTERS[framework] })}>Add a {framework === "react" ? "React" : "Vue"} version</Button>
                )}
              </div>
              {impl && (
                <>
                  {impl.files.map((f, i) => (
                    <div key={i} className="stack stack--sm">
                      <div className="row">
                        <Input aria-label="File name" value={f.path} onChange={(e) => updateFile(i, { path: e.target.value })} style={{ maxWidth: 260 }} />
                        <label className="checkbox" style={{ fontSize: "0.85rem" }}><input type="radio" name="entry" checked={impl.entry === f.path} onChange={() => updateImpl({ entry: f.path })} /> Entry file</label>
                        {impl.files.length > 1 && <Button variant="ghost" size="sm" onClick={() => updateImpl({ files: impl.files.filter((_, j) => j !== i) })}>Remove</Button>}
                      </div>
                      <Textarea aria-label={`Contents of ${f.path}`} code value={f.content} onChange={(e) => updateFile(i, { content: e.target.value })} />
                    </div>
                  ))}
                  <div className="row">
                    <Button size="sm" onClick={() => updateImpl({ files: [...impl.files, { path: `extra${impl.files.length}.css`, content: "" }] })}>+ Add file</Button>
                  </div>
                  <Field label="npm packages it needs" hint='One per line, like "motion ^12.0.0"'>
                    {(id) => (
                      <Textarea id={id} code style={{ minHeight: 70 }}
                        value={Object.entries(impl.dependencies).map(([k, v]) => `${k} ${v}`).join("\n")}
                        onChange={(e) => updateImpl({ dependencies: Object.fromEntries(e.target.value.split("\n").map((l) => l.trim().split(/\s+/)).filter((p) => p[0]).map(([k, v]) => [k, v ?? "latest"])) })} />
                    )}
                  </Field>
                </>
              )}
            </section>

            <section className="card card--pad stack" aria-labelledby="settings-h">
              <div className="row row--between">
                <h2 id="settings-h" style={{ margin: 0 }}>Settings (props)</h2>
                <Button size="sm" onClick={() => infer.mutate()} loading={infer.isPending} disabled={!impl}>Read props from code</Button>
              </div>
              <p className="faint" style={{ margin: 0, fontSize: "0.85rem" }}>"Profile path" fills a prop from the user's profile, like <code>basics.name</code> or <code>projects</code>.</p>
              {infer.data && !infer.data.found && <div className="alert alert--warn">No props found. Use a destructured first argument, like <code>function Hero({"{ name, role }"})</code>, or <code>defineProps</code> in Vue.</div>}
              {props.map((p, i) => (
                <div key={i} className="row" style={{ alignItems: "flex-end" }}>
                  <Input aria-label="Prop name" value={p.name} onChange={(e) => setProps(props.map((x, j) => (j === i ? { ...x, name: e.target.value } : x)))} style={{ flex: "1 1 110px" }} />
                  <Select aria-label="Type" value={p.type} onChange={(e) => setProps(props.map((x, j) => (j === i ? { ...x, type: e.target.value as PropType } : x)))} style={{ flex: "0 1 120px" }}>
                    {PROP_TYPES.map((t) => <option key={t}>{t}</option>)}
                  </Select>
                  <Input aria-label="Profile path" placeholder="profile path" value={p.bind ?? ""} onChange={(e) => setProps(props.map((x, j) => (j === i ? { ...x, bind: e.target.value || null } : x)))} style={{ flex: "1 1 120px" }} />
                  <Button variant="ghost" size="sm" onClick={() => setProps(props.filter((_, j) => j !== i))} aria-label={`Remove ${p.name}`}>✕</Button>
                </div>
              ))}
              <Button size="sm" style={{ justifySelf: "start" }} onClick={() => setProps([...props, { name: `prop${props.length + 1}`, type: "string" }])}>+ Add prop</Button>
            </section>
          </div>

          <div className="stack" style={{ position: "sticky", top: "calc(var(--header-h) + 1rem)" }}>
            <section className="card" style={{ overflow: "hidden", height: 460 }} aria-label="Preview">
              {preview.data ? <LivePreview preview={preview.data} /> : <div className="center faint">{preview.isFetching ? "Building the preview…" : "The preview appears here."}</div>}
            </section>
            {preview.error && <ErrorNote error={preview.error} />}
            <section className="card card--pad stack" aria-label="Publish">
              <Field label="Sample data for the preview (JSON)" error={sample === null ? "This isn't valid JSON yet." : null}>
                {(id) => <Textarea id={id} code value={sampleText} onChange={(e) => setSampleText(e.target.value)} style={{ minHeight: 120 }} />}
              </Field>
              <div className="row" style={{ alignItems: "flex-start" }}>
                <Field label="Version">{(id) => <Input id={id} value={version} onChange={(e) => setVersion(e.target.value)} pattern="\d+\.\d+\.\d+" style={{ width: 120 }} />}</Field>
                <div className="grow"><Field label="What changed">{(id) => <Input id={id} value={changelog} onChange={(e) => setChangelog(e.target.value)} />}</Field></div>
              </div>
              <ErrorNote error={save.error} />
              <Button variant="primary" size="lg" onClick={() => save.mutate()} loading={save.isPending} disabled={!name || sample === null}>
                {existingSlug ? `Publish v${version}` : "Publish component"}
              </Button>
              <p className="faint" style={{ margin: 0, fontSize: "0.8rem" }}>Shared components are MIT licensed so others can use and fork them. An automatic check flags network calls, eval and storage access for readers.</p>
            </section>
          </div>
        </div>
      )}
    </div>
  );
}
