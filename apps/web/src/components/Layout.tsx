import { useQueryClient } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { Link, NavLink, Navigate, Outlet, useLocation, useNavigate } from "react-router-dom";
import { api } from "@/lib/api";
import { useMe } from "@/lib/hooks";
import { Spinner } from "./ui";

export function Logo() {
  return (
    <Link to="/" className="brand" aria-label="Devfolio home">
      <svg className="brand__mark" viewBox="0 0 64 64" aria-hidden="true">
        <defs>
          <linearGradient id="logo-g" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#8b6cff" />
            <stop offset="1" stopColor="#22d3ee" />
          </linearGradient>
        </defs>
        <rect width="64" height="64" rx="16" fill="url(#logo-g)" />
        <path d="M20 18h12a14 14 0 0 1 0 28H20z" fill="none" stroke="#fff" strokeWidth="6" strokeLinejoin="round" />
      </svg>
      Devfolio
    </Link>
  );
}

export function Layout({ bare = false }: { bare?: boolean }) {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const navigate = useNavigate();

  async function signOut() {
    await api.logout();
    qc.clear();
    navigate("/");
  }

  return (
    <>
      <a className="skip-link" href="#content">Skip to content</a>
      <header className="header">
        <Logo />
        <nav className="nav" aria-label="Main">
          <NavLink className="nav__link" to="/templates">Templates</NavLink>
          <NavLink className="nav__link" to="/components">Components</NavLink>
          <NavLink className="nav__link" to="/leaderboard">Leaderboard</NavLink>
          {me && <NavLink className="nav__link" to="/dashboard">My portfolios</NavLink>}
          {me?.role === "admin" && <NavLink className="nav__link" to="/moderation">Review</NavLink>}
        </nav>
        <div className="header__end">
          {me ? (
            <>
              <span className="faint" style={{ fontSize: "0.9rem" }}>@{me.username}</span>
              <button className="btn btn--ghost btn--sm" type="button" onClick={signOut}>Sign out</button>
            </>
          ) : (
            <>
              <Link className="btn btn--ghost btn--sm" to="/login">Sign in</Link>
              <Link className="btn btn--primary btn--sm" to="/register">Start free</Link>
            </>
          )}
        </div>
      </header>
      <main id="content">
        <Outlet />
      </main>
      {!bare && (
        <footer className="footer">
          <div className="footer__inner">
            <span>Devfolio is free and open source (MIT). Your site, your code, your repo.</span>
            <a href="https://github.com/AkashProfessionalCoder/dev_folio">GitHub</a>
          </div>
        </footer>
      )}
    </>
  );
}

/** Renders children only for signed-in users; sends others to sign in and back. */
export function RequireAuth({ children }: { children: ReactNode }) {
  const { data: me, isLoading } = useMe();
  const location = useLocation();
  if (isLoading) return <Spinner />;
  if (!me) return <Navigate to={`/login?next=${encodeURIComponent(location.pathname)}`} replace />;
  return <>{children}</>;
}
