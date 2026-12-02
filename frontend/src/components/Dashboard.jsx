import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from "react";
import AgentPanel from "./AgentPanel";
import { mockForecast, mockReports, mockResponseTimes } from "../mocks";
import { getForecast, getResponseTimes, listReports, resolveReport, USE_MOCKS } from "../api";

const CityMap = lazy(() => import("./CityMap"));
const ForecastChart = lazy(() => import("./ForecastChart"));

const order = { high: 0, medium: 1, low: 2 };
const dot = { high: "#b3543f", medium: "#c19a4b", low: "#6b8f7a" };

export default function Dashboard() {
  const [reports, setReports] = useState(USE_MOCKS ? mockReports : []);
  const [selected, setSelected] = useState(null);
  const [issueFilter, setIssueFilter] = useState("all");
  const [severityFilter, setSeverityFilter] = useState("all");
  const [forecast, setForecast] = useState(USE_MOCKS ? mockForecast : []);
  const [loading, setLoading] = useState(!USE_MOCKS);
  const [error, setError] = useState("");
  const [forecastError, setForecastError] = useState("");
  const [responseTimes, setResponseTimes] = useState(USE_MOCKS ? mockResponseTimes : []);
  const [statsError, setStatsError] = useState("");
  const [resolvingId, setResolvingId] = useState(null);

  const refresh = useCallback(async () => {
    if (USE_MOCKS) { setReports(mockReports); setError(""); return; }
    setLoading(true); setError("");
    try { setReports(await listReports()); }
    catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => {
    if (USE_MOCKS) return;
    let cancelled = false;
    listReports().then((data) => { if (!cancelled) setReports(data); })
      .catch((err) => { if (!cancelled) setError(err.message); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, []);
  useEffect(() => {
    if (USE_MOCKS) return;
    let cancelled = false;
    getResponseTimes().then((data) => { if (!cancelled) { setResponseTimes(data); setStatsError(""); } })
      .catch((err) => { if (!cancelled) setStatsError(err.message); });
    return () => { cancelled = true; };
  }, []);
  useEffect(() => {
    if (USE_MOCKS) return;
    let cancelled = false;
    getForecast({ wardId: selected?.ward_id, hours: 48 })
      .then((data) => { if (!cancelled) { setForecast(data); setForecastError(""); } })
      .catch((err) => { if (!cancelled) { setForecast([]); setForecastError(err.message); } });
    return () => { cancelled = true; };
  }, [selected?.ward_id]);

  const issues = useMemo(() => [...new Set(reports.map((report) => report.issue_class))], [reports]);
  const sorted = useMemo(() => reports
    .filter((report) => issueFilter === "all" || report.issue_class === issueFilter)
    .filter((report) => severityFilter === "all" || report.severity === severityFilter)
    .sort((a, b) => (order[a.severity] ?? 9) - (order[b.severity] ?? 9) || b.report_count - a.report_count),
  [reports, issueFilter, severityFilter]);

  async function handleResolve(id) {
    if (USE_MOCKS) { setReports((current) => current.filter((report) => report.id !== id)); return; }
    setResolvingId(id); setError("");
    try { await resolveReport(id); setReports((current) => current.filter((report) => report.id !== id)); }
    catch (err) { setError(`Could not resolve report ${id}: ${err.message}`); }
    finally { setResolvingId(null); }
  }

  return (
    <main className="dashboard-page">
      <div className="page-heading"><div><p className="eyebrow">CITY OPERATIONS</p><h1>Municipal operations</h1></div>
        {USE_MOCKS && <span className="mode-pill">Sample data</span>}</div>
      {error && <div className="notice error" role="alert">{error} <button onClick={refresh}>Retry</button></div>}
      <div className="dashboard-grid">
        <section className="panel map-panel" aria-label="Open civic issues map">
          <div className="panel-heading"><div><h2>Issue map</h2><p>Click a marker to view that ward’s forecast.</p></div></div>
          <Suspense fallback={<div className="chart-state">Loading map…</div>}><CityMap reports={reports} onSelect={setSelected} /></Suspense>
          <div className="forecast-heading"><div><h2>Air quality forecast</h2><p>{selected ? `Ward ${selected.ward_id} · next 48 hours` : USE_MOCKS ? "Sample city forecast · next 48 hours" : "Select a report to view its ward forecast"}</p></div></div>
          {forecastError && <div className="notice error" role="alert">{forecastError}</div>}
          <Suspense fallback={<div className="chart-state">Loading forecast chart…</div>}><ForecastChart data={forecast} /></Suspense>
        </section>
        <section className="panel issues-panel" aria-label="Open civic issues">
          <div className="stats-section">
            <div className="panel-heading"><div><h2>Response times</h2><p>Average time to resolve by ward</p></div></div>
            {statsError && <div className="notice error" role="alert">Could not load response statistics: {statsError}</div>}
            {!statsError && responseTimes.length === 0 && <p className="empty-state compact-empty">No response-time statistics available.</p>}
            {!statsError && responseTimes.length > 0 && <div className="stats-grid">{responseTimes.map((stat) => <div className="stat-card" key={stat.ward_id}><span>Ward {stat.ward_id}</span><strong>{Number(stat.avg_hours).toFixed(1)}<small> hrs</small></strong><small>{stat.open_count} open</small></div>)}</div>}
          </div>
          <div className="panel-heading"><div><h2>Open issues</h2><p>{loading ? "Loading reports…" : `${sorted.length} shown · ${reports.length} total`}</p></div>
            {!USE_MOCKS && <button className="quiet-button" onClick={refresh} disabled={loading}>Refresh</button>}
          </div>
          <div className="filters">
            <label>Issue type<select value={issueFilter} onChange={(event) => setIssueFilter(event.target.value)}><option value="all">All types</option>{issues.map((issue) => <option key={issue} value={issue}>{issue}</option>)}</select></label>
            <label>Severity<select value={severityFilter} onChange={(event) => setSeverityFilter(event.target.value)}><option value="all">All levels</option><option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option></select></label>
          </div>
          {!loading && !error && reports.length === 0 && <p className="empty-state">No open reports yet.</p>}
          {!loading && reports.length > 0 && sorted.length === 0 && <p className="empty-state">No reports match these filters.</p>}
          <div className="ticket-list">{sorted.map((report) => (
            <article key={report.id} className="ticket-card">
              <span className="severity-dot" style={{ background: dot[report.severity] ?? "#777" }} />
              <button className="ticket-select" onClick={() => setSelected(report)} aria-label={`View ${report.issue_class}, Ward ${report.ward_id}`}>
                <strong>{report.issue_class} · Ward {report.ward_id}</strong>
                <span>{report.severity} severity · {report.report_count} reports</span>
              </button>
              <button className="quiet-button resolve-button" onClick={() => handleResolve(report.id)} disabled={resolvingId === report.id}>{resolvingId === report.id ? "Saving…" : "Resolve"}</button>
            </article>
          ))}</div>
          <AgentPanel reports={reports} />
        </section>
      </div>
    </main>
  );
}
