import { useState } from "react";
import { signIn } from "../api";

export default function ControllerSignIn({ onSignedIn, onCancel }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const session = await signIn({ email, password });
      onSignedIn(session);
    } catch (err) {
      setError(err.message || "Could not sign in. Check your details and try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card" aria-labelledby="auth-title">
        <div className="auth-mark" aria-hidden="true">⌖</div>
        <p className="eyebrow">CITY OPERATIONS · MUMBAI</p>
        <h1 id="auth-title">Controller sign in</h1>
        <p className="auth-intro">Sign in with your authorized operations account to review and manage civic reports.</p>
        <form className="auth-form" onSubmit={handleSubmit}>
          <label htmlFor="controller-email">Work email</label>
          <input id="controller-email" type="email" autoComplete="username" value={email} onChange={(event) => setEmail(event.target.value)} required />
          <label htmlFor="controller-password">Password</label>
          <input id="controller-password" type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required />
          {error && <p className="auth-error" role="alert">{error}</p>}
          <button className="submit-report-button auth-submit" type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in to Operations"}<span aria-hidden="true">→</span></button>
        </form>
        <button className="auth-cancel" type="button" onClick={onCancel}>Back to citizen portal</button>
        <p className="auth-footnote">Access is limited to authorized city operations staff.</p>
      </section>
    </main>
  );
}
