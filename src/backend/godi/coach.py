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

log = logging.getLogger(__name__)

DEFAULT_MODEL = "global.amazon.nova-2-lite-v1:0"
DEFAULT_REGION = "ap-south-1"
TIMEOUT_S = 6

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
)
_REQUIRED = {"RED": ("108",), "YELLOW": ("आशा",), "GREEN": ()}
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
    compact = unicodedata.normalize("NFC", text).replace("\u093c", "")
    if any(p in compact for p in _FORBIDDEN):
        return False
    return all(w in compact for w in _REQUIRED[_status(status)])


def _client():
    import boto3
    from botocore.config import Config

    return boto3.client(
        "bedrock-runtime",
        region_name=os.environ.get("BEDROCK_REGION", DEFAULT_REGION),
        config=Config(connect_timeout=3, read_timeout=TIMEOUT_S, retries={"max_attempts": 1}),
    )


def _facts(status, reasons_hi, age_days, weight_g, min_c, mother_name) -> str:
    lines = [f"Triage status: {status}"]
    if reasons_hi:
        lines.append("Reasons (Hindi): " + "; ".join(reasons_hi))
    if age_days is not None:
        lines.append(f"Baby age: {age_days} days")
    if weight_g:
        lines.append(f"Birth weight: {weight_g} g")
    if min_c is not None:
        lines.append(f"Tonight's expected minimum temperature: {float(min_c):.0f} C")
    if mother_name:
        lines.append(f"Mother's name: {mother_name} (you may use it once)")
    return "\n".join(lines)


def _converse(client, status, facts) -> str:
    resp = client.converse(
        modelId=os.environ.get("MODEL_ID", DEFAULT_MODEL),
        system=[{"text": SYSTEM_PROMPT.format(actions=MANDATORY[status])}],
        messages=[{"role": "user", "content": [{"text": facts}]}],
        inferenceConfig={"maxTokens": 400, "temperature": 0.3},
    )
    parts = resp["output"]["message"]["content"]
    return "".join(p.get("text", "") for p in parts).strip()


def coach(status, reasons_hi=None, age_days=None, weight_g=None, min_c=None,
          mother_name=None, client=None) -> dict:
    """Return {"text": hindi text, "source": "bedrock" | "template"}. Never raises."""
    st = _status(status)
    try:
        text = _converse(client or _client(), st, _facts(st, reasons_hi, age_days, weight_g, min_c, mother_name))
        if acceptable(st, text):
            return {"text": text, "source": "bedrock"}
        log.warning("coach: model output rejected by safety check")
    except Exception as e:  # timeout, no credentials, model not enabled, malformed response
        log.warning("coach: bedrock unavailable (%s), using template", type(e).__name__)
    return {"text": TEMPLATES[st], "source": "template"}
