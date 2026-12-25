/** Publish numbered releases, connect a GitHub repository, download code. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { Badge, Button, ErrorNote, Field, Input, Select } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import type { Overrides, Portfolio, Target } from "@/lib/types";
import { TARGETS } from "../Dashboard";

export function PublishPanel({ portfolio, revision = 0, saving = false }: {
  portfolio: Portfolio;
  overrides: Overrides;
  onOverridesChange: (o: Overrides) => void;
  /** Goes up after every saved edit, so the "anything to publish?" check runs again. */
  revision?: number;
  /** An edit is still being saved; publishing now would miss it. */
  saving?: boolean;
}) {
  const qc = useQueryClient();
  const releases = useQuery({ queryKey: ["releases", portfolio.id], queryFn: () => api.releases(portfolio.id) });
  const status = useQuery({
    queryKey: ["publish-status", portfolio.id, revision, portfolio.target, portfolio.template_version],
    queryFn: () => api.publishStatus(portfolio.id),
  });
  const unchanged = status.data?.changed === false;
  const [notes, setNotes] = useState("");
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["releases", portfolio.id] });
    qc.invalidateQueries({ queryKey: ["publish-status", portfolio.id] });
    qc.invalidateQueries({ queryKey: ["portfolio", portfolio.id] });
  };
  const publish = useMutation({ mutationFn: () => api.publish(portfolio.id, notes), onSuccess: () => { setNotes(""); refresh(); } });
  const redeploy = useMutation({ mutationFn: (n: number) => api.redeploy(portfolio.id, n), onSuccess: refresh });
  const rollback = useMutation({ mutationFn: (n: number) => api.rollback(portfolio.id, n), onSuccess: refresh });
  const [confirmRollback, setConfirmRollback] = useState<number | null>(null);
  const setTarget = useMutation({ mutationFn: (t: Target) => api.updatePortfolio(portfolio.id, { target: t }), onSuccess: refresh });
  const dt = portfolio.deploy_target;

  return (
    <div className="stack">
      <Field label="Code to generate" hint={TARGETS.find((t) => t.value === portfolio.target)?.hint}>
        {(id) => (
          <Select id={id} value={portfolio.target} onChange={(e) => setTarget.mutate(e.target.value as Target)}>
            {TARGETS.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
          </Select>
        )}
      </Field>
      <ErrorNote error={setTarget.error} />

      <section className="card card--pad stack stack--sm" aria-labelledby="pub-h">
        <h2 id="pub-h" style={{ fontSize: "1rem", margin: 0 }}>
          {unchanged && !saving ? `v${status.data?.latest_release} is up to date` : `Publish v${(portfolio.latest_release ?? 0) + 1}`}
        </h2>
        <p className="faint" style={{ margin: 0, fontSize: "0.85rem" }}>
          {dt ? `Commits to ${dt.repo_owner}/${dt.repo_name} (${dt.branch}); GitHub Pages then deploys it.` : "Saves a release you can download. Connect GitHub below to deploy automatically."}
        </p>
        {unchanged && !saving ? (
          <p className="alert" role="status" style={{ margin: 0, fontSize: "0.88rem" }}>
            Nothing has changed since v{status.data?.latest_release}. Edit your profile, sections or design to publish a new version.
            {dt ? " To push the same version to GitHub again, use Push again under Releases." : ""}
          </p>
        ) : (
          <Input aria-label="Release notes" placeholder="What changed? (optional)" value={notes} onChange={(e) => setNotes(e.target.value)} />
        )}
        <Button variant="primary" onClick={() => publish.mutate()} loading={publish.isPending}
          disabled={saving || unchanged || status.isLoading}>
          {saving ? "Saving your edits…" : "Publish"}
        </Button>
        {!(unchanged && publish.error instanceof ApiError && publish.error.status === 409) && <ErrorNote error={publish.error} />}
        {publish.data?.deploy_status === "failed" && <div className="alert alert--error">Saved as v{publish.data.number}, but the push failed: {publish.data.deploy_error}</div>}
        {publish.data?.deploy_status === "pushed" && <div className="alert alert--ok">v{publish.data.number} is on GitHub. The site updates in a minute or two.</div>}
      </section>

      <GitHubConnect portfolio={portfolio} onSaved={refresh} />

      <section aria-labelledby="rel-h">
        <h2 id="rel-h" style={{ fontSize: "1rem" }}>Releases</h2>
        <a className="btn btn--sm" href={api.exportUrl(portfolio.id, undefined, portfolio.target)}>Download the current draft</a>
        {releases.data?.length ? (
          <div style={{ marginTop: "0.5rem" }}>
            {releases.data.map((r, i) => (
              <div className="release" key={r.id}>
                <div className="row row--between">
                  <strong>v{r.number}</strong>
                  <span className="row" style={{ gap: "0.35rem" }}>
                    {r.deploy_status === "pushed" && <Badge tone="green">On GitHub</Badge>}
                    {r.deploy_status === "failed" && <Badge tone="red">Push failed</Badge>}
                    <span className="faint" style={{ fontSize: "0.8rem" }}>{new Date(r.created_at).toLocaleString()}</span>
                  </span>
                </div>
                {r.notes && <span className="muted" style={{ fontSize: "0.88rem" }}>{r.notes}</span>}
                {r.deploy_error && <span className="field__error">{r.deploy_error}</span>}
                <div className="row" style={{ gap: "0.35rem" }}>
                  {TARGETS.map((t) => <a key={t.value} className="btn btn--sm btn--ghost" href={api.exportUrl(portfolio.id, r.number, t.value)}>{t.label} ZIP</a>)}
                  {dt && i === 0 && <Button size="sm" variant="ghost" onClick={() => redeploy.mutate(r.number)} loading={redeploy.isPending}>Push again</Button>}
                  {i > 0 && confirmRollback !== r.number && (
                    <Button size="sm" onClick={() => setConfirmRollback(r.number)}>Roll back to v{r.number}</Button>
                  )}
                </div>
                {confirmRollback === r.number && (
                  <div className="alert stack stack--sm" role="group" aria-label={`Roll back to v${r.number}`}>
                    <span style={{ fontSize: "0.88rem" }}>
                      This publishes v{r.number}'s content again as v{releases.data[0].number + 1}
                      {dt ? ` and pushes it to ${dt.repo_owner}/${dt.repo_name}` : ""}. Your draft stays as it is.
                    </span>
                    <div className="row">
                      <Button size="sm" variant="primary" loading={rollback.isPending}
                        onClick={() => rollback.mutate(r.number, { onSettled: () => setConfirmRollback(null) })}>Roll back</Button>
                      <Button size="sm" variant="ghost" onClick={() => setConfirmRollback(null)}>Cancel</Button>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        ) : <p className="faint" style={{ fontSize: "0.85rem" }}>No releases yet.</p>}
        <ErrorNote error={redeploy.error ?? rollback.error} />
      </section>
    </div>
  );
}

function GitHubConnect({ portfolio, onSaved }: { portfolio: Portfolio; onSaved: () => void }) {
  const dt = portfolio.deploy_target;
  const [editing, setEditing] = useState(!dt);
  const save = useMutation({
    mutationFn: (body: { repo_owner: string; repo_name: string; branch: string; token: string }) => api.setDeployTarget(portfolio.id, body),
    onSuccess: () => { setEditing(false); onSaved(); },
  });
  const remove = useMutation({ mutationFn: () => api.removeDeployTarget(portfolio.id), onSuccess: () => { setEditing(true); onSaved(); } });

  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    save.mutate({ repo_owner: String(f.get("owner")), repo_name: String(f.get("repo")), branch: String(f.get("branch") || "main"), token: String(f.get("token")) });
  }

  if (dt && !editing) {
    return (
      <section className="card card--pad stack stack--sm" aria-label="GitHub">
        <div className="row row--between">
          <strong>GitHub connected</strong>
          <Badge tone="green">{dt.repo_owner}/{dt.repo_name}</Badge>
        </div>
        <span className="faint" style={{ fontSize: "0.85rem" }}>Each publish commits to the {dt.branch} branch. Your token is stored encrypted and never shown again.</span>
        <div className="row">
          <Button size="sm" onClick={() => setEditing(true)}>Change</Button>
          <Button size="sm" variant="danger" onClick={() => remove.mutate()} loading={remove.isPending}>Disconnect</Button>
        </div>
      </section>
    );
  }
  return (
    <form className="card card--pad stack stack--sm" onSubmit={submit} aria-labelledby="gh-h">
      <h2 id="gh-h" style={{ fontSize: "1rem", margin: 0 }}>Deploy to your GitHub</h2>
      <ol className="muted" style={{ margin: 0, paddingLeft: "1.1rem", fontSize: "0.85rem" }}>
        <li>Create a repository, for example <code>yourname.github.io</code>.</li>
        <li>
          Create a <a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noreferrer">fine-grained token</a> for only that repository with
          read and write access to <strong>Contents</strong>, <strong>Workflows</strong> and <strong>Pages</strong>.
        </li>
        <li>Paste it below. Devfolio stores it encrypted and uses it only to publish.</li>
      </ol>
      <div className="row">
        <div className="grow"><Field label="Owner">{(id) => <Input id={id} name="owner" defaultValue={dt?.repo_owner} required />}</Field></div>
        <div className="grow"><Field label="Repository">{(id) => <Input id={id} name="repo" defaultValue={dt?.repo_name} required />}</Field></div>
      </div>
      <Field label="Branch">{(id) => <Input id={id} name="branch" defaultValue={dt?.branch ?? "main"} />}</Field>
      <Field label="Token">{(id) => <Input id={id} name="token" type="password" autoComplete="off" required minLength={20} />}</Field>
      <ErrorNote error={save.error} />
      <div className="row">
        <Button type="submit" variant="primary" loading={save.isPending}>Connect</Button>
        {dt && <Button type="button" variant="ghost" onClick={() => setEditing(false)}>Cancel</Button>}
      </div>
    </form>
  );
}
