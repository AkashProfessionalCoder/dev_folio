import "./EducationList.css";

const years = (start, end) => [start?.slice(0, 4), end?.slice(0, 4)].filter(Boolean).join(" – ");

/** Degrees as cards, certificates as pills. Either list may be empty. */
export default function EducationList({ title = "Education", education = [], certificates = [] }) {
  if (!education.length && !certificates.length) return null;
  return (
    <section className="dfel" aria-labelledby="dfel-title">
      <div className="dfel__wrap">
        <h2 className="dfel__title" id="dfel-title">{title}</h2>
        {education.length > 0 && (
          <ul className="dfel__grid">
            {education.map((e, i) => (
              <li key={`${e.institution}-${i}`}>
                <article className="dfel__card">
                  <span className="dfel__when">{years(e.startDate, e.endDate)}</span>
                  <h3 className="dfel__degree">{[e.studyType, e.area].filter(Boolean).join(", ")}</h3>
                  <p className="dfel__school">{e.url ? <a href={e.url} target="_blank" rel="noreferrer noopener">{e.institution}</a> : e.institution}</p>
                </article>
              </li>
            ))}
          </ul>
        )}
        {certificates.length > 0 && (
          <>
            <h3 className="dfel__certs-title">Certificates</h3>
            <ul className="dfel__certs">
              {certificates.map((c) => (
                <li className="dfel__cert" key={c.name}>
                  {c.url ? <a href={c.url} target="_blank" rel="noreferrer noopener">{c.name}</a> : c.name}
                  <span>{[c.issuer, c.date?.slice(0, 4)].filter(Boolean).join(" · ")}</span>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </section>
  );
}
