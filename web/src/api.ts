declare global {
  interface Window {
    API?: string;
    AWS_REGION?: string;
    BarcodeDetector?: new (opts?: { formats: string[] }) => {
      detect: (img: ImageBitmap) => Promise<Array<{ rawValue: string }>>;
    };
  }
}

export interface ExplanationLang {
  headline: string;
  reasons: string[];
}

export interface CampaignLink {
  kind: string;
  strength: "strong" | "medium" | "weak";
  indicator: string;
  count: number;
}

export const PRACTICE_DECOY_TEXT = "SHAGUNCHECK-PRACTICE-DECOY-V1";

export interface RescueCardData {
  status?: string;
  single_use_consumed?: boolean;
  verdict?: string;
  practice?: boolean;
  headline_en?: string;
  advice_en?: string;
  headline_hi?: string;
  advice_hi?: string;
  call_rule?: string;
  steps?: string[];
  ref_id?: string;
  error?: string;
  message_en?: string;
  message_hi?: string;
}

export interface ChainEdge {
  parent_token: string;
  child_token: string;
  verdict: string;
  dt: string;
  practice?: boolean;
}

export interface SpreadPoint {
  dt: string;
  sessions: number;
}

export interface ScanResult {
  status?: string;
  scanId?: string;
  hit?: boolean;
  skipped_upload?: boolean;
  cached?: boolean;
  practice?: boolean;
  ref_id?: string;
  related?: number;
  links?: CampaignLink[];
  guardduty_status?: string;
  reworded?: { en?: string; hi?: string };
  result: {
    verdict: "danger_signs" | "caution" | "none_found" | "could_not_check";
    score?: number;
    rules: string[];
    rules_version?: string;
    official_signer_verified?: boolean;
    official_publisher?: string;
    host?: string;
  };
  explanation: { en: ExplanationLang; hi: ExplanationLang };
  network_requests?: number;
}

const API = () => (window.API || "").replace(/\/$/, "");

export async function apiJson<T = unknown>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(API() + path, opts);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw Object.assign(new Error((body as { error?: string }).error || String(res.status)), {
      status: res.status,
      body
    });
  }
  return body as T;
}

export async function sha256File(file: File): Promise<string | null> {
  if (!window.crypto?.subtle) return null;
  const buf = await file.arrayBuffer();
  const digest = await window.crypto.subtle.digest("SHA-256", buf);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export async function speakText(text: string, lang: "hi" | "en", onEnd?: () => void, ssmlDigits?: string): Promise<void> {
  if (!text && !ssmlDigits) return;
  try {
    const res = await apiJson<{ audio_b64: string; contentType: string }>("/voice", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text.slice(0, 550), lang, ...(ssmlDigits ? { ssml_digits: ssmlDigits } : {}) })
    });
    const audio = new Audio(`data:${res.contentType};base64,${res.audio_b64}`);
    audio.onended = () => onEnd?.();
    audio.onerror = () => onEnd?.();
    await audio.play();
  } catch {
    if ("speechSynthesis" in window) {
      const spoken = ssmlDigits ? `${text} ${ssmlDigits.split("").join(" ")}`.trim() : text;
      const u = new SpeechSynthesisUtterance(spoken);
      u.lang = lang === "hi" ? "hi-IN" : "en-IN";
      u.onend = () => onEnd?.();
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(u);
    } else {
      onEnd?.();
    }
  }
}
