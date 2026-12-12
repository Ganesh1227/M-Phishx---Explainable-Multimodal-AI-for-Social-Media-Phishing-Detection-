import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getDashboardSummary, getModelStatus } from "../services/api.js";
import RiskBadge from "../components/RiskBadge.jsx";
// import { getDashboardSummary, getModelStatus } from "../services/api.js";
export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [modelStatus, setModelStatus] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([getDashboardSummary(), getModelStatus()])
      .then(([s, m]) => {
        setSummary(s.data);
        setModelStatus(m.data);
      })
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="error-box">Failed to load dashboard: {error}</div>;
  if (!summary || !modelStatus) return <div className="loading">Loading dashboard…</div>;

  return (
    <div>
      <h1>Dashboard</h1>
      <div className="grid grid-4">
        <div className="panel stat-card">
          <span className="stat-label">Total Analyses</span>
          <span className="stat-value">{summary.total_analyses}</span>
        </div>
        <div className="panel stat-card">
          <span className="stat-label">High Risk</span>
          <span className="stat-value" style={{ color: "var(--high)" }}>{summary.high_risk}</span>
        </div>
        <div className="panel stat-card">
          <span className="stat-label">Medium Risk</span>
          <span className="stat-value" style={{ color: "var(--medium)" }}>{summary.medium_risk}</span>
        </div>
        <div className="panel stat-card">
          <span className="stat-label">Low Risk</span>
          <span className="stat-value" style={{ color: "var(--low)" }}>{summary.low_risk}</span>
        </div>
      </div>

      <div className="grid grid-2" style={{ marginTop: 20 }}>
        <div className="panel">
          <h2>Average Risk Score</h2>
          <div className="stat-value">{summary.average_risk ?? "—"}</div>
          <div style={{ color: "var(--text-dim)", fontSize: 13, marginTop: 8 }}>
            Model version: {Object.values(modelStatus)[0]?.version ? "mphishx-v1" : "—"}
          </div>
        </div>
        <div className="panel">
          <h2>Model Status</h2>
          {Object.entries(modelStatus).map(([key, m]) => (
            <div key={key} style={{ display: "flex", justifyContent: "space-between", padding: "6px 0", fontSize: 13 }}>
              <span>{m.name}</span>
              <span style={{ color: m.trained ? "var(--low)" : "var(--high)" }}>
                {m.trained ? `Trained (${m.is_demo ? "demo" : "real"})` : "Not trained"}
              </span>
            </div>
          ))}
        </div>
      </div>

      <div className="panel" style={{ marginTop: 20 }}>
        <div className="section-row">
          <h2>Recent Analyses</h2>
          <Link to="/history" className="btn-secondary" style={{ textDecoration: "none" }}>View all</Link>
        </div>
        {summary.recent_analyses.length === 0 ? (
          <div className="loading">No analyses yet. Run one from the Analyze page.</div>
        ) : (
          <table>
            <thead><tr><th>ID</th><th>Date</th><th>Risk</th><th>Classification</th></tr></thead>
            <tbody>
              {summary.recent_analyses.map((a) => (
                <tr key={a.id}>
                  <td><Link className="row-link" to={`/result/${a.id}`}>#{a.id}</Link></td>
                  <td>{new Date(a.created_at).toLocaleString()}</td>
                  <td>{a.final_risk ?? "—"}</td>
                  <td><RiskBadge classification={a.classification} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
