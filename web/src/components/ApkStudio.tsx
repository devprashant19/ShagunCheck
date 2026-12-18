import { forwardRef, useImperativeHandle, useRef, useState } from "react";
import { UploadCloud, Shield, Smartphone, FileText, Sparkles, X } from "lucide-react";
import { apiJson, sha256File, type ScanResult } from "../api";
import { ResultView } from "./ResultView";
import { RiskRuleChart } from "./Charts";

interface Props {
  onScanState: (busy: boolean) => void;
  onOpenRecovery: () => void;
}

export interface ApkStudioHandle {
  runHashDemo: () => void;
}

const STAGES = [
  "1. Local SHA-256",
  "2. Cache Lookup",
  "3. Presigned S3",
  "4. Isolated VPC + GuardDuty",
  "5. Verdict & Links"
];

export const ApkStudio = forwardRef<ApkStudioHandle, Props>(function ApkStudio({ onScanState, onOpenRecovery }, ref) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [drag, setDrag] = useState(false);
  const [stage, setStage] = useState<number>(-1);
  const [fileName, setFileName] = useState("");
  const [scan, setScan] = useState<ScanResult | null>(null);
  const [uploadedSid, setUploadedSid] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState("");
  const [pdfOpen, setPdfOpen] = useState(false);
  const [pdfFields, setPdfFields] = useState({
    complainant_name: "",
    bank_name: "",
    utr: "",
    amount: "",
    incident_date: "",
    notes: ""
  });
  const [pdfLink, setPdfLink] = useState("");
  const [pdfStatus, setPdfStatus] = useState("");

  const runFile = async (file: File) => {
    setErrMsg("");
    setScan(null);
    setUploadedSid(null);
    setFileName(file.name);
    onScanState(true);
    setStage(0);
    try {
      const sha = await sha256File(file);
      if (sha) {
        setStage(1);
        try {
          const lk = await apiJson<ScanResult>("/scans/lookup", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ sha256: sha, name: file.name })
          });
          if (lk.hit) {
            setStage(4);
            setScan(lk);
            return;
          }
        } catch { /* fall through to upload */ }
      }

      setStage(2);
      const up = await apiJson<{ scanId: string; upload: { url: string; fields: Record<string, string> } }>("/uploads", {
        method: "POST"
      });
      const form = new FormData();
      Object.entries(up.upload.fields).forEach(([k, v]) => form.append(k, v));
      form.append("file", file);
      const s3Res = await fetch(up.upload.url, { method: "POST", body: form });
      if (!s3Res.ok) throw new Error("Upload failed");
      setUploadedSid(up.scanId);

      setStage(3);
      await apiJson("/scans", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scanId: up.scanId, name: file.name })
      });

      for (let i = 0; i < 90; i++) {
        await new Promise((r) => setTimeout(r, 2000));
        const st = await apiJson<ScanResult>(`/scans/${up.scanId}`);
        if (st.status === "done") {
          setStage(4);
          setScan(st);
          return;
        }
      }
      throw new Error("timeout");
    } catch {
      setErrMsg("We could not check this file. Do not install it. हम इस फ़ाइल की जाँच नहीं कर पाए। इसे इंस्टॉल न करें।");
    } finally {
      onScanState(false);
    }
  };

  const runHashDemo = async () => {
    setErrMsg("");
    setScan(null);
    setUploadedSid(null);
    setFileName("Wedding Invitation.apk");
    onScanState(true);
    setStage(1);
    try {
      const fossifySha = "76cb0756d22fae9b8b24683d550d7391963b9b856d331dd536f74de8bf628674";
      const lk = await apiJson<ScanResult>("/scans/lookup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sha256: fossifySha, name: "Wedding Invitation.apk" })
      });
      if (lk.hit) {
        setStage(4);
        setScan(lk);
      } else {
        setStage(-1);
        setErrMsg("24h DynamoDB cache expired for this hash — choose any .apk file above to run a live AWS analysis.");
      }
    } catch {
      setErrMsg("Lookup unavailable right now.");
    } finally {
      onScanState(false);
    }
  };

  useImperativeHandle(ref, () => ({ runHashDemo }));

  const createPdf = async () => {
    setPdfStatus("Generating Hindi + English PDF… PDF बन रही है…");
    setPdfLink("");
    try {
      const res = await apiJson<{ url: string }>("/reports/pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scanId: uploadedSid || "",
          app_name: fileName,
          ...pdfFields
        })
      });
      setPdfLink(res.url);
      setPdfStatus("PDF ready (expiring S3 link valid for 15 minutes).");
    } catch {
      setPdfStatus("Could not generate PDF right now. Call 1930 immediately.");
    }
  };

  return (
    <section id="check" className="section reveal">
      <div className="section-head">
        <span className="eyebrow">
          <Shield size={14} /> Tier 1 · Primary File Check
        </span>
        <h2 className="section-title">Check an APK before you tap Install / इंस्टॉल करने से पहले जाँचें</h2>
        <p className="lede">
          Select a downloaded <code className="mono">.apk</code> from WhatsApp or Downloads. Known SHA-256 hashes resolve locally without uploading; unknown files go to an air-gapped AWS VPC.
        </p>
      </div>

      <div className="grid-2" style={{ alignItems: "start" }}>
        <div className="card">
          <div
            className={`dropzone ${drag ? "drag" : ""}`}
            role="button"
            tabIndex={0}
            aria-label="Choose downloaded .apk file to check"
            onClick={() => inputRef.current?.click()}
            onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && inputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault();
              setDrag(true);
            }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDrag(false);
              const f = e.dataTransfer.files[0];
              if (f) runFile(f);
            }}
          >
            {stage >= 0 && stage < 4 && <div className="scan-beam" aria-hidden="true" />}
            <UploadCloud size={40} style={{ color: "var(--deep)", margin: "0 auto 10px" }} />
            <p style={{ fontWeight: 700, fontSize: "1.12rem" }}>
              {fileName ? `Selected: ${fileName}` : "Tap to choose .apk file or drop here / .apk फ़ाइल चुनें"}
            </p>
            <p style={{ fontSize: "0.9rem", color: "var(--dim)", marginTop: 4 }}>
              <Smartphone size={15} style={{ display: "inline", verticalAlign: "-2px" }} /> Two-phone tip: send the suspicious file to a relative's phone to check.
            </p>
            <input
              ref={inputRef}
              type="file"
              className="sr-only"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) runFile(f);
              }}
            />
          </div>

          <div className="actions">
            <button type="button" className="btn btn-primary" onClick={() => inputRef.current?.click()}>
              Choose .apk File / फ़ाइल चुनें
            </button>
            <button type="button" className="btn" onClick={runHashDemo}>
              <Sparkles size={18} /> Live Hash-Skip Demo
            </button>
            <button type="button" className="btn" onClick={() => setPdfOpen(true)}>
              <FileText size={18} /> Complaint PDF
            </button>
          </div>

          {stage >= 0 && (
            <div className="stage-track" aria-label="AWS analysis pipeline progress">
              {STAGES.map((label, idx) => (
                <div key={label} className={`stage-step ${idx < stage ? "done" : idx === stage ? (stage === 4 ? "done" : "active") : ""}`}>
                  <span>{idx <= stage ? "●" : "○"}</span>
                  <span>{label}</span>
                </div>
              ))}
            </div>
          )}

          {errMsg && (
            <div className="verdict-box verdict-danger" role="alert">
              {errMsg}
            </div>
          )}

          {scan && (
            <ResultView
              scan={scan}
              fileName={fileName}
              uploadedScanId={uploadedSid}
              onDeleted={() => setUploadedSid(null)}
              onOpenRecovery={onOpenRecovery}
              onOpenPdf={() => setPdfOpen(true)}
            />
          )}
        </div>

        <RiskRuleChart activeRules={scan?.result.rules || []} />
      </div>

      {pdfOpen && (
        <div className="card card-raised" style={{ marginTop: 20 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h3 style={{ fontSize: "1.2rem" }}>Hindi + English Cybercrime Complaint Pack PDF</h3>
            <button type="button" className="chip-btn" aria-label="Close PDF panel" onClick={() => setPdfOpen(false)}>
              <X size={18} /> Close
            </button>
          </div>
          <p style={{ fontSize: "0.9rem", color: "var(--dim)", marginTop: 4 }}>
            Optional fields — rendered directly into your expiring S3 PDF, never stored in DynamoDB.
          </p>
          <div className="grid-2">
            <div>
              <label className="field-label" htmlFor="pdf-name">Your Name / आपका नाम</label>
              <input id="pdf-name" className="input" value={pdfFields.complainant_name} onChange={(e) => setPdfFields({ ...pdfFields, complainant_name: e.target.value })} placeholder="राजेश शर्मा" />
            </div>
            <div>
              <label className="field-label" htmlFor="pdf-bank">Bank Name / बैंक</label>
              <input id="pdf-bank" className="input" value={pdfFields.bank_name} onChange={(e) => setPdfFields({ ...pdfFields, bank_name: e.target.value })} placeholder="State Bank of India" />
            </div>
            <div>
              <label className="field-label" htmlFor="pdf-utr">UTR / Reference Number</label>
              <input id="pdf-utr" className="input" value={pdfFields.utr} onChange={(e) => setPdfFields({ ...pdfFields, utr: e.target.value })} placeholder="435219876543" />
            </div>
            <div>
              <label className="field-label" htmlFor="pdf-amt">Amount (INR) / राशि</label>
              <input id="pdf-amt" className="input" value={pdfFields.amount} onChange={(e) => setPdfFields({ ...pdfFields, amount: e.target.value })} placeholder="15000" />
            </div>
          </div>
          <label className="field-label" htmlFor="pdf-notes">Incident Notes / विवरण</label>
          <textarea id="pdf-notes" className="textarea" value={pdfFields.notes} onChange={(e) => setPdfFields({ ...pdfFields, notes: e.target.value })} placeholder="शादी निमंत्रण फ़ाइल भेजी गई थी" />
          <div className="actions">
            <button type="button" className="btn btn-primary" onClick={createPdf}>
              Generate Expiring PDF / PDF बनाएँ
            </button>
            {pdfLink && (
              <a className="btn btn-blue" href={pdfLink} target="_blank" rel="noopener noreferrer">
                Download PDF (15 min link)
              </a>
            )}
          </div>
          {pdfStatus && <p style={{ marginTop: 10, fontWeight: 600 }}>{pdfStatus}</p>}
        </div>
      )}
    </section>
  );
});
