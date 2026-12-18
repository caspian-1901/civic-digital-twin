import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

function shortTime(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString([], { month: "short", day: "numeric", hour: "numeric" });
}

export default function ForecastChart({ data = [] }) {
  if (!data.length) return <div className="chart-state">No future forecast points remain for this observation window.</div>;
  return (
    <div className="chart-wrap" role="img" aria-label="Air quality forecast for the selected ward">
      <ResponsiveContainer width="100%" height={230}>
        <LineChart data={data} margin={{ top: 12, right: 12, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="#e5e4df" strokeDasharray="3 3" />
          <XAxis dataKey="ts" tickFormatter={shortTime} minTickGap={55} tick={{ fontSize: 11 }} />
          <YAxis width={52} tick={{ fontSize: 11 }} label={{ value: "µg/m³", angle: -90, position: "insideLeft", fontSize: 11 }} />
          <Tooltip labelFormatter={(value) => new Date(value).toLocaleString()} formatter={(value) => [`${value} µg/m³`, "PM2.5"]} />
          <Line type="monotone" dataKey="value" name="PM2.5" stroke="#3d6b5c" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
