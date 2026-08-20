import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const RISK_COLOR = "#b91c1c";
const SAFE_COLOR = "#15803d";
const BASE_COLOR = "#64748b";

function formatFeatureName(feature) {
  return feature.replaceAll("_", " ");
}

function CustomTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const row = payload[0].payload;
  return (
    <div className="card" style={{ padding: "8px 12px", margin: 0 }}>
      <strong>{row.name}</strong>
      <div className="muted">
        {row.isBase ? row.display.toFixed(4) : `${row.display >= 0 ? "+" : ""}${row.display.toFixed(4)}`}
      </div>
    </div>
  );
}

//shap-explainer
export default function ShapWaterfall({ baseValue, contributions, riskScore }) {
  let running = baseValue;
  const rows = [{ name: "Base rate", range: [0, baseValue], display: baseValue, color: BASE_COLOR, isBase: true }];

  contributions.forEach((c) => {
    const start = running;
    running += c.contribution;
    rows.push({
      name: formatFeatureName(c.feature),
      range: c.contribution >= 0 ? [start, running] : [running, start],
      display: c.contribution,
      color: c.contribution >= 0 ? RISK_COLOR : SAFE_COLOR,
    });
  });

  rows.push({ name: "Risk score", range: [0, riskScore], display: riskScore, color: BASE_COLOR, isBase: true });

  return (
    <ResponsiveContainer width="100%" height={40 * rows.length + 20}>
      <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 24, bottom: 4, left: 8 }}>
        <XAxis type="number" domain={[0, 1]} tickFormatter={(v) => v.toFixed(2)} />
        <YAxis type="category" dataKey="name" width={160} tick={{ fontSize: 12 }} />
        <Tooltip content={<CustomTooltip />} />
        <Bar dataKey="range" isAnimationActive={false} barSize={18}>
          {rows.map((row, i) => (
            <Cell key={i} fill={row.color} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
