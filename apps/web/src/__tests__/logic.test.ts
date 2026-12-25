import { describe as describeError } from "@/lib/api";
import { dateProblem, linkProblem } from "@/lib/validate";
import { imageSrc } from "@/lib/api";
import { describe, expect, it } from "vitest";
import { slugify } from "@/lib/hooks";
import { effectiveSections, newSectionId, orderedSections } from "@/pages/editor/SectionsPanel";
import type { SectionRef } from "@/lib/types";

const s = (id: string): SectionRef => ({ id, component: "c", version: "1.0.0", props: {}, bindings: {} });

describe("orderedSections", () => {
  it("puts listed ids first and keeps the template order for the rest, like the API", () => {
    const out = orderedSections([s("a"), s("b"), s("c")], ["c", "missing", "a"]);
    expect(out.map((x) => x.id)).toEqual(["c", "a", "b"]);
  });
  it("places sections new to the order next to their template neighbour and keeps the footer last", () => {
    const terminal = ["nav", "hero", "stats", "about", "skills", "education", "contact", "footer"].map(s);
    const auroraOrder = ["nav", "hero", "about", "skills", "contact", "footer"];
    expect(orderedSections(terminal, auroraOrder).map((x) => x.id))
      .toEqual(["nav", "hero", "stats", "about", "skills", "education", "contact", "footer"]);
  });
});

describe("slugify", () => {
  it("makes URL-safe slugs", () => {
    expect(slugify("  Neon Timeline v2!  ")).toBe("neon-timeline-v2");
    expect(slugify("Café Déjà Vu")).toBe("cafe-deja-vu");
  });
});

describe("imageSrc", () => {
  it("loads uploads from the API and leaves URLs alone", () => {
    expect(imageSrc("asset://3f0c2a4e-1b2c-4d5e-8f90-123456789abc")).toBe("/api/assets/3f0c2a4e-1b2c-4d5e-8f90-123456789abc");
    expect(imageSrc("https://example.com/me.png")).toBe("https://example.com/me.png");
  });
  it("shows nothing for values that can't be an image", () => {
    expect(imageSrc("")).toBeNull();
    expect(imageSrc("javascript:alert(1)")).toBeNull();
    expect(imageSrc("asset://nope")).toBeNull();
  });
});

describe("field checks", () => {
  it("accepts web, mail and phone links and refuses script links", () => {
    expect(linkProblem("https://ada.dev")).toBeNull();
    expect(linkProblem("mailto:ada@example.com")).toBeNull();
    expect(linkProblem("")).toBeNull();
    expect(linkProblem("javascript:alert(1)")).toMatch(/https/);
    expect(linkProblem("ada.dev")).toBe("Add https:// at the start.");
  });
  it("accepts YYYY-MM dates and refuses impossible ones", () => {
    expect(dateProblem("2024-03")).toBeNull();
    expect(dateProblem("2024")).toBeNull();
    expect(dateProblem("2024/13")).toMatch(/YYYY-MM/);
    expect(dateProblem("2024-13")).toMatch(/month/);
    expect(dateProblem("2023-02-29")).toMatch(/day/);
  });
});

describe("API error messages", () => {
  it("turn validation errors into plain messages by field", () => {
    const { message, fields } = describeError([
      { loc: ["body", "username"], msg: "Value error, use letters, numbers and dashes, and start with a letter or number" },
      { loc: ["body", "password"], msg: "String should have at least 10 characters" },
    ]);
    expect(fields).toEqual({ username: "Use letters, numbers and dashes, and start with a letter or number", password: "Use at least 10 characters." });
    expect(message).not.toMatch(/Value error/);
  });
});

describe("added and swapped sections", () => {
  const tpl = ["nav", "hero", "projects", "footer"].map((id) => ({ id, component: id === "footer" ? "footer-minimal" : `${id}-c`, version: "1.0.0", props: { a: 1 }, bindings: {} }));
  it("puts added sections before the footer and swaps components in place", () => {
    const out = effectiveSections(tpl, {
      added: [{ id: "stats", component: "stats-counter", version: "1.0.0" }],
      swaps: { projects: { component: "bento-projects", version: "1.0.0" } },
    });
    expect(out.map((s) => s.id)).toEqual(["nav", "hero", "projects", "stats", "footer"]);
    expect(out[2]).toMatchObject({ component: "bento-projects", props: {} });
  });
  it("gives new sections an unused id", () => {
    expect(newSectionId("stats-counter", ["stats-counter"])).toBe("stats-counter-2");
    expect(newSectionId("3d-card", [])).toBe("d-card");
  });
});
