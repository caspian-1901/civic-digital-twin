import { lazy, Suspense, useState } from "react";
import CitizenForm from "./components/CitizenForm";
const Dashboard = lazy(() => import("./components/Dashboard"));

export default function App() {
  const [view, setView] = useState("citizen");
  return (
    <div className="app-shell">
      <nav className="app-nav" aria-label="Main navigation">
        <div className="brand-lockup">
          <span className="brand-mark" aria-hidden="true"><span /><span /><span /></span>
          <span className="brand-copy"><strong>Civic Twin</strong><small>Mumbai · City operations</small></span>
        </div>
        <div className="nav-actions">
          <button className={view === "citizen" ? "nav-button active" : "nav-button"} aria-current={view === "citizen" ? "page" : undefined} onClick={() => setView("citizen")}>
            <span className="nav-glyph citizen-glyph" aria-hidden="true" />Citizen portal
          </button>
          <button className={view === "officer" ? "nav-button active" : "nav-button"} aria-current={view === "officer" ? "page" : undefined} onClick={() => setView("officer")}>
            <span className="nav-glyph ops-glyph" aria-hidden="true" />Operations
          </button>
        </div>
        <div className="header-meta"><span className="header-dot" />CITY SYSTEM</div>
      </nav>
      {view === "citizen" ? <CitizenForm /> : <Suspense fallback={<p className="loading-screen">Loading operations dashboard…</p>}><Dashboard /></Suspense>}
    </div>
  );
}
