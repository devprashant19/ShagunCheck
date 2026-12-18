import { useEffect, useRef, useState } from "react";
import { Shield, Sun, Moon, WifiOff, ArrowDown, PhoneCall } from "lucide-react";
import { apiJson, type ScanResult } from "./api";
import { useNavIndicator, useReveal, useScrolled } from "./motion";
import { BrandLogo } from "./components/BrandLogo";
import { HeroCanvas } from "./components/HeroCanvas";
import { ApkStudio } from "./components/ApkStudio";
import { ScamLab } from "./components/ScamLab";
import { RecoveryWizard } from "./components/RecoveryWizard";
import { AwsShowcase } from "./components/AwsShowcase";
import { ResultView } from "./components/ResultView";

export function App() {
  const rootRef = useRef<HTMLDivElement | null>(null);
  const navRef = useRef<HTMLElement | null>(null);
  const scrolled = useScrolled(16);
  const [theme, setTheme] = useState<"cream" | "night">("cream");
  const [activeNav, setActiveNav] = useState("check");
  const [scanning, setScanning] = useState(false);
  const [offline, setOffline] = useState(typeof navigator !== "undefined" ? !navigator.onLine : false);
  const [helperScan, setHelperScan] = useState<ScanResult | null>(null);
  const [helperErr, setHelperErr] = useState("");

  useReveal(rootRef);
  useNavIndicator(navRef, activeNav);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme === "night" ? "night" : "light");
  }, [theme]);

  useEffect(() => {
    const onOnline = () => setOffline(false);
    const onOffline = () => setOffline(true);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  useEffect(() => {
    const hp = new URLSearchParams(window.location.search).get("helper");
    if (!hp) return;
    apiJson<ScanResult>(`/helper-links/${encodeURIComponent(hp)}`)
      .then(setHelperScan)
      .catch(() => setHelperErr("This helper link has expired or is invalid. यह मदद लिंक समाप्त या अमान्य है।"));
  }, []);

  const scrollTo = (id: string, key: string) => {
    setActiveNav(key);
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <div ref={rootRef}>
      <a href="#main-content" className="sr-only">Skip to main content</a>

      <div className="topbar-wrap">
        <header className={`topbar ${scrolled ? "scrolled" : ""}`}>
          <a href="#top" className="brand" onClick={() => setActiveNav("check")}>
            <BrandLogo size={40} />
            <div>
              <div className="brand-name">Shagun Check · शगुन चेक</div>
              <div className="brand-sub">Cyber Kavach on AWS</div>
            </div>
          </a>

          <nav ref={navRef} className="nav-pills" aria-label="Primary sections">
            <span className="nav-ind" aria-hidden="true" />
            <a data-key="check" className={activeNav === "check" ? "active" : ""} href="#check" onClick={() => setActiveNav("check")}>
              Check / जाँच
            </a>
            <a data-key="scam-lab" className={activeNav === "scam-lab" ? "active" : ""} href="#scam-lab" onClick={() => setActiveNav("scam-lab")}>
              Msg · Link · UPI
            </a>
            <a data-key="recover" className={activeNav === "recover" ? "active" : ""} href="#recover" onClick={() => setActiveNav("recover")}>
              1930 Help
            </a>
            <a data-key="proof" className={activeNav === "proof" ? "active" : ""} href="#proof" onClick={() => setActiveNav("proof")}>
              Proof &amp; AWS
            </a>
          </nav>

          <div className="top-controls">
            {offline && (
              <span className="stat-pill" style={{ background: "var(--amber-bg)", color: "var(--amber-ink)" }}>
                <WifiOff size={15} /> Offline Mode
              </span>
            )}
            <button
              type="button"
              className="chip-btn"
              aria-label="Toggle Night Shift theme"
              onClick={() => setTheme((t) => (t === "cream" ? "night" : "cream"))}
            >
              {theme === "cream" ? <Moon size={16} /> : <Sun size={16} />}
              {theme === "cream" ? "Night" : "Cream"}
            </button>
          </div>
        </header>
      </div>

      <main id="main-content" className="page-wrap">
        {(helperScan || helperErr) && (
          <section className="card" style={{ marginBottom: 24 }} aria-live="polite">
            <h2 style={{ fontSize: "1.25rem" }}>Relative Helper Link View / परिवारजन मदद परिणाम</h2>
            {helperErr && <p className="verdict-box verdict-danger">{helperErr}</p>}
            {helperScan && <ResultView scan={helperScan} fileName="Shared Helper View" onOpenRecovery={() => scrollTo("recover", "recover")} />}
          </section>
        )}

        <section id="top" className="hero-grid">
          <div style={{ display: "flex", flexDirection: "column", justifyContent: "center" }}>
            <span className="eyebrow">
              <Shield size={14} /> Hindi-First Civic Defence · No Login Required
            </span>
            <h1 className="display">
              जाँचो, फिर भरोसा करो — <em>Check any forwarded APK, link or QR</em> before trusting it.
            </h1>
            <p className="lede">
              When a WhatsApp wedding card, challan notice, or KYC message arrives in the family group, Shagun Check inspects it inside an air-gapped AWS vault, speaks the verdict in Hindi &amp; English via Amazon Polly, and guides victims in the first critical hour.
            </p>
            <div className="actions">
              <button type="button" className="btn btn-primary" onClick={() => scrollTo("check", "check")}>
                Check a File / फ़ाइल जाँचें <ArrowDown size={18} />
              </button>
              <button type="button" className="btn btn-coral" onClick={() => scrollTo("recover", "recover")}>
                <PhoneCall size={18} /> I Already Installed It (1930)
              </button>
            </div>
          </div>

          <div className="hero-visual">
            <HeroCanvas pulseActive={scanning} />
            <div className="hero-badge-row">
              <span className="stat-pill"><span className="pulse-dot" /> VPC Air-Gapped (nat=0)</span>
              <span className="stat-pill"><span className="pulse-dot amber" /> GuardDuty S3 Active</span>
              <span className="stat-pill"><span className="pulse-dot coral" /> Cedar ENFORCE</span>
            </div>
            <div className="story-ticker">
              <div style={{ fontWeight: 700, fontSize: "0.9rem" }}>Deterministic Verdict Guarantee · 2026.12-2</div>
              <div className="mono" style={{ fontSize: "0.82rem", color: "var(--dim)", marginTop: 4 }}>
                16/18 test spyware flagged · 0/17 normal F-Droid false alarms · 50/50 load verified
              </div>
            </div>
          </div>
        </section>

        <ApkStudio onScanState={setScanning} onOpenRecovery={() => scrollTo("recover", "recover")} />
        <ScamLab />
        <RecoveryWizard />
        <AwsShowcase />

        <footer className="footer">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <BrandLogo size={30} />
            <div>
              <strong>Shagun Check / शगुन चेक</strong> — Serverless AWS Cyber Protection (us-east-1)
            </div>
          </div>
          <div style={{ display: "flex", gap: 16, flexWrap: "wrap", alignItems: "center" }}>
            <a href="/accuracy.html">Accuracy Report</a>
            <a href="/trends.html">Anonymous Trends</a>
            <a href="https://github.com/devprashant19/ShagunCheck" target="_blank" rel="noopener noreferrer">GitHub Repo</a>
          </div>
        </footer>
      </main>
    </div>
  );
}
