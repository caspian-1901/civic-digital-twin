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

  function handleFile(event) {
    const selectedFile = event.target.files[0];
    if (!selectedFile) return;
    if (!selectedFile.type.startsWith("image/")) { setStatus("Choose an image file."); return; }
    if (selectedFile.size > 10 * 1024 * 1024) { setStatus("Choose an image smaller than 10 MB."); return; }
    if (preview) URL.revokeObjectURL(preview);
    setFile(selectedFile);
    setPreview(URL.createObjectURL(selectedFile));
    setResult(null);
    setStatus("");
  }

  function getLocation() {
    if (!navigator.geolocation) { setStatus("Location is not supported by this browser."); return; }
    setStatus("Getting your location…");
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setCoords({ lat: position.coords.latitude.toFixed(5), lng: position.coords.longitude.toFixed(5) });
        setStatus("");
      },
      (error) => setStatus(error.code === error.PERMISSION_DENIED ? "Location access was denied. Allow it in your browser settings and try again." : "Could not get your location. Check your device settings and try again."),
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 },
    );
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!file || !coords) { setStatus("Add a photo and your location to continue."); return; }
    setBusy(true); setResult(null); setStatus("");
    try {
      const response = USE_MOCKS ? await mockSubmitReport() : await submitReport({ file, ...coords });
      setResult(response);
      setStatus("Your report was submitted.");
    } catch (error) { setStatus(error.message || "Report submission failed. Please try again."); }
    finally { setBusy(false); }
  }

  return (
    <main className="citizen-page">
      <header className="citizen-intro">
        <p className="eyebrow">CITIZEN PORTAL <span className="intro-divider">/</span> MUMBAI</p>
        <h1>Help make your<br /><span>neighborhood better.</span></h1>
        <p className="intro-copy">Report a civic issue and help the city team respond where it matters most.</p>
      </header>
      <div className="citizen-layout">
        <aside className="citizen-aside">
          <div className="aside-note"><span className="aside-note-icon">i</span><div><strong>How it works</strong><p>Share a clear photo and your location. We’ll route it to the right city team.</p></div></div>
          <div className="aside-steps"><div className="aside-step"><span>01</span><p>Add a photo</p></div><div className="step-rule" /><div className="aside-step"><span>02</span><p>Pin your location</p></div><div className="step-rule" /><div className="aside-step"><span>03</span><p>Send your report</p></div></div>
          <p className="privacy-note"><span aria-hidden="true">◇</span> Your location is used to route this report to the correct ward.</p>
        </aside>

        <section className="report-card">
          <div className="report-card-heading"><div><p className="eyebrow">NEW REPORT</p><h2>Tell us what’s happening</h2></div><span className="required-note">* Required</span></div>
          <form onSubmit={handleSubmit}>
            <div className="form-section-heading"><span className="form-step-number">1</span><div><strong>Issue photo</strong><small>Use a clear image of the problem.</small></div></div>
            <label className={preview ? "upload-dropzone has-file" : "upload-dropzone"} htmlFor="report-photo">
              <input id="report-photo" className="upload-input" type="file" accept="image/*" onChange={handleFile} aria-describedby="photo-help" />
              {preview ? <img src={preview} alt="Preview of the selected issue" className="photo-preview" /> : <span className="upload-content"><span className="upload-icon" aria-hidden="true">↑</span><strong>Choose a photo to upload</strong><small>JPG or PNG · up to 10 MB</small></span>}
            </label>
            {file && <p className="file-name">{file.name}</p>}
            <small id="photo-help" className="screen-reader-only">Image files up to 10 MB.</small>

            <div className="form-section-heading location-heading"><span className="form-step-number">2</span><div><strong>Issue location</strong><small>We’ll use this to find the correct ward.</small></div></div>
            <div className={coords ? "location-card located" : "location-card"}>
              <span className="location-pin" aria-hidden="true">⌖</span>
              <div className="location-copy"><strong>{coords ? "Location captured" : "Add your current location"}</strong><small>{coords ? `${coords.lat}, ${coords.lng}` : "Allow location access to place your report."}</small></div>
              <button type="button" className="location-button" onClick={getLocation} disabled={busy}>{coords ? "Update" : "Use my location"}</button>
            </div>

            <button type="submit" className="submit-report-button" disabled={busy}>{busy ? "Submitting report…" : "Submit report"}<span aria-hidden="true">→</span></button>
            {status && <p className={result ? "form-status success" : "form-status"} role="status" aria-live="polite">{status}</p>}
            {result && <div className="report-result" role="status"><div className="result-check" aria-hidden="true">✓</div><div><strong>Report received</strong><p>{result.issue_class} · {result.severity} severity · Ward {result.ward_id}</p>{result.deduped && <small>Joined an existing report. {result.report_count} people have reported this issue.</small>}</div></div>}
          </form>
        </section>
      </div>
    </main>
  );
}
