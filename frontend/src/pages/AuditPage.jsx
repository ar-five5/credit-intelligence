import { useEffect, useState } from "react";
import client from "../api/client.js";
import ShapWaterfall from "../components/ShapWaterfall.jsx";

const DECISION_PILL = {
  approve: "pill pill-approve",
  review: "pill pill-review",
  decline: "pill pill-decline",
};

export default function AuditPage() {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [applicantFilter, setApplicantFilter] = useState("");
  const [decisionFilter, setDecisionFilter] = useState("");
  const [regionFilter, setRegionFilter] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [detail, setDetail] = useState(null);
  const [reExplainResult, setReExplainResult] = useState(null);
  const [chainStatus, setChainStatus] = useState(null);
  const [loading, setLoading] = useState(false);

  function loadRecords() {
    setLoading(true);
    client
      .get("/audit", {
        params: {
          applicant_id: applicantFilter || undefined,
          decision: decisionFilter || undefined,
          region: regionFilter || undefined,
          limit: 50,
        },
      })
      .then(({ data }) => {
        setRecords(data.records);
        setTotal(data.total);
      })
      .finally(() => setLoading(false));
  }

  useEffect(loadRecords, [applicantFilter, decisionFilter, regionFilter]);

  function openDetail(id) {
    setSelectedId(id);
    setReExplainResult(null);
    client.get(`/audit/${id}`).then(({ data }) => setDetail(data));
  }

  function closeDetail() {
    setSelectedId(null);
    setDetail(null);
    setReExplainResult(null);
  }

  //model-versioning
  function runReExplain() {
    client.post(`/audit/${selectedId}/re-explain`).then(({ data }) => setReExplainResult(data));
  }

  //audit-logger
  function verifyChain() {
    client.get("/audit/verify-chain").then(({ data }) => setChainStatus(data));
  }

  return (
    <div>
      <div className="page-header">
        <h1>Audit Log</h1>
        <button className="secondary" onClick={verifyChain}>
          Verify chain integrity
        </button>
      </div>
      <p className="page-subtitle">
        Every assessment is written to a tamper-evident, hash-chained record — click a row to see
        the full inputs and explanation behind that decision.
      </p>

      {chainStatus && (
        <div className={`card callout ${chainStatus.valid ? "callout-pass" : "callout-fail"}`}>
          <strong className={chainStatus.valid ? "pass" : "fail"}>
            {chainStatus.valid ? "Chain intact" : "Chain broken"}
          </strong>{" "}
          — {chainStatus.records_checked} records checked
          {!chainStatus.valid && ` (broken at id ${chainStatus.broken_at_id}: ${chainStatus.reason})`}
        </div>
      )}

      <div className="card">
        <div className="filters-row">
          <input
            placeholder="Search applicant ID"
            value={applicantFilter}
            onChange={(e) => setApplicantFilter(e.target.value)}
          />
          <select value={decisionFilter} onChange={(e) => setDecisionFilter(e.target.value)}>
            <option value="">All decisions</option>
            <option value="approve">Approve</option>
            <option value="review">Review</option>
            <option value="decline">Decline</option>
          </select>
          <select value={regionFilter} onChange={(e) => setRegionFilter(e.target.value)}>
            <option value="">All regions</option>
            <option value="north">north</option>
            <option value="south">south</option>
            <option value="east">east</option>
            <option value="west">west</option>
          </select>
        </div>

        <p className="muted">{total} record(s)</p>

        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Applicant</th>
              <th>Date</th>
              <th>Region</th>
              <th className="num">Risk score</th>
              <th>Decision</th>
              <th>Model</th>
            </tr>
          </thead>
          <tbody>
            {records.map((r) => (
              <tr key={r.id} className="clickable-row" onClick={() => openDetail(r.id)}>
                <td>{r.id}</td>
                <td>{r.applicant_id}</td>
                <td>{new Date(r.created_at).toLocaleString()}</td>
                <td>{r.protected_group}</td>
                <td className="num">{r.risk_score.toFixed(2)}</td>
                <td>
                  <span className={DECISION_PILL[r.decision] || "pill"}>{r.decision}</span>
                </td>
                <td>{r.model_version}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {loading && <p className="muted">Loading...</p>}
      </div>

      {selectedId && detail && (
        <div className="modal-backdrop" onClick={closeDetail}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>Audit record #{detail.id}</h2>
              <button className="secondary" onClick={closeDetail}>
                Close
              </button>
            </div>

            <dl className="kv-grid">
              <dt>Applicant</dt>
              <dd>{detail.applicant_id}</dd>
              <dt>Timestamp</dt>
              <dd>{detail.created_at}</dd>
              <dt>Model version</dt>
              <dd>{detail.model_version}</dd>
              <dt>Decision</dt>
              <dd>{detail.decision}</dd>
              <dt>Risk score</dt>
              <dd>{detail.risk_score.toFixed(4)}</dd>
              <dt>Protected group</dt>
              <dd>{detail.protected_group}</dd>
              <dt>Record hash</dt>
              <dd className="hash">{detail.record_hash}</dd>
              <dt>Prev hash</dt>
              <dd className="hash">{detail.prev_hash}</dd>
            </dl>

            <p className="nl-summary">{detail.nl_summary}</p>

            <h3>Stored SHAP explanation</h3>
            <ShapWaterfall
              baseValue={detail.base_value}
              contributions={detail.contributions}
              riskScore={detail.risk_score}
            />

            <button onClick={runReExplain}>Re-explain from stored model version + inputs</button>

            {reExplainResult && (
              <div
                className={`callout ${reExplainResult.matches_stored_record ? "callout-pass" : "callout-fail"}`}
                style={{ marginTop: 12 }}
              >
                <strong className={reExplainResult.matches_stored_record ? "pass" : "fail"}>
                  {reExplainResult.matches_stored_record
                    ? "Reproduced exactly — matches the stored decision."
                    : "Mismatch detected versus stored record."}
                </strong>
                <p className="muted">
                  Recomputed risk score: {reExplainResult.recomputed_risk_score.toFixed(4)} (stored:{" "}
                  {detail.risk_score.toFixed(4)})
                </p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
