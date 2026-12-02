import { lazy, Suspense, useState } from "react";
import CitizenForm from "./components/CitizenForm";
const Dashboard = lazy(() => import("./components/Dashboard"));

export default function App() {
  const [view, setView] = useState("citizen");
  return (
    <div>
      <nav className="app-nav" aria-label="Main navigation">
        <strong className="brand">Civic Digital Twin</strong>
        <div className="nav-actions">
          <button className={view === "citizen" ? "nav-button active" : "nav-button"} aria-current={view === "citizen" ? "page" : undefined} onClick={() => setView("citizen")}>Citizen</button>
          <button className={view === "officer" ? "nav-button active" : "nav-button"} aria-current={view === "officer" ? "page" : undefined} onClick={() => setView("officer")}>Officer dashboard</button>
        </div>
      </nav>
      {view === "citizen" ? <CitizenForm /> : <Suspense fallback={<p className="loading-screen">Loading operations dashboard…</p>}><Dashboard /></Suspense>}
    </div>
  );
}
