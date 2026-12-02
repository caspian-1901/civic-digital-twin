import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import L from "leaflet";

function makeIcon(severity) {
  return L.divIcon({
    className: `severity-map-icon severity-${severity}`,
    html: "<span></span>",
    iconSize: [22, 22],
    iconAnchor: [11, 11],
  });
}

export default function CityMap({ reports, onSelect }) {
  const mappableReports = reports.filter((report) => Number.isFinite(Number(report.lat)) && Number.isFinite(Number(report.lng)));
  return (
    <div className="map-frame">
      <MapContainer center={[19.076, 72.877]} zoom={11} className="city-map-canvas">
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution="&copy; OpenStreetMap contributors"
        />
        {mappableReports.map((r) => (
          <Marker key={r.id} position={[r.lat, r.lng]} icon={makeIcon(r.severity)}
            eventHandlers={{ click: () => onSelect(r) }}>
            <Popup>
              <strong>{r.issue_class}</strong><br />
              Severity: {r.severity}<br />
              {r.report_count} reports
            </Popup>
          </Marker>
        ))}
      </MapContainer>
      <div className="map-legend"><span><i className="legend-dot high" />High</span><span><i className="legend-dot medium" />Medium</span><span><i className="legend-dot low" />Low</span><b>{mappableReports.length} mapped</b></div>
    </div>
  );
}
