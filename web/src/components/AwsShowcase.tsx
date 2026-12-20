import { useEffect, useState } from "react";
import { Lock, Server, Database, CheckCircle2, Users } from "lucide-react";
import { apiJson } from "../api";
import { AirGappedVpcSvg, ParentStorySvg } from "./Illustrations";
import { AccuracyBarChart, ClusterDonutChart, LoadLatencyChart } from "./Charts";

interface AccuracyJson {
  rules_version: string;
  dataset?: { spyware_total: number; normal_total: number; certificate_clusters: number; verified_official_signers?: number };
  test?: { spyware_detected: number; spyware_caution: number; spyware_total: number; normal_false_alarms: number; normal_caution: number; normal_total: number };
  blind_v4?: { spyware_detected: number; spyware_total: number; india_lures_detected: number; india_lures_total: number; normal_false_alarms: number; normal_total: number };
  limits?: string[];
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
          <h2 className="section-title">Measured across 242 real APKs &amp; 75 live AWS load scans</h2>
          <p className="lede">
            140 cert-clustered SpyNote/SpyMax + F-Droid APKs plus a strictly blind 102-APK holdout (frozen before ingestion across 11 malware families &amp; high-permission controls).
          </p>
        </div>

        <div className="grid-4">
          <div className="metric-tile">
            <div className="n mono">{acc?.blind_v4?.spyware_detected ?? 36} / {acc?.blind_v4?.spyware_total ?? 47}</div>
            <div className="l">Blind v4 multi-family spyware ({acc?.blind_v4?.india_lures_detected ?? 16}/{acc?.blind_v4?.india_lures_total ?? 16} India lures)</div>
          </div>
          <div className="metric-tile">
            <div className="n mono">{acc?.blind_v4?.normal_false_alarms ?? 0} / {acc?.blind_v4?.normal_total ?? 55}</div>
            <div className="l">Blind high-perm F-Droid false alarms (0% CI [0, 6.5%])</div>
          </div>
          <div className="metric-tile">
            <div className="n mono">{acc?.dataset?.certificate_clusters ?? 27} · {acc?.dataset?.verified_official_signers ?? 15}</div>
            <div className="l">Baseline cert clusters &amp; verified official Indian signers</div>
          </div>
          <div className="metric-tile">
            <div className="n mono">50 / 50</div>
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
              Limits: 15 publisher certs protect Indian UPI/civic apps; controls are F-Droid (not closed banking binaries), and 5/110 blind scans timed out at 60s. See <a href="/accuracy.html">accuracy.html</a>.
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
            <Server size={14} /> Built End-to-End on AWS (<code className="mono">{window.AWS_REGION || "us-east-1"}</code> preview · ap-south-1 quota-blocked)
          </span>
          <h2 className="section-title">Visual AWS Isolation &amp; Governance Blueprint</h2>
          <p className="lede">
            Every security boundary is mechanical infrastructure — zero NAT Gateways, deterministic rules (<code className="mono">analyzer/rules.py</code>), and Cedar Gateway enforcement. Preview runs in <code className="mono">us-east-1</code> because this account limits <code className="mono">ap-south-1</code> to 10 Lambda concurrency and 0 Bedrock Haiku 4.5 quota.
          </p>
        </div>

        <div className="grid-2" style={{ marginBottom: 20, alignItems: "stretch" }}>
          <div className="illus-frame">
            <img src="/illustrations/aws-vault-recovery.webp" loading="lazy" alt="Internet-isolated deep-teal AWS inspection VPC separated from external network waves" style={{ height: "100%" }} />
            <span className="illus-badge" style={{ top: 14, left: 14 }}>Internet-Isolated VPC (nat_gateways = 0)</span>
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
              <code className="mono">15</code> verified SHA-256 publisher certs (<code className="mono">mParivahan</code>, <code className="mono">DigiLocker</code>, <code className="mono">mAadhaar</code>, <code className="mono">Fossify</code>, <code className="mono">Paytm</code>, <code className="mono">Google Pay</code>, <code className="mono">IRCTC</code>, <code className="mono">UMANG</code>, <code className="mono">WhatsApp</code>, etc.) live in DynamoDB <code className="mono">SIGNER#</code>. Drafts pause on Step Functions <code className="mono">.waitForTaskToken</code>.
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
