import { useEffect, useRef, useState } from "react";
import "./StatsCounter.css";

const format = (n) => (Number.isInteger(n) ? n.toLocaleString() : n.toFixed(1));

/** Counts from 0 to the final value once the band is in view. Without JavaScript the final numbers show. */
function Counter({ value, run }) {
  const [shown, setShown] = useState(value);
  useEffect(() => {
    if (!run) return undefined;
    const motion = Number(getComputedStyle(document.documentElement).getPropertyValue("--df-motion") || 1);
    if (motion === 0 || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return undefined;
    const duration = 1400 / Math.max(motion, 0.4);
    let frame;
    const start = performance.now();
    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setShown(Number.isInteger(value) ? Math.round(value * eased) : value * eased);
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [run, value]);
  return format(shown);
}

export default function StatsCounter({ stats = [] }) {
  const ref = useRef(null);
  const [run, setRun] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el || !("IntersectionObserver" in window)) return undefined;
    const io = new IntersectionObserver(([e]) => {
      if (e.isIntersecting) {
        setRun(true);
        io.disconnect();
      }
    }, { threshold: 0.4 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  if (!stats.length) return null;
  return (
    <section className="dfsc" aria-label="Highlights">
      <ul className="dfsc__grid" ref={ref}>
        {stats.map((s) => (
          <li className="dfsc__item" key={s.label}>
            <span className="dfsc__value"><Counter value={Number(s.value) || 0} run={run} />{s.suffix}</span>
            <span className="dfsc__label">{s.label}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
