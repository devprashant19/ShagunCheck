import { useEffect, useState } from "react";
import { apiJson, type ChainEdge, type SpreadPoint } from "../api";

interface Props {
  latestVerdict?: string;
  latestPractice?: boolean;
}

export function TracePanel({ latestVerdict, latestPractice }: Props) {
  const [edges, setEdges] = useState<ChainEdge[]>([]);
  const [series, setSeries] = useState<SpreadPoint[]>([]);
  const [suppressed, setSuppressed] = useState(0);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);

  const refresh = async () => {
    setLoading(true);
    try {
      const [c, sp] = await Promise.all([
        apiJson<{ edges: ChainEdge[] }>("/chain"),
        apiJson<{ series: SpreadPoint[]; suppressed_dates?: number }>("/spread"),
      ]);
      setEdges(c.edges || []);
      setSeries(sp.series || []);
      setSuppressed(sp.suppressed_dates || 0);
      setStatus("");
    } catch {
      setStatus("Trace endpoints offline or mock-only in preview. ट्रेस डेटा अभी उपलब्ध नहीं है।");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refresh();
  }, []);

  const addAnonEdge = async (practiceMode: boolean) => {
    try {
      const parent = edges.length > 0 && !practiceMode ? edges[0].child_token : null;
      await apiJson<ChainEdge>("/chain/edge", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ parent_token: parent, verdict: latestVerdict || "danger_signs", practice: practiceMode }),
      });
      await refresh();
      setStatus(
        practiceMode
          ? "Practice token recorded separately (never counted in public graph). अभ्यास टोकन अलग रखा गया है।"
          : "Anonymous token edge appended & streamed to AppSync Events + Kinesis. अनाम टोकन लिंक जोड़ा गया।"
      );
    } catch {
      setStatus("Could not record chain edge right now.");
    }
  };

  const shownEdges = edges.slice(0, 6);
  const maxSess = Math.max(5, ...series.map((s) => s.sessions));

  return (
    <section id="trace" className="section reveal">
      <div className="section-head">
        <span className="eyebrow">Trace · Anonymous Chain &amp; Spread (P0)</span>
        <h2 className="section-title">Anonymous Chain Graph &amp; Spread Curve / अनाम प्रसार ग्राफ़</h2>
        <p className="lede">
          Every edge uses random 16-hex tokens only — zero phone numbers, contacts, or IPs. Clicking <strong>Warn Family</strong> attaches <code className="mono">?parent=&lt;16-hex&gt;</code> so relatives who check their copy extend the forwarding graph automatically; practice checks stay isolated in <code className="mono">practice=true</code>, and days below 5 sessions are suppressed automatically.
        </p>
      </div>

      <div className="grid-2">
        <div className="card" data-testid="feature-T4">
          <h3 style={{ fontSize: "1.2rem" }}>T4 · Anonymous Token Chain (AppSync Events + DynamoDB)</h3>
          <p style={{ fontSize: "0.9rem", color: "var(--dim)", marginTop: 4 }}>
            Only opaque <code className="mono">parent_token → child_token</code> pairs appear here; <code className="mono">practice=true</code> runs are never mixed in.
          </p>

          <svg viewBox="0 0 460 150" role="img" aria-label="Anonymous forwarding token chain graph" style={{ width: "100%", height: "auto", marginTop: 12, background: "var(--raised)", borderRadius: 12, padding: 8 }}>
            {shownEdges.length === 0 ? (
              <text x="230" y="78" textAnchor="middle" fill="currentColor" fontSize="13">
                ROOT → [16-hex anonymous token hops appear as checks are traced]
              </text>
            ) : (
              shownEdges.map((e, i) => {
                const y = 26 + i * 21;
                return (
                  <g key={e.child_token + i}>
                    <rect x="14" y={y - 12} width="128" height="18" rx="6" fill="var(--deep-soft)" stroke="var(--deep)" />
                    <text x="78" y={y} textAnchor="middle" fill="currentColor" fontSize="10" fontFamily="monospace">
                      {e.parent_token.slice(0, 12)}
                    </text>
                    <line x1="142" y1={y - 3} x2="218" y2={y - 3} stroke="var(--coral-ink)" strokeWidth="2" />
                    <polygon points={`218,${y - 7} 226,${y - 3} 218,${y + 1}`} fill="var(--coral-ink)" />
                    <rect x="228" y={y - 12} width="132" height="18" rx="6" fill="var(--amber-bg)" stroke="var(--amber-ink)" />
                    <text x="294" y={y} textAnchor="middle" fill="currentColor" fontSize="10" fontFamily="monospace">
                      {e.child_token.slice(0, 12)}
                    </text>
                    <text x="410" y={y} textAnchor="middle" fill="currentColor" fontSize="10">
                      {e.verdict}
                    </text>
                  </g>
                );
              })
            )}
          </svg>

          <div className="actions">
            <button type="button" className="btn" onClick={() => addAnonEdge(Boolean(latestPractice))} disabled={loading}>
              Record Anonymous Hop / टोकन जोड़ें
            </button>
            <button type="button" className="btn" onClick={refresh} disabled={loading}>
              Refresh Graph
            </button>
          </div>
        </div>

        <div className="card" data-testid="feature-T5">
          <h3 style={{ fontSize: "1.2rem" }}>T5 · Spread Curve (Kinesis → Firehose → S3 → Athena)</h3>
          <p style={{ fontSize: "0.9rem", color: "var(--dim)", marginTop: 4 }}>
            Saved Athena query <code className="mono">ShagunSpreadCurve</code> enforces <code className="mono">sessions ≥ 5</code> &amp; <code className="mono">practice = false</code>.
          </p>

          <svg viewBox="0 0 460 150" role="img" aria-label="Anonymous daily spread curve suppressing buckets under 5" style={{ width: "100%", height: "auto", marginTop: 12, background: "var(--raised)", borderRadius: 12, padding: 8 }}>
            {series.length === 0 ? (
              <text x="230" y="78" textAnchor="middle" fill="currentColor" fontSize="13">
                Threshold ≥ 5 sessions per day required ({suppressed} small buckets hidden)
              </text>
            ) : (
              series.slice(-6).map((pt, i, arr) => {
                const barW = 48;
                const x = 32 + i * (400 / Math.max(arr.length, 1));
                const h = Math.max(12, Math.round((pt.sessions / maxSess) * 95));
                return (
                  <g key={pt.dt}>
                    <rect x={x} y={118 - h} width={barW} height={h} rx="6" fill="var(--deep)" />
                    <text x={x + barW / 2} y={112 - h} textAnchor="middle" fill="currentColor" fontSize="11" fontWeight="700">
                      {pt.sessions}
                    </text>
                    <text x={x + barW / 2} y="136" textAnchor="middle" fill="currentColor" fontSize="10" fontFamily="monospace">
                      {pt.dt.slice(5)}
                    </text>
                  </g>
                );
              })
            )}
          </svg>
          {status && <p style={{ marginTop: 10, fontSize: "0.9rem", fontWeight: 600 }}>{status}</p>}
        </div>
      </div>
    </section>
  );
}
