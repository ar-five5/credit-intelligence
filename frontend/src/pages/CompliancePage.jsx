import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import client from "../api/client.js";

const REGION_COLOR = "#2563eb";

function toChartData(obj) {
  return Object.entries(obj || {}).map(([name, value]) => ({ name, value }));
}

function formatMetric(value) {
  return typeof value === "number" ? value.toFixed(3) : "N/A";
}

function severityColor(severity) {
  if (severity === "significant") return "#dc2626";
  if (severity === "moderate") return "#d97706";
  return "#16a34a";
}

//bias-check
export default function CompliancePage() {
  const [approval, setApproval] = useState({});
  const [accuracy, setAccuracy] = useState({});
  const [regionalMetrics, setRegionalMetrics] = useState(null);
  const [disparateImpact, setDisparateImpact] = useState(null);
  const [mitigation, setMitigation] = useState(null);
  const [drift, setDrift] = useState({});
  const [driftFeature, setDriftFeature] = useState("");
  const [driftSeries, setDriftSeries] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      client.get("/compliance/approval-by-group"),
      client.get("/compliance/accuracy-by-group"),
      client.get("/compliance/regional-metrics"),
      client.get("/compliance/disparate-impact"),
      client.get("/compliance/bias-mitigation-comparison"),
      client.get("/compliance/drift"),
    ])
      .then(([approvalRes, accuracyRes, regionalMetricsRes, diRes, mitigationRes, driftRes]) => {
        setApproval(approvalRes.data);
        setAccuracy(accuracyRes.data);
        setRegionalMetrics(regionalMetricsRes.data);
        setDisparateImpact(diRes.data);
        setMitigation(mitigationRes.data);
        setDrift(driftRes.data);
        const features = Object.keys(driftRes.data);
        if (features.length > 0) setDriftFeature(features[0]);
      })
      .catch((err) => setError(err?.response?.data?.detail || "Failed to load compliance data"));
  }, []);

  //feature-drift
  useEffect(() => {
    if (!driftFeature) return;
    client
      .get(`/compliance/drift/${driftFeature}/timeseries`)
      .then(({ data }) => setDriftSeries(data.map((bucket, i) => ({ ...bucket, label: `Period ${i + 1}` }))))
      .catch(() => setDriftSeries([]));
  }, [driftFeature]);

  const activeVersion = mitigation ? Object.keys(mitigation).find((v) => !v.includes("mitigated")) : null;
  const mitigatedVersion = mitigation ? Object.keys(mitigation).find((v) => v.includes("mitigated")) : null;
  const regionalNames = regionalMetrics
    ? Array.from(new Set([
        ...Object.keys(approval),
        ...Object.keys(accuracy),
        ...Object.keys(regionalMetrics.default_recall_by_group || {}),
        ...Object.keys(regionalMetrics.false_rejection_rate_by_group || {}),
      ])).sort()
    : [];

  return (
    <div>
      <div className="page-header">
        <h1>Compliance Dashboard</h1>
      </div>
      {error && <p className="error-text">{error}</p>}

      <div className="grid-charts">
        <div className="card">
          <h3>Approval rate by region (live, from audit log)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={toChartData(approval)}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis domain={[0, 1]} />
              <Tooltip formatter={(v) => v.toFixed(3)} />
              <Bar dataKey="value" fill={REGION_COLOR} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3>Model accuracy by region (held-out test set)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={toChartData(accuracy)}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis domain={[0, 1]} />
              <Tooltip formatter={(v) => v.toFixed(3)} />
              <Bar dataKey="value" fill="#7c3aed" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {regionalMetrics && (
        <div className="card">
          <h3>Regional metrics by region (SYNTHETIC DATA)</h3>
          <table>
            <thead>
              <tr>
                <th>Region</th>
                <th>Approval rate (live audit)</th>
                <th>Accuracy (held-out)</th>
                <th>Default recall</th>
                <th>False rejection rate</th>
              </tr>
            </thead>
            <tbody>
              {regionalNames.map((region) => (
                <tr key={region}>
                  <td>{region}</td>
                  <td>{formatMetric(approval[region])}</td>
                  <td>{formatMetric(accuracy[region])}</td>
                  <td>{formatMetric(regionalMetrics.default_recall_by_group?.[region])}</td>
                  <td>{formatMetric(regionalMetrics.false_rejection_rate_by_group?.[region])}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="muted">
            Default recall is measured at the 0.5 classifier cutoff. False rejection rate is
            measured at the 0.35 approval cutoff.
          </p>
          <p className="muted">These use different cutoffs and are not a matched pair.</p>
        </div>
      )}

      {disparateImpact && (
        <div className="card">
          <h3>Disparate impact (4/5ths rule)</h3>
          <div className="stat-tile" style={{ textAlign: "left" }}>
            <span className={disparateImpact.passes_four_fifths_rule ? "pass" : "fail"}>
              <span className="stat-value">{disparateImpact.ratio?.toFixed(3) ?? "N/A"}</span>{" "}
              {disparateImpact.passes_four_fifths_rule ? "— PASSES" : "— FAILS"}
            </span>
            <p className="muted">
              Ratio of lowest to highest approval rate across regions. Regulatory guidance flags
              ratios below 0.80 as potential adverse impact.
            </p>
          </div>
        </div>
      )}

      {mitigation && activeVersion && mitigatedVersion && (
        <div className="card">
          <h3>Bias mitigation comparison (full synthetic population)</h3>
          <div className="grid-2">
            <div>
              <strong>Baseline ({activeVersion}) — live scoring model</strong>
              <p className={mitigation[activeVersion].disparate_impact.passes_four_fifths_rule ? "pass" : "fail"}>
                Disparate impact ratio: {mitigation[activeVersion].disparate_impact.ratio.toFixed(3)}
              </p>
              <p className="muted">Features: {mitigation[activeVersion].features_used.join(", ")}</p>
            </div>
            <div>
              <strong>Mitigated variant — drops 2 infra-sensitive proxies</strong>
              <p className={mitigation[mitigatedVersion].disparate_impact.passes_four_fifths_rule ? "pass" : "fail"}>
                Disparate impact ratio: {mitigation[mitigatedVersion].disparate_impact.ratio.toFixed(3)}
              </p>
              <p className="muted">Features: {mitigation[mitigatedVersion].features_used.join(", ")}</p>
            </div>
          </div>
        </div>
      )}

      <div className="card">
        <h3>Feature drift (Population Stability Index vs. training baseline)</h3>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={toChartData(Object.fromEntries(Object.entries(drift).map(([k, v]) => [k, v.psi])))} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis type="number" domain={[0, "dataMax"]} />
            <YAxis type="category" dataKey="name" width={180} tick={{ fontSize: 12 }} />
            <Tooltip formatter={(v) => v.toFixed(4)} />
            <Bar dataKey="value" isAnimationActive={false}>
              {Object.entries(drift).map(([feature, d], i) => (
                <Cell key={i} fill={severityColor(d.severity)} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
        <p className="muted">PSI &lt; 0.1 stable · 0.1-0.25 moderate · &gt; 0.25 significant drift.</p>
      </div>

      <div className="card">
        <div className="page-header" style={{ marginBottom: 8 }}>
          <h3 style={{ margin: 0 }}>Drift over time</h3>
          <select value={driftFeature} onChange={(e) => setDriftFeature(e.target.value)}>
            {Object.keys(drift).map((feature) => (
              <option key={feature} value={feature}>
                {feature.replaceAll("_", " ")}
              </option>
            ))}
          </select>
        </div>
        <ResponsiveContainer width="100%" height={220}>
          <LineChart data={driftSeries}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="label" tick={{ fontSize: 12 }} />
            <YAxis domain={[0, "dataMax"]} />
            <Tooltip formatter={(v) => v.toFixed(4)} labelFormatter={(_, p) => p?.[0]?.payload?.period_start?.slice(0, 10)} />
            <Line type="monotone" dataKey="psi" stroke="#2563eb" strokeWidth={2} dot />
          </LineChart>
        </ResponsiveContainer>
        <p className="muted">
          PSI for the selected feature, bucketed chronologically across the seeded audit history.
        </p>
      </div>
    </div>
  );
}
