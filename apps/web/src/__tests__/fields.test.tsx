// @vitest-environment jsdom
/**
 * Regression tests for the editor's text fields: typing must never lose characters,
 * and "separate with commas" fields must accept commas (test report C1 and C2).
 */
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it } from "vitest";
import { Input, Textarea } from "@/components/ui";

afterEach(cleanup);

function ListField({ onList }: { onList: (items: string[]) => void }) {
  const [items, setItems] = useState<string[]>([]);
  return (
    <Input aria-label="Technologies" value={items.join(", ")}
      onChange={(e) => { const next = e.target.value.split(",").map((s) => s.trim()).filter(Boolean); setItems(next); onList(next); }} />
  );
}

/** Types like a person: each key appends to whatever the field shows at that moment. */
function typeChars(el: HTMLElement, text: string) {
  for (const ch of text) fireEvent.change(el, { target: { value: (el as HTMLInputElement).value + ch } });
}

describe("comma separated fields", () => {
  it("keep commas and spaces while typing and split into items", () => {
    let list: string[] = [];
    render(<ListField onList={(l) => { list = l; }} />);
    const input = screen.getByLabelText("Technologies") as HTMLInputElement;
    fireEvent.focus(input);
    typeChars(input, "React, Vue, Tailwind CSS");
    expect(input.value).toBe("React, Vue, Tailwind CSS");
    expect(list).toEqual(["React", "Vue", "Tailwind CSS"]);
    fireEvent.blur(input);
    expect(input.value).toBe("React, Vue, Tailwind CSS");
  });
});

describe("text fields", () => {
  it("keep what was typed even if the parent re-renders with an older value mid-typing", () => {
    function Stale() {
      const [value, setValue] = useState("");
      const [, force] = useState(0);
      return (
        <>
          <Textarea aria-label="About" value={value} onChange={(e) => setValue(e.target.value)} />
          {/* Simulates an autosave answer that writes an older copy back while someone types. */}
          <button onClick={() => { setValue("This is"); force((n) => n + 1); }}>stale</button>
        </>
      );
    }
    render(<Stale />);
    const about = screen.getByLabelText("About") as HTMLTextAreaElement;
    fireEvent.focus(about);
    typeChars(about, "This is a QA");
    act(() => { fireEvent.click(screen.getByText("stale")); });
    typeChars(about, " run");
    expect(about.value).toBe("This is a QA run");
  });

  it("show the parent's value again once focus leaves", () => {
    function Normalizing() {
      const [value, setValue] = useState("");
      return <Input aria-label="Slug" value={value} onChange={(e) => setValue(e.target.value.toLowerCase().replace(/\s+/g, "-"))} />;
    }
    render(<Normalizing />);
    const slug = screen.getByLabelText("Slug") as HTMLInputElement;
    fireEvent.focus(slug);
    typeChars(slug, "My Site");
    expect(slug.value).toBe("My Site");
    fireEvent.blur(slug);
    expect(slug.value).toBe("my-site");
  });
});
