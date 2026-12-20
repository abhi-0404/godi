// Language helpers with no React in them, so scripts/check-mock.mjs can test them in node.
// Language is 'hi' or 'en'. English is the default unless the browser asks for Hindi.

export const LANGS = ["hi", "en"];
export const STORAGE_KEY = "godi-lang";

// Which language to start in. A ?lang=hi|en URL param wins and should be remembered (persist: true).
export function pickLang({ search = "", stored = null, navLang = "" } = {}) {
  let q = null;
  try {
    q = new URLSearchParams(search).get("lang");
  } catch (e) {
    q = null;
  }
  q = q ? q.toLowerCase() : null;
  if (LANGS.includes(q)) return { lang: q, persist: true };
  if (LANGS.includes(stored)) return { lang: stored, persist: false };
  return { lang: String(navLang || "").toLowerCase().startsWith("hi") ? "hi" : "en", persist: false };
}

// ---------------------------------------------------------------- Hindi coaching text -> English gloss

// Hindi text from the backend is matched after this: NFC, no nukta (spelling varies), single spaces.
export function normHi(s) {
  return String(s || "")
    .normalize("NFC")
    .replace(/\u093c/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

export const COACHING_FALLBACK_EN = "(Hindi coaching, read aloud to the mother)";

// Known template texts: the backend templates (coach.py TEMPLATES) and the offline mock texts.
const COACHING_PAIRS = [
  // backend GREEN
  [
    "आपने बच्चे को देखा, यह अच्छी बात है। आज रात भी बच्चे को अपनी छाती से चिपकाकर (त्वचा से त्वचा) रखिए। बच्चे के सिर पर टोपी और पैरों में मोज़े पहनाइए। रात में बीच-बीच में बच्चे के पैर छूकर देखती रहिए।",
    "Good that you checked on the baby. Tonight too, keep the baby held against your chest, skin to skin. Put a cap on the baby's head and socks on the feet. Through the night, keep touching the baby's feet to check them.",
  ],
  // backend YELLOW
  [
    "बच्चे को अभी अपनी छाती से चिपकाकर (त्वचा से त्वचा) रखिए। सिर पर टोपी और पैरों में मोज़े पहनाइए, और ऊपर से कपड़ा या कंबल ओढ़ाकर सिर भी ढकिए। कमरे की दरारें और खुली जगहें बंद कीजिए, बच्चे को दूध पिलाइए, और एक घंटे बाद फिर जांच कीजिए। आशा दीदी आपकी यह जांच देख सकती हैं, और अगर बच्चा दूध न पिए या सुस्त लगे तो उन्हें तुरंत फोन कीजिए।",
    "Hold the baby against your chest, skin to skin, right now. Put a cap on the head and socks on the feet, and cover the baby with cloth or a blanket, head included. Close gaps and drafts in the room, feed the baby, and check again in one hour. Asha didi can see this check. If the baby stops feeding or seems very sleepy, call her at once.",
  ],
  // backend RED
  [
    "बच्चे को अभी अपनी छाती से चिपकाकर (त्वचा से त्वचा) रखिए, और हो सके तो दूध पिलाती रहिए। आशा दीदी को अभी बुलाया जा रहा है, मदद आ रही है। अगर बच्चा जागे नहीं या सांस लेने में तकलीफ़ हो, तो तुरंत 108 पर फोन कीजिए।",
    "Hold the baby against your chest, skin to skin, right now, and keep feeding if you can. Asha didi is being called now, help is coming. If the baby does not wake up or has trouble breathing, call 108 at once.",
  ],
  // offline mock
  [
    "बहुत अच्छा। आज रात भी बच्चे को सीने से लगाकर (त्वचा से त्वचा) गर्म रखिए। सिर पर टोपी और पैरों में मोज़े पहनाइए, और बार-बार दूध पिलाइए। कोई भी परेशानी लगे तो आशा दीदी या 108 को बुलाइए।",
    "Very good. Tonight too, keep the baby warm against your chest, skin to skin. Put a cap on the head and socks on the feet, and feed often. If anything worries you, call Asha didi or 108.",
  ],
  [
    "बच्चे को अभी अपनी छाती से लगाकर त्वचा से त्वचा में रखिए। टोपी और मोज़े पहनाइए, दरवाज़े का छेद बंद कीजिए और दूध पिलाइए। एक घंटे बाद दोबारा जांच कीजिए। आशा दीदी को भी खबर है।",
    "Hold the baby against your chest, skin to skin, right now. Put on a cap and socks, close the gap in the door and feed the baby. Check again in one hour. Asha didi has been told too.",
  ],
  [
    "घबराइए नहीं। बच्चे को ज़्यादा कपड़ों में न लपेटिए, हल्का कपड़ा रखिए और दूध पिलाते रहिए। आशा दीदी को खबर दे दी गई है, वे आ रही हैं। ज़रूरत हो तो 108 पर फ़ोन कीजिए।",
    "Do not panic. Do not wrap the baby in too many clothes, keep a light cloth and keep feeding. Asha didi has been told and is on her way. Call 108 if needed.",
  ],
  [
    "घबराइए नहीं। बच्चे को तुरंत अपनी छाती से लगाकर कंबल से ढक लीजिए और सिर पर टोपी पहनाइए। आशा दीदी को खबर दे दी गई है, वे आ रही हैं। ज़रूरत हो तो 108 पर फ़ोन कीजिए।",
    "Do not panic. Hold the baby against your chest right away, cover with a blanket and put a cap on the head. Asha didi has been told and is on her way. Call 108 if needed.",
  ],
];

const COACHING_EN = new Map(COACHING_PAIRS.map(([hi, en]) => [normHi(hi), en]));

// English gloss for a Hindi coaching text, or null when the text is not a known template
// (for example a text written by the language model).
export function coachingEn(hi) {
  return COACHING_EN.get(normHi(hi)) || null;
}

// ---------------------------------------------------------------- Hindi reasons -> English

const REASON_PAIRS = [
  // rules.py REASONS_HI
  ["तापमान 35.5°C से कम है (बहुत ठंडा)", "Temperature is below 35.5°C (very cold)"],
  ["तापमान 37.5°C या उससे ज़्यादा है (बुखार)", "Temperature is 37.5°C or higher (fever)"],
  ["बच्चा ठीक से दूध नहीं पी रहा", "Baby is not feeding well"],
  ["बच्चा बहुत सुस्त है या मुश्किल से जागता है", "Baby is very sleepy or hard to wake"],
  ["तापमान थोड़ा कम है (35.5 से 36.4°C)", "Temperature is slightly low (35.5 to 36.4°C)"],
  ["बच्चे के पैर ठंडे हैं", "Baby's feet are cold"],
  ["पैरों की जानकारी नहीं मिली", "Feet were not checked"],
  ["दूध पीने की जानकारी नहीं मिली", "Feeding was not answered"],
  ["सुस्ती की जानकारी नहीं मिली", "Sleepiness was not answered"],
  ["थर्मामीटर की रीडिंग सही नहीं लगती, दोबारा देखें", "Thermometer reading looks wrong, please check again"],
  // risk.py
  ["उम्र 7 दिन या कम", "Age 7 days or less"],
  ["उम्र 8 से 14 दिन", "Age 8 to 14 days"],
  ["उम्र 15 से 28 दिन", "Age 15 to 28 days"],
  ["जन्म वज़न 1.5 kg से कम", "Birth weight under 1.5 kg"],
  ["जन्म वज़न 2 kg से कम", "Birth weight under 2 kg"],
  ["जन्म वज़न 2.5 kg से कम", "Birth weight under 2.5 kg"],
  ["समय से पहले जन्म", "Born early (preterm)"],
  ["कच्चा घर", "Kachha (mud) house, hard to keep warm"],
  ["पिछली जांच में खतरे के संकेत (लाल)", "Last check-in showed danger signs (RED)"],
  ["पिछली जांच में चेतावनी (पीला)", "Last check-in needed care (YELLOW)"],
  ["खतरे के संकेत", "Danger signs"],
];
const REASON_EN = new Map(REASON_PAIRS.map(([hi, en]) => [normHi(hi), en]));
const COLD_WORD = { "शीत लहर": "cold wave", "बहुत ठंड": "very cold", "ठंडी रात": "cold night" };

// English for a Hindi reason line, or null when unknown (the caller then shows the Hindi alone).
export function reasonEn(hi) {
  const k = normHi(hi);
  if (REASON_EN.has(k)) return REASON_EN.get(k);
  const m = k.match(/^आज रात (-?\d+)°C \((शीत लहर|बहुत ठंड|ठंडी रात)\)$/);
  if (m) return `Tonight ${m[1]}°C (${COLD_WORD[m[2]]})`;
  return null;
}

// ---------------------------------------------------------------- India-specific terms

// One line each, shown as a tooltip and, on first appearance, as a visible subtitle.
export const GLOSSARY = {
  asha: {
    en: "ASHA: community health worker, about 1 per 1,000 people",
    hi: "आशा: गाँव की स्वास्थ्य कार्यकर्ता, लगभग हर 1,000 लोगों पर एक",
  },
  anm: {
    en: "ANM: auxiliary nurse midwife, the ASHA's supervisor",
    hi: "ANM: सहायक नर्स दाई, आशा की सुपरवाइज़र",
  },
  imnci: {
    en: "IMNCI: WHO and UNICEF guideline for sick young infants",
    hi: "IMNCI: बीमार छोटे शिशुओं के लिए WHO और UNICEF की गाइडलाइन",
  },
  district: {
    en: "District: the local health administration area (Bahraich here), run by a District Health Officer",
    hi: "ज़िला: स्वास्थ्य प्रशासन का इलाका (यहाँ बहराइच), जिसे ज़िला स्वास्थ्य अधिकारी चलाते हैं",
  },
  nhm: {
    en: "NHM: National Health Mission, India's public health programme",
    hi: "NHM: राष्ट्रीय स्वास्थ्य मिशन, भारत का सरकारी स्वास्थ्य कार्यक्रम",
  },
  kachha: {
    en: "Kachha: a mud or thatch house, hard to keep warm",
    hi: "कच्चा घर: मिट्टी या फूस का घर, गर्म रखना मुश्किल",
  },
  "108": {
    en: "108: India's free emergency ambulance number",
    hi: "108: भारत का मुफ़्त एम्बुलेंस नंबर",
  },
};
