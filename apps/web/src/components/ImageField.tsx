/**
 * An image value: paste a URL or upload a file.
 *
 * Uploads become `asset://<id>` references. Previews load them from the API and
 * exports copy the file into the generated site, so nothing needs hosting elsewhere.
 */
import { useRef, useState } from "react";
import { api, ApiError, imageSrc } from "@/lib/api";
import { linkProblem } from "@/lib/validate";
import { Button, Field, Input } from "./ui";

const ACCEPT = "image/png,image/jpeg,image/webp,image/gif,image/avif";
const MAX_BYTES = 2_000_000;

export function ImageField({ label, hint, value, onChange, placeholder }: {
  label: string;
  hint?: string;
  value: string | undefined;
  onChange: (value: string | undefined) => void;
  placeholder?: string;
}) {
  const fileInput = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const src = imageSrc(value);
  const isUpload = value?.startsWith("asset://") ?? false;

  async function pick(file: File | undefined) {
    if (!file) return;
    setError(null);
    // Checked again on the server; this just saves a round trip for an obvious miss.
    if (file.size > MAX_BYTES) return setError("Images can be up to 2 MB. Try a smaller or compressed file.");
    setBusy(true);
    try {
      const asset = await api.uploadAsset(file);
      onChange(asset.ref);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "The upload didn't go through. Try again.");
    } finally {
      setBusy(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  }

  return (
    <Field label={label} hint={hint ?? "Paste a link or upload a file. Uploads are copied into your exported site."} error={error ?? linkProblem(value)}>
      {(id) => (
        <div className="image-field">
          {src && <img className="image-field__thumb" src={src} alt="" width={44} height={44} loading="lazy" />}
          <Input id={id} type="text" inputMode="url" value={isUpload ? "Uploaded image" : value ?? ""} readOnly={isUpload}
            placeholder={placeholder ?? "https://…"} onChange={(e) => onChange(e.target.value || undefined)} />
          <input ref={fileInput} type="file" accept={ACCEPT} hidden onChange={(e) => pick(e.target.files?.[0])}
            aria-label={`Upload ${label.toLowerCase()}`} />
          <Button size="sm" type="button" loading={busy} onClick={() => fileInput.current?.click()}>Upload</Button>
          {value && <Button size="sm" variant="ghost" type="button" onClick={() => onChange(undefined)} aria-label={`Remove ${label.toLowerCase()}`}>Remove</Button>}
        </div>
      )}
    </Field>
  );
}
