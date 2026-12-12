import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { getAnalysis } from "../services/api.js";
import RiskBadge from "../components/RiskBadge.jsx";
import ModalityCard from "../components/ModalityCard.jsx";

// NOTE: /api/analysis/{id} returns the persisted record. For richer live
// explanations right after submission we re-fetch by id; the persisted
// record includes explanations too.
export default function Result() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    setData(null);
    setError(null);
    getAnalysis(id).then((r) => setData(r.data)).catch((e) => setError(e.message));
  }, [id]);

  if (error) return <div className="error-box">Failed to load analysis #{id}: {error}</div>;
  if (!data) return <div className="loading">Loading analysis…</div>;

  const explanationsByModality = { profile: [], message: [], url: [] };
  (data.explanations || []).forEach((e) => {
    if (explanationsByModality[e.modality]) explanationsByModality[e.modality].push(e);
  });

  // Each modality's card: "available" is true only if that modality was
  // actually persisted (i.e. its model was trained at analysis time).
  // is_demo comes straight from the DB record for that modality — never
  // hardcoded — so this stays correct even if a model's demo status
  // changes on retraining.
  const modalityCardData = (m) => {
    const rec = data[m];
    const available = rec && rec.risk !== null && rec.risk !== undefined;
    return {
      available,
      risk_score: rec?.risk,
      classification: bucket(rec?.risk),
      prediction: rec?.prediction,
      is_demo: rec?.is_demo,
    };
  };

  return (
    <div>
      <div className="section-row">
        <h1>Analysis #{data.id}</h1>
        <Link to="/analyze" className="btn-secondary" style={{ textDecoration: "none" }}>New analysis</Link>
      </div>

      {data.is_demo && (
        <div className="demo-banner">
          This result includes at least one DEMO / SYNTHETIC-trained model (see badges below). It illustrates
          the full working pipeline but must not be cited as validated research evidence. See the Research page
          for details.
        </div>
      )}

      <div className="panel" style={{ textAlign: "center", marginBottom: 20 }}>
        <div className="risk-gauge-wrap">
          <div className="stat-label">Phishing Risk Score</div>
          <div className="risk-number">{data.final_risk ?? "—"} / 100</div>
          <RiskBadge classification={data.classification} />
          <div style={{ fontSize: 13, color: "var(--text-dim)", marginTop: 4 }}>Model version: {data.model_version}</div>
        </div>
      </div>

      <div className="grid grid-3">
        <ModalityCard title="Profile Risk" data={modalityCardData("profile")} explanations={explanationsByModality.profile} />
        <ModalityCard title="Message Risk" data={modalityCardData("message")} explanations={explanationsByModality.message} />
        <ModalityCard title="URL Risk" data={modalityCardData("url")} explanations={explanationsByModality.url} />
      </div>

      <div className="panel" style={{ marginTop: 20 }}>
        <h2>Why did the model produce this result?</h2>
        <p style={{ color: "var(--text-dim)", fontSize: 13 }}>
          Feature contributions below are generated directly from each trained model (Random Forest feature
          importance for Profile/URL, Logistic Regression term coefficients for Message). Nothing here is
          hand-written or able to contradict the underlying model.
        </p>
        <div className="grid grid-3">
          {["profile", "message", "url"].map((m) => (
            <div key={m}>
              <h3>{m.charAt(0).toUpperCase() + m.slice(1)}</h3>
              {explanationsByModality[m].length === 0 ? (
                <div style={{ fontSize: 13, color: "var(--text-dim)" }}>No explanation available.</div>
              ) : (
                <ul className="feature-list">
                  {explanationsByModality[m].map((e, i) => (
                    <li key={i}>
                      <span>{e.explanation_text}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function bucket(risk) {
  if (risk === null || risk === undefined) return null;
  if (risk <= 30) return "LOW_RISK";
  if (risk <= 60) return "MEDIUM_RISK";
  return "HIGH_RISK";
}
