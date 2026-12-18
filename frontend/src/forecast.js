export function futureForecastPoints(points, now = Date.now()) {
  if (!Array.isArray(points)) return [];
  return points.filter((point) => {
    const timestamp = Date.parse(point?.ts);
    return Number.isFinite(timestamp) && timestamp > now
      && point.value != null && Number.isFinite(Number(point.value));
  }).sort((a, b) => Date.parse(a.ts) - Date.parse(b.ts));
}
