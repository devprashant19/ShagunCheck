import { useRef, useState } from "react";
import { MessageSquareWarning, Link as LinkIcon, QrCode, Image as ImageIcon, Mic, Square } from "lucide-react";
import { apiJson, type ScanResult } from "../api";
import { ResultView } from "./ResultView";

type Tab = "msg" | "link" | "upi" | "shot" | "voice";

const WRITTEN_EXAMPLES = [
  { label: "Digital Arrest", txt: "CBI Digital Arrest: drugs found in FedEx parcel, stay on video call or face arrest warrant" },
  { label: "Electricity Cut", txt: "Dear consumer electricity power will be disconnected tonight 9:30pm update bill immediately" },
  { label: "KYC Freeze", txt: "Your SBI account KYC expired today update PAN link immediately to avoid block" },
  { label: "Lottery / Task", txt: "Congratulations KBC lottery prize claim by paying urgent processing fee" }
];

export function ScamLab() {
  const [tab, setTab] = useState<Tab>("msg");
  const [msgText, setMsgText] = useState("");
  const [urlText, setUrlText] = useState("");
  const [upiText, setUpiText] = useState("");
  const [upiResult, setUpiResult] = useState<{
    upi: { payee_vpa: string; payee_name: string; amount: string; currency: string; note: string };
    pin_warning: { en: string; hi: string };
  } | null>(null);
  const [shotText, setShotText] = useState("");
  const [shotReady, setShotReady] = useState(false);
  const [voiceLang, setVoiceLang] = useState("hi-IN");
  const [recording, setRecording] = useState(false);
  const [voiceText, setVoiceText] = useState("");
  const [voiceReady, setVoiceReady] = useState(false);
  const [triage, setTriage] = useState<{ steps_hi: string[]; steps_en: string[] } | null>(null);
  const [scanOut, setScanOut] = useState<ScanResult | null>(null);
  const [outLabel, setOutLabel] = useState("");
  const [err, setErr] = useState("");
  const recRef = useRef<MediaRecorder | null>(null);

  const clearOut = () => {
    setScanOut(null);
    setUpiResult(null);
    setTriage(null);
    setErr("");
  };

  const checkMsg = async (override?: string) => {
    clearOut();
    const text = override ?? msgText;
    if (override) setMsgText(override);
    try {
      const r = await apiJson<ScanResult>("/checks/text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text })
      });
      setOutLabel("Message Rule Check");
      setScanOut(r);
    } catch {
      setErr("Paste a message first. कृपया पहले मैसेज लिखें।");
    }
  };

  const checkUrl = async (override?: string) => {
    clearOut();
    const url = override ?? urlText;
    if (override) setUrlText(override);
    try {
      const r = await apiJson<ScanResult>("/checks/link", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url })
      });
      setOutLabel(`URL Text Only (${r.network_requests ?? 0} outbound requests)`);
      setScanOut(r);
    } catch {
      setErr("Enter a valid http:// or https:// URL. कृपया सही लिंक डालें।");
    }
  };

  const checkUpi = async (override?: string) => {
    clearOut();
    const qr = override ?? upiText;
    if (override) setUpiText(override);
    try {
      const r = await apiJson<typeof upiResult>("/checks/upi", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ qr })
      });
      setUpiResult(r);
    } catch {
      setErr("Enter a valid upi://pay?... QR text. कृपया सही UPI लिंक डालें।");
    }
  };

  const decodeQrImg = async (f: File) => {
    if (!window.BarcodeDetector) {
      setErr("Browser QR camera detector unavailable; paste the upi:// link text directly.");
      return;
    }
    try {
      const det = new window.BarcodeDetector({ formats: ["qr_code"] });
      const bmp = await createImageBitmap(f);
      const codes = await det.detect(bmp);
      if (codes[0]?.rawValue) {
        checkUpi(codes[0].rawValue);
      } else {
        setErr("No QR detected in that image.");
      }
    } catch {
      setErr("Could not decode QR image.");
    }
  };

  const runScreenshotOcr = async (f: File) => {
    clearOut();
    setShotReady(false);
    try {
      const buf = await f.arrayBuffer();
      const b64 = btoa(String.fromCharCode(...new Uint8Array(buf)));
      const r = await apiJson<{ extracted_text: string }>("/checks/screenshot", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image_b64: b64, media_type: f.type || "image/png" })
      });
      setShotText(r.extracted_text);
      setShotReady(true);
    } catch {
      setErr("Could not extract screenshot text right now; paste message text in Message tab.");
    }
  };

  const toggleRecord = async () => {
    if (recording && recRef.current) {
      recRef.current.stop();
      setRecording(false);
      return;
    }
    clearOut();
    if (!navigator.mediaDevices) {
      setErr("Microphone API unavailable in this browser — describe what happened below instead.");
      setVoiceReady(true);
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks: Blob[] = [];
      const mr = new MediaRecorder(stream);
      recRef.current = mr;
      mr.ondataavailable = (e) => chunks.push(e.data);
      mr.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const mime = (mr.mimeType || "audio/webm").toLowerCase();
        const fmt = mime.includes("mp4") ? "mp4" : mime.includes("ogg") ? "ogg" : mime.includes("mpeg") || mime.includes("mp3") ? "mp3" : "webm";
        const buf = await new Blob(chunks).arrayBuffer();
        const b64 = btoa(String.fromCharCode(...new Uint8Array(buf)));
        try {
          const st = await apiJson<{ jobId: string }>("/checks/voice-intake", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ audio_b64: b64, lang: voiceLang, format: fmt })
          });
          for (let i = 0; i < 30; i++) {
            await new Promise((r) => setTimeout(r, 2000));
            const p = await apiJson<{ status: string; transcript?: string }>(`/checks/voice-intake/${st.jobId}`);
            if (p.status === "done") {
              setVoiceText(p.transcript || "");
              setVoiceReady(true);
              return;
            }
          }
          setErr("Transcription timed out; type what happened below.");
          setVoiceReady(true);
        } catch {
          setErr("Voice intake failed; type what happened below.");
          setVoiceReady(true);
        }
      };
      mr.start();
      setRecording(true);
    } catch {
      setErr("Microphone permission denied — type what happened below instead.");
      setVoiceReady(true);
    }
  };

  const confirmVoiceTriage = async () => {
    clearOut();
    try {
      const r = await apiJson<{ triage: { steps_hi: string[]; steps_en: string[] } }>("/checks/voice-triage", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ transcript: voiceText })
      });
      setTriage(r.triage);
    } catch {
      setErr("Describe what happened first.");
    }
  };

  return (
    <section id="scam-lab" className="section reveal">
      <div className="section-head">
        <span className="eyebrow">Tier 3 · Everyday Scam Checks</span>
        <h2 className="section-title">Check a message, link text, UPI QR, screenshot, or voice</h2>
        <p className="lede">
          Every check is transparent: URL inspection makes <strong>0</strong> outbound network requests, UPI explains who gets paid, and AI OCR/Transcribe strictly extract text for your confirmation — rules decide the verdict.
        </p>
      </div>

      <div className="grid-2" style={{ alignItems: "center", marginBottom: 20 }}>
        <div className="illus-frame">
          <img src="/illustrations/scam-traps-visual.webp" loading="lazy" alt="Visual motifs for wedding card APK, electricity cut-off threat, digital arrest video call, and UPI QR scanner trap" />
          <span className="illus-badge" style={{ top: 12, left: 12 }}>Wedding APK &amp; Bill Traps</span>
          <span className="illus-badge b2" style={{ bottom: 12, left: 12 }}>Digital Arrest Call</span>
          <span className="illus-badge b3" style={{ bottom: 12, right: 12 }}>UPI Collect QR</span>
        </div>
        <div className="card card-raised" style={{ padding: 20 }}>
          <h3 style={{ fontSize: "1.15rem", marginBottom: 8 }}>Four Common Traps Checked Without Guessing</h3>
          <div className="grid-2" style={{ gap: 10 }}>
            <button type="button" className="chip-btn" style={{ justifyContent: "flex-start" }} onClick={() => { setTab("msg"); checkMsg(WRITTEN_EXAMPLES[0].txt); }}>
              1. Digital Arrest Call
            </button>
            <button type="button" className="chip-btn" style={{ justifyContent: "flex-start" }} onClick={() => { setTab("msg"); checkMsg(WRITTEN_EXAMPLES[1].txt); }}>
              2. Bijli Cutoff SMS
            </button>
            <button type="button" className="chip-btn" style={{ justifyContent: "flex-start" }} onClick={() => { setTab("link"); checkUrl("http://sbi-kyc.xn--p1ai/login/update.apk"); }}>
              3. Lookalike APK Link
            </button>
            <button type="button" className="chip-btn" style={{ justifyContent: "flex-start" }} onClick={() => { setTab("upi"); checkUpi("upi://pay?pa=prize-claim@ybl&pn=KBC%20Lottery&am=4999&cu=INR&tn=Processing"); }}>
              4. UPI PIN Receive Trap
            </button>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="tab-bar" role="tablist" aria-label="Scam check modes">
          <button type="button" role="tab" aria-selected={tab === "msg"} className={`tab-pill ${tab === "msg" ? "active" : ""}`} onClick={() => { setTab("msg"); clearOut(); }}>
            <MessageSquareWarning size={17} /> Message
          </button>
          <button type="button" role="tab" aria-selected={tab === "link"} className={`tab-pill ${tab === "link" ? "active" : ""}`} onClick={() => { setTab("link"); clearOut(); }}>
            <LinkIcon size={17} /> Link Text (0 Network)
          </button>
          <button type="button" role="tab" aria-selected={tab === "upi"} className={`tab-pill ${tab === "upi" ? "active" : ""}`} onClick={() => { setTab("upi"); clearOut(); }}>
            <QrCode size={17} /> UPI QR Explainer
          </button>
          <button type="button" role="tab" aria-selected={tab === "shot"} className={`tab-pill ${tab === "shot" ? "active" : ""}`} onClick={() => { setTab("shot"); clearOut(); }}>
            <ImageIcon size={17} /> Screenshot OCR
          </button>
          <button type="button" role="tab" aria-selected={tab === "voice"} className={`tab-pill ${tab === "voice" ? "active" : ""}`} onClick={() => { setTab("voice"); clearOut(); }}>
            <Mic size={17} /> Voice Triage
          </button>
        </div>

        {tab === "msg" && (
          <div>
            <label className="field-label" htmlFor="msg-box">Paste SMS / WhatsApp text (or tap a written test example):</label>
            <textarea id="msg-box" className="textarea" value={msgText} onChange={(e) => setMsgText(e.target.value)} placeholder="Paste suspicious message here..." />
            <div className="actions">
              <button type="button" className="btn btn-primary" onClick={() => checkMsg()}>Check Message / मैसेज जाँचें</button>
              {WRITTEN_EXAMPLES.map((ex) => (
                <button key={ex.label} type="button" className="chip-btn" onClick={() => checkMsg(ex.txt)}>
                  Example: {ex.label}
                </button>
              ))}
            </div>
          </div>
        )}

        {tab === "link" && (
          <div>
            <label className="field-label" htmlFor="url-box">Paste link URL text (never fetched or opened on server or client):</label>
            <input id="url-box" className="input mono" value={urlText} onChange={(e) => setUrlText(e.target.value)} placeholder="http://sbi-kyc-update.xn--p1ai/app.apk" />
            <div className="actions">
              <button type="button" className="btn btn-primary" onClick={() => checkUrl()}>Check Link Text Only</button>
              <button type="button" className="chip-btn" onClick={() => checkUrl("http://sbi-kyc.xn--p1ai/login/update.apk")}>
                Example: Homograph + APK
              </button>
              <button type="button" className="chip-btn" onClick={() => checkUrl("https://bit.ly/3demo")}>
                Example: URL Shortener
              </button>
            </div>
          </div>
        )}

        {tab === "upi" && (
          <div>
            <label className="field-label" htmlFor="upi-box">Paste upi:// QR string or upload a QR photo:</label>
            <input id="upi-box" className="input mono" value={upiText} onChange={(e) => setUpiText(e.target.value)} placeholder="upi://pay?pa=example@ybl&pn=Name&am=5000" />
            <div className="actions">
              <button type="button" className="btn btn-primary" onClick={() => checkUpi()}>Explain UPI Request</button>
              <button type="button" className="chip-btn" onClick={() => checkUpi("upi://pay?pa=prize-claim@ybl&pn=KBC%20Lottery&am=4999&cu=INR&tn=Processing")}>
                Example: Refund/Prize QR Trap
              </button>
              <label className="chip-btn" style={{ cursor: "pointer" }}>
                Scan QR Image
                <input type="file" accept="image/*" className="sr-only" onChange={(e) => { const f = e.target.files?.[0]; if (f) decodeQrImg(f); }} />
              </label>
            </div>
          </div>
        )}

        {tab === "shot" && (
          <div>
            <p>Upload a message screenshot — Amazon Bedrock Nova Lite behind WordGuardrail extracts only visible text so you can confirm/edit it before rule evaluation.</p>
            <div className="actions">
              <label className="btn btn-primary" style={{ cursor: "pointer" }}>
                <ImageIcon size={18} /> Choose Screenshot (PNG/JPG)
                <input type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" onChange={(e) => { const f = e.target.files?.[0]; if (f) runScreenshotOcr(f); }} />
              </label>
            </div>
            {shotReady && (
              <div style={{ marginTop: 14 }}>
                <label className="field-label" htmlFor="shot-confirm-box">Confirm or edit extracted text:</label>
                <textarea id="shot-confirm-box" className="textarea" value={shotText} onChange={(e) => setShotText(e.target.value)} />
                <div className="actions">
                  <button type="button" className="btn btn-primary" onClick={() => checkMsg(shotText)}>
                    Confirm Text &amp; Run Rules
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {tab === "voice" && (
          <div>
            <p>Speak what happened in Hindi or English — Amazon Transcribe drafts the transcript for your confirmation, then applies our fixed triage tree.</p>
            <div className="actions" style={{ alignItems: "center" }}>
              <select aria-label="Spoken language" className="select" style={{ width: "auto" }} value={voiceLang} onChange={(e) => setVoiceLang(e.target.value)}>
                <option value="hi-IN">Hindi (hi-IN)</option>
                <option value="en-IN">Indian English (en-IN)</option>
              </select>
              <button type="button" className={`btn ${recording ? "btn-coral" : "btn-primary"}`} onClick={toggleRecord}>
                {recording ? <><Square size={18} /> Stop &amp; Transcribe</> : <><Mic size={18} /> Record Voice</>}
              </button>
              <button type="button" className="chip-btn" onClick={() => { setVoiceText("I installed a wedding APK and shared my bank OTP"); setVoiceReady(true); }}>
                Use Sample Transcript
              </button>
            </div>
            {voiceReady && (
              <div style={{ marginTop: 14 }}>
                <label className="field-label" htmlFor="v-tx">Confirm what we understood:</label>
                <textarea id="v-tx" className="textarea" value={voiceText} onChange={(e) => setVoiceText(e.target.value)} />
                <div className="actions">
                  <button type="button" className="btn btn-primary" onClick={confirmVoiceTriage}>
                    Confirm &amp; Show Recovery Steps
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {err && <div className="verdict-box verdict-danger" role="alert">{err}</div>}
        {scanOut && <ResultView scan={scanOut} fileName={outLabel} />}
        {upiResult && (
          <div className="verdict-box verdict-danger">
            <h3>{upiResult.pin_warning.hi}</h3>
            <p style={{ marginTop: 6 }}>{upiResult.pin_warning.en}</p>
            <p className="mono" style={{ marginTop: 10 }}>
              Payee: {upiResult.upi.payee_name} ({upiResult.upi.payee_vpa}) | Amount: {upiResult.upi.amount} {upiResult.upi.currency} | Note: {upiResult.upi.note}
            </p>
          </div>
        )}
        {triage && (
          <div className="verdict-box verdict-caution">
            <h3>Recommended First-Hour Steps / तत्काल बचाव चरण</h3>
            <ul style={{ margin: "10px 0 0 18px" }}>
              {triage.steps_hi.map((s, i) => <li key={`hi-${i}`}>{s}</li>)}
              {triage.steps_en.map((s, i) => <li key={`en-${i}`}>{s}</li>)}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}
