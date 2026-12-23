import { useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Button, ErrorNote, Field, Input } from "@/components/ui";
import { api } from "@/lib/api";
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

  return (
    <div className="auth">
      <form className="card auth__card stack" onSubmit={submit}>
        <div>
          <h1 style={{ fontSize: "1.6rem" }}>Start building</h1>
          <p className="muted">Free forever. Your site ends up in your own repository.</p>
        </div>
        <Field label="Your name">{(id) => <Input id={id} name="display_name" autoComplete="name" required maxLength={120} />}</Field>
        <Field label="Username" hint="Shown on components you share.">
          {(id) => <Input id={id} name="username" autoComplete="username" required pattern="[A-Za-z0-9][A-Za-z0-9-]{1,38}" />}
        </Field>
        <Field label="Email">{(id) => <Input id={id} name="email" type="email" autoComplete="email" required />}</Field>
        <Field label="Password" hint="At least 10 characters.">
          {(id) => <Input id={id} name="password" type="password" autoComplete="new-password" minLength={10} required />}
        </Field>
        <ErrorNote error={error} />
        <Button variant="primary" size="lg" loading={busy} type="submit">Create account</Button>
        <p className="muted" style={{ margin: 0 }}>Have an account? <Link to="/login">Sign in</Link></p>
      </form>
    </div>
  );
}
