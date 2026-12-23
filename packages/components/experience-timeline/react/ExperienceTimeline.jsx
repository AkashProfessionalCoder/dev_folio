import { useEffect, useRef, useState } from "react";
import { formatRange } from "./dates.js";
import "./ExperienceTimeline.css";

/** Roles on a timeline. The line fills as the reader scrolls through the section. */
export default function ExperienceTimeline({ title = "Experience", work = [] }) {
  const listRef = useRef(null);
  const [progress, setProgress] = useState(0);
  const [shown, setShown] = useState(() => new Set());

  useEffect(() => {
    const list = listRef.current;
    if (!list) return undefined;
    let frame = 0;
    const update = () => {
      frame = 0;
      const rect = list.getBoundingClientRect();
      const viewport = window.innerHeight;
      const p = (viewport * 0.6 - rect.top) / rect.height;
      setProgress(Math.min(1, Math.max(0, p)));
    };
    const onScroll = () => { if (!frame) frame = requestAnimationFrame(update); };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);

    let io;
    if ("IntersectionObserver" in window) {
      io = new IntersectionObserver((entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) setShown((prev) => new Set(prev).add(e.target.dataset.index));
        });
      }, { threshold: 0.25 });
      list.querySelectorAll("[data-index]").forEach((el) => io.observe(el));
    } else {
      setShown(new Set(work.map((_, i) => String(i))));
    }
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      cancelAnimationFrame(frame);
      io?.disconnect();
    };
  }, [work]);

  return (
    <section className="dfet" aria-labelledby="dfet-title">
      <div className="dfet__wrap">
        <h2 className="dfet__title" id="dfet-title">{title}</h2>
        <ol className="dfet__list" ref={listRef}>
          <span className="dfet__progress" style={{ "--p": progress }} aria-hidden="true" />
          {work.map((job, i) => (
            <li key={`${job.name}-${i}`} data-index={i} className={`dfet__item${shown.has(String(i)) ? " dfet__item--in" : ""}`}>
              <span className="dfet__when">{formatRange(job.startDate, job.endDate)}</span>
              <h3 className="dfet__role">{job.position}</h3>
              {job.url ? (
                <a className="dfet__org" href={job.url} target="_blank" rel="noreferrer noopener">{job.name}</a>
              ) : (
                <span className="dfet__org">{job.name}</span>
              )}
              {job.summary && <p className="dfet__summary">{job.summary}</p>}
              {job.highlights?.length > 0 && (
                <ul className="dfet__highlights">
                  {job.highlights.map((h) => <li key={h}>{h}</li>)}
                </ul>
              )}
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
