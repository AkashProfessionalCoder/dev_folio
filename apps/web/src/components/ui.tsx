/** Small UI primitives. Styling lives in styles/app.css; these only add structure and accessibility. */
import { type ButtonHTMLAttributes, type ChangeEvent, type FocusEvent, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, type TextareaHTMLAttributes, useId, useState } from "react";

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "ghost" | "danger" | "default";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
};

export function Button({ variant = "default", size = "md", loading, className = "", children, disabled, ...rest }: ButtonProps) {
  const cls = ["btn", variant !== "default" && `btn--${variant}`, size !== "md" && `btn--${size}`, className].filter(Boolean).join(" ");
  return (
    <button className={cls} disabled={disabled || loading} aria-busy={loading || undefined} {...rest}>
      {loading && <span className="spinner" style={{ width: 14, height: 14 }} aria-hidden="true" />}
      {children}
    </button>
  );
}

export function Field({ label, hint, error, children }: { label: string; hint?: ReactNode; error?: string | null; children: (id: string) => ReactNode }) {
  const id = useId();
  return (
    <div className="field">
      <label className="field__label" htmlFor={id}>{label}</label>
      {children(id)}
      {hint && <span className="field__hint">{hint}</span>}
      {error && <span className="field__error" role="alert">{error}</span>}
    </div>
  );
}

/**
 * While a field has focus, what the person typed is the source of truth.
 *
 * Controlled fields normally show the parent's value. If the parent normalizes it
 * (splitting "React, " into ["React"]) or re-renders with an older value while a save
 * or preview refresh is in flight, keystrokes vanish. So a focused field shows its own
 * draft and only reports changes; it takes the parent's value again on blur.
 */
function useDraft<E extends HTMLInputElement | HTMLTextAreaElement>(props: {
  value?: InputHTMLAttributes<E>["value"];
  onChange?: (e: ChangeEvent<E>) => void;
  onFocus?: (e: FocusEvent<E>) => void;
  onBlur?: (e: FocusEvent<E>) => void;
}) {
  const controlled = typeof props.value === "string" && props.onChange !== undefined;
  const [draft, setDraft] = useState<string | null>(null);
  if (!controlled) return {};
  return {
    value: draft ?? (props.value as string),
    onFocus: (e: FocusEvent<E>) => { setDraft(props.value as string); props.onFocus?.(e); },
    onChange: (e: ChangeEvent<E>) => { setDraft(e.target.value); props.onChange?.(e); },
    onBlur: (e: FocusEvent<E>) => { setDraft(null); props.onBlur?.(e); },
  };
}

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  const draft = useDraft<HTMLInputElement>(props);
  return <input className="input" {...props} {...draft} />;
}

export function Textarea({ code, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement> & { code?: boolean }) {
  const draft = useDraft<HTMLTextAreaElement>(props);
  return <textarea className={`textarea${code ? " textarea--code" : ""}`} spellCheck={code ? false : undefined} {...props} {...draft} />;
}
export const Select = (props: SelectHTMLAttributes<HTMLSelectElement>) => <select className="select" {...props} />;

export function Tabs<T extends string>({ value, onChange, options, label }: { value: T; onChange: (v: T) => void; options: { value: T; label: string }[]; label: string }) {
  return (
    // A segmented control: one pressed button per group (not ARIA tabs, which need linked panels).
    <div className="tabs" role="group" aria-label={label}>
      {options.map((o) => (
        <button key={o.value} type="button" aria-pressed={value === o.value} className="tabs__tab" onClick={() => onChange(o.value)}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

export const Spinner = ({ label = "Loading" }: { label?: string }) => (
  <div className="center" role="status">
    <span className="spinner" aria-hidden="true" />
    <span className="sr-only">{label}</span>
  </div>
);

export const Empty = ({ children }: { children: ReactNode }) => <div className="empty">{children}</div>;

export function ErrorNote({ error }: { error: unknown }) {
  if (!error) return null;
  const message = error instanceof Error ? error.message : String(error);
  return <div className="alert alert--error" role="alert" style={{ whiteSpace: "pre-line" }}>{message}</div>;
}

export function Badge({ tone, children }: { tone?: "accent" | "green" | "amber" | "red"; children: ReactNode }) {
  return <span className={`badge${tone ? ` badge--${tone}` : ""}`}>{children}</span>;
}

export const Toast = ({ message }: { message: string | null }) =>
  message ? <div className="toast" role="status" aria-live="polite">{message}</div> : null;
