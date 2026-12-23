/**
 * Live, in-browser preview of a generated project.
 *
 * The API returns the same files that an export would contain. This component
 * maps them onto Sandpack (CodeSandbox's open source in-browser bundler), so
 * the preview runs the real exported code: no AI, no server-side rendering.
 * Previews run in a cross-origin iframe, so pasted component code can't reach
 * the builder's page or its session.
 */
import { SandpackCodeEditor, SandpackLayout, SandpackPreview, SandpackProvider, useSandpack } from "@codesandbox/sandpack-react";
import { useEffect, useMemo, useState } from "react";
import type { Preview as PreviewData } from "@/lib/types";

const TOOLING = new Set(["vite", "@vitejs/plugin-react", "@vitejs/plugin-vue", "tailwindcss", "@tailwindcss/vite", "@tailwindcss/postcss", "typescript", "@types/react", "@types/node"]);
const SKIP = /^(\.github\/|README\.md|CREDITS\.md|devfolio\.json|\.gitignore|vite\.config\.js|package\.json|public\/(robots\.txt|sitemap\.xml|\.nojekyll))/;

export type Device = "desktop" | "tablet" | "phone";

/** Generated project files -> Sandpack files, dependencies and template. */
export function toSandpack(preview: PreviewData) {
  const vue = preview.target === "vue-vite";
  const tailwind = "tailwindcss" in preview.dependencies;
  const files: Record<string, string> = {};
  for (const [path, content] of Object.entries(preview.files)) {
    if (SKIP.test(path)) continue;
    if (path === "index.html") {
      // Keep the head (fonts, theme color); Sandpack injects the entry script itself.
      let html = content.replace(/<script type="module"[^>]*><\/script>/, "");
      if (tailwind) html = html.replace("</head>", '<script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script></head>');
      files["/public/index.html"] = html;
      files["/index.html"] = html;
      continue;
    }
    files[`/${path}`] = tailwind && path.endsWith("base.css") ? content.replace('@import "tailwindcss";\n', "") : content;
  }
  const dependencies = Object.fromEntries(Object.entries(preview.dependencies).filter(([name]) => !TOOLING.has(name)));
  return { files, dependencies, template: vue ? ("vue" as const) : ("react" as const), entry: vue ? "/src/main.js" : "/src/main.jsx" };
}

function hashFiles(files: Record<string, string>): string {
  let h = 0;
  for (const [k, v] of Object.entries(files)) for (const s of [k, v]) for (let i = 0; i < s.length; i += 7) h = (h * 31 + s.charCodeAt(i)) | 0;
  return String(h);
}

interface PreviewProps {
  preview: PreviewData;
  device?: Device;
  /** Show a code editor next to the preview; edits are reported through onFilesChange. */
  editable?: string[];
  onFilesChange?: (files: Record<string, string>) => void;
  height?: number | string;
}

export function LivePreview({ preview, device = "desktop", editable, onFilesChange, height = "100%" }: PreviewProps) {
  const setup = useMemo(() => toSandpack(preview), [preview]);
  const key = useMemo(() => hashFiles(setup.files) + setup.template, [setup]);
  return (
    <div className={editable ? "code-shell" : "preview-shell"} style={{ height }}>
      <div className={`device device--${device}`} data-preview-root style={editable ? { background: "transparent", border: 0 } : undefined}>
        <SandpackProvider
          key={key}
          template={setup.template}
          files={setup.files}
          theme="dark"
          customSetup={{ dependencies: setup.dependencies, entry: setup.entry }}
          options={{ bundlerURL: import.meta.env.VITE_SANDPACK_BUNDLER_URL || undefined, activeFile: editable?.[0], visibleFiles: editable, recompileMode: "delayed", recompileDelay: 400, initMode: "lazy" }}
        >
          <SandpackLayout style={{ height: "100%" }}>
            {editable && <SandpackCodeEditor showTabs showLineNumbers wrapContent style={{ height: typeof height === "number" ? height : 560 }} />}
            <SandpackPreview showOpenInCodeSandbox={false} showRefreshButton style={{ height: editable ? (typeof height === "number" ? height : 560) : "100%" }} />
          </SandpackLayout>
          {onFilesChange && <FileReporter onChange={onFilesChange} />}
          <Watchdog />
        </SandpackProvider>
      </div>
    </div>
  );
}

/**
 * If the bundler never answers (blocked network, offline, extension), say so instead of
 * leaving an empty box. The export and publish paths don't depend on the preview.
 */
function Watchdog() {
  const { listen } = useSandpack();
  const [state, setState] = useState<"waiting" | "ok" | "slow">("waiting");
  useEffect(() => {
    const stop = listen((msg) => {
      if (msg.type === "done" || msg.type === "success") setState("ok");
    });
    const id = setTimeout(() => setState((s) => (s === "waiting" ? "slow" : s)), 25_000);
    return () => {
      stop();
      clearTimeout(id);
    };
  }, [listen]);
  if (state !== "slow") return null;
  return (
    <div className="alert alert--warn" role="status" style={{ position: "absolute", left: 16, right: 16, bottom: 16 }}>
      The live preview is taking a long time to start. It runs on CodeSandbox's open source bundler, which your
      network may block. Your work is saved, and download and publish still work.
    </div>
  );
}

/** Reports edited file contents back to the parent (the component editor saves them). */
function FileReporter({ onChange }: { onChange: (files: Record<string, string>) => void }) {
  const { sandpack } = useSandpack();
  useEffect(() => {
    const out: Record<string, string> = {};
    for (const [path, file] of Object.entries(sandpack.files)) out[path] = file.code;
    onChange(out);
  }, [sandpack.files, onChange]);
  return null;
}
