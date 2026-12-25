import "./FooterMinimal.css";

export default function FooterMinimal({ name = "", note = "", showCredit = true }) {
  const year = new Date().getFullYear();
  return (
    <footer className="dffm">
      <div className="dffm__wrap">
        <p>© {year} {name}{note ? ` · ${note}` : ""}</p>
        <p className="dffm__right">
          {showCredit && <a href="https://github.com/AkashProfessionalCoder/dev_folio">Built with Devfolio</a>}
          <a href="#main">Back to top ↑</a>
        </p>
      </div>
    </footer>
  );
}
