import { lazy, Suspense, useEffect, useState } from "react";
import CitizenForm from "./components/CitizenForm";
import ControllerSignIn from "./components/ControllerSignIn";
const Dashboard = lazy(() => import("./components/Dashboard"));

export default function App() {
  const [view, setView] = useState("citizen");
  const [session, setSession] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem("civic-controller-session") || "null"); }
    catch { return null; }
  });

  useEffect(() => {
    function handleExpiredSession() {
      sessionStorage.removeItem("civic-controller-session");
      setSession(null);
      setView("signin");
    }
    window.addEventListener("civic-auth-expired", handleExpiredSession);
    return () => window.removeEventListener("civic-auth-expired", handleExpiredSession);
  }, []);

  function handleSignedIn(nextSession) {
    sessionStorage.setItem("civic-controller-session", JSON.stringify(nextSession));
    setSession(nextSession);
    setView("officer");
  }

  function signOut() {
    sessionStorage.removeItem("civic-controller-session");
    setSession(null);
    setView("citizen");
  }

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
          <button className={view === "officer" || view === "signin" ? "nav-button active" : "nav-button"} aria-current={view === "officer" || view === "signin" ? "page" : undefined} onClick={() => setView(session?.access_token && session?.user?.role === "controller" ? "officer" : "signin")}>
            <span className="nav-glyph ops-glyph" aria-hidden="true" />{session?.user?.role === "controller" ? "Operations" : "Controller sign in"}
          </button>
        </div>
        <div className="header-meta">{view === "officer" && session?.user?.role === "controller" ? <button className="sign-out-button" onClick={signOut}>Sign out</button> : <><span className="header-dot" />CITY SYSTEM</>}</div>
      </nav>
      {view === "citizen" && <CitizenForm />}
      {view === "signin" && <ControllerSignIn onSignedIn={handleSignedIn} onCancel={() => setView("citizen")} />}
      {view === "officer" && session?.access_token && session?.user?.role === "controller"
        ? <Suspense fallback={<p className="loading-screen">Loading operations dashboard…</p>}><Dashboard accessToken={session.access_token} /></Suspense>
        : view === "officer" ? <ControllerSignIn onSignedIn={handleSignedIn} onCancel={() => setView("citizen")} /> : null}
    </div>
  );
}
