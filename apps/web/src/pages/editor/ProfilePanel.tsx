/** Edits the profile (JSON Resume). Every template reads from it. */
import { useState } from "react";
import { ImageField } from "@/components/ImageField";
import { ListEditor } from "@/components/PropsForm";
import { Button, Field, Input, Textarea } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { dateProblem, linkProblem } from "@/lib/validate";
import type { ResumeProfile } from "@/lib/types";

type Rec = Record<string, unknown>;
const str = (v: unknown) => (typeof v === "string" ? v : "");

export function ProfilePanel({ value, onChange }: { value: ResumeProfile; onChange: (v: ResumeProfile) => void }) {
  const basics = value.basics ?? {};
  const setBasics = (patch: Partial<NonNullable<ResumeProfile["basics"]>>) => onChange({ ...value, basics: { ...basics, ...patch } });
  const setList = (key: string, items: Rec[]) => onChange({ ...value, [key]: items });
  const [showImport, setShowImport] = useState(false);
  const [importText, setImportText] = useState("");
  const [importError, setImportError] = useState<string | null>(null);
  const [showGitHub, setShowGitHub] = useState(false);
  const [ghUser, setGhUser] = useState("");
  const [ghBusy, setGhBusy] = useState(false);
  const [ghNote, setGhNote] = useState<{ ok: boolean; text: string } | null>(null);

  async function importGitHub() {
    if (!ghUser.trim()) return;
    setGhBusy(true);
    setGhNote(null);
    try {
      const res = await api.importGitHub(ghUser.trim());
      onChange(res.data);
      const parts = [
        res.projects_added.length && `added ${res.projects_added.length} project${res.projects_added.length === 1 ? "" : "s"} (${res.projects_added.join(", ")})`,
        res.filled.length && `filled ${res.filled.join(", ")}`,
        res.skills_added.length && `added your languages`,
      ].filter(Boolean);
      setGhNote({ ok: true, text: parts.length ? `Done: ${parts.join("; ")}. Edit anything below.` : "Nothing new to add: your profile already has it all." });
      setShowGitHub(false);
    } catch (e) {
      setGhNote({ ok: false, text: e instanceof ApiError ? e.message : "The import didn't work. Try again." });
    } finally {
      setGhBusy(false);
    }
  }

  const text = (label: string, key: keyof NonNullable<ResumeProfile["basics"]>, opts: { area?: boolean; type?: string; hint?: string } = {}) => (
    <Field label={label} hint={opts.hint}>
      {(id) => opts.area
        ? <Textarea id={id} value={str(basics[key])} onChange={(e) => setBasics({ [key]: e.target.value })} />
        : <Input id={id} type={opts.type ?? "text"} value={str(basics[key])} onChange={(e) => setBasics({ [key]: e.target.value })} />}
    </Field>
  );

  const itemField = (items: Rec[], key: string, i: number, field: string, label: string, area = false,
                     check?: (v: unknown) => string | null) => {
    const set = (v: string) => setList(key, items.map((it, j) => (j === i ? { ...it, [field]: v } : it)));
    return (
      <Field label={label} key={field} error={check?.(items[i][field])}>
        {(id) => area ? <Textarea id={id} value={str(items[i][field])} onChange={(e) => set(e.target.value)} style={{ minHeight: 70 }} />
          : <Input id={id} value={str(items[i][field])} onChange={(e) => set(e.target.value)} />}
      </Field>
    );
  };
  const listField = (items: Rec[], key: string, i: number, field: string, label: string) => (
    <Field label={label} hint="Separate with commas" key={field}>
      {(id) => (
        <Input id={id} value={Array.isArray(items[i][field]) ? (items[i][field] as string[]).join(", ") : ""}
          onChange={(e) => setList(key, items.map((it, j) => (j === i ? { ...it, [field]: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) } : it)))} />
      )}
    </Field>
  );

  const work = (value.work ?? []) as Rec[];
  const projects = (value.projects ?? []) as Rec[];
  const skills = (value.skills ?? []) as Rec[];
  const education = (value.education ?? []) as Rec[];
  const profiles = (basics.profiles ?? []) as Rec[];

  function doImport() {
    try {
      const parsed = JSON.parse(importText);
      if (typeof parsed !== "object" || !parsed || !("basics" in parsed)) throw new Error("A JSON Resume has a \"basics\" object at the top.");
      onChange(parsed);
      setShowImport(false);
      setImportError(null);
    } catch (e) {
      setImportError(e instanceof Error ? e.message : "That isn't valid JSON.");
    }
  }

  return (
    <div className="stack">
      <p className="faint" style={{ margin: 0, fontSize: "0.85rem" }}>
        This is your profile, shared by all your portfolios. It follows the open <a href="https://jsonresume.org/schema" target="_blank" rel="noreferrer">JSON Resume</a> format.
      </p>
      <div className="row">
        <Button size="sm" onClick={() => setShowGitHub(!showGitHub)} aria-expanded={showGitHub}>Import from GitHub</Button>
        <Button size="sm" onClick={() => setShowImport(!showImport)} aria-expanded={showImport}>Import a JSON Resume</Button>
        <a className="btn btn--sm btn--ghost" download="resume.json" href={`data:application/json;charset=utf-8,${encodeURIComponent(JSON.stringify(value, null, 2))}`}>Download as JSON</a>
      </div>
      {showGitHub && (
        <form className="stack stack--sm" onSubmit={(e) => { e.preventDefault(); importGitHub(); }}>
          <Field label="GitHub username" hint="Public repositories only. Fills empty fields and adds your best projects; nothing you wrote is replaced.">
            {(id) => <Input id={id} value={ghUser} onChange={(e) => setGhUser(e.target.value)} placeholder="octocat" autoComplete="off" spellCheck={false} />}
          </Field>
          <Button size="sm" variant="primary" type="submit" loading={ghBusy} disabled={!ghUser.trim()}>Import</Button>
        </form>
      )}
      {ghNote && <p role="status" className={ghNote.ok ? "faint" : "field__error"} style={{ margin: 0, fontSize: "0.85rem" }}>{ghNote.text}</p>}
      {showImport && (
        <div className="stack stack--sm">
          <Textarea code aria-label="JSON Resume" value={importText} onChange={(e) => setImportText(e.target.value)} placeholder='{"basics": {"name": "..."}}' />
          {importError && <span className="field__error">{importError}</span>}
          <Button size="sm" variant="primary" onClick={doImport}>Replace my profile with this</Button>
        </div>
      )}
      <h2 style={{ fontSize: "1rem", margin: "0.5rem 0 0" }}>Basics</h2>
      {text("Name", "name")}
      {text("Headline", "label", { hint: "For example: Product engineer" })}
      {text("Email", "email", { type: "email" })}
      <ImageField label="Photo" value={str(basics.image) || undefined} onChange={(v) => setBasics({ image: v ?? "" })} />
      {text("About you", "summary", { area: true })}
      <Field label="City">{(id) => <Input id={id} value={basics.location?.city ?? ""} onChange={(e) => setBasics({ location: { ...basics.location, city: e.target.value } })} />}</Field>
      <ListEditor label="Profiles and links" items={profiles} newItem={() => ({ network: "", url: "" })}
        itemLabel={(it) => str(it.network) || "Link"}
        onChange={(items) => setBasics({ profiles: items })}
        render={(_, i) => [
          <Field label="Network" key="n">{(id) => <Input id={id} value={str(profiles[i].network)} placeholder="GitHub" onChange={(e) => setBasics({ profiles: profiles.map((p, j) => (j === i ? { ...p, network: e.target.value } : p)) })} />}</Field>,
          <Field label="URL" key="u" error={linkProblem(profiles[i].url)}>{(id) => <Input id={id} type="url" value={str(profiles[i].url)} onChange={(e) => setBasics({ profiles: profiles.map((p, j) => (j === i ? { ...p, url: e.target.value } : p)) })} />}</Field>,
        ]} />
      <ListEditor label="Experience" items={work} newItem={(): Rec => ({})} itemLabel={(it) => str(it.name) || "Role"} onChange={(items) => setList("work", items)}
        render={(_, i) => [
          itemField(work, "work", i, "position", "Role"), itemField(work, "work", i, "name", "Company"),
          itemField(work, "work", i, "startDate", "Start (YYYY-MM)", false, dateProblem),
          itemField(work, "work", i, "endDate", "End (YYYY-MM, empty = present)", false, dateProblem),
          itemField(work, "work", i, "summary", "What you did", true), listField(work, "work", i, "highlights", "Highlights"),
        ]} />
      <ListEditor label="Projects" items={projects} newItem={(): Rec => ({})} itemLabel={(it) => str(it.name) || "Project"} onChange={(items) => setList("projects", items)}
        render={(_, i) => [
          itemField(projects, "projects", i, "name", "Name"), itemField(projects, "projects", i, "description", "Description", true),
          itemField(projects, "projects", i, "url", "Link", false, linkProblem),
          <ImageField key="image" label="Screenshot" value={str(projects[i].image) || undefined}
            onChange={(v) => setList("projects", projects.map((it, j) => (j === i ? { ...it, image: v ?? "" } : it)))} />,
          listField(projects, "projects", i, "keywords", "Technologies"),
        ]} />
      <ListEditor label="Skills" items={skills} newItem={(): Rec => ({})} itemLabel={(it) => str(it.name) || "Group"} onChange={(items) => setList("skills", items)}
        render={(_, i) => [itemField(skills, "skills", i, "name", "Group"), listField(skills, "skills", i, "keywords", "Skills")]} />
      <ListEditor label="Education" items={education} newItem={(): Rec => ({})} itemLabel={(it) => str(it.institution) || "School"} onChange={(items) => setList("education", items)}
        render={(_, i) => [
          itemField(education, "education", i, "institution", "School"), itemField(education, "education", i, "area", "Subject"),
          itemField(education, "education", i, "studyType", "Degree"), itemField(education, "education", i, "endDate", "Finished (YYYY-MM)", false, dateProblem),
        ]} />
    </div>
  );
}
