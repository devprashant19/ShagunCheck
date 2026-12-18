import { lazy, Suspense, useState } from "react";
import { PhoneCall, ExternalLink, Volume2, ArrowLeft, ArrowRight, WifiOff } from "lucide-react";
import { speakText } from "../api";
const GoldenHourTimelineSvg = lazy(() => import("./Charts").then((m) => ({ default: m.GoldenHourTimelineSvg })));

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
  const step = STEPS[idx];

  const listen = async () => {
    setPlaying(true);
    await speakText(`${step.hi} ${step.en}`, "hi", () => setPlaying(false));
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
          <button type="button" className="btn" disabled={idx === 0} onClick={() => setIdx(Math.max(0, idx - 1))}>
            <ArrowLeft size={18} /> Back / पीछे
          </button>
          <button type="button" className="btn btn-primary" disabled={idx === STEPS.length - 1} onClick={() => setIdx(Math.min(STEPS.length - 1, idx + 1))}>
            Next / अगला <ArrowRight size={18} />
          </button>
        </div>
      </div>
    </section>
  );
}
