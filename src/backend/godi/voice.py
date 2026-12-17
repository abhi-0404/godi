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


def transcription_result(job_name: str, fetch=None) -> dict:
    """{"status": "IN_PROGRESS"} | {"status": "COMPLETED", "transcript": str} | {"status": "FAILED", "error": str}.

    QUEUED counts as IN_PROGRESS. Raises whatever boto3 raises if the job does not exist.
    """
    client = _get_client("transcribe")
    job = client.get_transcription_job(TranscriptionJobName=job_name)["TranscriptionJob"]
    status = job["TranscriptionJobStatus"]
    if status == "COMPLETED":
        data = (fetch or _fetch_json)(job["Transcript"]["TranscriptFileUri"])
        transcripts = (data.get("results") or {}).get("transcripts") or [{}]
        return {"status": "COMPLETED", "transcript": (transcripts[0].get("transcript") or "").strip()}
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

# feeding
_POOR_FEEDING = [_re(p) for p in (
    rf"{_NAHI}\s*(?:पी|पि|चूस|चुस|ले\s*र)",
    r"(?:nahi|nahin|nhi)\s*(?:pi|pee|peet|chus|le\b)",
    rf"(?:दूध|दुध|स्तनपान|फीड|doodh|dudh|milk|feed)\s*(?:भी\s*)?(?:पी\s*)?{_NAHI}",
    rf"(?:पी|पि|चूस|चुस|pi|pee|chus){_WORD_REST}\s*{_FILL}{_NAHI}",
    r"(?:कम|थोडा|kam|thoda)\s*(?:ही\s*|hi\s*)?(?:दूध\s*|doodh\s*|milk\s*)?(?:पी|पि|pi|pee)",
    r"\bnot\s+(?:feeding|feed|drinking|drink|sucking|suck|taking|eating|latching|breastfeeding)",
    r"\bno\s+(?:feeding|milk)\b",
    r"\brefus\w*|\bwon'?t\s+(?:feed|drink|eat|suck)|\b(?:stopped|stop)\s+(?:feeding|drinking)",
    r"\bpoor(?:ly)?\s+feed|\bfeed\w*\s+(?:poor|badly|bad|less)",
    # drinks less / will not latch or pull / barely fed
    r"(?:पीना|पीने|पिना)\s*(?:कम|बंद|बन्द)",
    rf"(?:खींच|खीच|पकड़|पकड|चूस){_WORD_REST}\s*{_FILL}{_NAHI}",
    r"\b(?:barely|hardly)\s+(?:feed|fed|drink|drank|suck|sucked|taking)",
    r"\bonly\s+fed\s+(?:once|twice)|\bfed\s+(?:only\s+)?(?:once|twice)\s+since",
    r"\b(?:cannot|can'?t|unable\s+to)\s+(?:latch|suck|feed|drink)",
    rf"(?:लेता|लेती|लेते)\s*(?:ही\s*|भी\s*)?{_NAHI}",  # "मुँह में लेता ही नहीं"
    r"\b(?:leta|leti)\s*(?:hi\s*|bhi\s*)?(?:nahi|nahin|nhi)\b",
    r"(?:मुंह|मुह|muh|munh|mooh)\s*(?:हटा|मोड़|मोड|फेर|hata|mod|fer)",  # turns the mouth away from the breast
)]
_GOOD_FEEDING = [_re(p) for p in (
    r"(?:पी|पि)\s*(?:रहा|रही|रहे)",
    r"(?:पीता|पीती|पीते|पिया|पिलाया|चूस\s*रहा|चूस\s*रही|चूसता|चूसती)",
    r"\b(?:pi|pee)\s*(?:raha|rahi|rahe)\b",
    r"\b(?:peeta|peeti|peete|piya|piyaa|pilaya)\b",
    r"\b(?:feeding|drinking|sucking|breastfeeding|breastfed|feeds\s+well)\b",
    r"(?:पियत|पीयत|पियता|पीयता|पियेला|पीएला)",  # Awadhi / Bhojpuri "drinks"
    r"\b(?:sucked|latched|fed\s+well|drank|drinks)\b",
)]

# feet
_COLD = _re(rf"ठ(?:ं|ण्|न्)?[डढ][\u0900-\u097f]*|\bth+a+n+d\w*|\bcold\b|\bchill\w*|\bfreez\w*|\bice\b|{_DB}बर्?फ|\bbaraf")
_WARM = _re(rf"{_DB}ग(?:र्|र)म[\u0900-\u097f]*|{_DB}गुनगुन[\u0900-\u097f]*|\bga?rm\b|\bgaram\b|\bgunguna\w*|\bwarm\w*")
_NOT_FEET_WARM = _re(r"\s*(?:कपड|कंबल|कम्बल|चादर|रजाई|टोपी|मोज|स्वेटर|दूध|पानी|कमरा|जगह|kapd|kambal|blanket|clothes|sweater|doodh|milk|water|paani|room)")

# lethargy: words that a following "not" cancels, and phrases that already contain the negation
_LETHARGY_WORD = _re(
    rf"{_DB}(?:सुस्त|सुसत|आलस|नींद|निंद|नीद|सोत[ाी]\s*(?:ही\s*)?रह)|\bsust\w*|\bneend\b|\bnind\b|\bsleepy\b|\bdrowsy\b|\blethargi\w*|\bsleeps?\s+a\s+lot")
_LETHARGY_PHRASE = [_re(p) for p in (
    rf"{_DB}(?:उठ|जाग|जग|हिल|होश|रो|रोता|रोती|हरकत|आंख){_WORD_REST}\s*(?:भी\s*|ही\s*)?{_FILL}{_NAHI}",
    rf"{_NAHI}\s*(?:उठ|जाग|जग|हिल|रो\b|रोता|रोती|आंख)",
    r"\bnot\s+(?:waking|wake|responding|moving|crying|active|alert)",
    r"\bwon'?t\s+wake|\bdoesn'?t\s+(?:wake|respond|move|cry)|\bunresponsive|\bunconscious|\blimp\b|\bfloppy",
    r"\b(?:uth|jag|jaag|hil|hosh)\w*\s*(?:(?:raha|rahi|rahe|hai|hain)\s*){0,2}(?:nahi|nahin|nhi)",
    r"(?:nahi|nahin|nhi)\s*(?:uth|jag|jaag|hil|ro\b)",
    r"बेहोश|बेजान|निढाल|\bbehosh\b|\bnidhal\b",
    # "sleeps a lot / all day" (Hindi, Awadhi/Bhojpuri "sovat")
    rf"(?:बहुत|ज़्यादा|ज्यादा|दिन\s*भर|पूरा\s*दिन|सारा\s*दिन|हर\s*समय){_WORD_REST}?\s*(?:सोत|सोव|सो\s*रह|सोए|सोया)",
    r"\b(?:bahut|zyada|jyada|din\s*bhar)\s+(?:sota|soti|so\s*raha|so\s*rahi|sovat)",
)]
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


def _parse_temp(t: str):
    for pat, val in _TENS_WORDS:
        t = pat.sub(val, t)
    t = _SADHE.sub(r"\1.5", t)
    t = _AFTER_POINT.sub(_digit, t)
    for m in _NUMBER.finditer(t):
        v = float(f"{m.group(1)}.{m.group(2) or 0}")
        if 30 <= v <= 43:
            return round(v, 1)
        if 90 <= v <= 106:  # Fahrenheit thermometer
            return round((v - 32) * 5 / 9, 1)
    return None


def _negated_after(t: str, end: int) -> bool:
    return bool(_AFTER_NEGATION.match(t, end))


def _negated(t: str, m) -> bool:
    return _negated_after(t, m.end()) or bool(_BEFORE_NEGATION.search(t[:m.start()]))


def _feet(t: str) -> str:
    cold = warm = False
    for m in _COLD.finditer(t):
        if _negated(t, m):
            warm = True  # "thande nahi hain"
        else:
            cold = True
    for m in _WARM.finditer(t):
        if _NOT_FEET_WARM.match(t, m.end()):
            continue  # "garam kapde", "garam doodh": not about the feet
        if _negated(t, m):
            cold = True  # "garam nahi hain"
        else:
            warm = True
    return "cold" if cold else "warm" if warm else "unknown"


def _feeding(t: str) -> str:
    if any(p.search(t) for p in _POOR_FEEDING):
        return "poor"
    if any(p.search(t) for p in _GOOD_FEEDING):
        return "good"
    return "unknown"


def _lethargic(t: str):
    """True if a danger sign is heard, False only if explicitly denied, None if not mentioned."""
    if any(p.search(t) for p in _LETHARGY_PHRASE):
        return True
    denied = False
    for m in _LETHARGY_WORD.finditer(t):
        if not _negated(t, m):
            return True
        denied = True
    return False if denied else None


def parse_answers(transcript: str) -> dict:
    """{"feet": warm|cold|unknown, "feeding": good|poor|unknown, "lethargic": bool|None, "temp_c": float|None}"""
    t = _norm(transcript)
    return {"feet": _feet(t), "feeding": _feeding(t), "lethargic": _lethargic(t), "temp_c": _parse_temp(t)}
