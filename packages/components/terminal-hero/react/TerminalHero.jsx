import "./TerminalHero.css";

/**
 * A hero that reads like a terminal session. Every line is real text in the page (good for search engines);
 * the typing is pure CSS, so it costs no JavaScript and stops when motion is off.
 */
export default function TerminalHero({ name = "Your Name", label = "", summary = "", location = "", user = "guest", links = [] }) {
  const host = (name.split(" ")[0] || "home").toLowerCase();
  const steps = [
    { cmd: "whoami", out: <h1 className="dfth__name">{name}</h1> },
    label && { cmd: "cat role.txt", out: <p className="dfth__out">{label}{location && <span className="dfth__muted"> · {location}</span>}</p> },
    summary && { cmd: "cat about.md", out: <p className="dfth__out dfth__muted">{summary}</p> },
    links.length > 0 && {
      cmd: "ls links/",
      out: (
        <ul className="dfth__links">
          {links.map((l) => <li key={l.url}><a href={l.url} target="_blank" rel="noreferrer noopener">{(l.network || "link").toLowerCase()}</a></li>)}
        </ul>
      ),
    },
  ].filter(Boolean);

  return (
    <header className="dfth">
      <div className="dfth__window">
        <div className="dfth__bar" aria-hidden="true">
          <span className="dfth__dot" /><span className="dfth__dot" /><span className="dfth__dot" />
          <span className="dfth__title">{user}@{host}: ~</span>
        </div>
        <div className="dfth__body">
          {steps.map((s, i) => (
            <div className="dfth__step" key={s.cmd} style={{ "--d": i * 1.4, "--n": s.cmd.length }}>
              <span className="dfth__prompt" aria-hidden="true">$ </span>
              <span className="dfth__cmd">{s.cmd}</span>
              {s.out}
            </div>
          ))}
          <div className="dfth__step" style={{ "--d": steps.length * 1.4, "--n": 0 }} aria-hidden="true">
            <span className="dfth__prompt">$ </span><span className="dfth__cursor" />
          </div>
        </div>
      </div>
    </header>
  );
}
