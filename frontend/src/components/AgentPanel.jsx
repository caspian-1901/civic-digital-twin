import { useState } from "react";
import { generateAgentPlan, USE_MOCKS } from "../api";
import { mockGeneratePlan } from "../mocks";

export default function AgentPanel({ reports = [], accessToken }) {
  const [plan, setPlan] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function generate() {
    setLoading(true); setError("");
    try {
      const result = USE_MOCKS ? await mockGeneratePlan() : await generateAgentPlan({ reports }, accessToken);
      setPlan(result);
    } catch (err) { setError(err.message || "Could not generate a plan."); }
    finally { setLoading(false); }
  }

  return (
    <section className="agent-panel">
      <div className="agent-heading"><div><p className="eyebrow">DECISION SUPPORT</p><h2>Recommended actions</h2></div>
        <button className="primary-button compact" onClick={generate} disabled={loading}>{loading ? "Analysing…" : "Generate plan"}</button>
      </div>
      {!plan && !loading && <p className="muted-copy">Generate a prioritized action plan from open reports and city conditions.</p>}
      {error && <div role="alert" className="notice error">{error}</div>}
      {plan?.length === 0 && <p className="empty-state">The service returned no recommended actions.</p>}
      {plan?.map((action, index) => <article className="action-card" key={`${action.priority}-${action.ward}-${index}`}>
        <span className="priority-rank">{action.priority}</span><div><strong>{action.action}</strong><p className="action-meta">{action.ward} · {action.issue}</p><p className="action-why">{action.justification}</p></div>
      </article>)}
    </section>
  );
}
