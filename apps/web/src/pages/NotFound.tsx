import { Link } from "react-router-dom";
import { usePageMeta } from "@/lib/hooks";

export default function NotFound() {
  usePageMeta("Page not found");
  return (
    <div className="container container--narrow center" style={{ textAlign: "center" }}>
      <div>
        <h1>That page doesn't exist</h1>
        <p className="muted">The link may be old, or the item may be private.</p>
        <Link className="btn btn--primary" to="/">Go to the home page</Link>
      </div>
    </div>
  );
}
