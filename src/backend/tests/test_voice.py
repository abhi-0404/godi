import io

import pytest

from godi import voice
from godi.voice import parse_answers


def p(text):
    return parse_answers(text)


# ---- feet ---------------------------------------------------------------------------

@pytest.mark.parametrize("text,expected", [
    ("पैर ठंडे हैं", "cold"),
    ("बच्चे के पैर ठण्डे हैं", "cold"),
    ("पैर ठंढे लग रहे हैं", "cold"),
    ("पाँव ठँडे हैं", "cold"),
    ("pair thande hain", "cold"),
    ("paer thanda hai", "cold"),
    ("THANDI hai", "cold"),
    ("feet are cold", "cold"),
    ("पैर गर्म हैं", "warm"),
    ("पैर गरम हैं", "warm"),
    ("पैर गुनगुने हैं", "warm"),
    ("pair garam hain", "warm"),
    ("feet are warm", "warm"),
    ("गर्म", "warm"),
    ("पैर ठंडे नहीं हैं", "warm"),
    ("pair thande nahi hain", "warm"),
    ("पैर गर्म नहीं हैं", "cold"),
    ("pair garam nahi hai", "cold"),
    ("feet are not warm", "cold"),
    ("feet are not cold", "warm"),
    ("गर्म कपड़े पहनाए हैं", "unknown"),
    ("garam kapde pehnaye hain", "unknown"),
    ("गर्म दूध पिलाया", "unknown"),
    ("पैर गर्म हैं और ठंडे भी हैं", "cold"),  # conflict: the worrying reading wins
    ("hello", "unknown"),
    ("", "unknown"),
    (None, "unknown"),
])
def test_feet(text, expected):
    assert p(text)["feet"] == expected


# ---- feeding ------------------------------------------------------------------------

@pytest.mark.parametrize("text,expected", [
    ("दूध नहीं पी रहा", "poor"),
    ("बच्चा दूध नहीं पी रहा है", "poor"),
    ("ठीक से दूध नहीं पी रहा", "poor"),
    ("नहीं पी रहा", "poor"),
    ("पी नहीं रहा", "poor"),
    ("दूध नहीं", "poor"),
    ("दूध नही पी रही", "poor"),
    ("कम दूध पी रहा है", "poor"),
    ("स्तनपान नहीं कर रहा", "poor"),
    ("doodh nahi pi raha", "poor"),
    ("dudh nahi pee raha hai", "poor"),
    ("nahi pi raha", "poor"),
    ("pi nahi raha", "poor"),
    ("not feeding", "poor"),
    ("baby is not drinking milk", "poor"),
    ("refuses to feed", "poor"),
    ("feeding poorly", "poor"),
    ("दूध पी रहा है", "good"),
    ("बच्ची दूध पी रही है", "good"),
    ("ठीक से दूध पी रहा है", "good"),
    ("चूस रहा है", "good"),
    ("doodh pi raha hai", "good"),
    ("peeta hai", "good"),
    ("feeding well", "good"),
    ("baby is drinking", "good"),
    ("हाँ", "unknown"),
    ("yes", "unknown"),
    ("", "unknown"),
])
def test_feeding(text, expected):
    assert p(text)["feeding"] == expected


# ---- lethargy -----------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "बच्चा सुस्त है", "बहुत सुस्त लग रहा है", "सुस्ती है", "बहुत नींद आ रही है",
    "बच्चा उठ नहीं रहा", "जाग नहीं रहा है", "जागता नहीं", "आंख नहीं खोल रहा", "हिल नहीं रहा", "रो नहीं रहा",
    "बेहोश है", "sust hai", "bahut sust lag raha hai", "neend aa rahi hai", "uth nahi raha", "jag nahi raha hai",
    "not waking up", "won't wake", "he is lethargic", "unresponsive", "baby is very sleepy", "limp",
    "सुस्त है और दूध नहीं पी रहा",
])
def test_lethargic_true(text):
    assert p(text)["lethargic"] is True


@pytest.mark.parametrize("text", [
    "बच्चा सुस्त नहीं है", "सुस्त नहीं", "बिल्कुल सुस्त नहीं है", "sust nahi hai", "not lethargic", "not sleepy at all",
    "सुस्त नहीं है, दूध नहीं पी रहा",
])
def test_lethargic_explicitly_denied_is_false(text):
    assert p(text)["lethargic"] is False


@pytest.mark.parametrize("text", ["पैर गर्म हैं दूध पी रहा है", "", "pair garam hain"])
def test_lethargy_not_mentioned_is_unknown(text):
    # Not mentioned must stay unknown (None) so the rules never read silence as "no".
    assert p(text)["lethargic"] is None


def test_sleeping_peacefully_is_never_a_false_alarm_or_a_reassurance_by_itself():
    assert p("बच्चा आराम से सो रहा है")["lethargic"] is not True


def test_negated_lethargy_does_not_hide_other_answers():
    out = p("सुस्त नहीं है, दूध नहीं पी रहा")
    assert out["lethargic"] is False and out["feeding"] == "poor"


# ---- temperature --------------------------------------------------------------------

@pytest.mark.parametrize("text,expected", [
    ("36.8", 36.8),
    ("तापमान 35.2 है", 35.2),
    ("temperature is 37.5", 37.5),
    ("36,5", 36.5),
    ("36", 36.0),
    ("३६.८", 36.8),
    ("पैंतीस पॉइंट दो", 35.2),
    ("पैंतीस point 5", 35.5),
    ("पैंतीस दशमलव पांच", 35.5),
    ("छत्तीस", 36.0),
    ("साढ़े पैंतीस", 35.5),
    ("साढ़े छत्तीस डिग्री", 36.5),
    ("सैंतीस पॉइंट पाँच", 37.5),
    ("चौंतीस", 34.0),
    ("thirty five point two", 35.2),
    ("thirty-six", 36.0),
    ("chhattis point 4", 36.4),
    ("98.6", 37.0),
    ("97.5 F", 36.4),
    ("पैर ठंडे हैं, दूध पी रहा है, बुखार 36.8", 36.8),
])
def test_temperature(text, expected):
    assert p(text)["temp_c"] == pytest.approx(expected, abs=0.05)


@pytest.mark.parametrize("text", [
    "बच्चा 15 दिन का है", "वज़न 2500 ग्राम", "108 पर फोन करूंगी", "तापमान 45", "पैर ठंडे हैं", "तीस", "", None,
    "1.8 kg",
])
def test_temperature_absent_or_implausible(text):
    assert p(text)["temp_c"] is None


# ---- whole sentences ----------------------------------------------------------------

def test_full_hindi_answers():
    assert p("पैर ठंडे हैं, दूध नहीं पी रहा, बच्चा सुस्त है, तापमान पैंतीस पॉइंट दो") == {
        "feet": "cold", "feeding": "poor", "lethargic": True, "temp_c": 35.2}


def test_full_hinglish_answers():
    assert p("pair garam hain aur doodh pi raha hai, temperature 36.6") == {
        "feet": "warm", "feeding": "good", "lethargic": None, "temp_c": 36.6}


def test_full_english_answers():
    assert p("The feet are cold and she is not feeding well") == {
        "feet": "cold", "feeding": "poor", "lethargic": None, "temp_c": None}


def test_mixed_negations_in_one_sentence():
    out = p("पैर ठंडे नहीं हैं, दूध पी रहा है, सुस्त नहीं है")
    assert out == {"feet": "warm", "feeding": "good", "lethargic": False, "temp_c": None}


def test_output_is_always_complete():
    assert p("") == {"feet": "unknown", "feeding": "unknown", "lethargic": None, "temp_c": None}


# ---- Polly / S3 / Transcribe with fakes ---------------------------------------------

class FakeS3:
    def __init__(self):
        self.objects = {}

    def head_object(self, Bucket, Key):
        if (Bucket, Key) not in self.objects:
            raise KeyError("404")

    def put_object(self, Bucket, Key, Body, ContentType):
        self.objects[(Bucket, Key)] = (Body, ContentType)

    def generate_presigned_url(self, op, Params, ExpiresIn):
        return f"https://s3.fake/{Params['Bucket']}/{Params['Key']}?op={op}&ttl={ExpiresIn}"


class FakePolly:
    def __init__(self):
        self.calls = []

    def synthesize_speech(self, **kw):
        self.calls.append(kw)
        return {"AudioStream": io.BytesIO(b"mp3-bytes")}


class FakeTranscribe:
    def __init__(self, statuses, uri="https://t.fake/out.json"):
        self.statuses, self.uri, self.started, self.polled = list(statuses), uri, [], 0

    def start_transcription_job(self, **kw):
        self.started.append(kw)

    def get_transcription_job(self, TranscriptionJobName):
        self.polled += 1
        status = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
        job = {"TranscriptionJobStatus": status}
        if status == "COMPLETED":
            job["Transcript"] = {"TranscriptFileUri": self.uri}
        if status == "FAILED":
            job["FailureReason"] = "bad audio"
        return {"TranscriptionJob": job}


@pytest.fixture
def aws(monkeypatch):
    clients = {"s3": FakeS3(), "polly": FakePolly()}
    monkeypatch.setattr(voice, "_get_client", lambda name: clients[name])
    monkeypatch.setenv("AUDIO_BUCKET", "bkt")
    return clients


def test_prompt_text_has_three_questions_and_name():
    text = voice.prompt_text("सुनीता")
    assert text.startswith("नमस्ते सुनीता")
    assert "पैर" in text and "दूध" in text and "थर्मामीटर" in text
    assert voice.prompt_text().startswith("नमस्ते।")


def test_audio_url_synthesizes_once_and_caches(aws):
    url1 = voice.audio_url("नमस्ते")
    url2 = voice.audio_url("नमस्ते")
    assert url1 == url2 and "op=get_object" in url1
    assert len(aws["polly"].calls) == 1
    call = aws["polly"].calls[0]
    assert (call["VoiceId"], call["Engine"], call["LanguageCode"], call["OutputFormat"]) == (
        "Kajal", "neural", "hi-IN", "mp3")
    (key,), = [[k[1]] for k in aws["s3"].objects]
    assert key.startswith("audio/") and key.endswith(".mp3")
    assert aws["s3"].objects[("bkt", key)] == (b"mp3-bytes", "audio/mpeg")
    voice.audio_url("कुछ और")
    assert len(aws["polly"].calls) == 2


def test_upload_url_is_a_presigned_put_under_uploads(aws):
    out = voice.upload_url("B01")
    assert out["key"].startswith("uploads/B01/") and out["key"].endswith(".webm")
    assert "op=put_object" in out["upload_url"]
    assert voice.upload_url("../../x")["key"].startswith("uploads/x/")


def test_start_transcription_returns_the_job_name_without_waiting(aws):
    tr = FakeTranscribe(["IN_PROGRESS"])
    aws["transcribe"] = tr
    name = voice.start_transcription("uploads/B01/a.webm")
    assert voice.valid_job(name) and tr.polled == 0  # started, never polled
    job = tr.started[0]
    assert job["TranscriptionJobName"] == name
    assert (job["LanguageCode"], job["MediaFormat"]) == ("hi-IN", "webm")
    assert job["Media"] == {"MediaFileUri": "s3://bkt/uploads/B01/a.webm"}


def test_job_names_are_validated():
    assert voice.valid_job("godi-" + "a" * 32)
    for bad in ("", None, "godi-xyz", "other-" + "a" * 32, "godi-" + "A" * 32, "godi-" + "a" * 33, 5):
        assert not voice.valid_job(bad)


def test_transcription_result_in_progress_completed_failed(aws):
    aws["transcribe"] = FakeTranscribe(["QUEUED"])
    assert voice.transcription_result("godi-x") == {"status": "IN_PROGRESS"}
    aws["transcribe"] = FakeTranscribe(["IN_PROGRESS"])
    assert voice.transcription_result("godi-x") == {"status": "IN_PROGRESS"}
    aws["transcribe"] = FakeTranscribe(["COMPLETED"])
    out = voice.transcription_result(
        "godi-x", fetch=lambda url: {"results": {"transcripts": [{"transcript": " पैर ठंडे हैं "}]}})
    assert out == {"status": "COMPLETED", "transcript": "पैर ठंडे हैं", "words": []}
    aws["transcribe"] = FakeTranscribe(["FAILED"])
    assert voice.transcription_result("godi-x") == {"status": "FAILED", "error": "bad audio"}


def test_audio_url_falls_back_to_standard_voice(aws):
    class FlakyPolly(FakePolly):
        def synthesize_speech(self, **kw):
            if kw["Engine"] == "neural":
                raise RuntimeError("engine not supported")
            return super().synthesize_speech(**kw)

    aws["polly"] = FlakyPolly()
    assert "op=get_object" in voice.audio_url("नमस्ते फिर से")
    assert [(c["VoiceId"], c["Engine"]) for c in aws["polly"].calls] == [("Aditi", "standard")]


# ---- dialect, indirect phrasings, number words and units (parser fixes) ------------------------

@pytest.mark.parametrize("text", [
    "दूध नाहीं पियत", "लइका दूध नाही पियता", "बचवा दूध नाहीं पियत है", "लइका आज दूध नाहीं पी रहल बा",
    "लइका के गोड़ ठंडा हो गइल बा आ दूध पियत नइखे",
    "दूध पीना कम कर दिया है", "दूध खींच नहीं पा रहा", "बच्चा माँ का दूध पकड़ नहीं रहा",
    "दूध मुँह में लेता ही नहीं", "doodh pilane par muh hata leta hai", "doodh nahi leta",
    "baby only fed once since morning", "he can't latch", "he hardly feeds",
])
def test_poor_feeding_dialect_and_indirect_phrasings(text):
    assert p(text)["feeding"] == "poor"


@pytest.mark.parametrize("text", [
    "लइका दूध पियत बा", "बच्चा दूध पियत है", "गोड़ गरम बाटे, दूध पियत बाटे", "he sucked well this evening",
    "he drinks well",
])
def test_good_feeding_dialect_and_past_tense(text):
    assert p(text)["feeding"] == "good"


@pytest.mark.parametrize("text", [
    "बहुत सोवत है", "बच्चा पूरा दिन सोवत रहा", "बच्चा जागत नाहीं बा", "लइका उठत नइखे",
    "लरिका बहुत सोवत बाटे, जगावे पर भी नाहीं उठत", "बच्चा रो भी नहीं रहा",
    "बच्चा 38 घंटे से सोया है, उठता नहीं", "baccha din bhar sota rehta hai",
])
def test_lethargy_sleeps_a_lot_and_dialect_negations(text):
    assert p(text)["lethargic"] is True


@pytest.mark.parametrize("text", ["बच्चा सुस्त तो नहीं है पर दूध कम पी रहा है", "गोड़ गरम बा, दूध पियत बा, सुस्त नइखे"])
def test_lethargy_denial_with_particles_stays_false(text):
    assert p(text)["lethargic"] is False


def test_won_t_wake_for_feeds_is_not_good_feeding():
    out = p("he has been sleeping the whole day and won't wake up for feeds")
    assert out["lethargic"] is True and out["feeding"] != "good"


@pytest.mark.parametrize("text,expected", [
    ("गोड़ बरफ जइसन बा", "cold"), ("पैर बरफ जैसे हैं", "cold"), ("पैर बर्फ जैसे हैं", "cold"),
    ("गोड़ ठंडा नइखे", "warm"), ("पैर ठंडे तो नहीं हैं", "warm"),
])
def test_feet_dialect_and_ice(text, expected):
    assert p(text)["feet"] == expected


@pytest.mark.parametrize("text,expected", [
    ("छियानवे डिग्री आ रहा है", 35.6), ("थर्मामीटर में सत्तानवे पॉइंट आठ आ रहा है", 36.6),
    ("अट्ठानवे पॉइंट छह", 37.0), ("सौ डिग्री बुखार है", 37.8), ("temperature 100.2 aa raha hai", 37.9),
])
def test_temperature_fahrenheit_in_words(text, expected):
    assert p(text)["temp_c"] == pytest.approx(expected, abs=0.15)


@pytest.mark.parametrize("text", [
    "बच्चा 35 दिन का है, पैर गर्म हैं", "बच्चा 36 घंटे से दूध नहीं पी रहा", "बच्चा 40 दिन का है और दूध ठीक से पी रहा है",
    "वज़न 2 किलो 40 ग्राम है", "baccha 38 din ka hai", "born 36 hours ago", "he is 40 days old",
])
def test_ages_and_weights_are_not_temperatures(text):
    assert p(text)["temp_c"] is None


def test_a_real_temperature_next_to_an_age_is_still_read():
    assert p("बच्चा 10 दिन का है, तापमान 36.4")["temp_c"] == 36.4
