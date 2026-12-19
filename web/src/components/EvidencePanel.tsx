import { useEffect, useState } from "react";
import { BarChart3, ShieldAlert } from "lucide-react";
import { apiJson } from "../api";

const BASELINE_ROWS = [
  { name: "Lure filename regex only", det: "2 / 18", fa: "1 / 17", f1: "0.1905" },
  { name: "SMS permission only", det: "14 / 18", fa: "1 / 17", f1: "0.8485" },
  { name: "Permission count (>= 12)", det: "16 / 18", fa: "6 / 17", f1: "0.8000" },
  { name: "Shagun Check frozen baseline (2026.12-2)", det: "16 / 18 (+2 caution)", fa: "0 / 17 (2 caution)", f1: "0.9412" }
];

export function EvidencePanel() {
  const [rulesCfg, setRulesCfg] = useState<{ rules_version: string; source: string } | null>(null);

  useEffect(() => {
    apiJson<{ rules_version: string; source: string }>("/rules/version").then(setRulesCfg).catch(() => {});
  }, []);

  return (
    <section id="benchmarks" className="section reveal">
      <div className="section-head">
        <span className="eyebrow">
          <BarChart3 size={14} /> Baseline Ablation &amp; Verification Proof
        </span>
        <h2 className="section-title">Why multi-signal deterministic rules beat naive checks</h2>
        <p className="lede">
          Measured across 35 held-out APKs (18 SpyNote/SpyMax without wedding-invite names; 17 open-source F-Droid apps with no mainstream or banking apps). Headline score is 16/18 detected (+2 caution) and 0/17 false alarms (2/17 caution); official-signer rules arrived alongside regroup.csv so 18/18 re-evaluation and 10-seed bootstrap scores on n=35 are excluded from held-back claims.
        </p>
      </div>

      <div className="card" data-testid="feature-F44">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 12 }}>
          <strong>Held-Out Baseline Comparison (`eval/benchmark_baselines.py`)</strong>
          <span className="stat-pill mono">
            Active Rules: {rulesCfg?.rules_version || "2026.12-2"} ({rulesCfg?.source || "appconfig/bundled"})
          </span>
        </div>

        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.9rem", textAlign: "left" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid var(--line)" }}>
                <th style={{ padding: "8px 6px" }}>Strategy</th>
                <th style={{ padding: "8px 6px" }}>Spyware Flagged</th>
                <th style={{ padding: "8px 6px" }}>Normal False Alarms</th>
                <th style={{ padding: "8px 6px" }}>F1 Score</th>
              </tr>
            </thead>
            <tbody>
              {BASELINE_ROWS.map((row) => (
                <tr key={row.name} style={{ borderBottom: "1px solid var(--line)" }}>
                  <td style={{ padding: "8px 6px", fontWeight: row.name.includes("Shagun") ? 700 : 500 }}>{row.name}</td>
                  <td className="mono" style={{ padding: "8px 6px" }}>{row.det}</td>
                  <td className="mono" style={{ padding: "8px 6px" }}>{row.fa}</td>
                  <td className="mono" style={{ padding: "8px 6px" }}>{row.f1}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <p style={{ fontSize: "0.84rem", color: "var(--dim)", marginTop: 10, display: "flex", alignItems: "center", gap: 6 }}>
          <ShieldAlert size={15} /> Scope note: Spyware comes from MalwareBazaar (`SpyNote`/`SpyMax`); `docs/claims.md` links exact command receipts and unverified `ap-south-1` items.
        </p>
      </div>
    </section>
  );
}
