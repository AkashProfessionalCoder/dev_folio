import { useEffect, useRef, useState } from "react";
import "./AboutSplit.css";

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
    }, { threshold: 0.2 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return [ref, inView];
}

/** Your story next to a photo, with a few quick facts. */
export default function AboutSplit({ title = "About me", summary = "", image = "", name = "", facts = [] }) {
  const [ref, inView] = useInView();
  return (
    <section ref={ref} className={`dfab${inView ? " dfab--in" : ""}`} aria-labelledby="dfab-title">
      <div className="dfab__wrap">
        <div>
          <p className="dfab__kicker">About</p>
          <h2 className="dfab__title" id="dfab-title">{title}</h2>
          {summary && <p className="dfab__text">{summary}</p>}
          {facts.length > 0 && (
            <dl className="dfab__facts">
              {facts.map((fact) => (
                <div className="dfab__fact" key={fact.label}>
                  <dt>{fact.label}</dt>
                  <dd>{fact.value}</dd>
                </div>
              ))}
            </dl>
          )}
        </div>
        <div className="dfab__media">
          {image ? (
            <img className="dfab__img" src={image} alt={name ? `Portrait of ${name}` : "Portrait"} loading="lazy" />
          ) : (
            <div className="dfab__placeholder" aria-hidden="true">{(name || "?").charAt(0)}</div>
          )}
        </div>
      </div>
    </section>
  );
}
