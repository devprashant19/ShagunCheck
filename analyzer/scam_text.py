"""Deterministic rules for pasted scam messages, URL text, UPI URIs, voice triage, and PII redaction.
Zero outbound network calls are ever made here. Models never decide verdicts.
"""
import re
import urllib.parse

SCAM_TEXT_RULES = [
    ("DIGITAL_ARREST", 6, re.compile(r"(digital arrest|cbi|ed notice|trai|drugs in parcel|stay on video|skype arrest|डिजिटल अरेस्ट)", re.I)),
    ("ELECTRICITY_CUTOFF", 6, re.compile(r"(electricity.*disconnect|power.*cut|bijli.*kat|bill.*tonight|बिजली.*कट|विद्युत)", re.I)),
    ("KYC_FREEZE", 5, re.compile(r"(kyc.*(expir|updat|block|suspend)|pan.*(updat|link)|account.*suspend|केवाईसी)", re.I)),
    ("COURIER_CUSTOMS", 4, re.compile(r"(customs.*parcel|fedex.*hold|courier.*seized|पार्सल.*कस्टम)", re.I)),
    ("LOTTERY_SCAM", 6, re.compile(r"(kbc|lottery.*win|prize.*claim|processing fee|task.*earning|लॉटरी)", re.I)),
    ("URGENCY_OTP_PAY", 3, re.compile(r"(immediately|urgent|otp|pin|\.apk|तुरंत|ओटीपी)", re.I)),
]

TEXT_REASON = {
    "DIGITAL_ARREST": ("Mentions 'digital arrest', CBI/TRAI/ED, or parcel threat — real police never arrest on video calls.", "इसमें 'डिजिटल अरेस्ट', CBI/TRAI या पार्सल धमकी का ज़िक्र है — असली पुलिस वीडियो कॉल पर गिरफ़्तारी नहीं करती।"),
    "ELECTRICITY_CUTOFF": ("Threatens immediate electricity disconnection tonight — common utility scam.", "आज रात बिजली काटने की धमकी दी गई है — यह एक आम बिजली बिल ठगी है।"),
    "KYC_FREEZE": ("Asks for urgent KYC or PAN/bank update via message or unknown link.", "तुरंत KYC या PAN/बैंक अपडेट करने का दबाव डाला जा रहा है।"),
    "COURIER_CUSTOMS": ("Claims a courier/parcel is held by customs to demand money or call back.", "पार्सल कस्टम में फँसा होने का झूठा दावा कर पैसे या कॉल माँगे जा रहे हैं।"),
    "LOTTERY_SCAM": ("Promises lottery, prize, or easy task money after paying a fee.", "लॉटरी, इनाम या आसान कमाई के नाम पर फ़ीस या जानकारी माँगी जा रही है।"),
    "URGENCY_OTP_PAY": ("Creates artificial urgency or asks for OTP, PIN, or installing an APK.", "जल्दबाज़ी दिखाकर OTP, PIN या APK इंस्टॉल करने को कहा जा रहा है।"),
}

BRANDS = ("sbi", "hdfc", "icici", "axis", "parivahan", "digilocker", "aadhaar", "uidai", "epfo", "irctc", "npci", "bhim")
OFFICIAL_SUFFIXES = (".gov.in", ".nic.in", ".sbi.co.in", ".onlinesbi.sbi", ".hdfcbank.com", ".icicibank.com", ".axisbank.com", ".irctc.co.in", ".npci.org.in")
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "cutt.ly", "rb.gy", "is.gd", "goo.gl"}
SUSP_TLDS = (".top", ".xyz", ".tk", ".vip", ".buzz", ".click", ".loan")
IPV4 = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
PHONE_OR_UPI = re.compile(r"(?:\+?91[\s-]?)?[6-9]\d{9}|[A-Za-z0-9._-]+@[a-zA-Z]{2,20}")


def redact_pii(text: str) -> str:
    return PHONE_OR_UPI.sub("[REDACTED]", str(text or ""))


def evaluate_text(text: str) -> dict:
    clean = str(text or "").strip()
    fired = [(rid, pts) for rid, pts, pat in SCAM_TEXT_RULES if pat.search(clean)]
    score = sum(p for _, p in fired)
    verdict = "danger_signs" if score >= 6 else ("caution" if score >= 3 else "none_found")
    rules = [r for r, _ in fired]
    head = {
        "danger_signs": ("Strong scam message signs found. Do not reply, pay, or share OTP.", "मैसेज में ठगी के स्पष्ट संकेत हैं। जवाब न दें, पैसे या OTP न भेजें।"),
        "caution": ("Caution: this message asks for urgent action. Verify independently via official helpline.", "सावधान: इस मैसेज में जल्दबाज़ी है। आधिकारिक नंबर से अलग से जाँच करें।"),
        "none_found": ("No known scam phrase matched (written-rule preview only; verify sender before acting).", "कोई ज्ञात ठगी वाक्य नहीं मिला (यह केवल लिखित नियमों पर आधारित है; भेजने वाले की पुष्टि करें)।"),
    }[verdict]
    return {
        "result": {"verdict": verdict, "score": score, "rules": rules, "rules_version": "text-2026.12-1"},
        "explanation": {
            "en": {"headline": head[0], "reasons": [TEXT_REASON[r][0] for r in rules]},
            "hi": {"headline": head[1], "reasons": [TEXT_REASON[r][1] for r in rules]},
        },
        "source_note": "Evaluated with deterministic rules written for common Indian scam patterns.",
    }


def evaluate_url(url: str) -> dict:
    raw = str(url or "").strip()
    if "://" not in raw and "." in raw and " " not in raw:
        raw = "https://" + raw
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("valid http or https URL is required")
    host = (parsed.hostname or "").lower()
    path = (parsed.path or "").lower()
    fired = []
    if path.endswith(".apk"):
        fired.append(("APK_DOWNLOAD_LINK", 6, ("Points directly to an Android .apk download.", "यह लिंक सीधे Android .apk फ़ाइल डाउनलोड कराता है।")))
    if "xn--" in host:
        fired.append(("PUNYCODE_HOMOGRAPH", 6, ("Uses punycode (xn--) characters that imitate another website.", "यह नकली दिखने वाले अक्षरों (punycode) का उपयोग करता है।")))
    if IPV4.fullmatch(host):
        fired.append(("RAW_IP_HOST", 5, ("Uses a bare IP address instead of a real domain name.", "असली वेबसाइट नाम के बजाय सीधे IP नंबर का उपयोग है।")))
    if "@" in parsed.netloc:
        fired.append(("CREDENTIAL_AT_TRAP", 5, ("Contains '@' inside address to disguise destination.", "असली पता छिपाने के लिए '@' का उपयोग किया गया है।")))
    if any(b in host for b in BRANDS) and not host.endswith(OFFICIAL_SUFFIXES):
        fired.append(("LOOKALIKE_BRAND", 6, (f"Mentions an Indian bank/govt keyword on unverified host '{host}'.", f"अनजान डोमेन '{host}' पर बैंक/सरकारी नाम का उपयोग किया गया है।")))
    if host in SHORTENERS:
        fired.append(("SHORTENED_URL", 3, ("Shortened link hides the true destination.", "छोटा लिंक असली वेबसाइट का पता छिपाता है।")))
    if any(host.endswith(t) for t in SUSP_TLDS):
        fired.append(("SUSPICIOUS_TLD", 2, ("Uses a high-risk top-level domain.", "यह संदिग्ध डोमेन एक्सटेंशन का उपयोग करता है।")))
    if parsed.scheme == "http":
        fired.append(("INSECURE_HTTP", 1, ("Unencrypted HTTP address.", "बिना एन्क्रिप्शन वाला HTTP पता है।")))

    score = sum(p for _, p, _ in fired)
    verdict = "danger_signs" if score >= 6 else ("caution" if score >= 3 else "none_found")
    head = {
        "danger_signs": ("Danger signs in link text. Do not open this link.", "लिंक के पते में खतरे के संकेत हैं। इसे न खोलें।"),
        "caution": ("Caution: suspicious or shortened link text. Do not enter banking details.", "सावधान: संदिग्ध या छोटा लिंक है। बैंक जानकारी न डालें।"),
        "none_found": ("No suspicious URL pattern matched (URL text only; link was never opened).", "पते में कोई ज्ञात संदिग्ध पैटर्न नहीं मिला (लिंक खोला नहीं गया है)।"),
    }[verdict]
    return {
        "network_requests": 0,
        "result": {"verdict": verdict, "score": score, "rules": [r for r, _, _ in fired], "host": host},
        "explanation": {
            "en": {"headline": head[0], "reasons": [msg[0] for _, _, msg in fired]},
            "hi": {"headline": head[1], "reasons": [msg[1] for _, _, msg in fired]},
        },
    }


def explain_upi(qr: str) -> dict:
    raw = str(qr or "").strip()
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme.lower() != "upi":
        raise ValueError("valid upi:// QR text is required")
    q = urllib.parse.parse_qs(parsed.query)
    pa = (q.get("pa") or [""])[0]
    if not pa or "@" not in pa:
        raise ValueError("UPI payee address (pa) missing")
    pn = (q.get("pn") or ["Unknown / अज्ञात"])[0]
    am = (q.get("am") or ["Any amount (caller enters) / कोई भी राशि"])[0]
    cu = (q.get("cu") or ["INR"])[0]
    tn = (q.get("tn") or ["-"])[0]
    return {
        "upi": {"payee_vpa": pa, "payee_name": pn, "amount": am, "currency": cu, "note": tn},
        "action_type": "PAY_OUT" if parsed.netloc.lower() == "pay" else parsed.netloc.lower(),
        "pin_warning": {
            "en": "STOP: This is a PAYMENT request that SENDS money out of your account. Receiving money NEVER requires entering your UPI PIN or scanning a QR code.",
            "hi": "रुकें: यह पैसे भेजने का अनुरोध है। पैसे लेने के लिए कभी UPI PIN डालने या QR कोड स्कैन करने की ज़रूरत नहीं होती।",
        },
    }


def voice_triage(transcript: str) -> dict:
    low = str(transcript or "").lower()
    steps_en, steps_hi = [], []
    if any(w in low for w in ("apk", "install", "app", "ऐप", "इंस्टॉल")):
        steps_en.append("1. Switch on Airplane Mode immediately to stop the app from reading OTPs or contacts.")
        steps_hi.append("1. तुरंत फ़ोन में Airplane Mode चालू करें ताकि ऐप OTP या कॉन्टैक्ट न भेज पाए।")
    if any(w in low for w in ("money", "upi", "bank", "paise", "otp", "pin", "ट्रांसफर", "पैसे", "बैंक")):
        steps_en.append("2. Call 1930 and your bank from another phone right away to freeze UPI/account.")
        steps_hi.append("2. दूसरे फ़ोन से तुरंत 1930 और अपने बैंक को कॉल करके UPI/खाता होल्ड करवाएँ।")
    if any(w in low for w in ("arrest", "police", "cbi", "अरेस्ट", "पुलिस")):
        steps_en.append("3. Disconnect the video call — genuine police or CBI never conduct digital arrests over video.")
        steps_hi.append("3. वीडियो कॉल तुरंत काट दें — असली पुलिस या CBI वीडियो कॉल पर गिरफ़्तारी नहीं करती।")
    if not steps_en:
        steps_en.append("1. Do not share OTP, PIN, or install unknown APKs. Call 1930 if any money moved.")
        steps_hi.append("1. कोई OTP, PIN या अनजान APK साझा न करें। पैसे कटने पर 1930 पर कॉल करें।")
    steps_en.append("Final: File a report on cybercrime.gov.in and warn family members.")
    steps_hi.append("अंतिम चरण: cybercrime.gov.in पर शिकायत दर्ज करें और परिवार को सावधान करें।")
    return {"steps_en": steps_en, "steps_hi": steps_hi}
