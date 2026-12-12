import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getHistory } from "../services/api.js";
import RiskBadge from "../components/RiskBadge.jsx";
import DemoBadge from "../components/DemoBadge.jsx";

export default function History() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [classification, setClassification] = useState("");
  const [sort, setSort] = useState("created_at_desc");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");

  // Debounce the search box so we don't fire a request on every keystroke.
  useEffect(() => {
    const t = setTimeout(() => setDebouncedQuery(query.trim()), 350);
    return () => clearTimeout(t);
  }, [query]);

  useEffect(() => {
    setLoading(true);
    getHistory({ classification: classification || undefined, sort, q: debouncedQuery || undefined, limit: 100 })
      .then((r) => { setItems(r.data.items); setTotal(r.data.total); })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [classification, sort, debouncedQuery]);

  return (
    <div>
      <div className="section-row">
        <h1>History</h1>
        <div className="filters">
          <input type="text" placeholder="Search by ID, username, message, or URL…" value={query} onChange={(e) => setQuery(e.target.value)} style={{ width: 260 }} />
          <select value={classification} onChange={(e) => setClassification(e.target.value)}>
            <option value="">All classifications</option>
            <option value="LOW_RISK">Low risk</option>
            <option value="MEDIUM_RISK">Medium risk</option>
            <option value="HIGH_RISK">High risk</option>
          </select>
          <select value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="created_at_desc">Newest first</option>
            <option value="created_at_asc">Oldest first</option>
            <option value="final_risk_desc">Highest risk first</option>
            <option value="final_risk_asc">Lowest risk first</option>
          </select>
        </div>
      </div>

      <div className="panel">
        {error && <div className="error-box">{error}</div>}
        {loading ? (
          <div className="loading">Loading history…</div>
        ) : items.length === 0 ? (
          <div className="loading">No analyses found.</div>
        ) : (
          <>
            <table>
              <thead>
                <tr>
                  <th>ID</th><th>Date</th><th>Final Risk</th><th>Classification</th>
                  <th>Profile</th><th>Message</th><th>URL</th><th>Model</th><th></th>
                </tr>
              </thead>
              <tbody>
                {items.map((a) => (
                  <tr key={a.id}>
                    <td>#{a.id}</td>
                    <td>{new Date(a.created_at).toLocaleString()}</td>
                    <td>{a.final_risk ?? "—"}</td>
                    <td><RiskBadge classification={a.classification} /> {a.is_demo && <DemoBadge isDemo={true} />}</td>
                    <td>{a.profile_risk ?? "—"}</td>
                    <td>{a.message_risk ?? "—"}</td>
                    <td>{a.url_risk ?? "—"}</td>
                    <td>{a.model_version}</td>
                    <td><Link className="row-link" to={`/result/${a.id}`}>View details</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 10 }}>
              Showing {items.length} of {total} total analyses.
            </div>
          </>
        )}
      </div>
    </div>
  );
}
