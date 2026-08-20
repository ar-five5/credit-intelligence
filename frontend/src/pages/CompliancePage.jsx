import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import client from "../api/client.js";

const REGION_COLOR = "#1e4fa3";
const ACCURACY_COLOR = "#334155";

function toChartData(obj) {
  return Object.entries(obj || {}).map(([name, value]) => ({ name, value }));
}

function formatMetric(value) {
  return typeof value === "number" ? value.toFixed(3) : "N/A";
}

function severityColor(severity) {
  if (severity === "significant") return "#b91c1c";
  if (severity === "moderate") return "#b45309";
  return "#15803d";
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
      <p className="page-subtitle">
        Live, computed-from-data measures of fairness across regions, and how the model behaves as
        the applicant population shifts over time.
      </p>
      {error && <p className="error-text">{error}</p>}

      <div className="grid-charts">
        <div className="card">
          <h3>Approval rate by region</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={toChartData(approval)}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis domain={[0, 1]} />
              <Tooltip formatter={(v) => v.toFixed(3)} />
              <Bar dataKey="value" fill={REGION_COLOR} />
            </BarChart>
          </ResponsiveContainer>
          <p className="caption">
            Share of applicants approved in each region, computed live from the audit log.
          </p>
        </div>

        <div className="card">
          <h3>Model accuracy by region</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={toChartData(accuracy)}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis domain={[0, 1]} />
              <Tooltip formatter={(v) => v.toFixed(3)} />
              <Bar dataKey="value" fill={ACCURACY_COLOR} />
            </BarChart>
          </ResponsiveContainer>
          <p className="caption">
            How often the model's approve/decline call matches the true outcome, on a held-out
            test set.
          </p>
        </div>
      </div>

      {regionalMetrics && (
        <div className="card">
          <h3>Regional metrics (SYNTHETIC DATA)</h3>
          <table className="table-zebra">
            <thead>
              <tr>
                <th>Region</th>
                <th className="num">Approval rate (live)</th>
                <th className="num">Accuracy (held-out)</th>
                <th className="num">Default recall (held-out)</th>
                <th className="num">False rejection rate (held-out)</th>
              </tr>
            </thead>
            <tbody>
              {regionalNames.map((region) => (
                <tr key={region}>
                  <td>{region}</td>
                  <td className="num">{formatMetric(approval[region])}</td>
                  <td className="num">{formatMetric(accuracy[region])}</td>
                  <td className="num">{formatMetric(regionalMetrics.default_recall_by_group?.[region])}</td>
                  <td className="num">{formatMetric(regionalMetrics.false_rejection_rate_by_group?.[region])}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="caption">
            Approval rate is computed live from the audit log. Accuracy, default recall, and false
            rejection rate come from the model's held-out test-set evaluation — a different
            source, not a live measurement.
          </p>
          <p className="caption">
            <strong>Approval rate</strong> — share of applicants approved. <strong>Accuracy</strong> —
            share of predictions matching the true outcome, on a held-out test set.{" "}
            <strong>Default recall</strong> — of applicants who actually defaulted, the share the
            model correctly flagged (measured at the 0.5 classifier cutoff).{" "}
            <strong>False rejection rate</strong> — creditworthy applicants who were not approved
            (measured at the 0.35 approval cutoff). Default recall and false rejection rate use
            different cutoffs, so they are not a matched pair.
          </p>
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
            <p className="caption">
              Approval rates across regions. Above 0.80 passes the regulatory four-fifths test.
            </p>
          </div>
        </div>
      )}

      {mitigation && activeVersion && mitigatedVersion && (
        <div className="card">
          <h3>Bias mitigation comparison</h3>
          <p className="caption">
            Same fairness test (above), computed on two model variants over the full synthetic
            population — with and without the two features most correlated with region.
          </p>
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
        <h3>Feature drift vs. training baseline</h3>
        <p className="caption">
          How much each alternative-data signal has shifted since the model was trained. A large
          shift can mean the model is now scoring a different kind of applicant than it learned on.
        </p>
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
        <p className="caption">
          PSI (Population Stability Index) below 0.1 is stable, 0.1–0.25 is moderate drift, above
          0.25 is significant drift.
        </p>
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
            <Line type="monotone" dataKey="psi" stroke={REGION_COLOR} strokeWidth={2} dot />
          </LineChart>
        </ResponsiveContainer>
        <p className="caption">
          The same drift measure for the selected feature, tracked chronologically across the
          seeded audit history.
        </p>
      </div>
    </div>
  );
}
