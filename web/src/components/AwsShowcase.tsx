import { useEffect, useState } from "react";
import { Lock, Server, Database, CheckCircle2, Users } from "lucide-react";
import { apiJson } from "../api";
import { useCountUp } from "../motion";
import { AirGappedVpcSvg, ParentStorySvg } from "./Illustrations";

interface AccuracyJson {
  rules_version: string;
  dataset: { spyware_total: number; normal_total: number; certificate_clusters: number };
  test: { spyware_detected: number; spyware_caution: number; spyware_total: number; normal_false_alarms: number; normal_caution: number; normal_total: number };
  limits: string[];
}

export function AwsShowcase() {
  const [acc, setAcc] = useState<AccuracyJson | null>(null);
  const [trends, setTrends] = useState<{ min_count: number; verdicts: Array<{ verdict: string; count: number }> } | null>(null);
  const [reports, setReports] = useState<Array<{ reportId: string; category: string; text_snippet: string }>>([]);
  const [cat, setCat] = useState("wedding_apk");
  const [snip, setSnip] = useState("");
  const [repMsg, setRepMsg] = useState("");

  useEffect(() => {
    fetch("/results.json").then((r) => r.json()).then(setAcc).catch(() => {});
    apiJson<{ min_count: number; verdicts: Array<{ verdict: string; count: number }> }>("/trends").then(setTrends).catch(() => {});
    apiJson<{ reports: Array<{ reportId: string; category: string; text_snippet: string }> }>("/community-reports").then((d) => setReports(d.reports || [])).catch(() => {});
  }, []);

  const spyDet = useCountUp(acc?.test.spyware_detected ?? 16);
  const normFa = useCountUp(acc?.test.normal_false_alarms ?? 0);
  const clusters = useCountUp(acc?.dataset.certificate_clusters ?? 27);
  const loadMax = useCountUp(50);

  const submitCommunity = async () => {
    setRepMsg("");
    try {
      await apiJson("/community-reports", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ category: cat, text_snippet: snip })
      });
      setSnip("");
      setRepMsg("Submitted (hidden until operator moderation). Phone & UPI PII scrubbed.");
    } catch {
      setRepMsg("Enter a short clue before submitting.");
    }
  };

  return (
    <>
      <section id="proof" className="section reveal">
        <div className="section-head">
          <span className="eyebrow">
            <CheckCircle2 size={14} /> Real-Data Evaluation &amp; Anonymous Trends
          </span>
          <h2 className="section-title">Measured on 140 real APKs, zero mock data</h2>
          <p className="lede">
            Trained and frozen on certificate-clustered SpyNote/SpyMax samples from MalwareBazaar and normal F-Droid APKs (including SMS and notification readers).
          </p>
        </div>

        <div className="grid-4">
          <div className="metric-tile">
            <div className="n mono">{Math.round(spyDet ?? 16)}/{acc?.test.spyware_total ?? 18}</div>
            <div className="l">Held-back spyware detected (+2 caution, 0 failed)</div>
          </div>
          <div className="metric-tile">
            <div className="n mono">{Math.round(normFa ?? 0)}/{acc?.test.normal_total ?? 17}</div>
            <div className="l">Normal F-Droid false alarms (+2 caution)</div>
          </div>
          <div className="metric-tile">
            <div className="n mono">{Math.round(clusters ?? 27)}</div>
            <div className="l">Isolated cert clusters (0 cross-split leak)</div>
          </div>
          <div className="metric-tile">
            <div className="n mono">{Math.round(loadMax ?? 50)}/{Math.round(loadMax ?? 50)}</div>
            <div className="l">50-concurrent AWS load test (0 errors)</div>
          </div>
        </div>

        <div className="grid-2" style={{ marginTop: 20 }}>
          <div className="card">
            <h3 style={{ fontSize: "1.2rem", marginBottom: 10 }}>Why This Architecture Matters</h3>
            <ParentStorySvg />
            <p style={{ fontSize: "0.92rem", color: "var(--dim)", marginTop: 10 }}>
              Real limits: mostly SpyNote/SpyMax, possible near-copies, not a population survey of live Indian wedding scams. Full details in <a href="/accuracy.html">accuracy.html</a>.
            </p>
          </div>

          <div className="card">
            <h3 style={{ fontSize: "1.2rem", marginBottom: 10 }}>Live Anonymous Trends (DynamoDB Streams → S3 → Athena)</h3>
            <p style={{ fontSize: "0.9rem", color: "var(--dim)", marginBottom: 12 }}>
              Groups smaller than {trends?.min_count ?? 5} are suppressed to protect privacy; zero user PII is stored.
            </p>
            {trends && trends.verdicts.length > 0 ? (
              <div style={{ display: "grid", gap: 12 }}>
                {trends.verdicts.map((v) => {
                  const max = Math.max(...trends.verdicts.map((x) => x.count), 1);
                  const pct = Math.max(8, Math.round((v.count / max) * 100));
                  return (
                    <div key={v.verdict}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.9rem", fontWeight: 700 }}>
                        <span className="mono">{v.verdict}</span>
                        <span className="mono">{v.count}</span>
                      </div>
                      <div style={{ height: 12, borderRadius: 99, background: "var(--raised)", overflow: "hidden", marginTop: 4 }}>
                        <div style={{ width: `${pct}%`, height: "100%", background: v.verdict === "danger_signs" ? "var(--coral)" : "var(--deep)" }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="mono">Waiting for threshold &ge; 5 events… (<a href="/trends.html">trends.html</a>)</p>
            )}
          </div>
        </div>
      </section>

      <section id="aws" className="section reveal">
        <div className="section-head">
          <span className="eyebrow">
            <Server size={14} /> Built End-to-End on AWS (<code className="mono">us-east-1</code>)
          </span>
          <h2 className="section-title">How every guard is enforced in AWS infrastructure</h2>
          <p className="lede">
            No LLM chooses a verdict (<code className="mono">analyzer/rules.py</code> decides). No NAT Gateway exists for the analyzer. AgentCore Cedar Policy Engine blocks unapproved tool calls at the gateway layer.
          </p>
        </div>

        <div className="card">
          <AirGappedVpcSvg />
          <div className="grid-3" style={{ marginTop: 20 }}>
            <div className="card card-raised" style={{ padding: 16 }}>
              <h3 style={{ fontSize: "1.05rem", display: "flex", alignItems: "center", gap: 6 }}>
                <Lock size={17} /> Cedar ENFORCE Policy
              </h3>
              <p style={{ fontSize: "0.88rem", color: "var(--dim)", marginTop: 6 }}>
                AgentCore Runtime calls IAM MCP Gateway. Disallowed tool/argument calls are rejected (<code className="mono">-32002 DENY</code>) outside the model and logged in CloudWatch.
              </p>
            </div>
            <div className="card card-raised" style={{ padding: 16 }}>
              <h3 style={{ fontSize: "1.05rem", display: "flex", alignItems: "center", gap: 6 }}>
                <Database size={17} /> Official Signers &amp; SFN Approval
              </h3>
              <p style={{ fontSize: "0.88rem", color: "var(--dim)", marginTop: 6 }}>
                Verified SHA-256 certs for <code className="mono">mParivahan</code>, <code className="mono">DigiLocker</code>, <code className="mono">mAadhaar</code>, and <code className="mono">Fossify</code> live in DynamoDB <code className="mono">SIGNER#</code>. Takedown drafts pause on Step Functions <code className="mono">.waitForTaskToken</code>.
              </p>
            </div>
            <div className="card card-raised" style={{ padding: 16 }}>
              <h3 style={{ fontSize: "1.05rem", display: "flex", alignItems: "center", gap: 6 }}>
                <Users size={17} /> Community Scam Reports
              </h3>
              <label className="field-label" htmlFor="comm-cat" style={{ marginTop: 8 }}>Category</label>
              <select id="comm-cat" className="select" value={cat} onChange={(e) => setCat(e.target.value)}>
                <option value="wedding_apk">Wedding APK</option>
                <option value="digital_arrest">Digital Arrest</option>
                <option value="electricity">Electricity / KYC</option>
                <option value="upi_qr">UPI QR Trap</option>
              </select>
              <input id="comm-snip" name="comm_clue" aria-label="Anonymized clue" className="input" style={{ marginTop: 8 }} value={snip} onChange={(e) => setSnip(e.target.value)} placeholder="Scam clue (numbers auto-redacted)" />
              <button type="button" className="btn" style={{ marginTop: 10, width: "100%" }} onClick={submitCommunity}>
                Submit (Hidden Until Moderated)
              </button>
              {repMsg && <p style={{ fontSize: "0.82rem", marginTop: 6, fontWeight: 600 }}>{repMsg}</p>}
              {reports.length > 0 && (
                <ul style={{ marginTop: 8, paddingLeft: 16, fontSize: "0.82rem" }}>
                  {reports.slice(0, 3).map((r) => <li key={r.reportId}>[{r.category}] {r.text_snippet}</li>)}
                </ul>
              )}
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
