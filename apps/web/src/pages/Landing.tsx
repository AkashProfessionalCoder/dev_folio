import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { TemplateCard } from "@/components/Cards";
import { api } from "@/lib/api";
import { useMe, usePageMeta } from "@/lib/hooks";

const COMPARE = [
  { label: "Monthly fee", others: "$10 to $30 per site", us: "Free, forever" },
  { label: "Who owns the code", others: "The platform", us: "You: a normal React, Next.js or Vue project" },
  { label: "Where it's hosted", others: "Their servers, gone if you cancel", us: "Your GitHub Pages, or anywhere" },
  { label: "History", others: "Edits overwrite the live site", us: "Numbered releases you can roll back" },
  { label: "Design pool", others: "A fixed set of templates", us: "Community components that keep growing" },
];

export default function Landing() {
  usePageMeta("", "Free, open source portfolio builder. Pick community components, fill in one profile, and publish real code to your own GitHub Pages.");
  const { data: me } = useMe();
  const templates = useQuery({ queryKey: ["templates"], queryFn: api.templates });
  const board = useQuery({ queryKey: ["leaderboard", "week"], queryFn: () => api.leaderboard("week") });

  return (
    <>
      <section className="hero">
        <p className="hero__eyebrow"><span style={{ color: "var(--green)" }}>●</span> Free and open source · MIT</p>
        <h1 className="hero__title">Build a portfolio <em>you actually own</em></h1>
        <p className="hero__lead">
          Pick animated sections the community made, fill in one profile, and publish a real React, Next.js or Vue
          site to your own GitHub. No subscription, no lock-in, every version saved.
        </p>
        <div className="hero__actions">
          <Link className="btn btn--primary btn--lg" to={me ? "/dashboard" : "/register"}>{me ? "Open my portfolios" : "Start building, it's free"}</Link>
          <Link className="btn btn--lg" to="/templates">Browse templates</Link>
        </div>
        <div className="hero__proof">
          <span>✓ Real source code</span><span>✓ Deploys to GitHub Pages</span><span>✓ No AI or paid services needed</span><span>✓ Your site needs nothing from us after export</span>
        </div>
      </section>

      <div className="container" style={{ paddingTop: 0 }}>
        <section className="section" aria-labelledby="how">
          <div className="section__head">
            <h2 id="how">From profile to live site in three steps</h2>
            <p className="muted">Devfolio writes the code. You keep it.</p>
          </div>
          <ol className="steps" style={{ padding: 0 }}>
            <li className="card step" style={{ listStyle: "none" }}>
              <h3>Fill in one profile</h3>
              <p className="muted">Your name, work, projects and skills, in the open JSON Resume format. Every template reads from it, so switching designs keeps your content.</p>
            </li>
            <li className="card step" style={{ listStyle: "none" }}>
              <h3>Pick and tune a design</h3>
              <p className="muted">Start from a template, reorder sections, swap in community components, and change colors, fonts and motion with a live preview.</p>
            </li>
            <li className="card step" style={{ listStyle: "none" }}>
              <h3>Publish to your repo</h3>
              <p className="muted">Each publish is a numbered release committed to your GitHub repository, with a workflow that deploys it to GitHub Pages for free.</p>
            </li>
          </ol>
        </section>

        <section className="section" aria-labelledby="templates">
          <div className="page-head">
            <div>
              <h2 id="templates" style={{ marginBottom: "0.25rem" }}>Start from a template</h2>
              <p className="muted">Each one is a set of community components plus design tokens.</p>
            </div>
            <Link className="btn btn--ghost" to="/templates">All templates →</Link>
          </div>
          <div className="grid">
            {templates.data?.slice(0, 3).map((t) => <TemplateCard key={t.slug} template={t} />)}
            {templates.isLoading && [0, 1, 2].map((i) => <div key={i} className="skeleton" style={{ height: 270 }} />)}
          </div>
        </section>

        <section className="section" aria-labelledby="why">
          <div className="section__head">
            <h2 id="why">Why not a hosted site builder?</h2>
            <p className="muted">Hosted builders rent you a site. Devfolio hands you the code.</p>
          </div>
          <div className="card" style={{ overflowX: "auto" }}>
            <table className="table">
              <thead><tr><th scope="col"><span className="sr-only">Feature</span></th><th scope="col">Typical hosted builder</th><th scope="col">Devfolio</th></tr></thead>
              <tbody>
                {COMPARE.map((r) => (
                  <tr key={r.label}><th scope="row" style={{ textAlign: "left" }}>{r.label}</th><td className="muted"><span className="cross">✕</span> {r.others}</td><td><span className="check">✓</span> {r.us}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="section" aria-labelledby="community">
          <div className="page-head">
            <div>
              <h2 id="community" style={{ marginBottom: "0.25rem" }}>Made by the community</h2>
              <p className="muted">Components climb the weekly board when people ship them in real portfolios.</p>
            </div>
            <Link className="btn btn--ghost" to="/leaderboard">Full leaderboard →</Link>
          </div>
          {board.data?.entries.length ? (
            <ol className="card card--pad stack stack--sm" style={{ margin: 0, listStyle: "none" }}>
              {board.data.entries.slice(0, 5).map((e) => (
                <li key={e.slug} className="row row--between">
                  <Link to={`/components/${e.slug}`}><strong>#{e.rank} {e.name}</strong></Link>
                  <span className="faint">@{e.author.username} · {e.score} pts</span>
                </li>
              ))}
            </ol>
          ) : (
            <div className="empty">This week's board is still empty. Publish a portfolio or share a component to be the first on it.</div>
          )}
        </section>
      </div>
    </>
  );
}
