import { useState } from "react";
import { Volume2, Share2, ShieldCheck, ShieldAlert, Trash2, FileText, Link2, Languages } from "lucide-react";
import { apiJson, speakText, type ScanResult } from "../api";

interface Props {
  scan: ScanResult;
  fileName: string;
  uploadedScanId?: string | null;
  onDeleted?: () => void;
  onOpenRecovery?: () => void;
  onOpenPdf?: () => void;
}

export function ResultView({ scan, fileName, uploadedScanId, onDeleted, onOpenRecovery, onOpenPdf }: Props) {
  const [speaking, setSpeaking] = useState<"hi" | "en" | null>(null);
  const [statusMsg, setStatusMsg] = useState("");
  const [trLang, setTrLang] = useState("mr");
  const [translated, setTranslated] = useState<{ text: string; notice: string } | null>(null);
  const [deleted, setDeleted] = useState(false);

  const v = scan.result.verdict;
  const cls = v === "danger_signs" ? "verdict-danger" : v === "caution" ? "verdict-caution" : "verdict-none";

  const playVoice = async (lang: "hi" | "en") => {
    setSpeaking(lang);
    const block = scan.explanation[lang];
    const txt = [block.headline, ...(block.reasons || [])].join(" ");
    await speakText(txt, lang, () => setSpeaking(null));
  };

  const shareFamily = async () => {
    const text =
      `Shagun Check Alert (${v})\n` +
      `Item: ${fileName || "forwarded check"}\n` +
      `HI: ${scan.explanation.hi.headline}\n` +
      `EN: ${scan.explanation.en.headline}\n` +
      `Check before installing: ${window.location.origin}`;
    try {
      if (navigator.share) {
        await navigator.share({ title: "Shagun Check Warning / चेतावनी", text, url: window.location.origin });
        setStatusMsg("Warning shared with family. परिवार को चेतावनी भेजी गई।");
        return;
      }
    } catch { /* clipboard fallback */ }
    try {
      await navigator.clipboard.writeText(text);
      setStatusMsg("Warning copied — paste into WhatsApp. चेतावनी कॉपी हो गई है — WhatsApp में पेस्ट करें।");
    } catch {
      setStatusMsg(text);
    }
  };

  const makeHelperLink = async () => {
    const sid = uploadedScanId || scan.scanId;
    if (!sid) return;
    try {
      const res = await apiJson<{ token: string }>("/helper-links", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scanId: sid, ttl_seconds: 3600 })
      });
      const url = `${window.location.origin}/?helper=${encodeURIComponent(res.token)}`;
      try { await navigator.clipboard.writeText(url); } catch { /* ignore */ }
      setStatusMsg(`Relative Helper Link (1h TTL): ${url}`);
    } catch {
      setStatusMsg("Helper links require a completed server scanId. पूर्ण सर्वर स्कैन के लिए मदद लिंक बनता है।");
    }
  };

  const runTranslate = async () => {
    const src = [scan.explanation.en.headline, ...(scan.explanation.en.reasons || [])].join(" ");
    try {
      const res = await apiJson<{ translated_text: string; notice: string }>("/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: src, target_lang: trLang })
      });
      setTranslated({ text: res.translated_text, notice: res.notice });
    } catch {
      setStatusMsg("Translation service busy right now. अनुवाद अभी उपलब्ध नहीं है।");
    }
  };

  const deleteNow = async () => {
    if (!uploadedScanId) return;
    try {
      await apiJson(`/scans/${uploadedScanId}`, { method: "DELETE" });
      setDeleted(true);
      setStatusMsg("Uploaded file & scan record deleted now. अपलोड और रिकॉर्ड अभी हटा दिए गए हैं।");
      onDeleted?.();
    } catch {
      setStatusMsg("Could not delete right now; auto-expires within 24h.");
    }
  };

  return (
    <div className={`verdict-box ${cls}`} role="region" aria-live="polite">
      <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 12 }}>
        {scan.skipped_upload && (
          <span className="stat-pill">
            <ShieldCheck size={16} /> Hash Hit — Skipped Upload (Data Saved)
          </span>
        )}
        {scan.result.official_signer_verified === true && (
          <span className="stat-pill">
            <ShieldCheck size={16} /> Verified Signer: {scan.result.official_publisher}
          </span>
        )}
        {scan.guardduty_status && (
          <span className="stat-pill mono">GuardDuty: {scan.guardduty_status}</span>
        )}
        {scan.result.rules_version && (
          <span className="stat-pill mono">Rules: {scan.result.rules_version}</span>
        )}
      </div>

      {(["hi", "en"] as const).map((lang) => (
        <div key={lang} style={{ marginBottom: 14 }}>
          <h3 style={{ fontSize: "1.35rem", display: "flex", alignItems: "center", gap: 8 }}>
            {v === "danger_signs" ? <ShieldAlert size={22} /> : <ShieldCheck size={22} />}
            {scan.explanation[lang].headline}
          </h3>
          {scan.reworded?.[lang] && <p style={{ marginTop: 6, fontStyle: "italic" }}>{scan.reworded[lang]}</p>}
          <ul style={{ margin: "8px 0 0 18px" }}>
            {(scan.explanation[lang].reasons || []).map((r, idx) => (
              <li key={idx}>{r}</li>
            ))}
          </ul>
        </div>
      ))}

      {scan.links && scan.links.length > 0 && (
        <p className="mono" style={{ fontSize: "0.86rem", marginTop: 10 }}>
          Campaign links: {scan.links.map((l) => `${l.kind} [${l.strength}: ${l.count}]`).join(" · ")} (shared host is weak evidence)
        </p>
      )}

      <div className="actions">
        <button type="button" className="btn" onClick={() => playVoice("hi")}>
          {speaking === "hi" ? <span className="wave-bars"><span /><span /><span /><span /></span> : <Volume2 size={18} />}
          सुनें (हिंदी)
        </button>
        <button type="button" className="btn" onClick={() => playVoice("en")}>
          {speaking === "en" ? <span className="wave-bars"><span /><span /><span /><span /></span> : <Volume2 size={18} />}
          Listen (English)
        </button>
        <button type="button" className="btn btn-primary" onClick={shareFamily}>
          <Share2 size={18} /> Warn Family / परिवार को सावधान करें
        </button>
        {onOpenRecovery && (
          <button type="button" className="btn btn-coral" onClick={onOpenRecovery}>
            I Already Installed It / 1930 मदद
          </button>
        )}
        {onOpenPdf && (
          <button type="button" className="btn" onClick={onOpenPdf}>
            <FileText size={18} /> Complaint PDF / शिकायत PDF
          </button>
        )}
        {(uploadedScanId || scan.scanId) && (
          <button type="button" className="btn" onClick={makeHelperLink}>
            <Link2 size={18} /> Relative Helper Link
          </button>
        )}
        {uploadedScanId && (
          <button type="button" className="btn" disabled={deleted} onClick={deleteNow}>
            <Trash2 size={18} /> {deleted ? "Deleted" : "Delete My Upload Now"}
          </button>
        )}
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center", marginTop: 14 }}>
        <Languages size={18} />
        <select
          aria-label="Translate verdict into another Indian language"
          className="select"
          style={{ width: "auto", minWidth: 210 }}
          value={trLang}
          onChange={(e) => setTrLang(e.target.value)}
        >
          <option value="mr">Marathi / मराठी</option>
          <option value="ta">Tamil / தமிழ்</option>
          <option value="te">Telugu / తెలుగు</option>
          <option value="bn">Bengali / বাংলা</option>
          <option value="gu">Gujarati / ગુજરાતી</option>
        </select>
        <button type="button" className="btn" onClick={runTranslate}>
          Translate (Machine) / अनुवाद
        </button>
      </div>

      {translated && (
        <div className="card card-raised" style={{ marginTop: 12, padding: 14 }}>
          <p>{translated.text}</p>
          <p style={{ fontSize: "0.82rem", color: "var(--dim)", marginTop: 4 }}>{translated.notice}</p>
        </div>
      )}

      {statusMsg && <p style={{ marginTop: 12, fontWeight: 700 }}>{statusMsg}</p>}
    </div>
  );
}
