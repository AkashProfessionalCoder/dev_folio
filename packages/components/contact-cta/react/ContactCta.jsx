import { useState } from "react";
import "./ContactCta.css";

/** Closing call to action with a copy-email button. */
export default function ContactCta({ title = "Let's build something together", text = "", email = "", links = [] }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(email);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      window.location.href = `mailto:${email}`;
    }
  }

  return (
    <section className="dfcc" aria-labelledby="dfcc-title">
      <div className="dfcc__card">
        <h2 className="dfcc__title" id="dfcc-title">{title}</h2>
        {text && <p className="dfcc__text">{text}</p>}
        {email && (
          <div className="dfcc__actions">
            <a className="dfcc__btn dfcc__btn--primary" href={`mailto:${email}`}>Email me</a>
            <button className="dfcc__btn dfcc__btn--ghost" type="button" onClick={copy} aria-live="polite">
              {copied ? "Copied ✓" : email}
            </button>
          </div>
        )}
        {links.length > 0 && (
          <ul className="dfcc__links">
            {links.map((link) => (
              <li key={link.url}>
                <a href={link.url} target="_blank" rel="noreferrer noopener">{link.network || link.label || link.url}</a>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
