"""Voice in and out: Polly prompts (cached in S3), Transcribe uploads, and the answer parser.

boto3 is imported lazily (it ships with the Lambda runtime and is not a dependency here).
All AWS clients come from _get_client(), which tests replace with fakes.
"""

import hashlib
import logging
import os
import re
import unicodedata
import urllib.request
import uuid

from .rules import CONFIRM_BELOW

log = logging.getLogger(__name__)

VOICE_ID = "Kajal"
FALLBACK_VOICE = ("Aditi", "standard")  # if neural Kajal is not available in the region
UPLOAD_PREFIX = "uploads/"
AUDIO_PREFIX = "audio/"
URL_TTL_S = 3600

_clients = {}


def _get_client(name: str):
    if name not in _clients:
        import boto3
        from botocore.config import Config

        region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "ap-south-1"
        if name == "s3":  # regional endpoint + SigV4 so presigned URLs work from browsers
            _clients[name] = boto3.client(
                "s3", region_name=region, endpoint_url=f"https://s3.{region}.amazonaws.com",
                config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}))
        else:
            _clients[name] = boto3.client(name, region_name=region)
    return _clients[name]


def _bucket() -> str:
    return os.environ["AUDIO_BUCKET"]


# ---- Polly prompts ------------------------------------------------------------------

def prompt_text(mother_name: str | None = None) -> str:
    hello = f"नमस्ते {mother_name}।" if mother_name else "नमस्ते।"
    return (
        f"{hello} मैं आपसे तीन बातें पूछूंगी। "
        "पहली बात, बच्चे के पैर छूकर देखिए, गर्म हैं या ठंडे? "
        "दूसरी बात, क्या बच्चा ठीक से दूध पी रहा है? "
        "तीसरी बात, अगर आपके पास थर्मामीटर है, तो बच्चे का तापमान बताइए।"
    )


def _audio_key(text: str) -> str:
    digest = hashlib.sha256(f"{VOICE_ID}|hi-IN|{text}".encode("utf-8")).hexdigest()[:40]
    return f"{AUDIO_PREFIX}{digest}.mp3"


def _exists(s3, key: str) -> bool:
    try:
        s3.head_object(Bucket=_bucket(), Key=key)
        return True
    except Exception:  # not found (404) or no permission: just synthesize again
        return False


def audio_url(text: str) -> str:
    """Hindi speech for `text` (Polly neural Kajal), cached in S3 by content hash. Returns a presigned GET URL."""
    s3 = _get_client("s3")
    key = _audio_key(text)
    if not _exists(s3, key):
        polly = _get_client("polly")
        try:
            resp = polly.synthesize_speech(
                Text=text, OutputFormat="mp3", VoiceId=VOICE_ID, Engine="neural", LanguageCode="hi-IN")
        except Exception as e:
            log.warning("neural %s failed (%s), using %s", VOICE_ID, type(e).__name__, FALLBACK_VOICE[0])
            resp = polly.synthesize_speech(
                Text=text, OutputFormat="mp3", VoiceId=FALLBACK_VOICE[0], Engine=FALLBACK_VOICE[1],
                LanguageCode="hi-IN")
        s3.put_object(Bucket=_bucket(), Key=key, Body=resp["AudioStream"].read(), ContentType="audio/mpeg")
    return s3.generate_presigned_url(
        "get_object", Params={"Bucket": _bucket(), "Key": key}, ExpiresIn=URL_TTL_S)


# ---- Transcribe ---------------------------------------------------------------------

def upload_url(baby_id: str) -> dict:
    """Presigned PUT for the mother's recording. The browser must send Content-Type: audio/webm."""
    safe = re.sub(r"[^A-Za-z0-9_-]", "", baby_id)[:32] or "baby"
    key = f"{UPLOAD_PREFIX}{safe}/{uuid.uuid4().hex}.webm"
    url = _get_client("s3").generate_presigned_url(
        "put_object", Params={"Bucket": _bucket(), "Key": key, "ContentType": "audio/webm"}, ExpiresIn=600)
    return {"upload_url": url, "key": key}


def _fetch_json(url: str) -> dict:
    import json

    with urllib.request.urlopen(url, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))


JOB_PREFIX = "godi-"
_JOB_RE = re.compile(r"^godi-[0-9a-f]{32}$")


def valid_job(name) -> bool:
    """Only jobs this app started can be read back (stops probing other Transcribe jobs)."""
    return isinstance(name, str) and bool(_JOB_RE.match(name))


def start_transcription(key: str) -> str:
    """Start a hi-IN batch job on an uploaded recording and return its job name at once.

    The API never waits for Transcribe (API Gateway cuts a request at 30 s): the browser
    polls GET /voice/parse?job=<name>, which calls transcription_result().
    """
    client = _get_client("transcribe")
    name = f"{JOB_PREFIX}{uuid.uuid4().hex}"
    client.start_transcription_job(
        TranscriptionJobName=name, LanguageCode="hi-IN", MediaFormat="webm",
        Media={"MediaFileUri": f"s3://{_bucket()}/{key}"})
    return name


def _word_confidences(items) -> list:
    """[{"text", "confidence"}] for the spoken words in a Transcribe result (punctuation items are skipped)."""
    words = []
    for item in items or []:
        if not isinstance(item, dict) or item.get("type") != "pronunciation":
            continue
        best = (item.get("alternatives") or [{}])[0]
        try:
            words.append({"text": str(best["content"]), "confidence": round(float(best["confidence"]), 3)})
        except (KeyError, TypeError, ValueError):
            continue
    return words


def transcription_result(job_name: str, fetch=None) -> dict:
    """{"status": "IN_PROGRESS"} | {"status": "COMPLETED", "transcript": str, "words": [...]} | {"status": "FAILED", "error": str}.

    QUEUED counts as IN_PROGRESS. Raises whatever boto3 raises if the job does not exist.
    """
    client = _get_client("transcribe")
    job = client.get_transcription_job(TranscriptionJobName=job_name)["TranscriptionJob"]
    status = job["TranscriptionJobStatus"]
    if status == "COMPLETED":
        data = (fetch or _fetch_json)(job["Transcript"]["TranscriptFileUri"])
        results = data.get("results") or {}
        transcripts = results.get("transcripts") or [{}]
        return {"status": "COMPLETED", "transcript": (transcripts[0].get("transcript") or "").strip(),
                "words": _word_confidences(results.get("items"))}
    if status == "FAILED":
        return {"status": "FAILED", "error": job.get("FailureReason") or "transcription failed"}
    return {"status": "IN_PROGRESS"}


# ---- answer parser ------------------------------------------------------------------
# Turns what the mother said (Hindi, Hinglish or English) into the check-in answers.
# When words conflict, the more worrying reading wins (cold beats warm, poor beats good).

_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def _fold(s: str) -> str:
    """Unicode clean-up shared by text and patterns: drop nukta/ZWJ, chandrabindu to anusvara."""
    s = unicodedata.normalize("NFC", s)
    s = re.sub("[\u200b-\u200d\ufeff\u093c]", "", s)
    return s.replace("\u0901", "\u0902")


def _norm(text: str) -> str:
    return _fold(text or "").lower().translate(_DEV_DIGITS)


def _re(pattern: str):
    return re.compile(_fold(pattern))


_NAHI = (r"(?:नह[ीि]\u0902?|नाह[ीि]\u0902?|नइ\u0902?|नइखे|नइखी|नैखे|नैखी|"
         r"nahi|nahin|nahee|nhi|naahi|\bnot\b|\bno\b|\bnever\b)")  # + Awadhi/Bhojpuri "naahin", "naikhe"
_FILL = r"(?:(?:रहा|रही|रहे|है|हैं|raha|rahi|rahe|hai|hain)\s*){0,2}"
_WORD_REST = r"[^\s,।.?!]*"
_DB = r"(?<![\u0900-\u097f])"  # Devanagari word start (\b does not work on matras)

# feeding. "strong" patterns say it outright; "weak" ones describe reduced or indirect intake, or are a
# bare keyword, so they are right less often (they lower the confidence, never the reading).
_POOR_STRONG = [_re(p) for p in (
    rf"{_NAHI}\s*(?:पी|पि|चूस|चुस|ले\s*र)",
    r"(?:nahi|nahin|nhi)\s*(?:pi|pee|peet|chus|le\b)",
    rf"(?:दूध|दुध|स्तनपान|फीड|doodh|dudh|milk|feed)\s*(?:भी\s*)?(?:पी\s*)?{_NAHI}",
    rf"(?:पी|पि|चूस|चुस|pi|pee|chus){_WORD_REST}\s*{_FILL}{_NAHI}",
    r"\bnot\s+(?:feeding|feed|drinking|drink|sucking|suck|taking|eating|latching|breastfeeding)",
    r"\bno\s+(?:feeding|milk)\b",
    r"\brefus\w*|\bwon'?t\s+(?:feed|drink|eat|suck)|\b(?:stopped|stop)\s+(?:feeding|drinking)",
    r"\bpoor(?:ly)?\s+feed|\bfeed\w*\s+(?:poor|badly|bad|less)",
    r"(?:पीना|पीने|पिना)\s*(?:बंद|बन्द)",
    rf"(?:खींच|खीच|पकड़|पकड|चूस){_WORD_REST}\s*{_FILL}{_NAHI}",
    r"\b(?:cannot|can'?t|unable\s+to)\s+(?:latch|suck|feed|drink)",
    rf"(?:लेता|लेती|लेते)\s*(?:ही\s*|भी\s*)?{_NAHI}",  # "मुँह में लेता ही नहीं"
    r"\b(?:leta|leti)\s*(?:hi\s*|bhi\s*)?(?:nahi|nahin|nhi)\b",
)]
_POOR_WEAK = [_re(p) for p in (
    r"(?:कम|थोडा|kam|thoda)\s*(?:ही\s*|hi\s*)?(?:दूध\s*|doodh\s*|milk\s*)?(?:पी|पि|pi|pee)",
    r"(?:पीना|पीने|पिना)\s*कम",
    r"\b(?:barely|hardly)\s+(?:feed|fed|drink|drank|suck|sucked|taking)",
    r"\bonly\s+fed\s+(?:once|twice)|\bfed\s+(?:only\s+)?(?:once|twice)\s+since",
    r"(?:मुंह|मुह|muh|munh|mooh)\s*(?:हटा|मोड़|मोड|फेर|hata|mod|fer)",  # turns the mouth away from the breast
)]
_POOR_FEEDING = _POOR_STRONG + _POOR_WEAK
_GOOD_STRONG = [_re(p) for p in (
    r"(?:पी|पि)\s*(?:रहा|रही|रहे)",
    r"(?:पीता|पीती|पीते|पिया|पिलाया|चूस\s*रहा|चूस\s*रही|चूसता|चूसती)",
    r"\b(?:pi|pee)\s*(?:raha|rahi|rahe)\b",
    r"\b(?:peeta|peeti|peete|piya|piyaa|pilaya)\b",
    r"\b(?:feeds\s+well|fed\s+well)\b",
    r"(?:पियत|पीयत|पियता|पीयता|पियेला|पीएला)",  # Awadhi / Bhojpuri "drinks"
)]
_GOOD_WEAK = [_re(p) for p in (
    r"\b(?:feeding|drinking|sucking|breastfeeding|breastfed)\b",
    r"\b(?:sucked|latched|drank|drinks)\b",
)]
_GOOD_FEEDING = _GOOD_STRONG + _GOOD_WEAK

# feet
_COLD = _re(rf"ठ(?:ं|ण्|न्)?[डढ][\u0900-\u097f]*|\bth+a+n+d\w*|\bcold\b|\bchill\w*|\bfreez\w*|\bice\b|{_DB}बर्?फ|\bbaraf")
_WARM = _re(rf"{_DB}ग(?:र्|र)म[\u0900-\u097f]*|{_DB}गुनगुन[\u0900-\u097f]*|\bga?rm\b|\bgaram\b|\bgunguna\w*|\bwarm\w*")
_NOT_FEET_WARM = _re(r"\s*(?:कपड|कंबल|कम्बल|चादर|रजाई|टोपी|मोज|स्वेटर|दूध|पानी|कमरा|जगह|kapd|kambal|blanket|clothes|sweater|doodh|milk|water|paani|room)")

# lethargy: words that a following "not" cancels, and phrases that already contain the negation.
# "weak" cues (sleepy, sleeps a lot) fit a healthy newborn too, so they are heard with less confidence.
_LETHARGY_WORD_STRONG = _re(rf"{_DB}(?:सुस्त|सुसत|आलस)|\bsust\w*|\blethargi\w*")
_LETHARGY_WORD_WEAK = _re(
    rf"{_DB}(?:नींद|निंद|नीद|सोत[ाी]\s*(?:ही\s*)?रह)|\bneend\b|\bnind\b|\bsleepy\b|\bdrowsy\b|\bsleeps?\s+a\s+lot")
_LETHARGY_WORD = _re(_LETHARGY_WORD_STRONG.pattern + "|" + _LETHARGY_WORD_WEAK.pattern)
_LETHARGY_PHRASE_STRONG = [_re(p) for p in (
    rf"{_DB}(?:उठ|जाग|जग|हिल|होश|रो|रोता|रोती|हरकत|आंख){_WORD_REST}\s*(?:भी\s*|ही\s*)?{_FILL}{_NAHI}",
    rf"{_NAHI}\s*(?:उठ|जाग|जग|हिल|रो\b|रोता|रोती|आंख)",
    r"\bnot\s+(?:waking|wake|responding|moving|crying|active|alert)",
    r"\bwon'?t\s+wake|\bdoesn'?t\s+(?:wake|respond|move|cry)|\bunresponsive|\bunconscious|\blimp\b|\bfloppy",
    r"\b(?:uth|jag|jaag|hil|hosh)\w*\s*(?:(?:raha|rahi|rahe|hai|hain)\s*){0,2}(?:nahi|nahin|nhi)",
    r"(?:nahi|nahin|nhi)\s*(?:uth|jag|jaag|hil|ro\b)",
    r"बेहोश|बेजान|निढाल|\bbehosh\b|\bnidhal\b",
)]
_LETHARGY_PHRASE_WEAK = [_re(p) for p in (
    # "sleeps a lot / all day" (Hindi, Awadhi/Bhojpuri "sovat")
    rf"(?:बहुत|ज़्यादा|ज्यादा|दिन\s*भर|पूरा\s*दिन|सारा\s*दिन|हर\s*समय){_WORD_REST}?\s*(?:सोत|सोव|सो\s*रह|सोए|सोया)",
    r"\b(?:bahut|zyada|jyada|din\s*bhar)\s+(?:sota|soti|so\s*raha|so\s*rahi|sovat)",
)]
_LETHARGY_PHRASE = _LETHARGY_PHRASE_STRONG + _LETHARGY_PHRASE_WEAK
_AFTER_NEGATION = _re(rf"\s*(?:(?:बहुत|बिल्कुल|bilkul|bahut|very)\s*)?(?:तो\s*|ही\s*)?{_FILL}{_NAHI}")
_BEFORE_NEGATION = re.compile(r"(?:\bnot|\bno|\bnever|\bnahi|\bnahin)\s+(?:(?:very|bahut|so)\s+)?$")

# temperature
_TENS_WORDS = [(_re(p), v) for p, v in (
    (r"चौ[ंन]?तीस|\bchau[n]?t[ie]+s\b", "34"),
    (r"पै[ंन]?तीस|\bpain?t[ie]+s\b|\bpaintees\b", "35"),
    (r"छत्तीस|छतीस|\bchhat+[ie]+s\b", "36"),
    (r"सै[ंन]?तीस|\bsain?t[ie]+s\b|\bsaintees\b", "37"),
    (r"अ[डठ]तीस|\b(?:ad|ar)t[ie]+s\b", "38"),
    (r"उन्?तालीस|\bunta+l[ie]+s\b", "39"),
    # Fahrenheit read out in words (96-100 F)
    (r"सत्तानवे|सत्तानबे|\bsattanabe\b|\bsattanve\b", "97"),
    (r"छियानवे|छियानबे|छानवे|\bchhiyanve\b|\bchhiyanbe\b", "96"),
    (r"अट्ठानवे|अठानवे|अट्ठानबे|\baththanve\b|\bathanve\b", "98"),
    (r"निन्यानवे|निन्यानबे|\bninyanve\b|\bninyanbe\b", "99"),
    (r"(?<![\u0900-\u097f])सौ(?![\u0900-\u097f])|\bsau\b|\bhundred\b", "100"),
    (r"\bthirty[\s-]*four\b", "34"), (r"\bthirty[\s-]*five\b", "35"), (r"\bthirty[\s-]*six\b", "36"),
    (r"\bthirty[\s-]*seven\b", "37"), (r"\bthirty[\s-]*eight\b", "38"), (r"\bthirty[\s-]*nine\b", "39"),
)]
_DIGIT_WORDS = {
    "शून्य": "0", "जीरो": "0", "zero": "0", "एक": "1", "ek": "1", "one": "1", "दो": "2", "do": "2", "two": "2",
    "तीन": "3", "teen": "3", "three": "3", "चार": "4", "char": "4", "four": "4",
    "पांच": "5", "panch": "5", "paanch": "5", "five": "5", "छह": "6", "छः": "6", "छे": "6", "chhe": "6",
    "chhah": "6", "six": "6", "सात": "7", "saat": "7", "seven": "7", "आठ": "8", "aath": "8", "eight": "8",
    "नौ": "9", "nau": "9", "nine": "9",
}
_DIGIT_WORDS = {_fold(k): v for k, v in _DIGIT_WORDS.items()}
_POINT = r"(?:point|पॉइंट|पॉइन्ट|पोइंट|प्वाइंट|दशमलव|डॉट|dot)"
_AFTER_POINT = re.compile(
    rf"\s*{_fold(_POINT)}\s*(\d|" + "|".join(sorted(map(re.escape, _DIGIT_WORDS), key=len, reverse=True)) + r")")
_SADHE = _re(r"(?:साढे|साडे|sadhe|saadhe|sade)\s*(\d{2})")
# a number followed by a unit of time or weight is an age or a weight, not a temperature
_NUMBER = re.compile(_fold(
    r"(?<![\d.,])(\d{2,3})(?:[.,](\d{1,2}))?(?!\d)"
    r"(?!\s*(?:दिन|घंटे|घण्टे|घंटा|हफ्ते|हफ़्ते|महीने|साल|किलो|ग्राम|बजे|din\b|ghante|ghanta|hafte|mahine|"
    r"kg\b|gram|hours?\b|hrs?\b|days?\b|weeks?\b|months?\b|%))"))


def _digit(m):
    g = m.group(1)
    return "." + (g if g.isdigit() else _DIGIT_WORDS[g])


def _temp_eval(t: str):
    """(value, confidence, snippet) for the temperature in normalized text; (None, 1.0, None) if none.

    Confidence: a decimal number read as digits is clearest; a whole number, number words, "saadhe" or a
    Fahrenheit reading (converted) are one inference away; two different plausible readings conflict.
    """
    inferred = False
    for pat, val in _TENS_WORDS:
        new = pat.sub(val, t)
        inferred = inferred or new != t
        t = new
    new = _SADHE.sub(r"\1.5", t)
    inferred = inferred or new != t
    t = new
    new = _AFTER_POINT.sub(_digit, t)
    inferred = inferred or new != t
    t = new
    found = []  # (celsius, whole_number, fahrenheit, snippet)
    for m in _NUMBER.finditer(t):
        v = float(f"{m.group(1)}.{m.group(2) or 0}")
        if 30 <= v <= 43:
            found.append((round(v, 1), m.group(2) is None, False, m.group(0)))
        elif 90 <= v <= 106:  # Fahrenheit thermometer
            found.append((round((v - 32) * 5 / 9, 1), m.group(2) is None, True, m.group(0)))
    if not found:
        return None, 1.0, None
    value, whole, fahrenheit, snippet = found[0]
    conf = CONF_CLEAR
    if whole or inferred or fahrenheit:
        conf = CONF_INFERRED
    if len({f[0] for f in found}) > 1:
        conf = min(conf, CONF_CONFLICT)
    return value, conf, snippet


def _parse_temp(t: str):
    return _temp_eval(t)[0]


def _negated_after(t: str, end: int) -> bool:
    return bool(_AFTER_NEGATION.match(t, end))


def _negated(t: str, m) -> bool:
    return _negated_after(t, m.end()) or bool(_BEFORE_NEGATION.search(t[:m.start()]))


# ---- per-field confidence -----------------------------------------------------------
# Every field the parser returns also gets a confidence from 0 to 1, from how it was matched:
#   clear keyword or phrase 0.95 | weak or indirect cue 0.8 | negated or inferred reading 0.85 and below |
#   dialect wording capped at 0.85 | hedged ("shayad", "maybe") capped at 0.6 | conflicting cues 0.55 |
#   a word Transcribe was unsure of scales it down (factor 0.4 + 0.6 * word confidence).
# Below CONFIRM_BELOW (rules.CONFIRM_BELOW) the field needs a tap to confirm. The reading itself never
# changes with confidence: the safety rule that acts on low confidence lives in rules.apply_confidence.

CONF_CLEAR = 0.95
CONF_WEAK = 0.8
CONF_INFERRED = 0.85
CONF_DIALECT_CAP = 0.85
CONF_HEDGE_CAP = 0.6
CONF_CONFLICT = 0.55
CONF_DENIAL = 0.8  # "not lethargic" is less reliable than "lethargic"
CONF_DENIAL_WEAK = 0.65  # "no sleepiness" can also mean the baby cannot sleep

_CLAUSE_BREAK = _re(
    r"[,।.?!;\n]|(?<![\u0900-\u097f])(?:लेकिन|मगर|परंतु)(?![\u0900-\u097f])|\b(?:but|lekin|magar|however|though)\b")
_HEDGE = _re(
    r"शायद|पता\s*नही[ंीि]?|लगता\s*है|कभी\s*कभी|कभी-कभी|\bmaybe\b|\bperhaps\b|\bnot\s+sure\b|\bi\s+think\b|"
    r"\bprobably\b|\bshayad\b|\bpata\s+nahi\w*|\blagta\b|\bkabhi\s*kabhi\b|\bsometimes\b")
_DIALECT = _re(
    r"नइखे|नइखी|नैखे|नैखी|नाहीं|नाही|पियत|पीयत|पियता|पीयता|पियेला|पीएला|सोवत|सोव\b|\bnaikhe\b|\bnaikhi\b|"
    r"\bnaahi\w*|\bsovat\b|\bpiyat\b|\bpiyela\b")


def _clause_bounds(t: str, pos: int):
    """(start, end) of the clause around `pos`: text between punctuation or a contrast word."""
    start, end = 0, len(t)
    for m in _CLAUSE_BREAK.finditer(t):
        if m.end() <= pos:
            start = m.end()
        elif m.start() >= pos:
            end = m.start()
            break
    return start, end


def _cap(conf: float, t: str, pos: int) -> float:
    """Apply the hedge and dialect caps using the clause the evidence sits in."""
    s, e = _clause_bounds(t, pos)
    clause = t[s:e]
    if _HEDGE.search(clause):
        conf = min(conf, CONF_HEDGE_CAP)
    if _DIALECT.search(clause):
        conf = min(conf, CONF_DIALECT_CAP)
    return conf


def _first(patterns, t):
    for p in patterns:
        m = p.search(t)
        if m:
            return m
    return None


_COLD_EXACT = {_fold(w) for w in ("ठंडे", "ठंडा", "ठंडी", "ठंड", "ठण्डे", "ठण्डा", "ठण्डी", "ठंढे", "ठंढा", "ठंढी", "thanda", "thande", "thandi", "cold")}
_WARM_EXACT = {_fold(w) for w in ("गर्म", "गरम", "garam", "warm", "garm")}


def _feet_eval(t: str):
    """(value, confidence, snippet, pos). Value logic: cold beats warm; negation flips a cue."""
    cold, warm = [], []  # (confidence, snippet, pos) of cues that read as cold / as warm
    for m in _COLD.finditer(t):
        neg = _negated(t, m)
        base = CONF_CLEAR if m.group(0) in _COLD_EXACT else CONF_WEAK
        (warm if neg else cold).append((base - (0.1 if neg else 0.0), m.group(0), m.start()))
    for m in _WARM.finditer(t):
        if _NOT_FEET_WARM.match(t, m.end()):
            continue  # "garam kapde", "garam doodh": not about the feet
        neg = _negated(t, m)
        base = CONF_CLEAR if m.group(0) in _WARM_EXACT else CONF_WEAK
        (cold if neg else warm).append((base - (0.1 if neg else 0.0), m.group(0), m.start()))
    if not cold and not warm:
        return "unknown", 1.0, None, 0
    side = cold or warm
    conf, snippet, pos = max(side)
    if cold and warm:
        conf = min(conf, CONF_CONFLICT)
    return ("cold" if cold else "warm"), _cap(conf, t, pos), snippet, pos


def _feeding_eval(t: str):
    poor_strong, poor_weak = _first(_POOR_STRONG, t), _first(_POOR_WEAK, t)
    good_strong, good_weak = _first(_GOOD_STRONG, t), _first(_GOOD_WEAK, t)
    if poor_strong or poor_weak:  # poor wins over good, as before
        m = poor_strong or poor_weak
        conf = CONF_CLEAR if poor_strong else CONF_WEAK
        # a clause that says "good" while no clause nearby says "poor" contradicts the poor reading
        poor_clauses = {_clause_bounds(t, x.start()) for p in _POOR_FEEDING for x in p.finditer(t)}
        for p in _GOOD_FEEDING:
            for g in p.finditer(t):
                if _clause_bounds(t, g.start()) not in poor_clauses:
                    conf = min(conf, CONF_CONFLICT)
        return "poor", _cap(conf, t, m.start()), m.group(0), m.start()
    if good_strong or good_weak:
        m = good_strong or good_weak
        return "good", _cap(CONF_CLEAR if good_strong else CONF_WEAK, t, m.start()), m.group(0), m.start()
    return "unknown", 1.0, None, 0


def _lethargic_eval(t: str):
    """True if a danger sign is heard, False only if explicitly denied, None if not mentioned."""
    positives, denials = [], []  # (confidence, snippet, pos)
    for lst, conf in ((_LETHARGY_PHRASE_STRONG, 0.9), (_LETHARGY_PHRASE_WEAK, 0.7)):
        for p in lst:
            for m in p.finditer(t):
                positives.append((conf, m.group(0), m.start()))
    for pat, pos_conf, deny_conf in ((_LETHARGY_WORD_STRONG, 0.9, CONF_DENIAL),
                                     (_LETHARGY_WORD_WEAK, 0.7, CONF_DENIAL_WEAK)):
        for m in pat.finditer(t):
            if _negated(t, m):
                denials.append((deny_conf, m.group(0), m.start()))
            else:
                positives.append((pos_conf, m.group(0), m.start()))
    if positives:
        conf, snippet, pos = max(positives)
        if denials:
            conf = min(conf, CONF_CONFLICT)
        return True, _cap(conf, t, pos), snippet, pos
    if denials:
        conf, snippet, pos = max(denials)
        return False, _cap(conf, t, pos), snippet, pos
    return None, 1.0, None, 0


def _feet(t: str) -> str:
    return _feet_eval(t)[0]


def _feeding(t: str) -> str:
    return _feeding_eval(t)[0]


def _lethargic(t: str):
    return _lethargic_eval(t)[0]


def _prepare_words(words):
    """[(normalized text, confidence)] from [{"text"|"content": str, "confidence": 0-1}]; bad items are skipped."""
    out = []
    for w in words or []:
        if not isinstance(w, dict):
            continue
        text = w.get("text", w.get("content"))
        try:
            c = float(w.get("confidence"))
        except (TypeError, ValueError):
            continue
        if isinstance(text, str) and text.strip() and 0.0 <= c <= 1.0:
            out.append((_norm(text), c))
    return out


def _acoustic(words, snippet):
    """How sure Transcribe was about the words that carried this answer (min over them), or None.

    With no words in the payload there is nothing to scale by. If none of the words can be matched to the
    snippet, fall back to the average over the whole transcript.
    """
    if not words:
        return None
    if snippet:
        hit = [c for w, c in words if len(w) >= 2 and (w in snippet or snippet in w)]
        if hit:
            return min(hit)
    return sum(c for _, c in words) / len(words)


def parse_detailed(transcript: str, words=None) -> dict:
    """Same readings as parse_answers, each with a confidence:

    {"feet": {"value", "confidence", "needs_confirm"}, "feeding": ..., "lethargic": ..., "temp_c": ...}

    `words` is the optional per-word Transcribe confidence list (see transcription_result). A field that was
    not mentioned has confidence 1.0: there is nothing to doubt, the rules treat it as missing.
    """
    t = _norm(transcript)
    ws = _prepare_words(words)
    temp = _temp_eval(t)
    evals = {
        "feet": _feet_eval(t)[:3], "feeding": _feeding_eval(t)[:3],
        "lethargic": _lethargic_eval(t)[:3], "temp_c": temp,
    }
    out = {}
    for field, (value, conf, snippet) in evals.items():
        if value is not None and value != "unknown":
            ac = _acoustic(ws, snippet)
            if ac is not None:
                conf *= 0.4 + 0.6 * ac
        conf = round(conf, 2)
        out[field] = {"value": value, "confidence": conf, "needs_confirm": conf < CONFIRM_BELOW}
    return out


def parse_answers(transcript: str) -> dict:
    """{"feet": warm|cold|unknown, "feeding": good|poor|unknown, "lethargic": bool|None, "temp_c": float|None}"""
    t = _norm(transcript)
    return {"feet": _feet(t), "feeding": _feeding(t), "lethargic": _lethargic(t), "temp_c": _parse_temp(t)}
