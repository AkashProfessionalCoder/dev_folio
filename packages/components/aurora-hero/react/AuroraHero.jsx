import { useEffect, useState } from "react";
import "./AuroraHero.css";

/**
 * Full-screen intro with an animated aurora background.
 * All props are optional; empty ones are simply not rendered.
 */
export default function AuroraHero({
  name = "Your Name",
  label = "",
  summary = "",
  image = "",
  location = "",
  ctaLabel = "See my work",
  ctaHref = "#projects",
  links = [],
}) {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const id = requestAnimationFrame(() => setReady(true));
    return () => cancelAnimationFrame(id);
  }, []);

  return (
    <header className={`dfah${ready ? " dfah--ready" : ""}`}>
      <div className="dfah__sky" aria-hidden="true">
        <span className="dfah__blob dfah__blob--a" />
        <span className="dfah__blob dfah__blob--b" />
        <span className="dfah__blob dfah__blob--c" />
      </div>
      <div className="dfah__grain" aria-hidden="true" />
      <div className="dfah__inner">
        {image && <img className="dfah__avatar dfah__reveal" style={{ "--i": 0 }} src={image} alt={name} width="96" height="96" />}
        {location && (
          <p className="dfah__eyebrow dfah__reveal" style={{ "--i": 1 }}>
            <span className="dfah__dot" aria-hidden="true" /> Based in {location}
          </p>
        )}
        <h1 className="dfah__name dfah__reveal" style={{ "--i": 2 }}>
          <span>{name}</span>
        </h1>
        {label && <p className="dfah__label dfah__reveal" style={{ "--i": 3 }}>{label}</p>}
        {summary && <p className="dfah__summary dfah__reveal" style={{ "--i": 4 }}>{summary}</p>}
        <div className="dfah__actions dfah__reveal" style={{ "--i": 5 }}>
          {ctaLabel && (
            <a className="dfah__btn dfah__btn--primary" href={ctaHref}>
              {ctaLabel} <span aria-hidden="true">→</span>
            </a>
          )}
          {links.slice(0, 3).map((link) => (
            <a key={link.url} className="dfah__btn dfah__btn--ghost" href={link.url} target="_blank" rel="noreferrer noopener">
              {link.network || link.label || "Link"}
            </a>
          ))}
        </div>
      </div>
      <span className="dfah__scroll" aria-hidden="true" />
    </header>
  );
}
