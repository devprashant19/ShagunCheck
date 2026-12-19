TEXT = {
 "SMS_ACCESS": ("It can read your text messages, including bank OTPs.", "यह आपके मैसेज और बैंक OTP पढ़ सकता है।"),
 "LURE_NAME_WITH_SMS": ("Its name looks like an invite or notice, but it asks for your messages.", "नाम निमंत्रण या सूचना जैसा है, पर यह आपके मैसेज माँगता है।"),
 "ACCESSIBILITY_SERVICE": ("It can watch and control your screen.", "यह आपकी स्क्रीन देख और चला सकता है।"),
 "NOTIFICATION_LISTENER": ("It can read your notifications.", "यह आपकी सूचनाएँ पढ़ सकता है।"),
 "NO_LAUNCHER_ICON": ("It has no app icon, so it can stay hidden.", "इसका कोई आइकन नहीं है, इसलिए यह छिपा रह सकता है।"),
 "EMBEDDED_APK": ("It carries a second app inside.", "इसके अंदर एक और ऐप छिपा है।"),
 "ZIP_WRAPPED_APK": ("An Android installer (.apk) is hidden inside a ZIP archive.", "ZIP फ़ाइल के अंदर एक Android इंस्टॉलर (.apk) छिपाकर भेजा गया है।"),
 "ZIP_TAMPER_EVASION": ("Its APK archive uses suspicious header encryption flags often seen in tampered scam apps.", "इस APK फ़ाइल में संदिग्ध एनक्रिप्शन फ्लैग मिले हैं, जो जाँच से बचने वाले ठगी ऐप्स में देखे जाते हैं।"),
 "TELEGRAM_BOT": ("It contains a link to a Telegram bot.", "इसमें Telegram बॉट का पता है।"),
 "CAN_INSTALL_APPS": ("It can ask to install more apps.", "यह और ऐप इंस्टॉल करने को कह सकता है।"),
 "SCREEN_OVERLAY": ("It can draw over other apps, which can hide fake screens.", "यह दूसरे ऐप के ऊपर स्क्रीन दिखा सकता है।"),
 "STAGED_DROPPER": ("It hides another app inside and asks to install apps.", "इसके अंदर दूसरा ऐप छिपा है और यह ऐप इंस्टॉल करने की अनुमति माँगता है।"),
 "SMS_WORM_CAPABILITY": ("It can send SMS messages and read contacts or device identity, enabling automated forwarding.", "यह SMS भेज सकता है और संपर्क या फ़ोन पहचान पढ़ सकता है।"),
 "LURE_NAME_WITH_INSTALLER": ("Its name looks like a bank notice, challan, or invitation and it asks to install other apps.", "इसका नाम बैंक, चालान या निमंत्रण जैसा है और यह अन्य ऐप इंस्टॉल करने की अनुमति माँगता है।"),
 "FAKE_OFFICIAL_SIGNER": ("It pretends to be an official app, but its signing certificate does NOT match the real publisher.", "यह सरकारी या आधिकारिक ऐप जैसा दिखता है, पर इसका प्रमाणपत्र असली प्रकाशक से मेल नहीं खाता।"),
 "LOOKALIKE_PACKAGE": ("Its internal package ID uses a lookalike spelling to impersonate an official Indian app.", "इसकी आंतरिक पैकेज आईडी किसी आधिकारिक भारतीय ऐप की नकल करती दिखती है।"),
}
EXTRA_TEXT = {
 "GUARDDUTY_THREATS_FOUND": ("AWS GuardDuty Malware Protection flagged threats in this file.", "AWS GuardDuty मालवेयर सुरक्षा ने इस फ़ाइल में खतरा पाया।"),
 "ENCRYPTED_ARCHIVE": ("This ZIP archive is password-protected, so it cannot be inspected. Do not open or install files from it.", "यह ZIP फ़ाइल पासवर्ड से लॉक है, इसलिए इसकी जाँच नहीं हो सकी। इसमें से कोई भी फ़ाइल न खोलें और न इंस्टॉल करें।"),
 "PRACTICE_SIMULATION": ("Practice simulation file — kept strictly out of public threat counts.", "यह अभ्यास सिमुलेशन फ़ाइल है — इसे सार्वजनिक आँकड़ों से अलग रखा गया है।"),
}
HEAD = {
    "danger_signs": ("Danger signs found. Do not install.", "खतरे के संकेत मिले। इंस्टॉल न करें।"),
    "caution": ("Caution: this app asks for sensitive access. Install only if you trust the sender.", "सावधान: यह ऐप संवेदनशील अनुमतियाँ माँगता है। केवल विश्वसनीय भेजने वाले से ही इंस्टॉल करें।"),
    "none_found": ("No known danger signs found. This does not prove the file is harmless.", "कोई ज्ञात खतरे का संकेत नहीं मिला। इसका मतलब यह नहीं कि फ़ाइल हानिरहित है।"),
    "could_not_check": ("We could not check this file. Do not install it.", "हम इस फ़ाइल की जाँच नहीं कर पाए। इसे इंस्टॉल न करें।"),
}


def explain(result: dict) -> dict:
    all_text = {**TEXT, **EXTRA_TEXT}
    return {lang: {"headline": HEAD[result["verdict"]][i], "reasons": [all_text[r][i] for r in result.get("rules", []) if r in all_text]}
            for i, lang in enumerate(("en", "hi"))}
