import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { TemplateCard } from "@/components/Cards";
import { Button, Empty, ErrorNote, Field, Input, Select, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { slugify, usePageMeta } from "@/lib/hooks";
import type { Target } from "@/lib/types";

export const TARGETS: { value: Target; label: string; hint: string }[] = [
  { value: "react-vite", label: "React + Vite", hint: "Simple single-page site." },
  { value: "nextjs", label: "Next.js (static)", hint: "Best for search engines: every page is HTML." },
  { value: "vue-vite", label: "Vue + Vite", hint: "Needs components with a Vue version." },
];

export default function Dashboard() {
  usePageMeta("My portfolios");
  const portfolios = useQuery({ queryKey: ["portfolios"], queryFn: api.portfolios });
  const templates = useQuery({ queryKey: ["templates"], queryFn: api.templates });
  const templateName = (slug: string) =>
    templates.data?.find((t) => t.slug === slug)?.name ?? slug.charAt(0).toUpperCase() + slug.slice(1);
  const [creating, setCreating] = useState(false);

  return (
    <div className="container">
      <div className="page-head">
        <div>
          <h1>My portfolios</h1>
          <p className="muted">Each portfolio is one site. Your profile is shared by all of them.</p>
        </div>
        <div className="row">
          <Link className="btn" to="/components?mine=1">My components</Link>
          <Link className="btn" to="/components/new">Share a component</Link>
          {!creating && <Button variant="primary" onClick={() => setCreating(true)}>+ New portfolio</Button>}
        </div>
      </div>
      {creating && <CreatePortfolio onCancel={() => setCreating(false)} />}
      {portfolios.isLoading ? (
        <Spinner />
      ) : portfolios.data?.length ? (
        <>
        <h2 className="sr-only">Your portfolios</h2>
        <div className="grid">
          {portfolios.data.map((p) => (
            <Link key={p.id} to={`/portfolios/${p.id}`} className="card card--link card--pad stack stack--sm">
              <div className="row row--between">
                <h3 style={{ margin: 0 }}>{p.name}</h3>
                <span className="badge">{TARGETS.find((t) => t.value === p.target)?.label}</span>
              </div>
              <span className="muted" style={{ display: "block" }}>{templateName(p.template)} template, v{p.template_version}</span>
              <span className="faint" style={{ display: "block", fontSize: "0.85rem" }}>
                {p.latest_release ? `Published v${p.latest_release}` : "Not published yet"}
                {p.deploy_target && ` · ${p.deploy_target.repo_owner}/${p.deploy_target.repo_name}`}
              </span>
            </Link>
          ))}
        </div>
        </>
      ) : (
        !creating && (
          <Empty>
            <h2 style={{ fontSize: "1.1rem" }}>No portfolios yet</h2>
            <p>Pick a template to start. You can change it at any time without losing your content.</p>
            <Button variant="primary" onClick={() => setCreating(true)}>Create my first portfolio</Button>
          </Empty>
        )
      )}
    </div>
  );
}

function CreatePortfolio({ onCancel }: { onCancel: () => void }) {
  const templates = useQuery({ queryKey: ["templates"], queryFn: api.templates });
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [template, setTemplate] = useState("aurora");
  const [name, setName] = useState("My portfolio");
  const [target, setTarget] = useState<Target>("react-vite");
  const create = useMutation({
    mutationFn: () => api.createPortfolio({ name, slug: slugify(name) || "portfolio", template, target }),
    onSuccess: (p) => {
      qc.invalidateQueries({ queryKey: ["portfolios"] });
      navigate(`/portfolios/${p.id}`);
    },
  });

  function submit(e: FormEvent) {
    e.preventDefault();
    create.mutate();
  }

  return (
    <form className="card card--pad stack" style={{ marginBottom: "2rem" }} onSubmit={submit} aria-labelledby="new-portfolio">
      <h2 id="new-portfolio" style={{ margin: 0 }}>New portfolio</h2>
      <div className="grid" role="radiogroup" aria-label="Template">
        {templates.data?.map((t) => <TemplateCard key={t.slug} template={t} selected={template === t.slug} onSelect={() => setTemplate(t.slug)} />)}
      </div>
      <div className="row" style={{ alignItems: "flex-start" }}>
        <div className="grow"><Field label="Name">{(id) => <Input id={id} value={name} onChange={(e) => setName(e.target.value)} required maxLength={120} />}</Field></div>
        <div className="grow">
          <Field label="Code to generate" hint={TARGETS.find((t) => t.value === target)?.hint}>
            {(id) => (
              <Select id={id} value={target} onChange={(e) => setTarget(e.target.value as Target)}>
                {TARGETS.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
              </Select>
            )}
          </Field>
        </div>
      </div>
      <ErrorNote error={create.error} />
      <div className="row">
        <Button variant="primary" type="submit" loading={create.isPending}>Create and open the editor</Button>
        <Button variant="ghost" type="button" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  );
}
