import { useEffect, useState } from "react";
import "./GlassNav.css";

/** Sticky navigation that highlights the section in view. Links that start with "#" scroll in place. */
export default function GlassNav({ name = "Portfolio", items = [], resumeUrl = "" }) {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [active, setActive] = useState("");

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    const targets = items
      .map((item) => item.href?.startsWith("#") && document.querySelector(item.href))
      .filter(Boolean);
    if (!targets.length || !("IntersectionObserver" in window)) return undefined;
    const io = new IntersectionObserver(
      (entries) => entries.forEach((e) => e.isIntersecting && setActive(`#${e.target.id}`)),
      { rootMargin: "-45% 0px -50% 0px" },
    );
    targets.forEach((t) => io.observe(t));
    return () => io.disconnect();
  }, [items]);

  return (
    <nav className={`dfgn${scrolled ? " dfgn--scrolled" : ""}${open ? " dfgn--open" : ""}`} aria-label="Main">
      <a className="dfgn__brand" href="#main">{name}</a>
      <button className="dfgn__toggle" type="button" aria-expanded={open} aria-controls="dfgn-list" onClick={() => setOpen(!open)}>
        <span className="dfgn__bars" />
        <span style={{ position: "absolute", width: 1, height: 1, overflow: "hidden", clip: "rect(0 0 0 0)" }}>Menu</span>
      </button>
      <ul className="dfgn__list" id="dfgn-list">
        {items.map((item) => (
          <li key={item.href}>
            <a className="dfgn__link" href={item.href} aria-current={active === item.href} onClick={() => setOpen(false)}>
              {item.label}
            </a>
          </li>
        ))}
        {resumeUrl && (
          <li>
            <a className="dfgn__cta" href={resumeUrl} target="_blank" rel="noreferrer noopener">Résumé</a>
          </li>
        )}
      </ul>
    </nav>
  );
}
