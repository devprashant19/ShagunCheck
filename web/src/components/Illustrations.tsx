export function ParentStorySvg() {
  return (
    <svg viewBox="0 0 420 220" width="100%" fill="none" role="img" aria-label="Parent phone protected from fake wedding APK before installation">
      <rect width="420" height="220" rx="18" fill="var(--raised)" />
      {/* Elder phone receiving lure */}
      <rect x="28" y="34" width="112" height="154" rx="18" fill="var(--surface)" stroke="var(--line-strong)" strokeWidth="2.5" />
      <rect x="40" y="54" width="88" height="44" rx="8" fill="var(--coral-bg)" stroke="var(--coral-ink)" strokeWidth="1.5" />
      <text x="50" y="73" fill="var(--coral-ink)" fontSize="11" fontWeight="700" fontFamily="sans-serif">Wedding.apk</text>
      <text x="50" y="88" fill="var(--coral-ink)" fontSize="9.5" fontFamily="sans-serif">SHAADI_CARD</text>
      <circle cx="84" cy="140" r="22" fill="var(--coral)" opacity="0.22" />
      <path d="M76 132L92 148M92 132L76 148" stroke="var(--coral-ink)" strokeWidth="3.5" strokeLinecap="round" />

      {/* Dashed flow into Shagun Shield */}
      <path d="M148 110H202" stroke="var(--deep)" strokeWidth="3" strokeDasharray="6 5" />
      <path d="M210 56L252 72V108C252 136 234 159 210 167C186 159 168 136 168 108V72L210 56Z" fill="var(--deep)" stroke="var(--amber)" strokeWidth="3" />
      <path d="M193 111L205 123L228 97" stroke="#ffffeb" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />

      {/* Protected OTP & Bank */}
      <path d="M258 110H292" stroke="var(--deep)" strokeWidth="3" />
      <rect x="298" y="42" width="96" height="60" rx="12" fill="var(--ok-bg)" stroke="var(--deep)" strokeWidth="2" />
      <text x="312" y="68" fill="var(--deep)" fontSize="11.5" fontWeight="700" fontFamily="sans-serif">Bank OTPs</text>
      <text x="312" y="85" fill="var(--deep)" fontSize="10" fontFamily="sans-serif">Untouched ✓</text>

      <rect x="298" y="116" width="96" height="60" rx="12" fill="var(--surface)" stroke="var(--line-strong)" strokeWidth="2" />
      <text x="312" y="142" fill="var(--text)" fontSize="11.5" fontWeight="700" fontFamily="sans-serif">Family Card</text>
      <text x="312" y="159" fill="var(--dim)" fontSize="10" fontFamily="sans-serif">Zero PII Alert</text>
    </svg>
  );
}

export function AirGappedVpcSvg() {
  return (
    <svg viewBox="0 0 680 230" width="100%" fill="none" role="img" aria-label="AWS air-gapped isolated VPC architecture with zero NAT gateway">
      <rect width="680" height="230" rx="18" fill="var(--raised)" stroke="var(--line)" />

      {/* CloudFront & WAF */}
      <rect x="20" y="70" width="128" height="90" rx="14" fill="var(--surface)" stroke="var(--line-strong)" strokeWidth="1.8" />
      <text x="34" y="102" fill="var(--deep)" fontSize="12" fontWeight="700" fontFamily="sans-serif">CloudFront + WAFv2</text>
      <text x="34" y="122" fill="var(--dim)" fontSize="10.5" fontFamily="sans-serif">Single-Origin CORS</text>
      <text x="34" y="140" fill="var(--dim)" fontSize="10.5" fontFamily="sans-serif">Browser SHA-256</text>

      <path d="M148 115H194" stroke="var(--deep)" strokeWidth="2.5" markerEnd="url(#arr)" />

      {/* Isolated VPC box */}
      <rect x="196" y="22" width="272" height="186" rx="16" fill="var(--ok-bg)" stroke="var(--deep)" strokeWidth="2.5" strokeDasharray="6 4" />
      <text x="212" y="45" fill="var(--deep)" fontSize="11.5" fontWeight="700" fontFamily="monospace">PRIVATE_ISOLATED VPC (nat=0)</text>

      {/* Analyze Container */}
      <rect x="216" y="64" width="144" height="72" rx="12" fill="var(--surface)" stroke="var(--deep)" strokeWidth="1.8" />
      <text x="228" y="88" fill="var(--text)" fontSize="12" fontWeight="700" fontFamily="sans-serif">Analyze Lambda</text>
      <text x="228" y="106" fill="var(--dim)" fontSize="10.5" fontFamily="sans-serif">extract.py + rules.py</text>
      <text x="228" y="123" fill="var(--dim)" fontSize="10.5" fontFamily="sans-serif">Official Signer + Dex</text>

      {/* Blocked Internet X */}
      <rect x="374" y="64" width="78" height="72" rx="12" fill="var(--coral-bg)" stroke="var(--coral-ink)" strokeWidth="1.5" />
      <text x="386" y="88" fill="var(--coral-ink)" fontSize="11" fontWeight="700" fontFamily="sans-serif">Internet</text>
      <text x="386" y="105" fill="var(--coral-ink)" fontSize="10.5" fontFamily="sans-serif">BLOCKED</text>
      <path d="M402 114L422 128M422 114L402 128" stroke="var(--coral-ink)" strokeWidth="3" strokeLinecap="round" />

      {/* VPC Gateway Endpoints */}
      <rect x="216" y="150" width="236" height="42" rx="10" fill="var(--surface)" stroke="var(--line-strong)" />
      <text x="230" y="175" fill="var(--deep)" fontSize="11" fontWeight="700" fontFamily="sans-serif">VPC Endpoints ONLY: S3 + DynamoDB</text>

      {/* GuardDuty & AgentCore */}
      <path d="M468 82H514" stroke="var(--amber-ink)" strokeWidth="2.5" />
      <rect x="516" y="28" width="144" height="78" rx="14" fill="var(--amber-bg)" stroke="var(--amber-ink)" strokeWidth="1.8" />
      <text x="530" y="54" fill="var(--amber-ink)" fontSize="12" fontWeight="700" fontFamily="sans-serif">GuardDuty S3 Scan</text>
      <text x="530" y="72" fill="var(--amber-ink)" fontSize="10.5" fontFamily="sans-serif">Raises severity only</text>
      <text x="530" y="90" fill="var(--amber-ink)" fontSize="10" fontFamily="monospace">Plan: ACTIVE</text>

      <path d="M468 148H514" stroke="var(--deep)" strokeWidth="2.5" />
      <rect x="516" y="122" width="144" height="80" rx="14" fill="var(--surface)" stroke="var(--line-strong)" strokeWidth="1.8" />
      <text x="530" y="148" fill="var(--text)" fontSize="12" fontWeight="700" fontFamily="sans-serif">AgentCore + Cedar</text>
      <text x="530" y="166" fill="var(--dim)" fontSize="10.5" fontFamily="sans-serif">ENFORCE Gateway</text>
      <text x="530" y="184" fill="var(--dim)" fontSize="10.5" fontFamily="sans-serif">SFN Task-Token OK</text>
    </svg>
  );
}
