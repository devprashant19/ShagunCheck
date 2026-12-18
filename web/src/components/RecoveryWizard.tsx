import { lazy, Suspense, useEffect, useState } from "react";
import { PhoneCall, ExternalLink, Volume2, ArrowLeft, ArrowRight, WifiOff, Clock, ShieldCheck } from "lucide-react";
import { speakText } from "../api";
const GoldenHourTimelineSvg = lazy(() => import("./Charts").then((m) => ({ default: m.GoldenHourTimelineSvg })));

const VERIFIED_HELPLINES = [
  {
    name: "National Cyber Crime Helpline / राष्ट्रीय साइबर हेल्पलाइन",
    contact: "1930",
    href: "tel:1930",
    source: "I4C, Ministry of Home Affairs (24x7 financial fraud hold)",
    verifiedOn: "2026-12-18"
  },
  {
    name: "National Cyber Crime Portal / राष्ट्रीय साइबर पोर्टल",
    contact: "cybercrime.gov.in",
    href: "https://cybercrime.gov.in",
    source: "I4C official reporting portal (Online Financial Fraud)",
    verifiedOn: "2026-12-18"
  },
  {
    name: "CERT-In Advisories / भारतीय साइबर सुरक्षा टीम",
    contact: "cert-in.org.in",
    href: "https://www.cert-in.org.in",
    source: "MeitY CERT-In official advisory source",
    verifiedOn: "2026-12-18"
  }
];

function isStale90(isoDate: string): boolean {
  const ts = Date.parse(isoDate);
  if (Number.isNaN(ts)) return true;
  return (Date.now() - ts) / 86_400_000 > 90;
}

const STEPS = [
  {
    title: "1. Cut Internet & Airplane Mode / मोबाइल डेटा बंद करें",
    hi: "अभी अपने फ़ोन का Mobile Data और Wi-Fi बंद करें, या Airplane Mode चालू करें। इससे ऐप आपके OTP और कॉन्टैक्ट बाहर नहीं भेज पाएगा।",
    en: "Turn off Mobile Data and Wi-Fi right now, or switch on Airplane Mode. This stops the app from forwarding OTPs and contacts.",
    action: null
  },
  {
    title: "2. Call Your Bank From Another Phone / दूसरे फ़ोन से बैंक को कॉल करें",
    hi: "किसी परिवारजन के दूसरे फ़ोन से अपने बैंक के आधिकारिक कस्टमर केयर नंबर पर कॉल करें। UPI, नेट बैंकिंग और कार्ड तुरंत ब्लॉक करवाएँ।",
    en: "Use a family member's phone (not this phone) to call your bank's official helpline. Freeze UPI, net banking, and cards immediately.",
    action: null
  },
  {
    title: "3. Dial 1930 Immediately / तुरंत 1930 पर कॉल करें",
    hi: "दूसरे फ़ोन से राष्ट्रीय साइबर क्राइम हेल्पलाइन 1930 पर तुरंत कॉल करें (24x7 सेवा)। ट्रांज़ैक्शन UTR/ID, तारीख और रकम तैयार रखें।",
    en: "Dial the National Cybercrime Helpline 1930 from another phone (24x7). Keep transaction UTR/ID, date, and amount ready so banks can hold funds.",
    action: { label: "Call 1930 / 1930 कॉल करें", href: "tel:1930" }
  },
  {
    title: "4. Report on cybercrime.gov.in / पोर्टल पर शिकायत दर्ज करें",
    hi: "दूसरे डिवाइस से आधिकारिक पोर्टल cybercrime.gov.in पर 'Online Financial Fraud' में शिकायत दर्ज करें और Acknowledgment नंबर संभाल कर रखें।",
    en: "From another device, file a report at cybercrime.gov.in under 'Online Financial Fraud'. Upload screenshots and save your Acknowledgment Number.",
    action: { label: "Open cybercrime.gov.in", href: "https://cybercrime.gov.in" }
  },
  {
    title: "5. Remove the App With Help / मदद लेकर ऐप हटाएँ",
    hi: "Airplane Mode चालू रखते हुए Settings → Apps में जाएँ, Accessibility या Device Admin बंद करें, फिर ऐप Uninstall करें। पैसे या OTP गए हों तो फ़ोटो बैकअप लेकर Factory Reset करें।",
    en: "Keeping Airplane Mode on, go to Settings → Apps, disable Accessibility or Device Admin if active, then Uninstall. If OTPs/money moved, back up photos and Factory Reset.",
    action: null
  }
];

export function RecoveryWizard() {
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [panicActive, setPanicActive] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState(3600);
  const step = STEPS[idx];

  useEffect(() => {
    if (!panicActive) return;
    const id = window.setInterval(() => {
      setSecondsLeft((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(id);
  }, [panicActive]);

  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const secs = String(secondsLeft % 60).padStart(2, "0");

  const listen = async () => {
    setPlaying(true);
    await speakText(`${step.hi} ${step.en}`, "hi", () => setPlaying(false));
  };

  const listen1930Digits = async () => {
    setPlaying(true);
    await speakText("तुरंत कॉल करें / Call immediately", "hi", () => setPlaying(false), "1930");
  };

  return (
    <section id="recover" className="section reveal">
      <div className="section-head">
        <span className="eyebrow">
          <WifiOff size={14} /> Offline Ready (PWA) · Golden Hour 1930
        </span>
        <h2 className="section-title">Already installed it? First-Hour Steps / मैंने इंस्टॉल कर लिया है</h2>
        <p className="lede">
          Official I4C (<code className="mono">1930</code> / <code className="mono">cybercrime.gov.in</code>) golden-hour action steps cached offline by the Service Worker so they open even in Airplane Mode.
        </p>
      </div>

      <div className="card" data-testid="feature-F4" style={{ borderWidth: 2, borderColor: "var(--coral-ink)" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
          <span className="stat-pill mono" style={{ background: "var(--coral-bg)", color: "var(--coral-ink)" }}>
            STEP {idx + 1} OF {STEPS.length} / चरण {idx + 1}
          </span>
          <div style={{ display: "flex", gap: 6 }}>
            {STEPS.map((_, i) => (
              <button
                key={i}
                type="button"
                aria-label={`Jump to recovery step ${i + 1}`}
                onClick={() => setIdx(i)}
                style={{
                  width: 44, height: 44, borderRadius: "50%", border: "1px solid var(--line-strong)",
                  background: i === idx ? "var(--deep)" : i < idx ? "var(--ok-bg)" : "var(--raised)",
                  color: i === idx ? "var(--deep-fg)" : "var(--text)", fontWeight: 700, cursor: "pointer"
                }}
              >
                {i + 1}
              </button>
            ))}
          </div>
        </div>

        <Suspense fallback={null}><GoldenHourTimelineSvg activeStep={idx} /></Suspense>
        <h3 style={{ fontFamily: "var(--font-display)", fontSize: "1.65rem", marginTop: 14 }}>{step.title}</h3>
        <p style={{ marginTop: 12, fontSize: "1.12rem", fontWeight: 600 }}>{step.hi}</p>
        <p style={{ marginTop: 8, color: "var(--dim)" }}>{step.en}</p>

        <div className="actions">
          {step.action && (
            <a
              className="btn btn-coral"
              href={step.action.href}
              target={step.action.href.startsWith("http") ? "_blank" : undefined}
              rel={step.action.href.startsWith("http") ? "noopener noreferrer" : undefined}
            >
              {step.action.href.startsWith("tel:") ? <PhoneCall size={18} /> : <ExternalLink size={18} />}
              {step.action.label}
            </a>
          )}
          <button type="button" className="btn" onClick={listen}>
            {playing ? <span className="wave-bars"><span /><span /><span /><span /></span> : <Volume2 size={18} />}
            सुनें / Listen
          </button>
          <button type="button" className="btn" data-testid="feature-F54" onClick={listen1930Digits}>
            <Volume2 size={18} /> 1930 अंक सुनें / 1930 Digits
          </button>
          <button type="button" className="btn" disabled={idx === 0} onClick={() => setIdx(Math.max(0, idx - 1))}>
            <ArrowLeft size={18} /> Back / पीछे
          </button>
          <button type="button" className="btn btn-primary" disabled={idx === STEPS.length - 1} onClick={() => setIdx(Math.min(STEPS.length - 1, idx + 1))}>
            Next / अगला <ArrowRight size={18} />
          </button>
        </div>

        <div className="grid-2" style={{ marginTop: 18 }}>
          <div data-testid="feature-F37" style={{ padding: 14, borderRadius: 12, border: "1px solid var(--line)", background: "rgba(255,255,255,0.03)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
              <strong style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <Clock size={16} /> Golden-Hour Timer (60 min)
              </strong>
              <span className="mono" style={{ fontSize: "1.25rem", fontWeight: 800, color: "var(--coral-ink)" }}>
                {mins}:{secs}
              </span>
            </div>
            <p style={{ fontSize: "0.85rem", color: "var(--dim)", marginTop: 4 }}>
              Runs strictly inside your browser — zero timer state or personal data leaves this device.
            </p>
            <div className="actions" style={{ marginTop: 8 }}>
              <button type="button" className="btn btn-coral" onClick={() => setPanicActive((v) => !v)}>
                {panicActive ? "Pause Timer / रोकें" : "Start 60-Min Timer / टाइमर शुरू करें"}
              </button>
              <button type="button" className="btn" onClick={() => { setPanicActive(false); setSecondsLeft(3600); }}>
                Reset / रीसेट
              </button>
            </div>
          </div>

          <div data-testid="feature-F38" style={{ padding: 14, borderRadius: 12, border: "1px solid var(--line)", background: "rgba(255,255,255,0.03)" }}>
            <strong style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <ShieldCheck size={16} /> Verified Official Helplines (90-day check)
            </strong>
            <ul style={{ listStyle: "none", padding: 0, margin: "8px 0 0", display: "grid", gap: 6, fontSize: "0.86rem" }}>
              {VERIFIED_HELPLINES.map((h) => {
                const stale = isStale90(h.verifiedOn);
                return (
                  <li key={h.contact} style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 6 }}>
                    <span>
                      <strong>{h.contact}</strong> · {h.source}
                    </span>
                    <span className="mono" style={{ color: stale ? "var(--coral-ink)" : "var(--dim)" }}>
                      {stale ? `STALE (>90d: ${h.verifiedOn})` : `Verified ${h.verifiedOn}`}
                    </span>
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}
