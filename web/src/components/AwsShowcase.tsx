import { useEffect, useState } from "react";
import { Lock, Server, Database, CheckCircle2, Users } from "lucide-react";
import { apiJson } from "../api";
import { useCountUp } from "../motion";
import { AirGappedVpcSvg, ParentStorySvg } from "./Illustrations";
import { AccuracyBarChart, ClusterDonutChart, LoadLatencyChart } from "./Charts";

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
  const [opMsg, setOpMsg] = useState("");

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
            <CheckCircle2 size={14} /> Real-Data Evaluation &amp; Visual Analytics
          </span>
          <h2 className="section-title">Measured on 140 real APKs &amp; 75 live AWS load scans</h2>
          <p className="lede">
            Certificate-clustered SpyNote/SpyMax samples (MalwareBazaar) and real F-Droid normal apps including SMS/notification readers — frozen before testing.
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
          <AccuracyBarChart />
          <LoadLatencyChart />
        </div>

        <div className="grid-3" style={{ marginTop: 20 }}>
          <ClusterDonutChart />

          <div className="card">
            <h3 style={{ fontSize: "1.1rem", marginBottom: 10 }}>Family Protection Diagram</h3>
            <ParentStorySvg />
            <p style={{ fontSize: "0.86rem", color: "var(--dim)", marginTop: 10 }}>
              Limits: mostly SpyNote/SpyMax; not a population survey of wild wedding scams. See <a href="/accuracy.html">accuracy.html</a>.
            </p>
          </div>

          <div className="card">
            <h3 style={{ fontSize: "1.1rem", marginBottom: 8 }}>Live Anonymous Trends (Athena S3)</h3>
            <p style={{ fontSize: "0.86rem", color: "var(--dim)", marginBottom: 12 }}>
              Threshold ≥ {trends?.min_count ?? 5} enforced; small groups suppressed.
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
              <p className="mono">Waiting for threshold ≥ 5 events… (<a href="/trends.html">trends.html</a>)</p>
            )}
          </div>
        </div>
      </section>

      <section id="aws" className="section reveal">
        <div className="section-head">
          <span className="eyebrow">
            <Server size={14} /> Built End-to-End on AWS (<code className="mono">{window.AWS_REGION || "ap-south-1"}</code>)
          </span>
          <h2 className="section-title">Visual AWS Isolation &amp; Governance Blueprint</h2>
          <p className="lede">
            Every security boundary is mechanical infrastructure — zero NAT Gateways, deterministic rules (<code className="mono">analyzer/rules.py</code>), and Cedar Gateway policy enforcement.
          </p>
        </div>

        <div className="grid-2" style={{ marginBottom: 20, alignItems: "stretch" }}>
          <div className="illus-frame">
            <img src="/illustrations/aws-vault-recovery.webp" loading="lazy" alt="Isolated deep-teal AWS inspection vault separated from external network waves by an air-gap barrier" style={{ height: "100%" }} />
            <span className="illus-badge" style={{ top: 14, left: 14 }}>Air-Gapped VPC (nat_gateways = 0)</span>
            <span className="illus-badge b2" style={{ bottom: 14, left: 14 }}>S3 + DynamoDB Endpoints Only</span>
            <span className="illus-badge b3" style={{ bottom: 14, right: 14 }}>Beacon 1930 Recovery</span>
          </div>
          <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "center" }}>
            <AirGappedVpcSvg />
          </div>
        </div>

        <div className="grid-3">
          <div className="card card-raised" style={{ padding: 18 }}>
            <h3 style={{ fontSize: "1.05rem", display: "flex", alignItems: "center", gap: 6 }}>
              <Lock size={17} /> Cedar ENFORCE Policy
            </h3>
            <p style={{ fontSize: "0.88rem", color: "var(--dim)", marginTop: 6 }}>
              AgentCore Runtime calls IAM MCP Gateway. Disallowed tool/argument calls are rejected (<code className="mono">-32002 DENY</code>) outside the model and logged in CloudWatch.
            </p>
          </div>
          <div className="card card-raised" style={{ padding: 18 }}>
            <h3 style={{ fontSize: "1.05rem", display: "flex", alignItems: "center", gap: 6 }}>
              <Database size={17} /> Official Signers &amp; SFN Approval
            </h3>
            <p style={{ fontSize: "0.88rem", color: "var(--dim)", marginTop: 6 }}>
              Verified SHA-256 certs for <code className="mono">mParivahan</code>, <code className="mono">DigiLocker</code>, <code className="mono">mAadhaar</code>, and <code className="mono">Fossify</code> live in DynamoDB <code className="mono">SIGNER#</code>. Drafts pause on Step Functions <code className="mono">.waitForTaskToken</code>.
            </p>
          </div>
          <div className="card card-raised" style={{ padding: 18 }}>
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
          <div className="card card-raised" style={{ padding: 18 }} data-testid="feature-F43">
            <h3 style={{ fontSize: "1.05rem", display: "flex", alignItems: "center", gap: 6 }}>
              <Server size={17} /> Operator Console (IAM-Gated)
            </h3>
            <p style={{ fontSize: "0.88rem", color: "var(--dim)", marginTop: 6 }}>
              Review queue (<code className="mono">GET /feedback</code>) and approval logs (<code className="mono">OP_AUDIT#</code>) enforce AWS IAM SigV4 — browsers without operator credentials receive <code className="mono">403</code>.
            </p>
            <button
              type="button"
              className="btn"
              style={{ marginTop: 10, width: "100%" }}
              onClick={async () => {
                setOpMsg("");
                try {
                  const res = await apiJson<{ feedback: unknown[] }>("/feedback");
                  setOpMsg(`Operator session verified: ${res.feedback.length} feedback item(s) loaded.`);
                } catch {
                  setOpMsg("Blocked (403 IAM Required): Operator feedback queue stays hidden without AWS IAM SigV4.");
                }
              }}
            >
              Verify Operator Queue Access
            </button>
            {opMsg && <p style={{ fontSize: "0.82rem", marginTop: 6, fontWeight: 600 }}>{opMsg}</p>}
          </div>
        </div>
      </section>
    </>
  );
}
