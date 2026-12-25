import { useEffect, useRef, useState } from "react";
import "./ProjectGrid.css";

function useInView() {
  const ref = useRef(null);
  const [inView, setInView] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el || !("IntersectionObserver" in window)) return setInView(true);
    const io = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        setInView(true);
        io.disconnect();
      }
    }, { threshold: 0.1 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return [ref, inView];
}

/** Tilt the card toward the pointer and move the light with it. */
function tilt(event) {
  const card = event.currentTarget;
  const rect = card.getBoundingClientRect();
  const x = (event.clientX - rect.left) / rect.width;
  const y = (event.clientY - rect.top) / rect.height;
  const strength = Number(getComputedStyle(card).getPropertyValue("--df-motion") || 1) * 8;
  card.style.setProperty("--ry", `${(x - 0.5) * strength}deg`);
  card.style.setProperty("--rx", `${(0.5 - y) * strength}deg`);
  card.style.setProperty("--mx", `${x * 100}%`);
  card.style.setProperty("--my", `${y * 100}%`);
}

function reset(event) {
  event.currentTarget.style.setProperty("--rx", "0deg");
  event.currentTarget.style.setProperty("--ry", "0deg");
}

export default function ProjectGrid({ title = "Selected work", intro = "", projects = [] }) {
  const [ref, inView] = useInView();
  return (
    <section ref={ref} className={`dfpg${inView ? " dfpg--in" : ""}`} aria-labelledby="dfpg-title">
      <div className="dfpg__wrap">
        <div className="dfpg__head">
          <h2 className="dfpg__title" id="dfpg-title">{title}</h2>
          {intro && <p className="dfpg__intro">{intro}</p>}
        </div>
        {projects.length === 0 ? (
          <p className="dfpg__empty">Projects you add to your profile show up here.</p>
        ) : (
          <ul className="dfpg__grid">
            {projects.map((project, i) => (
              <li className="dfpg__item" key={project.name || i} style={{ "--i": i }}>
                <article className="dfpg__card" onPointerMove={tilt} onPointerLeave={reset}>
                  <div className="dfpg__media">
                    {project.image ? (
                      <img src={project.image} alt="" loading="lazy" />
                    ) : (
                      <span className="dfpg__monogram" aria-hidden="true">{(project.name || "?").slice(0, 2)}</span>
                    )}
                  </div>
                  <div className="dfpg__body">
                    <h3 className="dfpg__name">
                      {project.url ? (
                        <a href={project.url} target="_blank" rel="noreferrer noopener">{project.name}</a>
                      ) : (
                        project.name
                      )}
                    </h3>
                    {project.description && <p className="dfpg__desc">{project.description}</p>}
                    {project.keywords?.length > 0 && (
                      <ul className="dfpg__tags" aria-label="Technologies">
                        {project.keywords.map((k) => <li className="dfpg__tag" key={k}>{k}</li>)}
                      </ul>
                    )}
                  </div>
                  {project.url && <span className="dfpg__arrow" aria-hidden="true">→</span>}
                </article>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
