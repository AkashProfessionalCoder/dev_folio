import "./BentoProjects.css";

function glow(event) {
  const rect = event.currentTarget.getBoundingClientRect();
  event.currentTarget.style.setProperty("--mx", `${event.clientX - rect.left}px`);
  event.currentTarget.style.setProperty("--my", `${event.clientY - rect.top}px`);
}

/** Projects in a bento grid. The first project is featured; the border light follows the cursor. */
export default function BentoProjects({ title = "Things I've built", intro = "", projects = [] }) {
  if (!projects.length) return null;
  return (
    <section className="dfbp" aria-labelledby="dfbp-title">
      <div className="dfbp__wrap">
        <h2 className="dfbp__title" id="dfbp-title">{title}</h2>
        {intro && <p className="dfbp__intro">{intro}</p>}
        <ul className="dfbp__grid">
          {projects.map((p, i) => (
            <li className="dfbp__item" key={p.name || i}>
              <article className="dfbp__card" onPointerMove={glow}>
                <div className="dfbp__inner">
                  {p.image && <img className="dfbp__img" src={p.image} alt="" loading="lazy" />}
                  <span className="dfbp__index" aria-hidden="true">{String(i + 1).padStart(2, "0")}</span>
                  <h3 className="dfbp__name">
                    {p.url ? <a href={p.url} target="_blank" rel="noreferrer noopener">{p.name} ↗</a> : p.name}
                  </h3>
                  {p.description && <p className="dfbp__desc">{p.description}</p>}
                  {p.keywords?.length > 0 && (
                    <ul className="dfbp__tags" aria-label="Technologies">{p.keywords.map((k) => <li key={k}>{k}</li>)}</ul>
                  )}
                </div>
              </article>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
