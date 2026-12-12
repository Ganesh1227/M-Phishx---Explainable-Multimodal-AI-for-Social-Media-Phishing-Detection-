import React, { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer, CartesianGrid,
  LineChart, Line, PieChart, Pie, Cell,
} from "recharts";
import { getResearchReport } from "../services/api.js";

const STATUS_BADGE = {
  REAL_RESEARCH_DATA: "badge-real",
  SYNTHETIC_DEMO_ONLY: "badge-demo",
  UNAVAILABLE: "badge-unavailable",
  NOT_TRAINED: "badge-unavailable",
};

const CLASS_COLORS = ["#2ecc71", "#ff5c5c"]; // legitimate, phishing

export default function Research() {
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);
  const [expanded, setExpanded] = useState(null);

  useEffect(() => {
    getResearchReport().then((r) => setReport(r.data)).catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="error-box">Failed to load research report: {error}</div>;
  if (!report) return <div className="loading">Loading research report…</div>;

  if (!report.available) {
    return (
      <div>
        <h1>Research</h1>
        <div className="panel">{report.message}</div>
      </div>
    );
  }

  const experimentsWithMetrics = Object.entries(report.experiments).filter(([, exp]) => exp.metrics);

  const comparisonData = experimentsWithMetrics.map(([, exp]) => ({
    name: exp.label,
    Accuracy: exp.metrics.accuracy,
    Precision: exp.metrics.precision,
    Recall: exp.metrics.recall,
    F1: exp.metrics.f1_score,
  }));

  return (
    <div>
      <h1>Research</h1>

      <div className="panel" style={{ marginBottom: 20 }}>
        <h2>Research Question</h2>
        <p>{report.research_question}</p>
        <h3>Answer Status</h3>
        <p style={{ fontSize: 13, color: "var(--text-dim)" }}>{report.answer_status}</p>
      </div>

      {comparisonData.length > 0 && (
        <div className="panel" style={{ marginBottom: 20 }}>
          <h2>Metric Comparison — experiments with computed metrics only</h2>
          <div style={{ width: "100%", height: 320 }}>
            <ResponsiveContainer>
              <BarChart data={comparisonData} margin={{ top: 10, right: 10, left: 0, bottom: 60 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#253253" />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#93a1c2" }} angle={-20} textAnchor="end" interval={0} height={80} />
                <YAxis domain={[0, 1]} tick={{ fontSize: 11, fill: "#93a1c2" }} />
                <Tooltip contentStyle={{ background: "#121a2b", border: "1px solid #253253" }} />
                <Legend />
                <Bar dataKey="Accuracy" fill="#4f8cff" />
                <Bar dataKey="Precision" fill="#7ad1ff" />
                <Bar dataKey="Recall" fill="#f5b942" />
                <Bar dataKey="F1" fill="#a06bff" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="grid grid-2">
        {Object.entries(report.experiments).map(([key, exp]) => (
          <div className="panel" key={key}>
            <div className="modality-header">
              <h2>{exp.label}</h2>
              <span className={`badge ${STATUS_BADGE[exp.status] || "badge-unavailable"}`}>{exp.status.replace(/_/g, " ")}</span>
            </div>
            <p style={{ fontSize: 12, color: "var(--text-dim)" }}>{exp.note}</p>
            {exp.dataset && <p style={{ fontSize: 12 }}><strong>Dataset:</strong> {exp.dataset}</p>}
            {exp.metrics ? (
              <>
                <table>
                  <tbody>
                    <tr><td>Accuracy</td><td>{exp.metrics.accuracy}</td></tr>
                    <tr><td>Precision</td><td>{exp.metrics.precision}</td></tr>
                    <tr><td>Recall</td><td>{exp.metrics.recall}</td></tr>
                    <tr><td>F1-score</td><td>{exp.metrics.f1_score}</td></tr>
                    <tr><td>ROC-AUC</td><td>{exp.metrics.roc_auc}</td></tr>
                    <tr><td>Train / Test size</td><td>{exp.metrics.train_size} / {exp.metrics.test_size}</td></tr>
                  </tbody>
                </table>
                <button className="btn-secondary" style={{ marginTop: 12 }} onClick={() => setExpanded(expanded === key ? null : key)}>
                  {expanded === key ? "Hide details" : "Show confusion matrix, ROC curve & feature importance"}
                </button>
                {expanded === key && <ExperimentDetail exp={exp} />}
              </>
            ) : (
              <div className="loading">Evaluation unavailable — train models using research data.</div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function ExperimentDetail({ exp }) {
  const m = exp.metrics;
  const cm = m.confusion_matrix; // [[TN, FP], [FN, TP]]
  const rocData = m.roc_curve
    ? m.roc_curve.fpr.map((f, i) => ({ fpr: f, tpr: m.roc_curve.tpr[i] }))
    : null;
  const classDist = m.class_distribution
    ? Object.entries(m.class_distribution).map(([k, v]) => ({
        name: k === "0" ? "Legitimate" : "Phishing",
        value: v,
      }))
    : null;
  const featureImportances = m.feature_importances
    ? Object.entries(m.feature_importances).slice(0, 8).map(([k, v]) => ({ name: k, value: v }))
    : null;

  return (
    <div style={{ marginTop: 16, borderTop: "1px solid var(--border)", paddingTop: 16 }}>
      {cm && (
        <div style={{ marginBottom: 20 }}>
          <h3>Confusion Matrix</h3>
          <table style={{ maxWidth: 320 }}>
            <thead>
              <tr><th></th><th>Predicted Legit</th><th>Predicted Phishing</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>Actual Legit</strong></td><td style={{ background: "rgba(46,204,113,0.12)" }}>{cm[0][0]}</td><td style={{ background: "rgba(255,92,92,0.12)" }}>{cm[0][1]}</td></tr>
              <tr><td><strong>Actual Phishing</strong></td><td style={{ background: "rgba(255,92,92,0.12)" }}>{cm[1][0]}</td><td style={{ background: "rgba(46,204,113,0.12)" }}>{cm[1][1]}</td></tr>
            </tbody>
          </table>
        </div>
      )}

      <div className="grid grid-2">
        {rocData && (
          <div>
            <h3>ROC Curve</h3>
            <div style={{ width: "100%", height: 220 }}>
              <ResponsiveContainer>
                <LineChart data={rocData} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#253253" />
                  <XAxis dataKey="fpr" type="number" domain={[0, 1]} tick={{ fontSize: 10, fill: "#93a1c2" }} label={{ value: "FPR", position: "insideBottom", offset: -3, fill: "#93a1c2", fontSize: 11 }} />
                  <YAxis dataKey="tpr" type="number" domain={[0, 1]} tick={{ fontSize: 10, fill: "#93a1c2" }} label={{ value: "TPR", angle: -90, position: "insideLeft", fill: "#93a1c2", fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: "#121a2b", border: "1px solid #253253" }} />
                  <Line type="monotone" dataKey="tpr" stroke="#7ad1ff" dot={false} strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {classDist && (
          <div>
            <h3>Class Distribution</h3>
            <div style={{ width: "100%", height: 220 }}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={classDist} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={70} label>
                    {classDist.map((entry, i) => <Cell key={i} fill={CLASS_COLORS[i % 2]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: "#121a2b", border: "1px solid #253253" }} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>

      {featureImportances && (
        <div style={{ marginTop: 12 }}>
          <h3>Top Feature Importances</h3>
          <div style={{ width: "100%", height: 240 }}>
            <ResponsiveContainer>
              <BarChart data={featureImportances} layout="vertical" margin={{ top: 5, right: 20, left: 60, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#253253" />
                <XAxis type="number" tick={{ fontSize: 10, fill: "#93a1c2" }} />
                <YAxis dataKey="name" type="category" tick={{ fontSize: 10, fill: "#93a1c2" }} width={100} />
                <Tooltip contentStyle={{ background: "#121a2b", border: "1px solid #253253" }} />
                <Bar dataKey="value" fill="#4f8cff" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
}

