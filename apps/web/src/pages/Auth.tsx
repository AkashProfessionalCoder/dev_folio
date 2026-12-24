import { useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Button, ErrorNote, Field, Input } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { usePageMeta } from "@/lib/hooks";

function useAfterAuth() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const next = params.get("next");
  return async () => {
    await qc.invalidateQueries({ queryKey: ["me"] });
    // Only same-site paths, so a crafted ?next= can't send people elsewhere.
    navigate(next && next.startsWith("/") && !next.startsWith("//") ? next : "/dashboard");
  };
}

export function Login() {
  usePageMeta("Sign in");
  const done = useAfterAuth();
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      await api.login({ email: String(form.get("email")), password: String(form.get("password")) });
      await done();
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth">
      <form className="card auth__card stack" onSubmit={submit}>
        <div>
          <h1 style={{ fontSize: "1.6rem" }}>Welcome back</h1>
          <p className="muted">Sign in to keep building.</p>
        </div>
        <Field label="Email">{(id) => <Input id={id} name="email" type="email" autoComplete="email" required />}</Field>
        <Field label="Password">{(id) => <Input id={id} name="password" type="password" autoComplete="current-password" required />}</Field>
        <ErrorNote error={error} />
        <Button variant="primary" size="lg" loading={busy} type="submit">Sign in</Button>
        <p className="muted" style={{ margin: 0 }}>New here? <Link to="/register">Create a free account</Link></p>
      </form>
    </div>
  );
}

export function Register() {
  usePageMeta("Create your account");
  const done = useAfterAuth();
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      await api.register({
        display_name: String(form.get("display_name")),
        username: String(form.get("username")),
        email: String(form.get("email")),
        password: String(form.get("password")),
      });
      await done();
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  const fields = error instanceof ApiError ? error.fields : {};
  const fieldError = (name: string) => fields[name] ?? null;
  return (
    <div className="auth">
      <form className="card auth__card stack" onSubmit={submit}>
        <div>
          <h1 style={{ fontSize: "1.6rem" }}>Start building</h1>
          <p className="muted">Free forever. Your site ends up in your own repository.</p>
        </div>
        <Field label="Your name" error={fieldError("display_name")}>{(id) => <Input id={id} name="display_name" autoComplete="name" required maxLength={120} />}</Field>
        <Field label="Username" hint="Letters, numbers and dashes. Shown on components you share." error={fieldError("username")}>
          {(id) => <Input id={id} name="username" autoComplete="username" required minLength={2} maxLength={39}
            pattern="[A-Za-z0-9][A-Za-z0-9\-]{1,38}" title="Letters, numbers and dashes, starting with a letter or number" />}
        </Field>
        <Field label="Email" error={fieldError("email")}>{(id) => <Input id={id} name="email" type="email" autoComplete="email" required />}</Field>
        <Field label="Password" hint="At least 10 characters." error={fieldError("password")}>
          {(id) => <Input id={id} name="password" type="password" autoComplete="new-password" minLength={10} required />}
        </Field>
        {Object.keys(fields).length === 0 && <ErrorNote error={error} />}
        <Button variant="primary" size="lg" loading={busy} type="submit">Create account</Button>
        <p className="muted" style={{ margin: 0 }}>Have an account? <Link to="/login">Sign in</Link></p>
      </form>
    </div>
  );
}
