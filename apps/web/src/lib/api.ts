/**
 * Thin client for the Devfolio API.
 * Sessions are an httpOnly cookie, so every request sends credentials and no token is kept in JS.
 */
import type {
  Asset,
  QueueItem,
  ReportReason,
  ComponentDetail,
  ComponentVersion,
  ComponentSummary,
  Implementation,
  LeaderboardEntry,
  Overrides,
  Portfolio,
  Preview,
  Release,
  ResumeProfile,
  SectionRef,
  Target,
  Template,
  Tokens,
  User,
} from "./types";

const BASE = import.meta.env.VITE_API_URL ?? "";

export class ApiError extends Error {
  /** Plain-language messages by field name (the last part of FastAPI's `loc`), for showing under inputs. */
  fields: Record<string, string>;
  constructor(public status: number, message: string, fields: Record<string, string> = {}) {
    super(message);
    this.fields = fields;
  }
}

type Issue = { loc?: (string | number)[]; msg?: string; type?: string };

/** Pydantic's "Value error, use letters..." -> "Use letters...". */
export function cleanMessage(msg = ""): string {
  const text = msg.replace(/^(Value error|Assertion failed), /i, "").replace(/^String should have at least (\d+) characters?$/, "Use at least $1 characters.");
  return text ? text[0].toUpperCase() + text.slice(1) : "Check this field.";
}

/** FastAPI returns {detail: string} or {detail: [{loc, msg}]} for validation errors. */
export function describe(detail: unknown): { message: string; fields: Record<string, string> } {
  if (typeof detail === "string") return { message: detail, fields: {} };
  if (Array.isArray(detail)) {
    const fields: Record<string, string> = {};
    const lines = (detail as Issue[]).map((d) => {
      const path = (d.loc ?? []).filter((p) => p !== "body");
      const name = String(path[path.length - 1] ?? "");
      const msg = cleanMessage(d.msg);
      if (name && !(name in fields)) fields[name] = msg;
      return name ? `${name.replace(/_/g, " ")}: ${msg}` : msg;
    });
    return { message: lines.join("\n"), fields };
  }
  return { message: "Something went wrong", fields: {} };
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method,
    credentials: "include",
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const { message, fields } = describe((data as { detail?: unknown }).detail);
    throw new ApiError(res.status, message, fields);
  }
  return data as T;
}

const get = <T>(path: string) => request<T>("GET", path);

/** Multipart upload; the browser sets the boundary, so no Content-Type header here. */
async function upload<T>(path: string, file: File): Promise<T> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${BASE}${path}`, { method: "POST", credentials: "include", body: form });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const { message, fields } = describe((data as { detail?: unknown }).detail);
    throw new ApiError(res.status, message, fields);
  }
  return data as T;
}

const ASSET_REF = /^asset:\/\/([0-9a-f-]{36})$/;

/** Where to show an image value in the builder: asset:// refs load from the API, URLs load as they are. */
export function imageSrc(value: string | undefined | null): string | null {
  if (!value) return null;
  const m = ASSET_REF.exec(value);
  if (m) return `${BASE}/api/assets/${m[1]}`;
  return /^https?:\/\//.test(value) ? value : null;
}
const qs = (params: Record<string, string | number | boolean | undefined | null>) => {
  const s = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => v !== undefined && v !== null && v !== "" && s.set(k, String(v)));
  const out = s.toString();
  return out ? `?${out}` : "";
};

export interface ComponentInput {
  slug: string;
  name: string;
  description?: string;
  kind?: string;
  tags?: string[];
  visibility?: "public" | "private";
  version: {
    version: string;
    props_schema: { props: unknown[] };
    implementations: Record<string, Implementation>;
    preview_props?: Record<string, unknown>;
    changelog?: string;
  };
}

export const api = {
  // auth
  me: () => get<User>("/api/auth/me"),
  session: () => get<{ user: User | null }>("/api/auth/session"),
  register: (body: { email: string; username: string; password: string; display_name?: string }) =>
    request<User>("POST", "/api/auth/register", body),
  login: (body: { email: string; password: string }) => request<User>("POST", "/api/auth/login", body),
  logout: () => request<void>("POST", "/api/auth/logout"),

  // profile
  profile: () => get<{ data: ResumeProfile; updated_at: string }>("/api/profile"),
  saveProfile: (data: ResumeProfile) => request<{ data: ResumeProfile }>("PUT", "/api/profile", { data }),
  importGitHub: (username: string, max_projects = 6) =>
    request<{ data: ResumeProfile; filled: string[]; projects_added: string[]; skills_added: string[] }>(
      "POST", "/api/profile/import/github", { username, max_projects }),

  // components
  components: (params: { q?: string; tag?: string; framework?: string; sort?: string; mine?: boolean; limit?: number; offset?: number }) =>
    get<{ items: ComponentSummary[]; total: number }>(`/api/components${qs(params)}`),
  component: (slug: string) => get<ComponentDetail>(`/api/components/${slug}`),
  componentVersion: (slug: string, version: string) => get<ComponentVersion>(`/api/components/${slug}/versions/${version}`),
  componentPreview: (slug: string, framework = "react", version?: string) =>
    get<Preview>(`/api/components/${slug}/preview${qs({ framework, version })}`),
  previewUnsaved: (body: { framework: string; implementation: Implementation; props: Record<string, unknown>; tokens?: Tokens }) =>
    request<Preview>("POST", "/api/components/preview", body),
  createComponent: (body: ComponentInput) => request<ComponentDetail>("POST", "/api/components", body),
  addVersion: (slug: string, body: ComponentInput["version"]) => request<ComponentDetail>("POST", `/api/components/${slug}/versions`, body),
  fork: (slug: string, newSlug: string) => request<ComponentDetail>("POST", `/api/components/${slug}/fork`, { slug: newSlug }),
  star: (slug: string, on: boolean) => request<void>(on ? "PUT" : "DELETE", `/api/components/${slug}/star`),
  inferProps: (source: string, framework: string) =>
    request<{ props: unknown[]; found: boolean }>("POST", "/api/components/infer-props", { source, framework }),
  importShadcn: (item: unknown, slug?: string) => request<ComponentDetail>("POST", "/api/components/import/shadcn", { item, slug }),

  // templates
  templates: () => get<Template[]>("/api/templates"),
  template: (slug: string) => get<Template>(`/api/templates/${slug}`),
  templatePreview: (slug: string, framework = "react") => get<Preview>(`/api/templates/${slug}/preview${qs({ framework })}`),
  createTemplate: (body: unknown) => request<Template>("POST", "/api/templates", body),
  addTemplateVersion: (slug: string, body: unknown) => request<Template>("POST", `/api/templates/${slug}/versions`, body),
  previewTemplate: (body: { sections: SectionRef[]; tokens: Tokens; framework?: string }) =>
    request<Preview>("POST", "/api/templates/preview", body),

  // portfolios
  portfolios: () => get<Portfolio[]>("/api/portfolios"),
  portfolio: (id: string) => get<Portfolio>(`/api/portfolios/${id}`),
  createPortfolio: (body: { name: string; slug: string; template: string; target: Target }) =>
    request<Portfolio>("POST", "/api/portfolios", body),
  updatePortfolio: (id: string, body: { name?: string; target?: Target; overrides?: Overrides; template?: string }) =>
    request<Portfolio>("PATCH", `/api/portfolios/${id}`, body),
  deletePortfolio: (id: string) => request<void>("DELETE", `/api/portfolios/${id}`),
  portfolioPreview: (id: string, target?: Target) => get<Preview>(`/api/portfolios/${id}/preview${qs({ target })}`),
  releases: (id: string) => get<Release[]>(`/api/portfolios/${id}/releases`),
  publish: (id: string, notes: string) => request<Release>("POST", `/api/portfolios/${id}/releases`, { notes, deploy: true }),
  publishStatus: (id: string) => get<{ latest_release: number | null; changed: boolean }>(`/api/portfolios/${id}/publish-status`),
  rollback: (id: string, number: number) => request<Release>("POST", `/api/portfolios/${id}/releases/${number}/rollback`),
  redeploy: (id: string, number: number) => request<Release>("POST", `/api/portfolios/${id}/releases/${number}/deploy`),
  setDeployTarget: (id: string, body: { repo_owner: string; repo_name: string; branch: string; token: string }) =>
    request<Portfolio>("PUT", `/api/portfolios/${id}/deploy-target`, body),
  removeDeployTarget: (id: string) => request<void>("DELETE", `/api/portfolios/${id}/deploy-target`),
  exportUrl: (id: string, number?: number, target?: Target) =>
    `${BASE}/api/portfolios/${id}${number ? `/releases/${number}` : ""}/export${qs({ target })}`,

  // leaderboard
  // Reports and moderation
  report: (slug: string, reason: ReportReason, details: string) =>
    request<{ id: string; status: string }>("POST", `/api/components/${slug}/reports`, { reason, details }),
  moderationQueue: () => get<{ reported: QueueItem[]; candidates: QueueItem[] }>("/api/moderation/queue"),
  resolveReport: (id: string, body: { action: "resolve" | "dismiss"; note?: string; component_status?: "community" | "official" | "flagged" }) =>
    request<void>("POST", `/api/moderation/reports/${id}/resolve`, body),
  setComponentStatus: (slug: string, value: "community" | "official" | "flagged") =>
    request<void>("PUT", `/api/components/${slug}/status?value=${value}`),

  // Images
  assets: () => get<Asset[]>("/api/assets"),
  uploadAsset: (file: File) => upload<Asset>("/api/assets", file),
  deleteAsset: (id: string) => request<void>("DELETE", `/api/assets/${id}`),

  leaderboard: (period: "week" | "month" | "all") =>
    get<{ period: string; since: string | null; entries: LeaderboardEntry[] }>(`/api/leaderboard/components${qs({ period })}`),
};
