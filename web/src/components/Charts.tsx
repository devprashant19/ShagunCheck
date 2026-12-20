import { useState } from "react";

const RULE_WEIGHTS = [
  { id: "FAKE_OFFICIAL_SIGNER", pts: 6, hi: "असली प्रकाशक प्रमाणपत्र बेमेल", color: "var(--coral-ink)" },
  { id: "SMS_ACCESS", pts: 3, hi: "SMS / बैंक OTP पढ़ना", color: "var(--coral)" },
  { id: "LURE_NAME_WITH_SMS", pts: 3, hi: "निमंत्रण/चालान नाम + SMS", color: "var(--coral)" },
  { id: "ACCESSIBILITY_SERVICE", pts: 3, hi: "स्क्रीन पढ़ना व चलाना", color: "var(--amber-ink)" },
  { id: "STAGED_DROPPER", pts: 3, hi: "छिपा ऐप + इंस्टॉल अनुमति", color: "var(--amber-ink)" },
  { id: "TELEGRAM_BOT", pts: 3, hi: "Telegram बॉट लिंक", color: "var(--amber-ink)" },
  { id: "SCREEN_OVERLAY", pts: 2, hi: "नकली स्क्रीन ओवरले", color: "var(--amber)" },
  { id: "NOTIFICATION_LISTENER", pts: 2, hi: "सूचनाएँ पढ़ना", color: "var(--amber)" },
  { id: "NO_LAUNCHER_ICON", pts: 2, hi: "छिपा हुआ आइकन", color: "var(--deep)" },
  { id: "CAN_INSTALL_APPS", pts: 1, hi: "अन्य ऐप इंस्टॉल पूछना", color: "var(--deep)" }
];

export function RiskRuleChart({ activeRules = [] }: { activeRules?: string[] }) {
  const activeSet = new Set(activeRules);
  return (
    <div className="chart-card">
      <div className="chart-head">
        <h4>Deterministic Rule Weights &amp; Thresholds / नियम स्कोर चार्ट</h4>
        <span className="mono chart-sub">Caution ≥ 3 · Danger ≥ 6</span>
      </div>
      <svg viewBox="0 0 540 270" width="100%" role="img" aria-label="Bar chart of deterministic rule point weights in analyzer rules.py">
        {/* Threshold vertical guides */}
        <line x1="210" y1="10" x2="210" y2="242" stroke="var(--line)" strokeDasharray="3 3" />
        <line x1="340" y1="10" x2="340" y2="242" stroke="var(--amber-ink)" strokeDasharray="4 4" />
        <line x1="470" y1="10" x2="470" y2="242" stroke="var(--coral-ink)" strokeDasharray="4 4" />
        <text x="340" y="258" textAnchor="middle" fill="var(--amber-ink)" fontSize="11" fontWeight="700" fontFamily="monospace">Caution (3)</text>
        <text x="470" y="258" textAnchor="middle" fill="var(--coral-ink)" fontSize="11" fontWeight="700" fontFamily="monospace">Danger (6+)</text>

        {RULE_WEIGHTS.map((r, i) => {
          const y = 16 + i * 22;
          const w = (r.pts / 6) * 260;
          const hit = activeSet.has(r.id);
          return (
            <g key={r.id}>
              <text x="4" y={y + 13} fill={hit ? "var(--coral-ink)" : "var(--text)"} fontSize="10.5" fontWeight={hit ? "700" : "600"} fontFamily="monospace">
                {r.id}
              </text>
              <rect x="210" y={y + 2} width="260" height="14" rx="7" fill="var(--raised)" />
              <rect
                x="210"
                y={y + 2}
                width={w}
                height="14"
                rx="7"
                fill={r.color}
                opacity={activeSet.size === 0 || hit ? 0.92 : 0.32}
              />
              <text x={218 + w} y={y + 13} fill="var(--text)" fontSize="10.5" fontWeight="700" fontFamily="monospace">
                +{r.pts}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function AccuracyBarChart() {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const [split, setSplit] = useState<"v4" | "base">("v4");
  const isV4 = split === "v4";
  const maxTick = isV4 ? 60 : 18;
  const ticks = isV4 ? [0, 15, 30, 45, 60] : [0, 5, 10, 15, 18];
  const groups = isV4
    ? [
        { label: "Spyware v4 (n=47)", danger: 36, caution: 9, none: 2 },
        { label: "Controls v4 (n=55)", danger: 0, caution: 22, none: 33 }
      ]
    : [
        { label: "Spyware Base (n=18)", danger: 16, caution: 2, none: 0 },
        { label: "Normal Base (n=17)", danger: 0, caution: 2, none: 15 }
      ];

  return (
    <div className="chart-card">
      <div className="chart-head" style={{ gap: 8, flexWrap: "wrap" }}>
        <h4>Held-Back Test Classification / होल्ड-बैक सटीकता ग्राफ़</h4>
        <div className="lang-pills" role="group" aria-label="Evaluation split">
          <button type="button" className={`pill-btn${isV4 ? " is-active" : ""}`} style={{ minHeight: 44, padding: "8px 12px", fontSize: "0.78rem" }} onClick={() => setSplit("v4")}>
            Blind v4 (n=102)
          </button>
          <button type="button" className={`pill-btn${!isV4 ? " is-active" : ""}`} style={{ minHeight: 44, padding: "8px 12px", fontSize: "0.78rem" }} onClick={() => setSplit("base")}>
            Baseline (n=35)
          </button>
        </div>
        <div className="chart-legend">
          <span><i style={{ background: "var(--coral-ink)" }} /> Danger Signs</span>
          <span><i style={{ background: "var(--amber)" }} /> Caution</span>
          <span><i style={{ background: "var(--deep)" }} /> None Found</span>
        </div>
      </div>
      <svg viewBox="0 0 460 220" width="100%" role="img" aria-label={isV4 ? "Blind v4 chart: Spyware 36 Danger 9 Caution 2 None; Controls 0 Danger 22 Caution 33 None" : "Baseline chart: Spyware 16 Danger 2 Caution 0 None; Normal 0 Danger 2 Caution 15 None"}>
        {ticks.map((tick) => {
          const y = 175 - (tick / maxTick) * 145;
          return (
            <g key={tick}>
              <line x1="44" y1={y} x2="438" y2={y} stroke="var(--line)" />
              <text x="36" y={y + 4} textAnchor="end" fill="var(--dim)" fontSize="11" fontFamily="monospace">{tick}</text>
            </g>
          );
        })}
        {groups.map((g, gi) => {
          const gx = 82 + gi * 195;
          const bars = [
            { val: g.danger, color: "var(--coral-ink)", name: "Danger" },
            { val: g.caution, color: "var(--amber)", name: "Caution" },
            { val: g.none, color: "var(--deep)", name: "None" }
          ];
          return (
            <g key={g.label} onMouseEnter={() => setHoverIdx(gi)} onMouseLeave={() => setHoverIdx(null)}>
              {bars.map((b, bi) => {
                const bh = (b.val / maxTick) * 145;
                const bx = gx + bi * 38;
                const by = 175 - bh;
                return (
                  <g key={b.name}>
                    <rect
                      x={bx}
                      y={by}
                      width="30"
                      height={Math.max(3, bh)}
                      rx="6"
                      fill={b.color}
                      opacity={hoverIdx === null || hoverIdx === gi ? 1 : 0.65}
                    />
                    <text x={bx + 15} y={by - 6} textAnchor="middle" fill="var(--text)" fontSize="11.5" fontWeight="700" fontFamily="monospace">
                      {b.val}
                    </text>
                  </g>
                );
              })}
              <text x={gx + 52} y="198" textAnchor="middle" fill="var(--text)" fontSize="12" fontWeight="700">
                {g.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function LoadLatencyChart() {
  const pts = [
    { n: "5 Users", p50: 21.47, p95: 28.48, wall: 28.48 },
    { n: "20 Users", p50: 65.22, p95: 74.22, wall: 74.22 },
    { n: "50 Users", p50: 67.21, p95: 149.47, wall: 165.36 }
  ];
  const maxS = 180;
  return (
    <div className="chart-card">
      <div className="chart-head">
        <h4>Cold-Scan AWS Latency (Mitigated via Local Hash Lookup)</h4>
        <div className="chart-legend">
          <span><i style={{ background: "var(--deep)" }} /> p50 (21.5s–67.2s)</span>
          <span><i style={{ background: "var(--amber)" }} /> p95 (up to 149.5s)</span>
        </div>
      </div>
      <svg viewBox="0 0 460 220" width="100%" role="img" aria-label="Load test latency chart for 5, 20, and 50 concurrent APK uploads">
        {[0, 45, 90, 135, 180].map((s) => {
          const y = 175 - (s / maxS) * 145;
          return (
            <g key={s}>
              <line x1="48" y1={y} x2="438" y2={y} stroke="var(--line)" />
              <text x="40" y={y + 4} textAnchor="end" fill="var(--dim)" fontSize="11" fontFamily="monospace">{s}s</text>
            </g>
          );
        })}
        {pts.map((p, i) => {
          const x = 86 + i * 124;
          const h50 = (p.p50 / maxS) * 145;
          const h95 = (p.p95 / maxS) * 145;
          return (
            <g key={p.n}>
              <rect x={x} y={175 - h50} width="32" height={h50} rx="6" fill="var(--deep)" />
              <text x={x + 16} y={175 - h50 - 6} textAnchor="middle" fill="var(--deep)" fontSize="10.5" fontWeight="700" fontFamily="monospace">{p.p50}s</text>
              <rect x={x + 38} y={175 - h95} width="32" height={h95} rx="6" fill="var(--amber)" />
              <text x={x + 54} y={175 - h95 - 6} textAnchor="middle" fill="var(--amber-ink)" fontSize="10.5" fontWeight="700" fontFamily="monospace">{p.p95}s</text>
              <text x={x + 35} y="198" textAnchor="middle" fill="var(--text)" fontSize="12" fontWeight="700">{p.n}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function ClusterDonutChart() {
  // Total = 242 cert-disjoint APKs across Baseline (140) + Blind v4 Holdout (102)
  const r = 56;
  const c = 2 * Math.PI * r;
  const segs = [
    { label: "Blind v4 Spyware (47)", n: 47, color: "var(--coral-ink)" },
    { label: "Spyware Baseline (104)", n: 104, color: "var(--coral)" },
    { label: "Blind v4 Controls (55)", n: 55, color: "var(--deep)" },
    { label: "Normal Baseline (36)", n: 36, color: "#58b09c" }
  ];
  let offset = 0;
  return (
    <div className="chart-card">
      <div className="chart-head">
        <h4>Real Dataset Split · 242 Cert-Disjoint APKs</h4>
        <span className="mono chart-sub">15 Verified Official Signers</span>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 18, flexWrap: "wrap" }}>
        <svg viewBox="0 0 150 150" width="150" height="150" role="img" aria-label="Dataset breakdown: 151 spyware and 91 normal APKs across baseline and blind v4">
          {segs.map((s) => {
            const len = (s.n / 242) * c;
            const dash = `${len} ${c - len}`;
            const cur = offset;
            offset += len;
            return (
              <circle
                key={s.label}
                cx="75"
                cy="75"
                r={r}
                fill="none"
                stroke={s.color}
                strokeWidth="22"
                strokeDasharray={dash}
                strokeDashoffset={-cur}
                transform="rotate(-90 75 75)"
              />
            );
          })}
          <text x="75" y="72" textAnchor="middle" fill="var(--text)" fontSize="22" fontWeight="700" fontFamily="monospace">242</text>
          <text x="75" y="90" textAnchor="middle" fill="var(--dim)" fontSize="10.5" fontWeight="600">Real APKs</text>
        </svg>
        <div style={{ display: "grid", gap: 8, fontSize: "0.88rem" }}>
          {segs.map((s) => (
            <div key={s.label} style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ width: 12, height: 12, borderRadius: 3, background: s.color, display: "inline-block" }} />
              <span className="mono">{s.label}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function GoldenHourTimelineSvg({ activeStep }: { activeStep: number }) {
  const milestones = [
    { t: "0–2m", hi: "नेट बंद", en: "Cut Data" },
    { t: "2–10m", hi: "बैंक फ़्रीज़", en: "Freeze Bank" },
    { t: "10–20m", hi: "1930 कॉल", en: "Dial 1930" },
    { t: "20–45m", hi: "पोर्टल", en: "cybercrime.gov.in" },
    { t: "45–60m", hi: "ऐप हटाएँ", en: "Remove App" }
  ];
  return (
    <svg viewBox="0 0 640 96" width="100%" role="img" aria-label="First-hour recovery timeline from 0 to 60 minutes">
      <line x1="56" y1="36" x2="584" y2="36" stroke="var(--line-strong)" strokeWidth="4" strokeLinecap="round" />
      <line
        x1="56"
        y1="36"
        x2={56 + activeStep * 132}
        y2="36"
        stroke="var(--coral-ink)"
        strokeWidth="5"
        strokeLinecap="round"
      />
      {milestones.map((m, i) => {
        const x = 56 + i * 132;
        const done = i <= activeStep;
        return (
          <g key={m.t}>
            <circle cx={x} cy="36" r={i === activeStep ? 15 : 12} fill={done ? "var(--coral-ink)" : "var(--raised)"} stroke="var(--surface)" strokeWidth="3" />
            <text x={x} y="40" textAnchor="middle" fill={done ? "#fff" : "var(--text)"} fontSize="10.5" fontWeight="700" fontFamily="monospace">{i + 1}</text>
            <text x={x} y="66" textAnchor="middle" fill="var(--text)" fontSize="11.5" fontWeight="700">{m.hi}</text>
            <text x={x} y="82" textAnchor="middle" fill="var(--dim)" fontSize="10" fontFamily="monospace">{m.t} · {m.en}</text>
          </g>
        );
      })}
    </svg>
  );
}
