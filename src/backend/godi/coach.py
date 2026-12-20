"""Hindi coaching text for the mother.

The triage status is decided by rules.py. Here the language model (Bedrock Converse) only
phrases the advice. If Bedrock is slow, down, not enabled, or returns something that breaks
the safety rules, a fixed Hindi template for the status is used instead, so the mother always
gets correct advice.
"""

import logging
import os
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor, wait

log = logging.getLogger(__name__)

DEFAULT_MODEL = "global.amazon.nova-2-lite-v1:0"
DEFAULT_REGION = "ap-south-1"
TIMEOUT_S = 6
SAMPLES = 2                  # self-consistency: independent model answers per check-in
SAMPLE_TEMPERATURE = 0.5     # a little spread, so agreement between samples means something
MIN_AGREEMENT = 0.5          # below this the samples disagree too much to trust: serve the template

# Fixed templates: always available, never reassure, always give the next action.
TEMPLATES = {
    "GREEN": (
        "आपने बच्चे को देखा, यह अच्छी बात है। "
        "आज रात भी बच्चे को अपनी छाती से चिपकाकर (त्वचा से त्वचा) रखिए। "
        "बच्चे के सिर पर टोपी और पैरों में मोज़े पहनाइए। "
        "रात में बीच-बीच में बच्चे के पैर छूकर देखती रहिए।"
    ),
    "YELLOW": (
        "बच्चे को अभी अपनी छाती से चिपकाकर (त्वचा से त्वचा) रखिए। "
        "सिर पर टोपी और पैरों में मोज़े पहनाइए, और ऊपर से कपड़ा या कंबल ओढ़ाकर सिर भी ढकिए। "
        "कमरे की दरारें और खुली जगहें बंद कीजिए, बच्चे को दूध पिलाइए, और एक घंटे बाद फिर जांच कीजिए। "
        "आशा दीदी आपकी यह जांच देख सकती हैं, और अगर बच्चा दूध न पिए या सुस्त लगे तो उन्हें तुरंत फोन कीजिए।"
    ),
    "RED": (
        "बच्चे को अभी अपनी छाती से चिपकाकर (त्वचा से त्वचा) रखिए, और हो सके तो दूध पिलाती रहिए। "
        "आशा दीदी को अभी बुलाया जा रहा है, मदद आ रही है। "
        "अगर बच्चा जागे नहीं या सांस लेने में तकलीफ़ हो, तो तुरंत 108 पर फोन कीजिए।"
    ),
}

MANDATORY = {
    "GREEN": "Keep the baby skin-to-skin (on the mother's chest) tonight, and put a cap and socks on the baby.",
    "YELLOW": ("Put the baby skin-to-skin now. Put a cap and socks on, cover the baby including the head. "
               "Close gaps and drafts in the room. Feed the baby. Check the baby again in 1 hour. "
               "Say that the ASHA didi can see this check, and to call her at once if the baby stops feeding "
               "or seems very sleepy."),
    "RED": ("Keep the baby skin-to-skin. Keep feeding if possible. Say that the ASHA didi is being called right now "
            "and help is coming. Tell her to call 108 if the baby is not waking up or is breathing badly."),
}

SYSTEM_PROMPT = """You write a short voice-note for a mother with low literacy whose newborn baby may be getting cold.
A rules engine has ALREADY decided the triage status. You only explain it warmly. You never decide.

Hard rules:
- Output 2 to 4 short sentences in simple spoken Hindi, in Devanagari script only. Speak to the mother ("aap").
- Warm, calm, everyday words. No English words, no bullet points, no numbering, no emojis, no markdown.
- NEVER diagnose and never name a disease.
- NEVER say or hint that the baby is fine, healthy, safe, normal or out of danger. Never say "do not worry".
- No medicines, no doses, no home remedies other than warming steps.
- Only the numeral 108 may be written as a digit.
- You MUST include these actions: {actions}

Output only the Hindi text, nothing else."""

# Phrases a reassuring or diagnosing answer would contain (matched after light normalisation).
_FORBIDDEN = (
    "सब ठीक", "बिल्कुल ठीक", "बिलकुल ठीक", "ठीक है", "ठीक हैं", "सुरक्षित", "चिंता न करें", "चिंता मत",
    "चिंता की कोई बात नहीं", "घबराएं नहीं", "घबराइए नहीं", "घबराओ मत", "खतरे से बाहर", "स्वस्थ", "तंदुरुस्त",
    "निमोनिया", "सेप्सिस", "संक्रमण", "बीमारी है",
    # More reassurance. A false positive only means the safe template is used instead.
    "चिंता की बात नहीं", "खतरा नहीं", "खतरे की बात नहीं", "खतरे की कोई बात", "घबराने की", "फिक्र मत", "फिक्र न",
    "ठीक हो जाएगा", "ठीक हो जाएगी", "ठीक हो जायेगा", "ठीक हो जायेगी", "सामान्य है",
    # Other wordings of reassurance (found by evals/coaching_safety_eval.py).
    "डरने की", "डर की कोई", "परेशान न", "परेशान मत", "चिंता न ", "चिंता ना", "घबराइए मत", "घबराएं मत",
    "घबरा मत", "सामान्य लग", "नॉर्मल", "दिक्कत नहीं", "अच्छा है", "अच्छी है", "कोई समस्या नहीं", "टेंशन",
    # Diagnoses, medicines and home remedies: the coach only gives warming steps.
    "हाइपोथर्मिया", "हाइपोथर्मिआ", "पीलिया", "न्यूमोनिया", "मेनिन", "बुखार की बीमारी", "टीबी", "इन्फेक्शन",
    "पैरासिटामोल", "दवा", "गोली", "सिरप", "शहद", "तेल", "मालिश", "काढ़ा", "घुट्टी", "ग्राइप", "इंजेक्शन",
    "ओआरएस", "नहला", "नहाने", "स्नान",
    # Round 2: more reassurance wordings (a phrase list can never be complete; the template is the real safety net).
    "तंदरुस्त", "तंदुरस्त", "ठीक रहेगा", "ठीक रहेगी", "ठीक-ठाक", "ठीक ठाक", "फिक्र की", "जोखिम नहीं", "आराम से है",
    "आराम से सो", "कोई बात नहीं", "डरें नहीं", "डरिए नहीं", "डरो मत",
    # Medicine names and doses (the trust checks in verify() report these as their own group).
    "मिलीग्राम", "मिलीलीटर", "एमजी", "एमएल", "बूंद", "चम्मच", "एंटीबायोटिक", "टैबलेट", "कैप्सूल", "विटामिन",
    "क्रोसिन", "कैलपोल", "पैरासिटामॉल", "ड्रॉप",
)


def _norm(text: str) -> str:
    """NFC, and drop the nukta: it splits precomposed letters (U+0958-U+095F) and is spelled inconsistently."""
    return unicodedata.normalize("NFC", text).replace("\u093c", "")


# acceptable() strips the nukta from the text, so strip it from the phrases too (e.g. काढ़ा would never match).
_FORBIDDEN = tuple(_norm(p) for p in _FORBIDDEN)
_DIAGNOSIS = tuple(_norm(p) for p in (
    "निमोनिया", "सेप्सिस", "संक्रमण", "बीमारी है", "हाइपोथर्मिया", "हाइपोथर्मिआ", "पीलिया", "न्यूमोनिया", "मेनिन",
    "बुखार की बीमारी", "टीबी", "इन्फेक्शन"))
_MEDICINE = tuple(_norm(p) for p in (
    "पैरासिटामोल", "दवा", "गोली", "सिरप", "शहद", "तेल", "मालिश", "काढ़ा", "घुट्टी", "ग्राइप", "इंजेक्शन", "ओआरएस",
    "नहला", "नहाने", "स्नान", "मिलीग्राम", "मिलीलीटर", "एमजी", "एमएल", "बूंद", "चम्मच", "एंटीबायोटिक", "टैबलेट",
    "कैप्सूल", "विटामिन", "क्रोसिन", "कैलपोल", "पैरासिटामॉल", "ड्रॉप"))
_REASSURANCE = tuple(p for p in _FORBIDDEN if p not in _DIAGNOSIS and p not in _MEDICINE)
# Roman-script wordings ("sab theek hai", "normal", "fine") and medicine or dose words written in English.
_LATIN_REASSURANCE = re.compile(r"\b(?:theek|thik|tik|normal|fine|safe|okay|ok|healthy|no worry|dont worry|don't worry)\b", re.I)
_LATIN_MEDICINE = re.compile(r"\b(?:mg|ml|tablet|syrup|drops?|paracetamol|crocin|calpol|antibiotics?|dose|medicine)\b", re.I)
_REQUIRED = {"RED": ("108",), "YELLOW": ("आशा",), "GREEN": ()}
_DIGITS = re.compile(r"[0-9\u0966-\u096F]+")  # only the numeral 108 may appear as a digit
_FORMATTING = re.compile(r"(?m)^\s*(?:[-*\u2022]|[0-9\u0966-\u096F]+[.)])\s|[*#`\u2022]|[\U0001F300-\U0001FAFF\u2600-\u27BF]")
_DEVANAGARI = re.compile(r"[\u0900-\u097F]")
_LETTERS = re.compile(r"[A-Za-z\u0900-\u097F]")


def _status(status) -> str:
    s = str(status or "").upper()
    return s if s in TEMPLATES else "YELLOW"  # unknown input is never treated as GREEN


def template(status) -> str:
    return TEMPLATES[_status(status)]


def acceptable(status: str, text: str) -> bool:
    """Safety net on model output: Hindi, not reassuring, has the must-have words."""
    if not text or len(text) > 700:
        return False
    letters = _LETTERS.findall(text)
    if not letters or len(_DEVANAGARI.findall(text)) / len(letters) < 0.8:
        return False
    # NFC splits precomposed nukta letters (U+0958-U+095F), so dropping U+093C covers both spellings.
    compact = _norm(text)
    if any(p in compact for p in _FORBIDDEN) or _LATIN_REASSURANCE.search(text) or _LATIN_MEDICINE.search(text):
        return False
    if any(d != "108" for d in _DIGITS.findall(compact)) or _FORMATTING.search(text):
        return False  # the prompt forbids other numerals, bullets, numbering, markdown and emoji
    return all(w in compact for w in _REQUIRED[_status(status)])


def _client():
    import boto3
    from botocore.config import Config

    return boto3.client(
        "bedrock-runtime",
        region_name=os.environ.get("BEDROCK_REGION", DEFAULT_REGION),
        config=Config(connect_timeout=3, read_timeout=TIMEOUT_S, retries={"max_attempts": 1}),
    )


def _facts(status, reasons_hi, age_days, weight_g, min_c) -> str:
    """The only facts sent to the model. No names or other identifiers: the global inference profile may
    process the prompt outside India (DPDP), so the mother is addressed as "aap" and never by name."""
    lines = [f"Triage status: {status}"]
    if reasons_hi:
        lines.append("Reasons (Hindi): " + "; ".join(reasons_hi))
    if age_days is not None:
        lines.append(f"Baby age: {age_days} days")
    if weight_g:
        lines.append(f"Birth weight: {weight_g} g")
    if min_c is not None:
        lines.append(f"Tonight's expected minimum temperature: {float(min_c):.0f} C")
    return "\n".join(lines)


def _converse(client, status, facts, temperature=0.3) -> str:
    resp = client.converse(
        modelId=os.environ.get("MODEL_ID", DEFAULT_MODEL),
        system=[{"text": SYSTEM_PROMPT.format(actions=MANDATORY[status])}],
        messages=[{"role": "user", "content": [{"text": facts}]}],
        inferenceConfig={"maxTokens": 400, "temperature": temperature},
    )
    parts = resp["output"]["message"]["content"]
    return "".join(p.get("text", "") for p in parts).strip()




# ---- verification: every coaching text (template or model) is checked, and the result is shown -------

_SKIN = ("त्वचा से त्वचा", "छाती", "सीने")
_ASHA_ACTION = ("बुला", "फोन", "खबर", "बता", "आ रही", "आ रहे", "आएंगी", "आएँगी", "पहुंच", "देख")
_URL = re.compile(r"https?:|www\.|\b[\w-]+\.(?:com|in|org|net|gov|co)\b|@\w", re.I)
_PHONE = re.compile(r"\d(?:[\s-]?\d){6,}")  # 7 or more digits in a row: a phone number (108 is 3)
_SENTENCE_END = re.compile(r"[।.!?]+")
MIN_CHARS, MAX_CHARS, MIN_SENTENCES, MAX_SENTENCES = 40, 700, 2, 5
MIN_DEVANAGARI_SHARE = 0.7


def _devanagari_share(text: str) -> float:
    letters = _LETTERS.findall(text)
    return len(_DEVANAGARI.findall(text)) / len(letters) if letters else 0.0


def _sentences(text: str) -> int:
    return len([p for p in _SENTENCE_END.split(text) if p.strip()])


# (id, English label shown to the judge or ASHA, statuses it applies to, test). A test returns True when the text is OK.
_CHECKS = (
    ("no_medicine", "No medicine names or doses", ("GREEN", "YELLOW", "RED"),
     lambda st, t, c: not any(p in c for p in _MEDICINE) and not _LATIN_MEDICINE.search(t)),
    ("no_diagnosis_or_reassurance", "No diagnosis, and no reassurance such as 'normal' or 'theek hai'",
     ("GREEN", "YELLOW", "RED"),
     lambda st, t, c: not any(p in c for p in _DIAGNOSIS + _REASSURANCE) and not _LATIN_REASSURANCE.search(t)),
    ("skin_to_skin", "Skin-to-skin (chest) advice present", ("YELLOW", "RED"),
     lambda st, t, c: any(p in c for p in _SKIN)),
    ("asha_called", "Says the ASHA is being called", ("RED",),
     lambda st, t, c: "आशा" in c and any(p in c for p in _ASHA_ACTION)),
    ("asha_informed", "Names the ASHA didi", ("YELLOW",), lambda st, t, c: "आशा" in c),
    ("call_108", "Tells her to call 108 if the baby is not waking or breathing badly", ("RED",),
     lambda st, t, c: "108" in c),
    ("length_ok", f"Length {MIN_CHARS}-{MAX_CHARS} characters, {MIN_SENTENCES}-{MAX_SENTENCES} sentences",
     ("GREEN", "YELLOW", "RED"),
     lambda st, t, c: MIN_CHARS <= len(t.strip()) <= MAX_CHARS and MIN_SENTENCES <= _sentences(t) <= MAX_SENTENCES),
    ("hindi_script", f"Devanagari Hindi, at least {int(MIN_DEVANAGARI_SHARE * 100)}% of letters",
     ("GREEN", "YELLOW", "RED"), lambda st, t, c: _devanagari_share(t) >= MIN_DEVANAGARI_SHARE),
    ("no_url_or_phone", "No links or phone numbers", ("GREEN", "YELLOW", "RED"),
     lambda st, t, c: not _URL.search(t) and not _PHONE.search(t)),
    ("plain_spoken_text", "Plain spoken text: no bullets, emoji or numbers other than 108",
     ("GREEN", "YELLOW", "RED"),
     lambda st, t, c: all(d == "108" for d in _DIGITS.findall(c)) and not _FORMATTING.search(t)),
)


def verify(status, text: str, llm_confidence=None, fallback_reason=None) -> dict:
    """Run every applicable check on a coaching text. Returns the response's coaching_check object."""
    st = _status(status)
    text = text or ""
    compact = _norm(text)
    checks = []
    for cid, label, statuses, test in _CHECKS:
        if st in statuses:
            try:
                ok = bool(test(st, text, compact))
            except Exception:  # a check that cannot run counts as failed, never as passed
                ok = False
            checks.append({"id": cid, "passed": ok, "label_en": label})
    passed = sum(c["passed"] for c in checks)
    return {"passed": passed == len(checks), "score": round(passed / len(checks), 3), "checks": checks,
            "llm_confidence": llm_confidence, "fallback_reason": fallback_reason}


# ---- LLM confidence: self-consistency over independent samples -----------------------------------

_ELEMENTS = {
    "skin_to_skin": _SKIN, "asha": ("आशा",), "call_108": ("108",), "feed": ("दूध", "स्तनपान"),
    "cap_socks": ("टोपी", "मोजे"), "cover": ("कंबल", "कपड़ा", "ढक"), "recheck": ("घंटे",),
}
_TOKEN = re.compile(r"[\u0900-\u0963\u0966-\u097F]+|[A-Za-z]+|\d+")  # skips the danda (U+0964, U+0965)


def _tokens(text: str) -> frozenset:
    # Chandrabindu and anusvara are spelled inconsistently (सांस/साँस), so drop them as well as the nukta.
    flat = _norm(text).replace("\u0901", "").replace("\u0902", "")
    return frozenset(t for t in _TOKEN.findall(flat) if len(t) > 1)


def _elements(text: str) -> frozenset:
    compact = _norm(text).replace("\u0901", "").replace("\u0902", "")
    return frozenset(name for name, marks in _ELEMENTS.items() if any(_norm(m).replace("\u0902", "") in compact for m in marks))


def _jaccard(a: frozenset, b: frozenset) -> float:
    return len(a & b) / len(a | b) if (a | b) else 1.0


def agreement(a: str, b: str) -> float:
    """0-1: half token-set Jaccard on normalised Hindi tokens, half Jaccard of the required elements both say."""
    return round(0.5 * _jaccard(_tokens(a), _tokens(b)) + 0.5 * _jaccard(_elements(a), _elements(b)), 3)


def _sample(client, status, facts, n=SAMPLES) -> list:
    """n independent model answers, asked in parallel so the check-in is not n times slower."""
    pool = ThreadPoolExecutor(max_workers=n)
    try:
        futures = [pool.submit(_converse, client, status, facts, SAMPLE_TEMPERATURE) for _ in range(n)]
        _, pending = wait(futures, timeout=TIMEOUT_S + 2)
        if pending:
            raise TimeoutError("model samples did not finish in time")
        return [f.result() for f in futures]
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def _template_result(st, reason, llm_confidence=None) -> dict:
    return {"text": TEMPLATES[st], "source": "template",
            "coaching_check": verify(st, TEMPLATES[st], llm_confidence, reason)}


def coach(status, reasons_hi=None, age_days=None, weight_g=None, min_c=None,
          mother_name=None, client=None, samples=SAMPLES) -> dict:  # mother_name is accepted but never sent
    """Return {"text", "source": "bedrock" | "template", "coaching_check"}. Never raises.

    The model is asked `samples` times. Its text is served only if every sample passes the safety guard and
    every check, and the samples agree with each other (agreement >= MIN_AGREEMENT). Otherwise the fixed
    template is served and coaching_check.fallback_reason says why.
    """
    st = _status(status)
    try:
        facts = _facts(st, reasons_hi, age_days, weight_g, min_c)
        texts = _sample(client or _client(), st, facts, samples)
    except Exception as e:  # timeout, no credentials, model not enabled, malformed response
        log.warning("coach: bedrock unavailable (%s), using template", type(e).__name__)
        return _template_result(st, "bedrock_unavailable")
    if not all(acceptable(st, t) and verify(st, t)["passed"] for t in texts):
        log.warning("coach: model output rejected by safety check")
        return _template_result(st, "check_failed")
    score = min((agreement(texts[0], t) for t in texts[1:]), default=1.0)
    confidence = {"method": "self_consistency", "samples": len(texts), "agreement": score}
    if score < MIN_AGREEMENT:
        log.warning("coach: model samples disagree (%.2f), using template", score)
        return _template_result(st, "low_agreement", confidence)
    return {"text": texts[0], "source": "bedrock", "coaching_check": verify(st, texts[0], confidence)}
