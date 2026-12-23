import "./SkillsMarquee.css";

/** Splits a list into two rows of roughly equal length. */
function rows(names) {
  const half = Math.ceil(names.length / 2);
  return [names.slice(0, half), names.slice(half)].filter((r) => r.length);
}

/** Skills that glide past. Each row is drawn twice so the loop is seamless; the copy is hidden from screen readers. */
export default function SkillsMarquee({ title = "Tools I work with", skills = [] }) {
  const names = skills.flatMap((s) => (s.keywords?.length ? s.keywords : [s.name])).filter(Boolean);
  if (!names.length) return null;
  return (
    <section className="dfsm" aria-labelledby="dfsm-title">
      <h2 className="dfsm__title" id="dfsm-title">{title}</h2>
      <p className="dfsm__sr">{names.join(", ")}</p>
      <div className="dfsm__track" aria-hidden="true">
        {rows(names).map((row, r) => (
          <div key={r} className={`dfsm__row${r % 2 ? " dfsm__row--reverse" : ""}`}>
            {row.map((n) => <span className="dfsm__chip" key={n}>{n}</span>)}
            {row.map((n) => <span className="dfsm__chip dfsm__dup" key={`dup-${n}`}>{n}</span>)}
          </div>
        ))}
      </div>
    </section>
  );
}
