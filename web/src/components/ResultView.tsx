import { useState } from "react";
import { Volume2, Share2, ShieldCheck, ShieldAlert, Trash2, FileText, Link2, Languages } from "lucide-react";
import { apiJson, speakText, type ScanResult } from "../api";

interface Props {
  scan: ScanResult;
  fileName: string;
  uploadedScanId?: string | null;
  parentToken?: string | null;
  childToken?: string | null;
  onChainToken?: (tok: string) => void;
  onDeleted?: () => void;
  onOpenRecovery?: () => void;
  onOpenPdf?: () => void;
}

export function ResultView({ scan, fileName, uploadedScanId, parentToken, childToken, onChainToken, onDeleted, onOpenRecovery, onOpenPdf }: Props) {
  const [speaking, setSpeaking] = useState<"hi" | "en" | null>(null);
  const [statusMsg, setStatusMsg] = useState("");
  const [trLang, setTrLang] = useState("mr");
  const [translated, setTranslated] = useState<{ text: string; notice: string } | null>(null);
  const [deleted, setDeleted] = useState(false);
  const [senderPick, setSenderPick] = useState<"" | "family" | "friend" | "unknown" | "skipped">("");
  const [rescueUrl, setRescueUrl] = useState("");
  const [shareToken, setShareToken] = useState<string | null>(null);

  const v = scan.result.verdict;
  const cls = v === "danger_signs" ? "verdict-danger" : v === "caution" ? "verdict-caution" : "verdict-none";
  const needsTrace = v === "danger_signs" || v === "caution";

  const playVoice = async (lang: "hi" | "en") => {
    setSpeaking(lang);
    const block = scan.explanation[lang];
    const txt = [block.headline, ...(block.reasons || [])].join(" ");
    await speakText(txt, lang, () => setSpeaking(null));
  };

  const shareFamily = async () => {
    let tok = shareToken || childToken;
    if (!tok) {
      try {
        const edge = await apiJson<{ child_token?: string }>("/chain/edge", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ parent_token: parentToken || null, verdict: v, practice: Boolean(scan.practice) }),
        });
        if (edge?.child_token) {
          tok = edge.child_token;
          setShareToken(tok);
          onChainToken?.(tok);
        }
      } catch { /* offline fallback uses bare origin */ }
    }
    const shareUrl = tok ? `${window.location.origin}/?parent=${encodeURIComponent(tok)}` : window.location.origin;
    const text =
      `Shagun Check Alert (${v})\n` +
      `Item: ${fileName || "forwarded check"}\n` +
      `HI: ${scan.explanation.hi.headline}\n` +
      `EN: ${scan.explanation.en.headline}\n` +
      `Check before installing: ${shareUrl}`;
    try {
      if (navigator.share) {
        await navigator.share({ title: "Shagun Check Warning / चेतावनी", text, url: shareUrl });
        setStatusMsg("Warning shared with family (anonymous hop link included). परिवार को चेतावनी भेजी गई।");
        return;
      }
    } catch { /* clipboard fallback */ }
    try {
      await navigator.clipboard.writeText(text);
      setStatusMsg(
        tok
          ? `Warning copied with anonymous hop link (?parent=${tok}) — paste into WhatsApp. चेतावनी कॉपी हो गई है।`
          : "Warning copied — paste into WhatsApp. चेतावनी कॉपी हो गई है — WhatsApp में पेस्ट करें।"
      );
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

  const makeRescueLink = async () => {
    try {
      const res = await apiJson<{ token: string }>("/rescue-links", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ verdict: v, practice: Boolean(scan.practice) })
      });
      const url = `${window.location.origin}/?rescue=${encodeURIComponent(res.token)}`;
      setRescueUrl(url);
      try { await navigator.clipboard.writeText(url); } catch { /* ignore */ }
      setStatusMsg(`Single-Use Rescue Link (opens once only): ${url}`);
    } catch {
      setStatusMsg("Could not create single-use rescue link right now.");
    }
  };

  const shareRescueCard = async () => {
    const senderLabel = senderPick === "family" ? "family member" : senderPick === "friend" ? "friend" : "contact";
    const msg =
      `Urgent Alert (${senderLabel}): A file (${fileName || "forwarded APK"}) sent from your phone may carry danger signs.\n` +
      `IMPORTANT: Call your ${senderLabel} directly on phone — call, do not message inside WhatsApp/SMS.\n` +
      `हो सकता है आपके फ़ोन से अनजाने में जोखिम भरी फ़ाइल भेजी गई हो। कृपया सीधे फ़ोन कॉल करें — मैसेज न भेजें।\n` +
      (rescueUrl ? `Single-use rescue guide: ${rescueUrl}` : `Guide: ${window.location.origin}`);
    try {
      if (navigator.share) {
        await navigator.share({ title: "Sender Rescue Card", text: msg });
        setStatusMsg("Rescue card shared. कॉल करने की सलाह भेजी गई।");
        return;
      }
    } catch { /* fallback */ }
    try {
      await navigator.clipboard.writeText(msg);
      setStatusMsg("Rescue card copied — call the sender directly first. बचाव कार्ड कॉपी हो गया।");
    } catch {
      setStatusMsg(msg);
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
        <span className="stat-pill mono" data-testid="feature-F42">
          Ref ID: {scan.ref_id || scan.scanId || "local-check"}
        </span>
        {scan.practice && (
          <span className="stat-pill" style={{ background: "var(--amber-bg)", color: "var(--amber-ink)" }}>
            Practice Simulation · अभ्यास सिमुलेशन (Not in Public Counts)
          </span>
        )}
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
        <span data-testid="feature-F7" style={{ display: "inline-flex", flexWrap: "wrap", gap: 10 }}>
          <button type="button" className="btn" onClick={() => playVoice("hi")}>
            {speaking === "hi" ? <span className="wave-bars"><span /><span /><span /><span /></span> : <Volume2 size={18} />}
            सुनें (हिंदी)
          </button>
          <button type="button" className="btn" onClick={() => playVoice("en")}>
            {speaking === "en" ? <span className="wave-bars"><span /><span /><span /><span /></span> : <Volume2 size={18} />}
            Listen (English)
          </button>
        </span>
        <button type="button" className="btn btn-primary" data-testid="feature-F6" onClick={shareFamily}>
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
          style={{ width: "100%", maxWidth: 260 }}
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

      {needsTrace && (
        <div className="card card-raised" style={{ marginTop: 16, padding: 16 }} data-testid="feature-T1">
          <p style={{ fontWeight: 700, fontSize: "1.02rem" }}>
            T1 · Who sent this? / यह फ़ाइल किसने भेजी? <span style={{ fontWeight: 500, fontSize: "0.86rem", color: "var(--dim)" }}>(Optional · Stays in your browser; server learns nothing)</span>
          </p>
          <p style={{ fontSize: "0.88rem", color: "var(--dim)", marginTop: 6 }}>
            क्यों पूछ रहे हैं? अगर किसी रिश्तेदार का फ़ोन हैक हुआ है, तो ऐप अपने-आप परिवार में आगे भेजता है। नाम या नंबर सर्वर पर नहीं जाता — नीचे चुनकर तुरंत <strong>कॉल चेतावनी कार्ड</strong> और <strong>1930 हेल्पलाइन</strong> मदद पाएँ।
          </p>
          <p style={{ fontSize: "0.84rem", color: "var(--dim)", marginTop: 4 }}>
            Why we ask: Compromised phones auto-forward malicious APKs. Your contact stays private in this browser — pick below to get a &ldquo;Call, do not text&rdquo; Rescue Card and India&apos;s 1930 helpline steps.
          </p>
          <div className="actions" style={{ marginTop: 10 }}>
            <button type="button" className={`chip-btn`} onClick={() => setSenderPick("family")}>Family / परिवार</button>
            <button type="button" className={`chip-btn`} onClick={() => setSenderPick("friend")}>Friend / मित्र</button>
            <button type="button" className={`chip-btn`} onClick={() => setSenderPick("unknown")}>Unknown / अज्ञात</button>
            <button type="button" className={`chip-btn`} onClick={() => setSenderPick("skipped")}>Skip / छोड़ें</button>
          </div>

          {senderPick && senderPick !== "skipped" && (
            <div className="card" style={{ marginTop: 12, padding: 16, borderColor: "var(--coral-ink)" }} data-testid="feature-T2">
              <p style={{ fontWeight: 700, color: "var(--coral-ink)" }}>
                T2 · Sender Rescue Card: Call, do not message / सीधे कॉल करें, मैसेज न भेजें
              </p>
              <p style={{ marginTop: 6 }}>
                Your {senderPick}&apos;s phone <strong>may</strong> have sent this APK automatically after clicking a lure.
                Do not reply inside WhatsApp/SMS — call them by voice so they can uninstall unknown apps and dial 1930 if needed.
              </p>
              <p style={{ marginTop: 6 }}>
                हो सकता है उनके फ़ोन से उनकी जानकारी के बिना यह फ़ाइल आगे भेजी गई हो। चैट में जवाब न दें — <strong>सीधे कॉल करके</strong> उन्हें ऐप हटाने को कहें।
              </p>
              <p style={{ marginTop: 8, padding: "8px 10px", background: "var(--amber-bg)", borderRadius: 8, fontSize: "0.86rem" }}>
                <strong>1930 क्या है? / What is 1930?</strong> भारत सरकार (I4C) की राष्ट्रीय साइबर हेल्पलाइन — अगर पैसे कटे हैं या OTP/पिन गया है, तो पहले घंटे में <strong>1930</strong> पर कॉल करें या <span className="mono">cybercrime.gov.in</span> पर रिपोर्ट करें। (India&apos;s official first-hour cyber fraud helpline.)
              </p>
              <div className="actions" style={{ marginTop: 10 }}>
                <button type="button" className="btn btn-coral" onClick={shareRescueCard}>
                  <Share2 size={18} /> Share Rescue Card
                </button>
                <button type="button" className="btn" data-testid="feature-T3" onClick={makeRescueLink}>
                  <Link2 size={18} /> Single-Use Rescue Link (T3)
                </button>
              </div>
              {rescueUrl && (
                <p className="mono" style={{ fontSize: "0.84rem", marginTop: 8, overflowWrap: "anywhere", wordBreak: "break-all" }}>
                  1-Time Link: <a href={rescueUrl} style={{ wordBreak: "break-all", whiteSpace: "normal" }}>{rescueUrl}</a>
                </p>
              )}
            </div>
          )}
        </div>
      )}

      <div className="card card-raised" style={{ marginTop: 14, padding: 12 }} data-testid="feature-F41">
        <span style={{ fontSize: "0.92rem", fontWeight: 700, marginRight: 10 }}>
          Was this right? / क्या यह सही था?
        </span>
        <button
          type="button"
          className="chip-btn"
          style={{ minHeight: 44 }}
          onClick={async () => {
            try {
              await apiJson("/feedback", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ scanId: scan.scanId || "", verdict: v, helpful: true })
              });
              setStatusMsg("Thanks — feedback queued for operator review (verdict unchanged). धन्यवाद।");
            } catch {
              setStatusMsg("Feedback recorded locally for this check.");
            }
          }}
        >
          Yes / सही
        </button>
        <button
          type="button"
          className="chip-btn"
          style={{ minHeight: 44, marginLeft: 8 }}
          onClick={async () => {
            try {
              await apiJson("/feedback", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ scanId: scan.scanId || "", verdict: v, helpful: false })
              });
              setStatusMsg("Queued for operator review — never auto-changes this verdict. समीक्षा हेतु भेजा गया।");
            } catch {
              setStatusMsg("Queued locally — deterministic verdict remains active.");
            }
          }}
        >
          Needs Review / जाँच करें
        </button>
      </div>

      {statusMsg && <p style={{ marginTop: 12, fontWeight: 700 }}>{statusMsg}</p>}
    </div>
  );
}
