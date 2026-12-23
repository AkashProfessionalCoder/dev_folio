/**
 * Forms generated from a component's props schema.
 *
 * Each prop renders the right control for its type. Leaving a field empty means
 * "use the profile or the default", which is shown as the placeholder, so people
 * only override what they want to change.
 */
import type { PropDef } from "@/lib/types";
import { ImageField } from "./ImageField";
import { Button, Field, Input, Textarea } from "./ui";

type Value = unknown;
type Values = Record<string, Value>;

const isEmpty = (v: Value) => v === undefined || v === null || v === "" || (Array.isArray(v) && v.length === 0);

function placeholderFor(prop: PropDef): string {
  if (prop.bind) return `From your profile (${prop.bind})`;
  if (prop.default !== undefined && prop.default !== null && typeof prop.default !== "object") return String(prop.default);
  return "";
}

export function PropField({ prop, value, onChange }: { prop: PropDef; value: Value; onChange: (v: Value) => void }) {
  const label = prop.label || prop.name;
  const hint = prop.description || (prop.bind ? `Linked to ${prop.bind}. Fill this in only to override it here.` : undefined);
  switch (prop.type) {
    case "boolean":
      return (
        <label className="checkbox">
          <input type="checkbox" checked={Boolean(value ?? prop.default)} onChange={(e) => onChange(e.target.checked)} />
          {label}
        </label>
      );
    case "text":
      return (
        <Field label={label} hint={hint}>
          {(id) => <Textarea id={id} value={(value as string) ?? ""} placeholder={placeholderFor(prop)} onChange={(e) => onChange(e.target.value || undefined)} />}
        </Field>
      );
    case "number":
      return (
        <Field label={label} hint={hint}>
          {(id) => <Input id={id} type="number" value={(value as number) ?? ""} placeholder={placeholderFor(prop)} onChange={(e) => onChange(e.target.value === "" ? undefined : Number(e.target.value))} />}
        </Field>
      );
    case "color":
      return (
        <Field label={label} hint={hint}>
          {(id) => (
            <div className="color-field">
              <input type="color" aria-label={`${label} picker`} value={(value as string) || "#7c5cff"} onChange={(e) => onChange(e.target.value)} />
              <Input id={id} value={(value as string) ?? ""} placeholder={placeholderFor(prop)} onChange={(e) => onChange(e.target.value || undefined)} />
            </div>
          )}
        </Field>
      );
    case "stringList":
      return (
        <Field label={label} hint={hint ?? "Separate with commas"}>
          {(id) => (
            <Input id={id} value={Array.isArray(value) ? (value as string[]).join(", ") : ""} placeholder={placeholderFor(prop)}
              onChange={(e) => onChange(e.target.value ? e.target.value.split(",").map((s) => s.trim()).filter(Boolean) : undefined)} />
          )}
        </Field>
      );
    case "image":
      return <ImageField label={label} hint={hint} value={value as string | undefined} placeholder={placeholderFor(prop)}
        onChange={(v) => onChange(v)} />;
    case "list":
      return <ListField prop={prop} value={value as Values[] | undefined} onChange={onChange} />;
    case "object":
      return <JsonField label={label} hint={hint} value={value} onChange={onChange} />;
    default:
      return (
        <Field label={label} hint={hint}>
          {(id) => (
            <Input id={id} type={prop.type === "url" ? "url" : "text"} value={(value as string) ?? ""}
              placeholder={placeholderFor(prop)} onChange={(e) => onChange(e.target.value || undefined)} />
          )}
        </Field>
      );
  }
}

function JsonField({ label, hint, value, onChange }: { label: string; hint?: string; value: Value; onChange: (v: Value) => void }) {
  return (
    <Field label={label} hint={hint ?? "JSON"}>
      {(id) => (
        <Textarea id={id} code defaultValue={value === undefined ? "" : JSON.stringify(value, null, 2)} style={{ minHeight: 120 }}
          onBlur={(e) => {
            try {
              onChange(e.target.value.trim() ? JSON.parse(e.target.value) : undefined);
            } catch {
              /* keep the text until it parses */
            }
          }} />
      )}
    </Field>
  );
}

/** A list of items; each item gets the fields from prop.fields, or raw JSON when the schema has none. */
function ListField({ prop, value, onChange }: { prop: PropDef; value: Values[] | undefined; onChange: (v: Value) => void }) {
  const label = prop.label || prop.name;
  if (!prop.fields?.length) return <JsonField label={label} hint={prop.bind ? `Linked to ${prop.bind}` : undefined} value={value} onChange={onChange} />;
  const items = value ?? [];
  const set = (i: number, next: Values) => onChange(items.map((it, j) => (j === i ? next : it)));
  return (
    <ListEditor
      label={label}
      hint={prop.bind && isEmpty(value) ? `Using your profile's ${prop.bind}. Add items to override it here.` : undefined}
      items={items}
      onChange={(next) => onChange(next.length ? next : undefined)}
      newItem={(): Values => ({})}
      render={(item, i) =>
        prop.fields!.map((f) => (
          <PropField key={f.name} prop={{ ...f, bind: undefined }} value={item[f.name]} onChange={(v) => set(i, { ...item, [f.name]: v })} />
        ))
      }
    />
  );
}

/** Generic list editor: add, remove and move items. */
export function ListEditor<T>({ label, hint, items, onChange, newItem, render, itemLabel }: {
  label: string;
  hint?: string;
  items: T[];
  onChange: (items: T[]) => void;
  newItem: () => T;
  render: (item: T, index: number) => React.ReactNode;
  itemLabel?: (item: T, index: number) => string;
}) {
  const move = (i: number, d: number) => {
    const next = [...items];
    const [it] = next.splice(i, 1);
    next.splice(i + d, 0, it);
    onChange(next);
  };
  return (
    <fieldset className="stack stack--sm" style={{ border: 0, padding: 0, margin: 0 }}>
      <legend className="field__label" style={{ marginBottom: "0.4rem" }}>{label}</legend>
      {hint && <span className="field__hint">{hint}</span>}
      {items.map((item, i) => (
        <div className="list-editor__item" key={i}>
          <div className="row row--between">
            <strong style={{ fontSize: "0.85rem" }}>{itemLabel ? itemLabel(item, i) : `Item ${i + 1}`}</strong>
            <div className="row" style={{ gap: "0.2rem" }}>
              <Button type="button" variant="ghost" size="sm" className="btn--icon" disabled={i === 0} onClick={() => move(i, -1)} aria-label="Move up">↑</Button>
              <Button type="button" variant="ghost" size="sm" className="btn--icon" disabled={i === items.length - 1} onClick={() => move(i, 1)} aria-label="Move down">↓</Button>
              <Button type="button" variant="ghost" size="sm" onClick={() => onChange(items.filter((_, j) => j !== i))}>Remove</Button>
            </div>
          </div>
          {render(item, i)}
        </div>
      ))}
      <Button type="button" size="sm" onClick={() => onChange([...items, newItem()])} style={{ justifySelf: "start" }}>+ Add</Button>
    </fieldset>
  );
}

export function PropsForm({ props, values, onChange }: { props: PropDef[]; values: Values; onChange: (v: Values) => void }) {
  if (!props.length) return <p className="faint">This component has no settings.</p>;
  return (
    <div className="stack">
      {props.map((p) => (
        <PropField key={p.name} prop={p} value={values[p.name]}
          onChange={(v) => {
            const next = { ...values };
            if (isEmpty(v)) delete next[p.name];
            else next[p.name] = v;
            onChange(next);
          }} />
      ))}
    </div>
  );
}
