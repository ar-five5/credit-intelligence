import { useEffect, useState } from "react";
import client from "../api/client.js";
import ScoreResult from "../components/ScoreResult.jsx";

const FEATURE_FIELDS = [
  { name: "mobile_recharge_freq", label: "Mobile recharge frequency (per month)", min: 0, max: 15, step: 0.1 },
  { name: "mobile_recharge_regularity", label: "Mobile recharge regularity (0-1)", min: 0, max: 1, step: 0.01 },
  { name: "utility_bill_timeliness", label: "Utility bill timeliness (0-1)", min: 0, max: 1, step: 0.01 },
  { name: "upi_txn_count", label: "UPI transaction count (per month)", min: 0, max: 300, step: 1 },
  { name: "upi_txn_variance", label: "UPI transaction variance (0-1)", min: 0, max: 1, step: 0.01 },
  { name: "rent_payment_consistency", label: "Rent payment consistency (0-1)", min: 0, max: 1, step: 0.01 },
  { name: "device_app_tenure_months", label: "Device / app tenure (months)", min: 0, max: 60, step: 1 },
];

const DEFAULT_MANUAL = {
  mobile_recharge_freq: 3,
  mobile_recharge_regularity: 0.7,
  utility_bill_timeliness: 0.7,
  upi_txn_count: 30,
  upi_txn_variance: 0.3,
  rent_payment_consistency: 0.7,
  device_app_tenure_months: 12,
};

const REGIONS = ["north", "south", "east", "west"];

export default function AssessPage() {
  const [mode, setMode] = useState("picker");
  const [applicants, setApplicants] = useState([]);
  const [regionFilter, setRegionFilter] = useState("");
  const [selectedApplicantId, setSelectedApplicantId] = useState("");
  const [manualFeatures, setManualFeatures] = useState(DEFAULT_MANUAL);
  const [manualRegion, setManualRegion] = useState("north");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    client
      .get("/applicants", { params: { region: regionFilter || undefined, limit: 50 } })
      .then(({ data }) => {
        setApplicants(data.applicants);
        if (data.applicants.length > 0) setSelectedApplicantId(data.applicants[0].applicant_id);
      })
      .catch(() => setApplicants([]));
  }, [regionFilter]);

  async function handleScore(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    setResult(null);
    try {
      const payload =
        mode === "picker"
          ? { applicant_id: selectedApplicantId }
          : { features: manualFeatures, region: manualRegion };
      const { data } = await client.post("/score", payload);
      setResult(data);
    } catch (err) {
      setError(err?.response?.data?.detail || "Scoring failed");
    } finally {
      setLoading(false);
    }
  }

  function updateManualField(name, value) {
    setManualFeatures((prev) => ({ ...prev, [name]: Number(value) }));
  }

  return (
    <div>
      <div className="page-header">
        <h1>Risk Assessment</h1>
      </div>
      <p className="page-subtitle">
        Score an applicant on alternative data — mobile, utility, UPI, and rent signals instead of
        a credit bureau file.
      </p>

      <div className="grid-2">
        <form className="card" onSubmit={handleScore}>
          <div className="filters-row">
            <button
              type="button"
              className={mode === "picker" ? "" : "secondary"}
              onClick={() => setMode("picker")}
            >
              Pick synthetic applicant
            </button>
            <button
              type="button"
              className={mode === "manual" ? "" : "secondary"}
              onClick={() => setMode("manual")}
            >
              Manual alt-data entry
            </button>
          </div>

          {mode === "picker" ? (
            <>
              <label>
                Filter by region
                <select value={regionFilter} onChange={(e) => setRegionFilter(e.target.value)}>
                  <option value="">All regions</option>
                  {REGIONS.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Synthetic applicant
                <select value={selectedApplicantId} onChange={(e) => setSelectedApplicantId(e.target.value)}>
                  {applicants.map((a) => (
                    <option key={a.applicant_id} value={a.applicant_id}>
                      {a.applicant_id} — region: {a.region}
                    </option>
                  ))}
                </select>
              </label>
            </>
          ) : (
            <>
              <label>
                Region (synthetic demographic context)
                <select value={manualRegion} onChange={(e) => setManualRegion(e.target.value)}>
                  {REGIONS.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </label>
              <div className="form-grid">
                {FEATURE_FIELDS.map((field) => (
                  <label key={field.name}>
                    {field.label}
                    <input
                      type="number"
                      min={field.min}
                      max={field.max}
                      step={field.step}
                      value={manualFeatures[field.name]}
                      onChange={(e) => updateManualField(field.name, e.target.value)}
                    />
                  </label>
                ))}
              </div>
            </>
          )}

          {error && <p className="error-text">{error}</p>}

          <button type="submit" disabled={loading || (mode === "picker" && !selectedApplicantId)}>
            {loading ? "Scoring..." : "Run risk assessment"}
          </button>
        </form>

        {result ? (
          <ScoreResult result={result} />
        ) : (
          <div className="card muted">
            Choose an applicant on the left and click <strong>Run risk assessment</strong> to see
            the decision, risk score, and a plain-English explanation of what drove it.
          </div>
        )}
      </div>
    </div>
  );
}
