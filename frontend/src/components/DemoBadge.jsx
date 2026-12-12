import React from "react";

export default function DemoBadge({ isDemo }) {
  if (isDemo === undefined || isDemo === null) return null;
  return isDemo ? (
    <span className="badge badge-demo" title="Synthetic Demonstration Data — Not for Research Evaluation">
      DEMO / SYNTHETIC
    </span>
  ) : (
    <span className="badge badge-real" title="Real, independently sourced research dataset">
      REAL DATA
    </span>
  );
}
