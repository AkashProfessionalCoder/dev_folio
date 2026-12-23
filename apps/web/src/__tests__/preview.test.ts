import { describe, expect, it } from "vitest";
import { toSandpack } from "@/components/Preview";

const base = {
  target: "react-vite",
  warnings: [],
  dependencies: { react: "^19.3.0", "react-dom": "^19.3.0", vite: "^8.4.0", "@vitejs/plugin-react": "^6.4.0", motion: "^12.0.0" },
  files: {
    "index.html": '<html><head><title>x</title></head><body><div id="root"></div><script type="module" src="/src/main.jsx"></script></body></html>',
    "src/main.jsx": "main",
    "src/styles/base.css": '@import "tailwindcss";\nbody{}',
    "package.json": "{}",
    ".github/workflows/deploy.yml": "x",
    "README.md": "x",
    "public/robots.txt": "x",
  },
};

describe("toSandpack", () => {
  it("maps a React export onto Sandpack's react template", () => {
    const out = toSandpack(base);
    expect(out.template).toBe("react");
    expect(out.entry).toBe("/src/main.jsx");
    expect(out.files["/src/main.jsx"]).toBe("main");
    expect(out.files["/public/index.html"]).not.toContain('type="module"');
  });

  it("drops build tooling and repository files", () => {
    const out = toSandpack(base);
    expect(out.dependencies).toEqual({ react: "^19.3.0", "react-dom": "^19.3.0", motion: "^12.0.0" });
    expect(Object.keys(out.files)).not.toContain("/package.json");
    expect(Object.keys(out.files).some((p) => p.startsWith("/.github"))).toBe(false);
    expect(Object.keys(out.files)).not.toContain("/public/robots.txt");
  });

  it("swaps Tailwind's build import for the browser runtime", () => {
    const out = toSandpack({ ...base, dependencies: { ...base.dependencies, tailwindcss: "^4.3.0" } });
    expect(out.files["/src/styles/base.css"]).not.toContain('@import "tailwindcss"');
    expect(out.files["/public/index.html"]).toContain("@tailwindcss/browser");
  });

  it("uses the vue template for Vue exports", () => {
    const out = toSandpack({ ...base, target: "vue-vite" });
    expect(out.template).toBe("vue");
    expect(out.entry).toBe("/src/main.js");
  });
});
