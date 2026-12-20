import { useEffect } from "react";
import { Compass, ArrowLeft, ArrowRight, X, CheckCircle2 } from "lucide-react";

export interface TourStop {
  id: string;
  targetId: string;
  badge: string;
  title: string;
  hi: string;
  en: string;
  ctaLabel?: string;
}

export const TOUR_STOPS: TourStop[] = [
  {
    id: "hero",
    targetId: "top",
    badge: "Stop 1 · Welcome & Civic Story",
    title: "Hindi-First Protection Before Install",
    hi: "यहाँ परिवार का कोई भी सदस्य बिना लॉगिन के संदिग्ध APK, मैसेज, लिंक या UPI QR की जाँच कर सकता है।",
    en: "Inspect forwarded wedding-card APKs, challans, messages, or QR codes with zero login — protected end-to-end on AWS."
  },
  {
    id: "apk",
    targetId: "check",
    badge: "Stop 2 · Hash-First & Official Signers",
    title: "Zero-Upload Hash Lookup & Signer Allowlist",
    hi: "ब्राउज़र पहले फ़ाइल का SHA-256 हैश जाँचता है; ज्ञात फ़ाइल बिना डेटा खर्च किए तुरंत जाँची जाती है।",
    en: "Your phone computes SHA-256 locally first to save mobile data, verifies mParivahan/DigiLocker/mAadhaar certs, or generates a Hindi Complaint PDF.",
    ctaLabel: "Try Live Hash-Skip Demo"
  },
  {
    id: "scam-lab",
    targetId: "scam-lab",
    badge: "Stop 3 · Everyday Scam Lab",
    title: "Message, Link (0 Network), UPI QR, Vision & Voice",
    hi: "डिजिटल अरेस्ट, बिजली बिल या केवाईसी मैसेज, नकली लिंक, UPI QR और स्क्रीनशॉट की जाँच एक ही जगह।",
    en: "Test Digital Arrest messages, text-only URL analysis (zero outbound fetches), UPI PIN traps, Nova Lite Vision OCR, and Transcribe triage."
  },
  {
    id: "recover",
    targetId: "recover",
    badge: "Stop 4 · Offline Golden-Hour Wizard",
    title: "5-Step 1930 Recovery Guide (Works in Airplane Mode)",
    hi: "यदि ऐप इंस्टॉल हो गया हो, तो ऑफ़लाइन भी 5 आसान चरणों में 1930 और बैंक फ़्रीज़ की मदद मिलती है।",
    en: "Cached by the PWA Service Worker (sw.js) so victims keep 1930 and cybercrime.gov.in steps even after switching off mobile data."
  },
  {
    id: "proof",
    targetId: "proof",
    badge: "Stop 5 · Measured Accuracy & Load Graphs",
    title: "242 Real APKs · 50-Concurrent Verified",
    hi: "151 असली मालवेयर और 91 सामान्य ऐप (ब्लाइंड v4 + बेसलाइन) पर सटीकता मापी गई है — कोई बनावटी डेटा नहीं।",
    en: "Explore blind India lure & multi-family charts (36/47 spyware, 16/16 India lures, 0/55 false alarms; +16/18 baseline) and live 5/20/50 AWS benchmarks."
  },
  {
    id: "aws",
    targetId: "aws",
    badge: "Stop 6 · AWS Air-Gap, GuardDuty & Cedar",
    title: "Enforced Outside the Model in AWS Infrastructure",
    hi: "विश्लेषण करने वाला VPC इंटरनेट से कटा रहता है (nat=0), और Cedar नीति अनधिकृत टूल कॉल रोकती है।",
    en: "Container Lambda runs with zero internet route, GuardDuty S3 adds malware scanning, and AgentCore PolicyEngine enforces tool limits."
  }
];

interface Props {
  activeIdx: number | null;
  onChange: (idx: number | null) => void;
  onTriggerHashDemo?: () => void;
}

export function TourGuide({ activeIdx, onChange, onTriggerHashDemo }: Props) {
  useEffect(() => {
    document.querySelectorAll(".tour-focus").forEach((el) => el.classList.remove("tour-focus"));
    if (activeIdx === null) return;
    const stop = TOUR_STOPS[activeIdx];
    const target = document.getElementById(stop.targetId);
    if (target) {
      target.classList.add("tour-focus");
      target.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    return () => {
      document.querySelectorAll(".tour-focus").forEach((el) => el.classList.remove("tour-focus"));
    };
  }, [activeIdx]);

  if (activeIdx === null) return null;
  const stop = TOUR_STOPS[activeIdx];

  return (
    <aside className="tour-dock" role="dialog" aria-label="Interactive Project Guided Tour">
      <div className="tour-head">
        <span className="stat-pill mono" style={{ background: "var(--deep)", color: "#ffffeb", borderColor: "var(--deep)" }}>
          <Compass size={15} /> {stop.badge} ({activeIdx + 1}/{TOUR_STOPS.length})
        </span>
        <button type="button" className="chip-btn" aria-label="Close Guided Tour" onClick={() => onChange(null)}>
          <X size={16} /> End Tour
        </button>
      </div>

      <h3 style={{ fontFamily: "var(--font-display)", fontSize: "1.35rem", marginTop: 10 }}>{stop.title}</h3>
      <p style={{ fontSize: "0.95rem", fontWeight: 600, marginTop: 4 }}>{stop.hi}</p>
      <p style={{ fontSize: "0.9rem", color: "var(--dim)", marginTop: 4 }}>{stop.en}</p>

      <div className="tour-progress-bar" aria-hidden="true">
        <div style={{ width: `${((activeIdx + 1) / TOUR_STOPS.length) * 100}%` }} />
      </div>

      <div className="actions" style={{ marginTop: 12, justifyContent: "space-between", alignItems: "center" }}>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {TOUR_STOPS.map((s, i) => (
            <button
              key={s.id}
              type="button"
              aria-label={`Tour stop ${i + 1}: ${s.title}`}
              onClick={() => onChange(i)}
              style={{
                minWidth: 44, height: 44, borderRadius: 999, border: "1px solid var(--line-strong)",
                background: i === activeIdx ? "var(--deep)" : i < activeIdx ? "var(--ok-bg)" : "var(--raised)",
                color: i === activeIdx ? "#ffffeb" : "var(--text)", fontWeight: 700, cursor: "pointer"
              }}
            >
              {i + 1}
            </button>
          ))}
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {stop.ctaLabel && onTriggerHashDemo && (
            <button type="button" className="btn btn-blue" onClick={onTriggerHashDemo}>
              {stop.ctaLabel}
            </button>
          )}
          <button type="button" className="btn" disabled={activeIdx === 0} onClick={() => onChange(Math.max(0, activeIdx - 1))}>
            <ArrowLeft size={16} /> Back
          </button>
          {activeIdx < TOUR_STOPS.length - 1 ? (
            <button type="button" className="btn btn-primary" onClick={() => onChange(activeIdx + 1)}>
              Next Stop <ArrowRight size={16} />
            </button>
          ) : (
            <button type="button" className="btn btn-primary" onClick={() => onChange(null)}>
              <CheckCircle2 size={16} /> Finish Tour
            </button>
          )}
        </div>
      </div>
    </aside>
  );
}
