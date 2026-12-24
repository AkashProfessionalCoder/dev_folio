/** Template choice and design tokens: colors, fonts, corner radius and motion. */
import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Button, ErrorNote, Field, Input, Select } from "@/components/ui";
import { api } from "@/lib/api";
import type { Overrides, Portfolio, Template, Tokens } from "@/lib/types";

export const COLOR_LABELS: Record<string, string> = {
  bg: "Background", surface: "Cards", text: "Text", muted: "Quiet text", accent: "Accent", "accent-2": "Second accent", border: "Lines",
};

/** Curated pairs; each loads from Google Fonts with one stylesheet. */
export const FONT_PAIRS = [
  { label: "Template default", heading: "", body: "", href: "" },
  { label: "Inter Tight + Inter", heading: "'Inter Tight', 'Inter', sans-serif", body: "'Inter', sans-serif", href: "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Inter+Tight:wght@700;800&display=swap" },
  { label: "Fraunces + Inter", heading: "'Fraunces', Georgia, serif", body: "'Inter', sans-serif", href: "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,800&family=Inter:wght@400;500;600&display=swap" },
  { label: "Space Grotesk + Inter", heading: "'Space Grotesk', sans-serif", body: "'Inter', sans-serif", href: "https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;500;600&display=swap" },
  { label: "Playfair Display + Source Sans 3", heading: "'Playfair Display', serif", body: "'Source Sans 3', sans-serif", href: "https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;800&family=Source+Sans+3:wght@400;600&display=swap" },
  { label: "JetBrains Mono + Inter", heading: "'JetBrains Mono', monospace", body: "'Inter', sans-serif", href: "https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Inter:wght@400;500;600&display=swap" },
];

export function DesignPanel({ portfolio, template, overrides, onChange, onTemplateChange }: {
  portfolio: Portfolio;
  template: Template;
  overrides: Overrides;
  onChange: (o: Overrides) => void;
  onTemplateChange: () => void;
}) {
  const templates = useQuery({ queryKey: ["templates"], queryFn: api.templates });
  const base = template.latest?.tokens ?? {};
  const mine: Tokens = overrides.tokens ?? {};
  const setTokens = (t: Tokens) => onChange({ ...overrides, tokens: t });
  const colors = { ...(base.colors ?? {}), ...(mine.colors ?? {}) };
  const switchTemplate = useMutation({
    mutationFn: (slug: string) => api.updatePortfolio(portfolio.id, { template: slug }),
    onSuccess: onTemplateChange,
  });
  const pair = FONT_PAIRS.find((f) => f.heading && f.heading === mine.fonts?.heading) ?? FONT_PAIRS[0];
  // Switching templates with custom colours or fonts asks whether to keep them (test report L7).
  const [pending, setPending] = useState<string | null>(null);
  const customDesign = Boolean(Object.keys(mine.colors ?? {}).length || mine.fonts?.heading || mine.fonts?.body || mine.fonts_href);
  const pendingName = templates.data?.find((t) => t.slug === pending)?.name ?? pending;
  const choose = (slug: string) => (customDesign ? setPending(slug) : switchTemplate.mutate(slug));
  const finish = (keep: boolean) => {
    if (!pending) return;
    if (!keep) setTokens({ ...(mine.radius ? { radius: mine.radius } : {}), ...(mine.motion ? { motion: mine.motion } : {}) });
    switchTemplate.mutate(pending);
    setPending(null);
  };

  return (
    <div className="stack">
      <Field label="Template" hint="Switching keeps your profile and section edits that still apply.">
        {(id) => (
          <Select id={id} value={portfolio.template} onChange={(e) => e.target.value !== portfolio.template && choose(e.target.value)}
            disabled={switchTemplate.isPending || pending !== null}>
            {templates.data?.map((t) => <option key={t.slug} value={t.slug}>{t.name}</option>)}
          </Select>
        )}
      </Field>
      {pending && (
        <div className="alert stack stack--sm" role="group" aria-label="Keep your colours and fonts?">
          <span style={{ fontSize: "0.88rem" }}>You've changed this site's colours or fonts. Keep them on {pendingName}, or use {pendingName}'s own design?</span>
          <div className="row">
            <Button size="sm" variant="primary" onClick={() => finish(false)}>Use {pendingName}'s design</Button>
            <Button size="sm" onClick={() => finish(true)}>Keep mine</Button>
            <Button size="sm" variant="ghost" onClick={() => setPending(null)}>Cancel</Button>
          </div>
        </div>
      )}
      <ErrorNote error={switchTemplate.error} />

      <fieldset className="stack stack--sm" style={{ border: 0, padding: 0, margin: 0 }}>
        <legend className="field__label" style={{ marginBottom: "0.5rem" }}>Colors</legend>
        {Object.entries(COLOR_LABELS).map(([key, label]) => (
          <div className="color-field" key={key}>
            <input type="color" aria-label={label} value={/^#[0-9a-f]{6}$/i.test(colors[key] ?? "") ? colors[key] : "#000000"}
              onChange={(e) => setTokens({ ...mine, colors: { ...(mine.colors ?? {}), [key]: e.target.value } })} />
            <span className="grow">{label}</span>
            <code className="faint">{colors[key]}</code>
          </div>
        ))}
        {mine.colors && Object.keys(mine.colors).length > 0 && (
          <Button variant="ghost" size="sm" style={{ justifySelf: "start" }} onClick={() => { const { colors: _c, ...rest } = mine; void _c; setTokens(rest); }}>Reset colors to the template's</Button>
        )}
      </fieldset>

      <Field label="Fonts">
        {(id) => (
          <Select id={id} value={pair.label} onChange={(e) => {
            const p = FONT_PAIRS.find((f) => f.label === e.target.value)!;
            const { fonts: _f, fonts_href: _h, ...rest } = mine; void _f; void _h;
            setTokens(p.heading ? { ...rest, fonts: { heading: p.heading, body: p.body }, fonts_href: p.href } : rest);
          }}>
            {FONT_PAIRS.map((f) => <option key={f.label}>{f.label}</option>)}
          </Select>
        )}
      </Field>

      <Field label={`Corner radius: ${mine.radius ?? base.radius ?? "14px"}`}>
        {(id) => (
          <input id={id} type="range" min={0} max={28} step={2} value={parseInt(mine.radius ?? base.radius ?? "14", 10)}
            onChange={(e) => setTokens({ ...mine, radius: `${e.target.value}px` })} style={{ accentColor: "var(--accent)" }} />
        )}
      </Field>

      <Field label="Motion" hint="Visitors who ask their device for less motion always get less.">
        {(id) => (
          <Select id={id} value={mine.motion ?? base.motion ?? "full"} onChange={(e) => setTokens({ ...mine, motion: e.target.value as Tokens["motion"] })}>
            <option value="full">Full animation</option><option value="reduced">Gentle</option><option value="none">None</option>
          </Select>
        )}
      </Field>
      <Field label="Site title for search engines" hint="Defaults to your name and headline.">
        {(id) => <Input id={id} value={overrides.meta?.title ?? ""} maxLength={70} onChange={(e) => onChange({ ...overrides, meta: { ...(overrides.meta ?? {}), title: e.target.value } })} />}
      </Field>
      <Field label="Description for search engines" hint="Defaults to your About text.">
        {(id) => <Input id={id} value={overrides.meta?.description ?? ""} maxLength={300} onChange={(e) => onChange({ ...overrides, meta: { ...(overrides.meta ?? {}), description: e.target.value } })} />}
      </Field>
    </div>
  );
}
