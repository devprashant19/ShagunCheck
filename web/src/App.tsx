import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { Shield, Sun, Moon, WifiOff, ArrowDown, PhoneCall, Compass, Menu, X } from "lucide-react";
import { apiJson, type RescueCardData, type ScanResult } from "./api";
import { useNavIndicator, useReveal, useScrolled } from "./motion";
import { BrandLogo } from "./components/BrandLogo";
import { ApkStudio, type ApkStudioHandle } from "./components/ApkStudio";
import { RecoveryWizard } from "./components/RecoveryWizard";
import { TracePanel } from "./components/TracePanel";

const HeroCanvas = lazy(() => import("./components/HeroCanvas").then((m) => ({ default: m.HeroCanvas })));

const ResultView = lazy(() => import("./components/ResultView").then((m) => ({ default: m.ResultView })));
const ScamLab = lazy(() => import("./components/ScamLab").then((m) => ({ default: m.ScamLab })));
const AwsShowcase = lazy(() => import("./components/AwsShowcase").then((m) => ({ default: m.AwsShowcase })));
const EvidencePanel = lazy(() => import("./components/EvidencePanel").then((m) => ({ default: m.EvidencePanel })));
const TourGuide = lazy(() => import("./components/TourGuide").then((m) => ({ default: m.TourGuide })));

export function App() {
  const rootRef = useRef<HTMLDivElement | null>(null);
  const navRef = useRef<HTMLElement | null>(null);
  const apkRef = useRef<ApkStudioHandle | null>(null);
  const scrolled = useScrolled(16);
  const [theme, setTheme] = useState<"cream" | "night">("cream");
  const [activeNav, setActiveNav] = useState("check");
  const [scanning, setScanning] = useState(false);
  const [tourIdx, setTourIdx] = useState<number | null>(null);
  const [offline, setOffline] = useState(typeof navigator !== "undefined" ? !navigator.onLine : false);
  const [helperScan, setHelperScan] = useState<ScanResult | null>(null);
  const [helperErr, setHelperErr] = useState("");
  const [rescueCard, setRescueCard] = useState<RescueCardData | null>(null);
  const [rescueErr, setRescueErr] = useState("");
  const [latestScan, setLatestScan] = useState<ScanResult | null>(null);
  const [showSecondary, setShowSecondary] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  useReveal(rootRef);
  useNavIndicator(navRef, activeNav);

  useEffect(() => {
    const revealAll = () => setShowSecondary(true);
    window.addEventListener("scroll", revealAll, { passive: true, once: true });
    const t = window.setTimeout(revealAll, 4500);
    return () => {
      window.removeEventListener("scroll", revealAll);
      window.clearTimeout(t);
    };
  }, []);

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
    const q = new URLSearchParams(window.location.search);
    const hp = q.get("helper");
    if (hp) {
      apiJson<ScanResult>(`/helper-links/${encodeURIComponent(hp)}`)
        .then(setHelperScan)
        .catch(() => setHelperErr("This helper link has expired or is invalid. यह मदद लिंक समाप्त या अमान्य है।"));
    }
    const rp = q.get("rescue");
    if (rp) {
      apiJson<RescueCardData>(`/rescue-links/${encodeURIComponent(rp)}`)
        .then(setRescueCard)
        .catch((err) => {
          const msg = err?.body?.message_en || err?.message || "";
          setRescueErr(
            msg.toLowerCase().includes("already used") || err?.status === 410
              ? "This single-use rescue link has already been used. / यह एक-बार उपयोग वाला बचाव लिंक पहले ही उपयोग हो चुका है।"
              : "Rescue link invalid or expired. / यह बचाव लिंक अमान्य या समाप्त हो गया है।"
          );
        });
    }
  }, []);

  const scrollTo = (id: string, key: string) => {
    setActiveNav(key);
    setShowSecondary(true);
    setMobileNavOpen(false);
    window.setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }), 30);
  };

  return (
    <div ref={rootRef}>
      <a href="#main-content" className="skip-link sr-only">Skip to main content</a>

      <div className="topbar-wrap">
        <header className={`topbar ${scrolled ? "scrolled" : ""}`}>
          <a href="#top" className="brand" onClick={() => setActiveNav("check")}>
            <BrandLogo size={40} />
            <div>
              <div className="brand-name">Shagun Check<span className="hide-xs"> · शगुन चेक</span></div>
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
              onClick={() => setTourIdx(tourIdx === null ? 0 : null)}
              style={{ background: "var(--deep)", color: "var(--deep-fg)", borderColor: "var(--deep)" }}
            >
              <Compass size={16} /> <span className="hide-xs">Guided </span>Tour
            </button>
            <button
              type="button"
              className="chip-btn"
              aria-label={theme === "cream" ? "Night theme" : "Cream theme"}
              onClick={() => setTheme((t) => (t === "cream" ? "night" : "cream"))}
            >
              {theme === "cream" ? <Moon size={16} /> : <Sun size={16} />}
              <span className="hide-xs">{theme === "cream" ? "Night" : "Cream"}</span>
            </button>
            <button
              type="button"
              className="chip-btn mob-menu-btn"
              aria-label={mobileNavOpen ? "Close menu" : "Open navigation menu"}
              aria-expanded={mobileNavOpen}
              aria-controls="mobile-nav"
              onClick={() => setMobileNavOpen((v) => !v)}
            >
              {mobileNavOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
          </div>
        </header>
        {mobileNavOpen && (
          <nav id="mobile-nav" className="mob-nav" aria-label="Mobile sections">
            <a
              href="#check"
              className={activeNav === "check" ? "active" : ""}
              onClick={(e) => {
                e.preventDefault();
                scrollTo("check", "check");
              }}
            >
              Check / जाँच
            </a>
            <a
              href="#scam-lab"
              className={activeNav === "scam-lab" ? "active" : ""}
              onClick={(e) => {
                e.preventDefault();
                scrollTo("scam-lab", "scam-lab");
              }}
            >
              Msg · Link · UPI
            </a>
            <a
              href="#recover"
              className={activeNav === "recover" ? "active" : ""}
              onClick={(e) => {
                e.preventDefault();
                scrollTo("recover", "recover");
              }}
            >
              1930 Help
            </a>
            <a
              href="#proof"
              className={activeNav === "proof" ? "active" : ""}
              onClick={(e) => {
                e.preventDefault();
                scrollTo("proof", "proof");
              }}
            >
              Proof &amp; AWS
            </a>
          </nav>
        )}
      </div>

      <main id="main-content" className="page-wrap">
        {(rescueCard || rescueErr) && (
          <section className="card" style={{ marginBottom: 24, borderWidth: 2, borderColor: "var(--coral-ink)" }} aria-live="polite" data-testid="feature-T3">
            <h2 style={{ fontSize: "1.25rem" }}>Single-Use Sender Rescue Link / एक-बार उपयोग बचाव लिंक</h2>
            {rescueErr && <div className="verdict-box verdict-danger">{rescueErr}</div>}
            {rescueCard && (
              <div className="verdict-box verdict-caution">
                <p className="mono" style={{ fontSize: "0.85rem" }} data-testid="feature-F42">Ref ID: {rescueCard.ref_id || "rescue"}</p>
                <h3 style={{ marginTop: 8 }}>{rescueCard.headline_hi}</h3>
                <p style={{ marginTop: 4 }}>{rescueCard.headline_en}</p>
                <p style={{ marginTop: 8, fontWeight: 700 }}>{rescueCard.call_rule}</p>
                <p style={{ marginTop: 6 }}>{rescueCard.advice_hi}</p>
                <p style={{ marginTop: 4 }}>{rescueCard.advice_en}</p>
                <ul style={{ margin: "10px 0 0 18px" }}>
                  {(rescueCard.steps || []).map((st, idx) => <li key={idx}>{st}</li>)}
                </ul>
              </div>
            )}
          </section>
        )}

        {(helperScan || helperErr) && (
          <section className="card" style={{ marginBottom: 24 }} aria-live="polite">
            <h2 style={{ fontSize: "1.25rem" }}>Relative Helper Link View / परिवारजन मदद परिणाम</h2>
            {helperErr && <p className="verdict-box verdict-danger">{helperErr}</p>}
            {helperScan && <Suspense fallback={null}><ResultView scan={helperScan} fileName="Shared Helper View" onOpenRecovery={() => scrollTo("recover", "recover")} /></Suspense>}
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
              When a fake wedding card <code className="mono">.apk</code>, electricity cutoff notice, or UPI trap lands in WhatsApp, Shagun Check inspects it inside an internet-isolated AWS VPC, speaks Hindi audio via Polly, and guides families in the first hour.
            </p>
            <div className="actions">
              <button type="button" className="btn btn-primary" onClick={() => scrollTo("check", "check")}>
                Check a File / फ़ाइल जाँचें <ArrowDown size={18} />
              </button>
              <button type="button" className="btn btn-blue" onClick={() => setTourIdx(0)}>
                <Compass size={18} /> Give Me a Tour / टूर देखें
              </button>
              <button type="button" className="btn btn-coral" onClick={() => scrollTo("recover", "recover")}>
                <PhoneCall size={18} /> I Already Installed It (1930)
              </button>
            </div>
            <div className="grid-3 hero-kpis" style={{ marginTop: 18, gap: 10 }}>
              <div className="card card-raised" style={{ padding: "10px 12px" }}>
                <div className="mono" style={{ fontWeight: 700, fontSize: "1.15rem", color: "var(--deep)" }}>36 / 47</div>
                <div style={{ fontSize: "0.78rem", color: "var(--dim)" }}>Blind Spyware (16/16 India Lures)</div>
              </div>
              <div className="card card-raised" style={{ padding: "10px 12px" }}>
                <div className="mono" style={{ fontWeight: 700, fontSize: "1.15rem", color: "var(--deep)" }}>0 / 55</div>
                <div style={{ fontSize: "0.78rem", color: "var(--dim)" }}>Normal False Alarms (v4 Holdout)</div>
              </div>
              <div className="card card-raised" style={{ padding: "10px 12px" }}>
                <div className="mono" style={{ fontWeight: 700, fontSize: "1.15rem", color: "var(--deep)" }}>nat = 0</div>
                <div style={{ fontSize: "0.78rem", color: "var(--dim)" }}>Internet-Isolated VPC</div>
              </div>
            </div>
          </div>

          <div className="hero-collage">
            <div className="hero-art-box">
              <img src="/illustrations/hero-family-shield.webp" alt="Indian grandmother and family member using Shagun Check shield to inspect suspicious wedding APK invitations" />
              <span className="illus-badge" style={{ top: 12, left: 12 }}>
                <span className="pulse-dot" /> Hash-First Check
              </span>
              <span className="illus-badge b2" style={{ bottom: 12, right: 12 }}>
                Invite &amp; KYC APK Check
              </span>
            </div>

            <div className="hero-visual" style={{ minHeight: 205 }}>
              <Suspense fallback={null}>
                <HeroCanvas pulseActive={scanning} />
              </Suspense>
              <div className="hero-badge-row">
                <span className="stat-pill"><span className="pulse-dot" /> Isolated VPC</span>
                <span className="stat-pill"><span className="pulse-dot amber" /> GuardDuty S3</span>
                <span className="stat-pill"><span className="pulse-dot coral" /> Cedar ENFORCE</span>
              </div>
              <div className="story-ticker">
                <div style={{ fontWeight: 700, fontSize: "0.88rem" }}>Deterministic Verdict · No Model Decides · 2026.12-4</div>
                <div className="mono" style={{ fontSize: "0.78rem", color: "var(--dim)", marginTop: 2 }}>
                  50/50 AWS load (p50 21s–67s) · us-east-1 preview · Offline PWA
                </div>
              </div>
            </div>
          </div>
        </section>

        <ApkStudio ref={apkRef} onScanState={setScanning} onOpenRecovery={() => scrollTo("recover", "recover")} onResult={setLatestScan} />
        <TracePanel latestVerdict={latestScan?.result?.verdict} latestPractice={latestScan?.practice} />
        <RecoveryWizard />
        {showSecondary && (
          <Suspense fallback={null}>
            <ScamLab />
            <AwsShowcase />
            <EvidencePanel />
          </Suspense>
        )}

        <footer className="footer">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <BrandLogo size={30} />
            <div>
              <strong>Shagun Check / शगुन चेक</strong> — Serverless AWS Cyber Protection ({window.AWS_REGION || "ap-south-1"})
            </div>
          </div>
          <div style={{ display: "flex", gap: 16, flexWrap: "wrap", alignItems: "center" }}>
            <a href="/accuracy.html">Accuracy Report</a>
            <a href="/trends.html">Anonymous Trends</a>
            <a href="https://github.com/devprashant19/ShagunCheck" target="_blank" rel="noopener noreferrer">GitHub Repo</a>
          </div>
        </footer>
      </main>

      {tourIdx !== null && (
        <Suspense fallback={null}>
          <TourGuide
            activeIdx={tourIdx}
            onChange={setTourIdx}
            onTriggerHashDemo={() => apkRef.current?.runHashDemo()}
          />
        </Suspense>
      )}
    </div>
  );
}
