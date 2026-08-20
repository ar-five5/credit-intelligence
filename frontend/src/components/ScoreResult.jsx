import ShapWaterfall from "./ShapWaterfall.jsx";

const DECISION_META = {
  approve: { word: "Approved", modifier: "approve", band: "Low risk" },
  review: { word: "Manual Review", modifier: "review", band: "Moderate risk" },
  decline: { word: "Declined", modifier: "decline", band: "High risk" },
};

//shap-explainer
export default function ScoreResult({ result }) {
  const meta = DECISION_META[result.decision] || { word: result.decision, modifier: "review", band: "" };
  const riskPercent = Math.round(result.risk_score * 100);

  return (
    <div className="card">
      <div className={`decision-hero decision-hero--${meta.modifier}`}>
        <p className="decision-word">{meta.word}</p>
        <div className="risk-figure-row">
          <span className="risk-figure">{riskPercent}%</span>
          <span className="risk-band">{meta.band}</span>
        </div>
        <p className="caption">Estimated chance this applicant defaults on repayment.</p>
        <p className="threshold-legend">
          Approve below 35% · Review 35–60% · Decline above 60%
        </p>
      </div>

      <p className="muted">
        Model version: {result.model_version} · Audit ID: {result.audit_id}
      </p>
      <p className="nl-summary">{result.nl_summary}</p>

      <h3>Contribution breakdown (SHAP)</h3>
      <p className="caption">How each signal moved this applicant's risk up or down.</p>
      <ShapWaterfall
        baseValue={result.base_value}
        contributions={result.contributions}
        riskScore={result.risk_score}
      />
    </div>
  );
}
