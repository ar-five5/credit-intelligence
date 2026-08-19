import ShapWaterfall from "./ShapWaterfall.jsx";

const DECISION_META = {
  approve: { label: "Approved", className: "badge badge-approve" },
  review: { label: "Manual Review", className: "badge badge-review" },
  decline: { label: "Declined", className: "badge badge-decline" },
};

//shap-explainer
export default function ScoreResult({ result }) {
  const meta = DECISION_META[result.decision] || { label: result.decision, className: "badge" };

  return (
    <div className="card">
      <div className="score-header">
        <div>
          <span className="score-value">{result.risk_score.toFixed(2)}</span>
          <span className="score-label">risk score</span>
        </div>
        <span className={meta.className}>{meta.label}</span>
      </div>
      <p className="muted">
        Model version: {result.model_version} · Audit ID: {result.audit_id}
      </p>
      <p className="nl-summary">{result.nl_summary}</p>

      <h3>Contribution breakdown (SHAP)</h3>
      <ShapWaterfall
        baseValue={result.base_value}
        contributions={result.contributions}
        riskScore={result.risk_score}
      />
    </div>
  );
}
