const $ = id => document.getElementById(id);
const api = (window.API || "").replace(/\/$/, "");
let lastScan = null;
let lastScanId = null;
let lastUploaded = false;
let lastName = "";
let wizIdx = 0;
let mediaRec = null;

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}

// Official I4C (1930 / cybercrime.gov.in) & CERT-In golden-hour recovery steps (one step per screen)
const STEPS = [
  {
    title: "1. Cut Mobile Data & Wi-Fi / मोबाइल डेटा और वाई-फ़ाई बंद करें",
    hi: "अभी अपने फ़ोन का Mobile Data और Wi-Fi बंद करें, या Airplane Mode चालू करें। इससे ऐप आपके OTP और कॉन्टैक्ट बाहर नहीं भेज पाएगा।",
    en: "Turn off Mobile Data and Wi-Fi right now, or switch on Airplane Mode. This stops the app from sending your OTPs and contacts.",
    action: null
  },
  {
    title: "2. Call Your Bank From Another Phone / दूसरे फ़ोन से बैंक को कॉल करें",
    hi: "किसी परिवारजन के दूसरे फ़ोन से अपने बैंक के आधिकारिक कस्टमर केयर नंबर पर कॉल करें। UPI, नेट बैंकिंग और कार्ड तुरंत ब्लॉक करवाएँ।",
    en: "Use a family member's phone (not this phone) to call your bank's official helpline. Ask them to freeze UPI, net banking, and cards immediately.",
    action: null
  },
  {
    title: "3. Call 1930 Immediately / तुरंत 1930 पर कॉल करें",
    hi: "दूसरे फ़ोन से राष्ट्रीय साइबर क्राइम हेल्पलाइन 1930 पर तुरंत कॉल करें (24x7 सेवा)। ट्रांज़ैक्शन UTR/ID, तारीख और रकम तैयार रखें ताकि पैसे रोके जा सकें।",
    en: "Dial the National Cybercrime Helpline 1930 right away from another phone (24x7). Keep transaction UTR/ID, date, and amount ready so banks can hold the funds.",
    action: { label: "Call 1930 / 1930 कॉल करें", href: "tel:1930" }
  },
  {
    title: "4. Report at cybercrime.gov.in / cybercrime.gov.in पर शिकायत दर्ज करें",
    hi: "दूसरे डिवाइस से आधिकारिक पोर्टल cybercrime.gov.in पर 'Online Financial Fraud' में शिकायत दर्ज करें। स्क्रीनशॉट अपलोड करें और Acknowledgment नंबर संभाल कर रखें।",
    en: "From another device, file a report at cybercrime.gov.in under 'Online Financial Fraud'. Upload screenshots and save your Acknowledgment Number.",
    action: { label: "Open cybercrime.gov.in", href: "https://cybercrime.gov.in" }
  },
  {
    title: "5. Remove the App With Help / मदद लेकर ऐप हटाएँ",
    hi: "भरोसेमंद व्यक्ति की मदद से: Airplane Mode चालू रखते हुए Settings → Apps में जाएँ, यदि Accessibility या Device Admin चालू है तो पहले उसे बंद करें, फिर ऐप Uninstall करें। यदि OTP या पैसे गए हों, तो फ़ोटो बैकअप लेकर Factory Reset करें।",
    en: "With a trusted person helping: keep Airplane Mode on, go to Settings → Apps, turn off Accessibility or Device Admin if active, then Uninstall the app. If OTPs or money were accessed, back up photos and do a Factory Reset.",
    action: null
  }
];

async function json(url, opts) {
  const r = await fetch(url, opts);
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(String(r.status)), { status: r.status, body });
  return body;
}

async function computeSha256(file) {
  if (!window.crypto || !window.crypto.subtle) return null;
  const buf = await file.arrayBuffer();
  const digest = await window.crypto.subtle.digest("SHA-256", buf);
  return Array.from(new Uint8Array(digest)).map(b => b.toString(16).padStart(2, "0")).join("");
}

function renderResultCard(targetEl, s) {
  targetEl.innerHTML = "";
  const cls = s.result && s.result.verdict === "danger_signs" ? "verdict-danger"
    : s.result && s.result.verdict === "caution" ? "verdict-caution" : "verdict-none";
  const box = document.createElement("div");
  box.className = "card " + cls;
  if (s.skipped_upload) {
    const p = document.createElement("p");
    p.textContent = "Checked by file hash without uploading (mobile data saved). फ़ाइल हैश से बिना अपलोड किए जाँच पूरी हुई।";
    box.append(p);
  }
  if (s.result && s.result.official_signer_verified === true) {
    const p = document.createElement("p");
    p.textContent = `Verified publisher signature: ${s.result.official_publisher}. प्रमाणपत्र असली प्रकाशक से मेल खाता है।`;
    box.append(p);
  }
  for (const lang of ["hi", "en"]) {
    const h = document.createElement("h2");
    h.textContent = s.explanation[lang].headline;
    box.append(h);
    if (s.reworded && s.reworded[lang]) {
      const rw = document.createElement("p");
      rw.textContent = s.reworded[lang];
      box.append(rw);
    }
    (s.explanation[lang].reasons || []).forEach(r => {
      const p = document.createElement("p");
      p.textContent = "• " + r;
      box.append(p);
    });
  }
  if (Array.isArray(s.links) && s.links.length > 0) {
    const lp = document.createElement("p");
    const desc = s.links.map(l => `${l.kind} (${l.strength}: ${l.count})`).join(", ");
    lp.textContent = `Campaign links / अभियान जुड़ाव: ${desc}. Note: shared host is weak evidence.`;
    box.append(lp);
  }
  targetEl.append(box);
}

function renderScan(s) {
  renderResultCard($("out"), s);
  $("post-actions").classList.remove("hidden");
  $("delete-btn").classList.toggle("hidden", !lastUploaded);
  $("delete-btn").disabled = false;
  $("share-btn").focus();
}

async function speak(text, lang) {
  if (!text) return;
  try {
    const res = await json(api + "/voice", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text.slice(0, 550), lang })
    });
    const audio = new Audio("data:" + res.contentType + ";base64," + res.audio_b64);
    await audio.play();
  } catch (_) {
    if ("speechSynthesis" in window) {
      const u = new SpeechSynthesisUtterance(text);
      u.lang = lang === "hi" ? "hi-IN" : "en-IN";
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(u);
    }
  }
}

function openWizard(idx) {
  wizIdx = Math.max(0, Math.min(STEPS.length - 1, idx));
  const st = STEPS[wizIdx];
  $("wizard").classList.remove("hidden");
  $("wiz-progress").textContent = `Step ${wizIdx + 1} of ${STEPS.length} / चरण ${wizIdx + 1} / ${STEPS.length}`;
  $("wiz-title").textContent = st.title;
  $("wiz-hi").textContent = st.hi;
  $("wiz-en").textContent = st.en;
  const extra = $("wiz-extra");
  extra.innerHTML = "";
  if (st.action) {
    const a = document.createElement("a");
    a.className = "btn-link primary";
    a.href = st.action.href;
    a.textContent = st.action.label;
    if (st.action.href.startsWith("http")) {
      a.target = "_blank";
      a.rel = "noopener noreferrer";
    }
    extra.append(a);
  }
  $("wiz-prev").disabled = wizIdx === 0;
  $("wiz-next").disabled = wizIdx === STEPS.length - 1;
  $("wiz-title").setAttribute("tabindex", "-1");
  $("wiz-title").focus();
}

$("go").onclick = async () => {
  const file = $("f").files[0];
  if (!file) {
    $("out").textContent = "Please choose a file first. कृपया पहले एक फ़ाइल चुनें।";
    $("f").focus();
    return;
  }
  lastName = file.name;
  lastScanId = null;
  lastUploaded = false;
  $("go").disabled = true;
  $("post-actions").classList.add("hidden");
  $("action-status").textContent = "";
  $("out").textContent = "Checking… जाँच हो रही है…";
  try {
    try {
      const sha = await computeSha256(file);
      if (sha) {
        const lk = await json(api + "/scans/lookup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ sha256: sha, name: file.name })
        });
        if (lk.hit) {
          lastScan = lk;
          lastScanId = lk.scanId;
          renderScan(lk);
          return;
        }
      }
    } catch (_) { /* continue with full upload if hash lookup fails */ }

    const { scanId, upload } = await json(api + "/uploads", { method: "POST" });
    const form = new FormData();
    Object.entries(upload.fields).forEach(([k, v]) => form.append(k, v));
    form.append("file", file);
    if (!(await fetch(upload.url, { method: "POST", body: form })).ok) throw new Error("upload");
    lastScanId = scanId;
    lastUploaded = true;
    await json(api + "/scans", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scanId, name: file.name })
    });
    for (let i = 0; i < 90; i++) {
      await new Promise(r => setTimeout(r, 2000));
      const s = await json(api + "/scans/" + scanId);
      if (s.status !== "done") continue;
      lastScan = s;
      renderScan(s);
      return;
    }
    throw new Error("timeout");
  } catch (e) {
    $("out").innerHTML = "";
    const box = document.createElement("div");
    box.className = "card verdict-danger";
    box.textContent = "We could not check this file. Do not install it. हम इस फ़ाइल की जाँच नहीं कर पाए। इसे इंस्टॉल न करें।";
    $("out").append(box);
    $("post-actions").classList.remove("hidden");
  } finally {
    $("go").disabled = false;
  }
};

$("listen-hi").onclick = () => {
  if (!lastScan) return;
  const hi = lastScan.explanation.hi;
  speak([hi.headline, ...(hi.reasons || [])].join(" "), "hi");
};
$("listen-en").onclick = () => {
  if (!lastScan) return;
  const en = lastScan.explanation.en;
  speak([en.headline, ...(en.reasons || [])].join(" "), "en");
};

$("share-btn").onclick = async () => {
  const verdict = lastScan && lastScan.result ? lastScan.result.verdict : "could_not_check";
  const hiHead = lastScan ? lastScan.explanation.hi.headline : "इस फ़ाइल को इंस्टॉल न करें।";
  const enHead = lastScan ? lastScan.explanation.en.headline : "Do not install this file.";
  const reasons = lastScan ? (lastScan.explanation.en.reasons || []).slice(0, 3).join("; ") : "";
  const text =
    `Shagun Check Alert (${verdict})\n` +
    `File: ${lastName || "forwarded APK"}\n` +
    `HI: ${hiHead}\n` +
    `EN: ${enHead}${reasons ? " (" + reasons + ")" : ""}\n` +
    `Check forwarded files before installing: ${window.location.origin}`;
  try {
    if (navigator.share) {
      await navigator.share({ title: "Shagun Check Warning / चेतावनी", text, url: window.location.origin });
      $("action-status").textContent = "Warning shared with family. परिवार को चेतावनी भेजी गई।";
      return;
    }
  } catch (_) { /* fall through to clipboard */ }
  try {
    await navigator.clipboard.writeText(text);
    $("action-status").textContent = "Warning copied to clipboard — paste it into WhatsApp. चेतावनी कॉपी हो गई है — WhatsApp में पेस्ट करें।";
  } catch (_) {
    $("action-status").textContent = text;
  }
};

$("helper-btn").onclick = async () => {
  if (!lastScanId) return;
  try {
    const res = await json(api + "/helper-links", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scanId: lastScanId, ttl_seconds: 3600 })
    });
    const link = `${window.location.origin}/?helper=${encodeURIComponent(res.token)}`;
    try { await navigator.clipboard.writeText(link); } catch (_) {}
    $("action-status").textContent = `Helper link (expires in 1h): ${link}`;
  } catch (_) {
    $("action-status").textContent = "Helper links work on completed server scans. केवल पूर्ण स्कैन के लिए मदद लिंक बनता है।";
  }
};

$("tr-btn").onclick = async () => {
  const lang = $("tr-lang").value;
  if (!lang || !lastScan) return;
  const src = [lastScan.explanation.en.headline, ...(lastScan.explanation.en.reasons || [])].join(" ");
  try {
    const res = await json(api + "/translate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: src, target_lang: lang })
    });
    $("action-status").textContent = `${res.translated_text} (${res.notice})`;
  } catch (_) {
    $("action-status").textContent = "Translation unavailable right now.";
  }
};

$("delete-btn").onclick = async () => {
  if (!lastScanId || !lastUploaded) return;
  $("delete-btn").disabled = true;
  try {
    await json(api + "/scans/" + lastScanId, { method: "DELETE" });
    lastUploaded = false;
    $("action-status").textContent = "Uploaded file and scan record deleted now. आपकी अपलोड की गई फ़ाइल और जाँच रिकॉर्ड अभी हटा दिए गए हैं।";
  } catch (_) {
    $("delete-btn").disabled = false;
    $("action-status").textContent = "Could not delete right now; files expire automatically within 24 hours. अभी हटाया नहीं जा सका; फ़ाइल 24 घंटे में अपने आप हट जाएगी।";
  }
};

$("toggle-other-scams").onclick = () => {
  $("other-scams").classList.toggle("hidden");
  loadCommunityReports();
};
$("msg-check").onclick = async () => {
  try {
    const r = await json(api + "/checks/text", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: $("msg-input").value }) });
    renderResultCard($("extra-out"), r);
  } catch (_) { $("extra-out").textContent = "Paste message text first. कृपया पहले मैसेज पेस्ट करें।"; }
};
$("url-check").onclick = async () => {
  try {
    const r = await json(api + "/checks/link", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: $("url-input").value }) });
    renderResultCard($("extra-out"), r);
  } catch (_) { $("extra-out").textContent = "Enter a valid link (http/https). कृपया सही लिंक डालें।"; }
};
$("upi-check").onclick = async () => {
  try {
    const r = await json(api + "/checks/upi", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ qr: $("upi-input").value }) });
    $("extra-out").innerHTML = `<div class="card verdict-danger"><h2>${r.pin_warning.hi}</h2><p>${r.pin_warning.en}</p><p>Payee: ${r.upi.payee_name} (${r.upi.payee_vpa}) | Amount: ${r.upi.amount} ${r.upi.currency}</p></div>`;
  } catch (_) { $("extra-out").textContent = "Paste a valid upi:// QR string. कृपया सही UPI लिंक डालें।"; }
};
$("qr-img").onchange = async () => {
  const f = $("qr-img").files[0];
  if (!f || !("BarcodeDetector" in window)) return;
  try {
    const det = new window.BarcodeDetector({ formats: ["qr_code"] });
    const bmp = await createImageBitmap(f);
    const codes = await det.detect(bmp);
    if (codes[0]) { $("upi-input").value = codes[0].rawValue; $("upi-check").click(); }
  } catch (_) {}
};
$("shot-check").onclick = async () => {
  const f = $("shot-img").files[0];
  if (!f) return;
  const buf = await f.arrayBuffer();
  const b64 = btoa(String.fromCharCode(...new Uint8Array(buf)));
  try {
    const r = await json(api + "/checks/screenshot", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ image_b64: b64, media_type: f.type || "image/png" }) });
    $("shot-text").value = r.extracted_text;
    $("shot-confirm").classList.remove("hidden");
  } catch (_) { $("extra-out").textContent = "Could not extract screenshot text; paste message text above."; }
};
$("shot-run-rules").onclick = async () => {
  $("msg-input").value = $("shot-text").value;
  $("msg-check").click();
};
$("voice-rec").onclick = async () => {
  if (!navigator.mediaDevices) return;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const chunks = [];
    mediaRec = new MediaRecorder(stream);
    mediaRec.ondataavailable = e => chunks.push(e.data);
    mediaRec.onstop = async () => {
      stream.getTracks().forEach(t => t.stop());
      const buf = await new Blob(chunks).arrayBuffer();
      const b64 = btoa(String.fromCharCode(...new Uint8Array(buf)));
      try {
        const start = await json(api + "/checks/voice-intake", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ audio_b64: b64, lang: $("voice-lang").value, format: "webm" }) });
        for (let i = 0; i < 30; i++) {
          await new Promise(r => setTimeout(r, 2000));
          const p = await json(api + "/checks/voice-intake/" + start.jobId);
          if (p.status === "done") { $("voice-text").value = p.transcript; $("voice-confirm").classList.remove("hidden"); return; }
        }
      } catch (_) { $("extra-out").textContent = "Voice transcription unavailable right now; please type what happened."; }
    };
    mediaRec.start();
    $("voice-rec").classList.add("hidden");
    $("voice-stop").classList.remove("hidden");
  } catch (_) { $("extra-out").textContent = "Microphone unavailable; please paste message text."; }
};
$("voice-stop").onclick = () => {
  if (mediaRec && mediaRec.state !== "inactive") mediaRec.stop();
  $("voice-stop").classList.add("hidden");
  $("voice-rec").classList.remove("hidden");
};
$("voice-confirm-btn").onclick = async () => {
  try {
    const r = await json(api + "/checks/voice-triage", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ transcript: $("voice-text").value }) });
    $("extra-out").innerHTML = `<div class="card verdict-caution"><h2>Recommended First-Hour Steps</h2><p>${r.triage.steps_hi.join("<br>")}</p><p>${r.triage.steps_en.join("<br>")}</p></div>`;
  } catch (_) {}
};
$("rep-submit").onclick = async () => {
  try {
    await json(api + "/community-reports", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ category: $("rep-cat").value, text_snippet: $("rep-txt").value }) });
    $("rep-txt").value = "";
    $("extra-out").textContent = "Submitted for moderation. समीक्षा के बाद प्रकाशित किया जाएगा।";
  } catch (_) {}
};
async function loadCommunityReports() {
  try {
    const r = await json(api + "/community-reports");
    $("rep-list").innerHTML = r.reports.map(x => `<p>• [${x.category}] ${x.text_snippet}</p>`).join("");
  } catch (_) {}
}

function openPdfForm() {
  $("pdf-panel").classList.remove("hidden");
  $("pdf-status").textContent = "";
  $("c-name").focus();
}
$("pdf-btn").onclick = openPdfForm;
$("open-pdf-direct").onclick = openPdfForm;
$("pdf-close").onclick = () => $("pdf-panel").classList.add("hidden");
$("pdf-submit").onclick = async () => {
  $("pdf-submit").disabled = true;
  $("pdf-status").textContent = "Creating PDF… PDF बन रही है…";
  try {
    const res = await json(api + "/reports/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scanId: lastUploaded && lastScanId ? lastScanId : "",
        app_name: lastName,
        complainant_name: $("c-name").value,
        bank_name: $("c-bank").value,
        utr: $("c-utr").value,
        amount: $("c-amt").value,
        incident_date: $("c-date").value,
        notes: $("c-notes").value
      })
    });
    const link = document.createElement("a");
    link.href = res.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.className = "btn-link primary";
    link.textContent = "Download Complaint PDF (expires in 15 min) / शिकायत PDF डाउनलोड करें";
    $("pdf-status").innerHTML = "";
    $("pdf-status").append(link);
  } catch (_) {
    $("pdf-status").textContent = "Could not create PDF right now. Call 1930 and submit screenshots on cybercrime.gov.in. अभी PDF नहीं बन सकी। 1930 पर कॉल करें।";
  } finally {
    $("pdf-submit").disabled = false;
  }
};

$("installed-btn").onclick = () => openWizard(0);
$("open-help-direct").onclick = () => openWizard(0);
$("wiz-prev").onclick = () => openWizard(wizIdx - 1);
$("wiz-next").onclick = () => openWizard(wizIdx + 1);
$("wiz-close").onclick = () => { $("wizard").classList.add("hidden"); $("checker-view").scrollIntoView(); };
$("wiz-listen").onclick = () => {
  const st = STEPS[wizIdx];
  speak(st.hi + " " + st.en, "hi");
};
document.addEventListener("keydown", e => {
  if ($("wizard").classList.contains("hidden")) return;
  if (e.key === "ArrowRight") openWizard(wizIdx + 1);
  if (e.key === "ArrowLeft") openWizard(wizIdx - 1);
  if (e.key === "Escape") $("wizard").classList.add("hidden");
});

const hp = new URLSearchParams(window.location.search).get("helper");
if (hp) {
  json(api + "/helper-links/" + encodeURIComponent(hp)).then(r => {
    $("helper-banner").classList.remove("hidden");
    renderResultCard($("helper-banner"), r);
  }).catch(() => {
    $("helper-banner").classList.remove("hidden");
    $("helper-banner").textContent = "Helper link expired or invalid. यह मदद लिंक समाप्त या अमान्य है।";
  });
}
