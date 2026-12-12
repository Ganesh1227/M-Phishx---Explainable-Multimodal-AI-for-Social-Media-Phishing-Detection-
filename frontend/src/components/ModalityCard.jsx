import React from "react";
import RiskBadge from "./RiskBadge.jsx";
import DemoBadge from "./DemoBadge.jsx";

export default function ModalityCard({ title, data, explanations }) {
  if (!data) return null;

  if (!data.available) {
    return (
      <div className="panel modality-card">
        <div className="modality-header">
          <h2>{title}</h2>
        </div>
        <div className="loading">{data.message || "Model not trained — evaluation unavailable."}</div>
      </div>
    );
  }

  return (
    <div className="panel modality-card">
      <div className="modality-header">
        <h2>{title}</h2>
        <DemoBadge isDemo={data.is_demo} />
      </div>
      <div style={{ display: "flex", alignItems: "baseline", gap: 12 }}>
        <span className="risk-number" style={{ fontSize: 32 }}>{data.risk_score}</span>
        <span>/ 100</span>
        <RiskBadge classification={data.classification} />
      </div>
      <div style={{ fontSize: 13, color: "var(--text-dim)" }}>
        Prediction: <strong style={{ color: "var(--text)" }}>{data.prediction}</strong>
        {" · "}Probability: {data.probability}
      </div>
      {explanations && explanations.length > 0 && (
        <ul className="feature-list">
          {explanations.map((e, i) => (
            <li key={i}>
              <span>{e.explanation_text}</span>
              <span className={e.contribution >= 0 ? "contribution-pos" : "contribution-neg"}>
                {e.contribution >= 0 ? "+" : ""}{e.contribution.toFixed(3)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
