import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { TemplateCard } from "@/components/Cards";
import { Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { useMe, usePageMeta } from "@/lib/hooks";

export default function Templates() {
  usePageMeta("Templates", "Free portfolio templates built from community components. Animated, accessible, and exported as real code.");
  const templates = useQuery({ queryKey: ["templates"], queryFn: api.templates });
  const { data: me } = useMe();
  return (
    <div className="container">
      <div className="page-head">
        <div>
          <h1>Templates</h1>
          <p className="muted">A template is an ordered set of components plus design tokens, like a WordPress theme. Every one is free.</p>
        </div>
        {me && <Link className="btn btn--primary" to="/templates/new">+ Create a template</Link>}
      </div>
      <h2 className="sr-only">All templates</h2>
      {templates.isLoading ? <Spinner /> : <div className="grid">{templates.data?.map((t) => <TemplateCard key={t.slug} template={t} />)}</div>}
    </div>
  );
}
