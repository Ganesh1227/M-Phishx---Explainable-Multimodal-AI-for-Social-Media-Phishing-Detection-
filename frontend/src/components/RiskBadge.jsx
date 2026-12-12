import React from "react";

const CLASS_MAP = {
  LOW_RISK: { label: "LOW RISK", cls: "badge-low" },
  MEDIUM_RISK: { label: "MEDIUM RISK", cls: "badge-medium" },
  HIGH_RISK: { label: "HIGH RISK", cls: "badge-high" },
};

export default function RiskBadge({ classification }) {
  const info = CLASS_MAP[classification] || { label: "UNKNOWN", cls: "badge-unavailable" };
  return <span className={`badge ${info.cls}`}>{info.label}</span>;
}
