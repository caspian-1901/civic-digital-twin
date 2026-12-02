import { useState } from "react";
import { submitReport, USE_MOCKS } from "../api";
import { mockSubmitReport } from "../mocks";

export default function CitizenForm() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [coords, setCoords] = useState(null);
  const [status, setStatus] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  function handleFile(e) {
    const f = e.target.files[0];
    if (!f) return;
    if (!f.type.startsWith("image/")) { setStatus("Choose an image file."); return; }
    if (f.size > 10 * 1024 * 1024) { setStatus("Choose an image smaller than 10 MB."); return; }
    if (preview) URL.revokeObjectURL(preview);
    setFile(f);
    setPreview(URL.createObjectURL(f));
    setResult(null);
  }

  function getLocation() {
    if (!navigator.geolocation) { setStatus("Location is not supported by this browser."); return; }
    setStatus("Getting location...");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({
          lat: pos.coords.latitude.toFixed(5),
          lng: pos.coords.longitude.toFixed(5),
        });
        setStatus("");
      },
      (error) => setStatus(error.code === error.PERMISSION_DENIED ? "Location access was denied. Allow location access or try again." : "Could not get your location. Check your device settings and try again."),
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 }
    );
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!file || !coords) {
      setStatus("Add a photo and your location first");
      return;
    }
    setBusy(true); setResult(null); setStatus("");
    try {
      const response = USE_MOCKS ? await mockSubmitReport() : await submitReport({ file, ...coords });
      setResult(response);
      setStatus("Your report was submitted.");
    } catch (error) {
      setStatus(error.message || "Report submission failed. Please try again.");
    } finally { setBusy(false); }
  }

  return (
    <div className="citizen-page" style={styles.page}>
      <p className="eyebrow">CITIZEN SERVICES</p>
      <h2 style={styles.title}>Report a civic issue</h2>
      <p>Share a photo and location so the city team can review the issue.</p>

      <form onSubmit={handleSubmit}>
      <label style={styles.label} htmlFor="report-photo">Photo</label>
      <input id="report-photo" type="file" accept="image/*" onChange={handleFile} aria-describedby="photo-help" />
      <small id="photo-help" className="helper-text">Image files up to 10 MB.</small>

      {preview && <img src={preview} alt="preview" style={styles.preview} />}

      <label style={styles.label}>Location</label>
      <button type="button" onClick={getLocation} style={styles.secondary} disabled={busy}>
        Use my current location
      </button>
      {coords && (
        <p style={styles.coords}>
          {coords.lat}, {coords.lng}
        </p>
      )}

      <button type="submit" style={styles.primary} disabled={busy}>
        {busy ? "Submitting…" : "Submit report"}
      </button>

      {status && <p role="status" aria-live="polite" style={styles.status}>{status}</p>}

      {result && (
        <div className="result-card" style={styles.card}>
          <h3 style={styles.cardTitle}>Report received</h3>
          <p><strong>Detected:</strong> {result.issue_class}</p>
          <p><strong>Severity:</strong> {result.severity}</p>
          <p><strong>Ward:</strong> {result.ward_id}</p>
          {result.deduped && (
            <p style={styles.merged}>
              Merged with an existing report — now {result.report_count} people
              have reported this.
            </p>
          )}
        </div>
      )}
      </form>
    </div>
  );
}

const styles = {
  page: { maxWidth: 480, margin: "0 auto", padding: 24,
          fontFamily: "system-ui, sans-serif", color: "#23231f" },
  title: { fontSize: 20, fontWeight: 600, marginBottom: 20 },
  label: { display: "block", marginTop: 18, marginBottom: 6,
           fontSize: 13, fontWeight: 600, color: "#5f5e5a" },
  preview: { width: "100%", borderRadius: 8, marginTop: 12,
             border: "1px solid #d3d1c7" },
  coords: { fontSize: 13, color: "#5f5e5a", marginTop: 8 },
  secondary: { padding: "8px 14px", borderRadius: 6,
               border: "1px solid #b4b2a9", background: "#f7f6f2",
               cursor: "pointer", fontSize: 14 },
  primary: { display: "block", width: "100%", marginTop: 24,
             padding: "12px", borderRadius: 6, border: "none",
             background: "#3d6b5c", color: "#fff", fontSize: 15,
             fontWeight: 600, cursor: "pointer" },
  status: { marginTop: 12, fontSize: 13, color: "#7a7871" },
  card: { marginTop: 24, padding: 16, borderRadius: 8,
          background: "#f7f6f2", border: "1px solid #d3d1c7" },
  cardTitle: { fontSize: 15, fontWeight: 600, marginTop: 0, marginBottom: 10 },
  merged: { marginTop: 10, padding: 10, borderRadius: 6,
            background: "#e8efe9", fontSize: 13, color: "#2f5347" },
};
