/**
 * The portfolio editor: settings on the left, the live site on the right.
 *
 * Changes save automatically (debounced) and the preview rebuilds from the
 * same code generator that exports and publishes, so the preview is exact.
 */
import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { type Device, LivePreview } from "@/components/Preview";
import { ErrorNote, Spinner, Tabs } from "@/components/ui";
import { api } from "@/lib/api";
import { useDebounced, usePageMeta } from "@/lib/hooks";
import type { ComponentVersion, Overrides, ResumeProfile } from "@/lib/types";
import { DesignPanel } from "./DesignPanel";
import { ProfilePanel } from "./ProfilePanel";
import { PublishPanel } from "./PublishPanel";
import { effectiveSections, SectionsPanel } from "./SectionsPanel";

type Panel = "profile" | "sections" | "design" | "publish";

export default function Editor() {
  const { id = "" } = useParams();
  const qc = useQueryClient();
  const [panel, setPanel] = useState<Panel>("profile");
  const [device, setDevice] = useState<Device>("desktop");

  const portfolio = useQuery({ queryKey: ["portfolio", id], queryFn: () => api.portfolio(id) });
  const profile = useQuery({ queryKey: ["profile"], queryFn: api.profile });
  const template = useQuery({
    queryKey: ["template", portfolio.data?.template],
    queryFn: () => api.template(portfolio.data!.template),
    enabled: Boolean(portfolio.data),
  });
  usePageMeta(portfolio.data ? `Editing ${portfolio.data.name}` : "Editor");

  const [overrides, setOverrides] = useState<Overrides | null>(null);
  const templateSections = template.data?.latest?.sections ?? [];
  // With swaps and added sections applied, so every section's settings form can load.
  const sections = effectiveSections(templateSections, overrides ?? {});
  const versionQueries = useQueries({
    queries: sections.map((s) => ({
      queryKey: ["component-version", s.component, s.version],
      queryFn: () => api.componentVersion(s.component, s.version),
      staleTime: Infinity, // versions never change
    })),
  });
  const schemas: Record<string, ComponentVersion | undefined> = Object.fromEntries(sections.map((s, i) => [s.id, versionQueries[i]?.data]));

  // ---- drafts with autosave
  const [resume, setResume] = useState<ResumeProfile | null>(null);
  useEffect(() => { if (portfolio.data && overrides === null) setOverrides(portfolio.data.overrides); }, [portfolio.data, overrides]);
  useEffect(() => { if (profile.data && resume === null) setResume(profile.data.data); }, [profile.data, resume]);

  const savedOverrides = useRef<string>("");
  const savedResume = useRef<string>("");
  const debouncedOverrides = useDebounced(overrides, 700);
  const debouncedResume = useDebounced(resume, 900);
  const [saveState, setSaveState] = useState<"saved" | "saving" | "error">("saved");
  const [previewVersion, setPreviewVersion] = useState(0);

  const saveOverrides = useMutation({
    mutationFn: (o: Overrides) => api.updatePortfolio(id, { overrides: o }),
    onSuccess: (p) => { qc.setQueryData(["portfolio", id], p); setPreviewVersion((v) => v + 1); },
  });
  const saveResume = useMutation({
    mutationFn: (r: ResumeProfile) => api.saveProfile(r),
    onSuccess: () => setPreviewVersion((v) => v + 1),
  });

  useEffect(() => {
    if (!debouncedOverrides) return;
    const s = JSON.stringify(debouncedOverrides);
    if (!savedOverrides.current) { savedOverrides.current = s; return; }
    if (s === savedOverrides.current) return;
    savedOverrides.current = s;
    setSaveState("saving");
    saveOverrides.mutate(debouncedOverrides, { onSuccess: () => setSaveState("saved"), onError: () => setSaveState("error") });
  }, [debouncedOverrides]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!debouncedResume) return;
    const s = JSON.stringify(debouncedResume);
    if (!savedResume.current) { savedResume.current = s; return; }
    if (s === savedResume.current) return;
    savedResume.current = s;
    setSaveState("saving");
    saveResume.mutate(debouncedResume, { onSuccess: () => setSaveState("saved"), onError: () => setSaveState("error") });
  }, [debouncedResume]); // eslint-disable-line react-hooks/exhaustive-deps

  const previewTarget = portfolio.data?.target === "vue-vite" ? "vue-vite" : "react-vite";
  const preview = useQuery({
    queryKey: ["portfolio-preview", id, previewTarget, previewVersion, portfolio.data?.template],
    queryFn: () => api.portfolioPreview(id, previewTarget),
    enabled: Boolean(portfolio.data),
    placeholderData: (prev) => prev,
    retry: false,
  });

  if (portfolio.isLoading || profile.isLoading) return <Spinner label="Loading the editor" />;
  if (portfolio.error) return <div className="container"><ErrorNote error={portfolio.error} /></div>;
  const p = portfolio.data!;

  return (
    <div className="editor">
      <aside className="editor__side" aria-label="Portfolio settings">
        <div className="editor__side-head">
          <div className="row row--between">
            <div>
              <Link to="/dashboard" className="faint" style={{ fontSize: "0.8rem", textDecoration: "none" }}>← My portfolios</Link>
              <h1 style={{ fontSize: "1.2rem", margin: "0.2rem 0 0" }}>{p.name}</h1>
            </div>
            <span className={`badge ${saveState === "error" ? "badge--red" : saveState === "saving" ? "badge--amber" : "badge--green"}`} role="status">
              {saveState === "saving" ? "Saving…" : saveState === "error" ? "Not saved" : "Saved"}
            </span>
          </div>
          <Tabs label="Editor panels" value={panel} onChange={setPanel}
            options={[{ value: "profile", label: "Profile" }, { value: "sections", label: "Sections" }, { value: "design", label: "Design" }, { value: "publish", label: "Publish" }]} />
        </div>
        <div className="editor__side-body">
          {(saveOverrides.error || saveResume.error) && <ErrorNote error={saveOverrides.error || saveResume.error} />}
          {panel === "profile" && resume && <ProfilePanel value={resume} onChange={setResume} />}
          {panel === "sections" && overrides && <SectionsPanel sections={templateSections} schemas={schemas} overrides={overrides} onChange={setOverrides}
            framework={portfolio.data?.target === "vue-vite" ? "vue" : "react"} />}
          {panel === "design" && overrides && template.data && (
            <DesignPanel portfolio={p} template={template.data} overrides={overrides} onChange={setOverrides}
              onTemplateChange={() => { qc.invalidateQueries({ queryKey: ["portfolio", id] }); setPreviewVersion((v) => v + 1); }} />
          )}
          {panel === "publish" && <PublishPanel portfolio={p} overrides={overrides ?? {}} onOverridesChange={setOverrides}
            revision={previewVersion} saving={saveState === "saving" || debouncedOverrides !== overrides || debouncedResume !== resume} />}
        </div>
      </aside>
      <section className="editor__main" aria-label="Live preview">
        <div className="editor__bar">
          <Tabs label="Device" value={device} onChange={setDevice} options={[{ value: "desktop", label: "Desktop" }, { value: "tablet", label: "Tablet" }, { value: "phone", label: "Phone" }]} />
          <span className="grow" />
          {preview.isFetching && <span className="faint" style={{ fontSize: "0.85rem" }}>Updating preview…</span>}
          {p.target === "nextjs" && <span className="faint" style={{ fontSize: "0.85rem" }}>Previewing the React build of your Next.js site</span>}
        </div>
        <div className="editor__canvas">
          {preview.error ? <ErrorNote error={preview.error} /> : preview.data ? <LivePreview preview={preview.data} device={device} /> : <div className="skeleton" style={{ height: "100%" }} />}
        </div>
      </section>
    </div>
  );
}
