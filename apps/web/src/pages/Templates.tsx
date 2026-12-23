import { useQuery } from "@tanstack/react-query";
import { TemplateCard } from "@/components/Cards";
import { Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { usePageMeta } from "@/lib/hooks";

export default function Templates() {
  usePageMeta("Templates", "Free portfolio templates built from community components. Animated, accessible, and exported as real code.");
  const templates = useQuery({ queryKey: ["templates"], queryFn: api.templates });
  return (
    <div className="container">
      <div className="page-head">
        <div>
          <h1>Templates</h1>
          <p className="muted">A template is an ordered set of components plus design tokens, like a WordPress theme. Every one is free.</p>
        </div>
      </div>
      {templates.isLoading ? <Spinner /> : <div className="grid">{templates.data?.map((t) => <TemplateCard key={t.slug} template={t} />)}</div>}
    </div>
  );
}
