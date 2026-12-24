/** Types that mirror the API's response models (apps/api/devfolio_api/schemas.py). */

export type Target = "react-vite" | "nextjs" | "vue-vite";
export type Framework = "react" | "vue";
export type PropType = "string" | "text" | "number" | "boolean" | "image" | "url" | "color" | "list" | "stringList" | "object";

export interface User {
  id: string;
  email: string;
  username: string;
  display_name: string;
  role: "user" | "admin";
}

export interface Author {
  username: string;
  display_name: string;
}

export interface PropDef {
  name: string;
  type: PropType;
  label?: string;
  default?: unknown;
  bind?: string | null;
  fields?: PropDef[];
  description?: string;
}

export interface SourceFile {
  path: string;
  content: string;
}

export interface Implementation {
  entry: string;
  files: SourceFile[];
  dependencies: Record<string, string>;
  styling: "css" | "tailwind";
}

export interface ScanWarning {
  code: string;
  message: string;
  file: string;
  framework?: string;
}

export interface ComponentVersion {
  id: string;
  version: string;
  props_schema: { props: PropDef[] };
  implementations: Partial<Record<Framework, Implementation>>;
  preview_props: Record<string, unknown>;
  warnings: ScanWarning[];
  changelog: string;
  created_at: string;
}

export interface ComponentSummary {
  slug: string;
  name: string;
  description: string;
  kind: string;
  tags: string[];
  license: string;
  status: "community" | "official" | "flagged";
  visibility: "public" | "private";
  author: Author;
  latest_version: string | null;
  frameworks: Framework[];
  stars: number;
  uses: number;
  forked_from: string | null;
  created_at: string;
}

export interface ComponentDetail extends ComponentSummary {
  versions: string[];
  latest: ComponentVersion | null;
  starred_by_me: boolean;
}

export interface SectionRef {
  id: string;
  component: string;
  version: string;
  props: Record<string, unknown>;
  bindings: Record<string, string>;
}

export interface Tokens {
  colors?: Record<string, string>;
  fonts?: Record<string, string>;
  radius?: string;
  motion?: "full" | "reduced" | "none";
  fonts_href?: string;
}

export interface TemplateVersion {
  id: string;
  version: string;
  sections: SectionRef[];
  tokens: Tokens;
  created_at: string;
}

export interface Template {
  slug: string;
  name: string;
  description: string;
  status: string;
  author: Author;
  versions: string[];
  latest: TemplateVersion | null;
  forked_from: string | null;
  created_at: string;
}

export interface ComponentPin {
  component: string;
  version: string;
}

export interface Overrides {
  order?: string[];
  hidden?: string[];
  props?: Record<string, Record<string, unknown>>;
  tokens?: Tokens;
  meta?: Record<string, string>;
  /** Sections added on top of the template. */
  added?: (ComponentPin & { id: string })[];
  /** Template sections drawn by another component, by section id. */
  swaps?: Record<string, ComponentPin>;
}

export interface Portfolio {
  id: string;
  name: string;
  slug: string;
  target: Target;
  template: string;
  template_version: string;
  overrides: Overrides;
  deploy_target: { provider: string; repo_owner: string; repo_name: string; branch: string } | null;
  latest_release: number | null;
  updated_at: string | null;
}

export interface Release {
  id: string;
  number: number;
  notes: string;
  target: Target;
  deploy_status: "none" | "pushed" | "failed";
  deploy_commit_sha: string | null;
  deploy_error: string | null;
  created_at: string;
  components: { section: string; slug: string; version: string; author: string }[];
}

export interface Preview {
  target: string;
  files: Record<string, string>;
  dependencies: Record<string, string>;
  warnings: string[];
}

export interface LeaderboardEntry {
  rank: number;
  slug: string;
  name: string;
  author: Author;
  score: number;
  uses: number;
  stars: number;
  forks: number;
}

/** JSON Resume (https://jsonresume.org/schema), the parts the builder edits. */
export interface ResumeProfile {
  basics?: {
    name?: string;
    label?: string;
    email?: string;
    phone?: string;
    url?: string;
    image?: string;
    summary?: string;
    location?: { city?: string; countryCode?: string };
    profiles?: { network?: string; username?: string; url?: string }[];
  };
  work?: Record<string, unknown>[];
  projects?: Record<string, unknown>[];
  skills?: { name?: string; keywords?: string[] }[];
  education?: Record<string, unknown>[];
  [key: string]: unknown;
}

/** An uploaded image. Put `ref` (asset://<id>) in a profile field or an image prop. */
export interface Asset {
  id: string;
  ref: string;
  url: string;
  filename: string;
  content_type: string;
  size: number;
  created_at: string;
}

export type ReportReason = "malicious" | "broken" | "copyright" | "spam" | "other";

export interface QueueItem {
  slug: string;
  name: string;
  author: string;
  status: string;
  latest_version: string;
  warnings: string[];
  open_reports: { id: string; reason: ReportReason; details: string; reporter: string; created_at: string }[];
}
