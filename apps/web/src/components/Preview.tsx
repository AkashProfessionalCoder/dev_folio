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
import { useEffect, useMemo, useRef, useState } from "react";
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

/**
 * The preview restarts (new iframe, fresh bundle) only when the framework or the npm
 * dependencies change. Content edits are sent as file updates, which Sandpack applies
 * in place, so typing never blanks the preview.
 */
export function sandboxKey(setup: ReturnType<typeof toSandpack>): string {
  return `${setup.template}:${Object.entries(setup.dependencies).sort().map(([n, v]) => `${n}@${v}`).join(",")}`;
}

/** Which files to update and delete to go from one file set to the next. */
export function fileChanges(before: Record<string, string>, after: Record<string, string>) {
  const updated: Record<string, string> = {};
  for (const [path, content] of Object.entries(after)) if (before[path] !== content) updated[path] = content;
  const removed = Object.keys(before).filter((path) => !(path in after));
  return { updated, removed };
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
  const key = useMemo(() => sandboxKey(setup), [setup]);
  useKeepTypingFocus();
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
          <FileSync files={setup.files} />
          {onFilesChange && <FileReporter onChange={onFilesChange} />}
          <Watchdog />
        </SandpackProvider>
      </div>
    </div>
  );
}

function FileSync({ files }: { files: Record<string, string> }) {
  const { sandpack } = useSandpack();
  const last = useRef(files);
  useEffect(() => {
    if (last.current === files) return;
    const { updated, removed } = fileChanges(last.current, files);
    last.current = files;
    removed.forEach((path) => sandpack.deleteFile(path));
    if (Object.keys(updated).length) sandpack.updateFile(updated);
  }, [files, sandpack]);
  return null;
}

/**
 * A refreshing preview iframe can take focus from the field someone is typing in, and the
 * next keystrokes then land in the iframe. If focus jumps into a preview within a moment
 * of a keystroke in the builder, put it back where it was, caret included.
 */
function useKeepTypingFocus() {
  useEffect(() => {
    let lastKey = 0;
    const onKey = () => { lastKey = Date.now(); };
    const onFocusOut = (e: FocusEvent) => {
      const field = e.target;
      if (!(field instanceof HTMLInputElement || field instanceof HTMLTextAreaElement)) return;
      const { selectionStart, selectionEnd } = field;
      setTimeout(() => {
        const now = document.activeElement;
        const stolen = now instanceof HTMLIFrameElement && now.closest("[data-preview-root]") && Date.now() - lastKey < 1000;
        if (!stolen || !field.isConnected) return;
        field.focus();
        try { field.setSelectionRange(selectionStart, selectionEnd); } catch { /* some input types have no caret */ }
      }, 0);
    };
    document.addEventListener("keydown", onKey, true);
    document.addEventListener("focusout", onFocusOut, true);
    return () => {
      document.removeEventListener("keydown", onKey, true);
      document.removeEventListener("focusout", onFocusOut, true);
    };
  }, []);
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
