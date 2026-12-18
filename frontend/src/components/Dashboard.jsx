import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from "react";
import AgentPanel from "./AgentPanel";
import { mockForecast, mockReports, mockResponseTimes } from "../mocks";
import { getForecast, getResponseTimes, listReports, resolveReport, USE_MOCKS } from "../api";
import { futureForecastPoints } from "../forecast";

const CityMap = lazy(() => import("./CityMap"));
const ForecastChart = lazy(() => import("./ForecastChart"));

const order = { high: 0, medium: 1, low: 2 };
const dot = { high: "#b3543f", medium: "#c19a4b", low: "#6b8f7a" };

export default function Dashboard({ accessToken }) {
  const [reports, setReports] = useState(USE_MOCKS ? mockReports : []);
  const [selected, setSelected] = useState(null);
  const [issueFilter, setIssueFilter] = useState("all");
  const [severityFilter, setSeverityFilter] = useState("all");
  const [forecast, setForecast] = useState(USE_MOCKS ? { points: mockForecast } : null);
  const [forecastNow, setForecastNow] = useState(Date.now);
  const [loading, setLoading] = useState(!USE_MOCKS);
  const [error, setError] = useState("");
  const [forecastError, setForecastError] = useState("");
  const [responseTimes, setResponseTimes] = useState(USE_MOCKS ? mockResponseTimes : []);
  const [statsError, setStatsError] = useState("");
  const [resolvingId, setResolvingId] = useState(null);

  useEffect(() => {
    const timer = window.setInterval(() => setForecastNow(Date.now()), 30000);
    return () => window.clearInterval(timer);
  }, []);

  const refreshStats = useCallback(async () => {
    if (USE_MOCKS) return;
    try { setResponseTimes(await getResponseTimes(accessToken)); setStatsError(""); }
    catch (err) { setStatsError(err.message); }
  }, [accessToken]);

  const refresh = useCallback(async () => {
    if (USE_MOCKS) { setReports(mockReports); setError(""); return; }
    setLoading(true); setError("");
    try { setReports(await listReports(accessToken)); }
    catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [accessToken]);

  useEffect(() => {
    if (USE_MOCKS) return;
    let cancelled = false;
    listReports(accessToken).then((data) => { if (!cancelled) setReports(data); })
      .catch((err) => { if (!cancelled) setError(err.message); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [accessToken]);
  useEffect(() => {
    if (USE_MOCKS) return;
    let cancelled = false;
    getResponseTimes(accessToken).then((data) => { if (!cancelled) { setResponseTimes(data); setStatsError(""); } })
      .catch((err) => { if (!cancelled) setStatsError(err.message); });
    return () => { cancelled = true; };
  }, [accessToken]);
  useEffect(() => {
    if (USE_MOCKS || selected?.ward_id == null) return;
    let cancelled = false;
    const wardId = selected.ward_id;
    getForecast({ wardId, hours: 48, accessToken })
      .then((data) => { if (!cancelled) { setForecast({ ...data, wardId }); setForecastNow(Date.now()); setForecastError(""); } })
      .catch((err) => { if (!cancelled) { setForecast(null); setForecastError(err.message); } });
    return () => { cancelled = true; };
  }, [selected?.ward_id, accessToken]);

  const issues = useMemo(() => [...new Set(reports.map((report) => report.issue_class))], [reports]);
  const currentForecast = USE_MOCKS || forecast?.wardId === selected?.ward_id ? forecast : null;
  const futurePoints = useMemo(() => futureForecastPoints(currentForecast?.points, forecastNow), [currentForecast, forecastNow]);
  const highSeverityCount = reports.filter((report) => report.severity === "high").length;
  const wardCount = new Set(reports.map((report) => report.ward_id)).size;
  const resolvedResponseTimes = responseTimes.filter(
    (stat) => stat.avg_hours != null && Number.isFinite(Number(stat.avg_hours)),
  );
  const averageResponse = resolvedResponseTimes.length
    ? resolvedResponseTimes.reduce((total, stat) => total + Number(stat.avg_hours), 0) / resolvedResponseTimes.length
    : null;
  const sorted = useMemo(() => reports
    .filter((report) => issueFilter === "all" || report.issue_class === issueFilter)
    .filter((report) => severityFilter === "all" || report.severity === severityFilter)
    .sort((a, b) => (order[a.severity] ?? 9) - (order[b.severity] ?? 9) || b.report_count - a.report_count),
  [reports, issueFilter, severityFilter]);

  function selectReport(report) {
    if (selected?.ward_id !== report.ward_id) setForecastError("");
    setSelected(report);
  }

  async function handleResolve(id) {
    if (USE_MOCKS) { setReports((current) => current.filter((report) => report.id !== id)); return; }
    setResolvingId(id); setError("");
    try {
      await resolveReport(id, accessToken);
      setReports((current) => current.filter((report) => report.id !== id));
      await refreshStats();
    }
    catch (err) { setError(`Could not resolve report ${id}: ${err.message}`); }
    finally { setResolvingId(null); }
  }

  return (
    <main className="dashboard-page">
      <div className="page-heading">
        <div><p className="eyebrow">MUMBAI · CIVIC RESPONSE CENTER</p><h1>Operations overview</h1><p className="page-subtitle">Monitor incoming reports and coordinate the city response.</p></div>
        <div className="heading-actions">{USE_MOCKS && <span className="mode-pill"><span />Sample environment</span>}</div>
      </div>
      {error && <div className="notice error" role="alert">{error} <button onClick={refresh}>Retry</button></div>}
      <section className="metrics-row" aria-label="City summary">
        <article className="metric-card metric-card-primary"><div className="metric-top"><span className="metric-icon icon-open" aria-hidden="true">↗</span><span className="metric-kicker">ACTIVE QUEUE</span></div><strong>{loading ? "—" : reports.length}</strong><span className="metric-label">Open reports</span></article>
        <article className="metric-card"><div className="metric-top"><span className="metric-icon icon-alert" aria-hidden="true">!</span><span className="metric-kicker">NEEDS ATTENTION</span></div><strong>{loading ? "—" : highSeverityCount}</strong><span className="metric-label">High severity</span></article>
        <article className="metric-card"><div className="metric-top"><span className="metric-icon icon-ward" aria-hidden="true">⌖</span><span className="metric-kicker">CITY COVERAGE</span></div><strong>{loading ? "—" : wardCount}</strong><span className="metric-label">Wards reporting</span></article>
        <article className="metric-card"><div className="metric-top"><span className="metric-icon icon-time" aria-hidden="true">◷</span><span className="metric-kicker">RESPONSE PACE</span></div><strong>{averageResponse == null ? "—" : averageResponse.toFixed(1)}<small>{averageResponse == null ? "" : "h"}</small></strong><span className="metric-label">Average response time</span></article>
      </section>
      <div className="dashboard-grid">
        <section className="panel map-panel" aria-label="Open civic issues map">
          <div className="panel-heading"><div className="panel-title-group"><span className="section-index">01</span><div><h2>City issue map</h2><p>Explore reported issues by location and severity.</p></div></div><span className="panel-tag">LIVE MAP</span></div>
          <Suspense fallback={<div className="chart-state">Loading map…</div>}><CityMap reports={reports} onSelect={selectReport} /></Suspense>
          <div className="forecast-heading"><div className="panel-title-group"><span className="section-index">02</span><div><h2>Air quality outlook</h2><p>{selected ? `Ward ${selected.ward_id} · future predictions` : USE_MOCKS ? "Sample city forecast · future predictions" : "Select a report to view its ward forecast"}</p></div></div><span className="forecast-unit">PM2.5 · µg/m³</span></div>
          {currentForecast && !USE_MOCKS && <div className="forecast-provenance">
            <span>{currentForecast.sourceWard ? `Source ward: ${currentForecast.sourceWard}` : "Source ward unavailable"}</span>
            <span>{currentForecast.proxyUsed === true ? "Proxy observations" : currentForecast.proxyUsed === false ? "Direct observations" : "Proxy status unavailable"}</span>
            {currentForecast.inputEnd && <span>Last observation: {new Date(currentForecast.inputEnd).toLocaleString()}</span>}
            {currentForecast.source === "historical" && <span>Historical source</span>}
          </div>}
          {currentForecast && <p className="forecast-caption">Only timestamps after the current time are shown. Predictions begin after the latest observation.</p>}
          {forecastError && <div className="notice error" role="alert">{forecastError}</div>}
          {!USE_MOCKS && !selected
            ? <div className="chart-state">Select a report or map marker to load its ward forecast.</div>
            : !currentForecast && !forecastError
              ? <div className="chart-state">Loading forecast…</div>
            : <Suspense fallback={<div className="chart-state">Loading forecast chart…</div>}><ForecastChart data={futurePoints} /></Suspense>}
        </section>
        <section className="panel issues-panel" aria-label="Open civic issues">
          <div className="stats-section">
            <div className="panel-heading"><div className="panel-title-group"><span className="section-index">03</span><div><h2>Response by ward</h2><p>Average time to resolve</p></div></div></div>
            {statsError && <div className="notice error" role="alert">Could not load response statistics: {statsError}</div>}
            {!statsError && responseTimes.length === 0 && <p className="empty-state compact-empty">No response-time statistics available.</p>}
            {!statsError && responseTimes.length > 0 && <div className="stats-grid">{responseTimes.map((stat) => <div className="stat-card" key={stat.ward_id}><span>Ward {stat.ward_id}</span><strong>{stat.avg_hours == null ? "—" : Number(stat.avg_hours).toFixed(1)}{stat.avg_hours == null ? null : <small> hrs</small>}</strong><small>{stat.open_count} open · {stat.avg_hours == null ? "no resolved reports" : "resolved"}</small></div>)}</div>}
          </div>
          <div className="panel-heading queue-heading"><div className="panel-title-group"><span className="section-index">04</span><div><h2>Open report queue</h2><p>{loading ? "Loading reports…" : `${sorted.length} shown · ${reports.length} total`}</p></div></div>
            {!USE_MOCKS && <button className="quiet-button" onClick={refresh} disabled={loading}><span className="refresh-glyph" aria-hidden="true">↻</span>Refresh</button>}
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
              <button className="ticket-select" onClick={() => selectReport(report)} aria-label={`View ${report.issue_class}, Ward ${report.ward_id}`}>
                <strong>{report.issue_class} · Ward {report.ward_id}</strong>
                <span>{report.severity} severity · {report.report_count} reports</span>
              </button>
              <button className="quiet-button resolve-button" onClick={() => handleResolve(report.id)} disabled={resolvingId === report.id}>{resolvingId === report.id ? "Saving…" : "Resolve"}</button>
            </article>
          ))}</div>
          <AgentPanel accessToken={accessToken} />
        </section>
      </div>
    </main>
  );
}
