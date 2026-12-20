import pytest

from godi import coach


class FakeBedrock:
    def __init__(self, text=None, error=None):
        self.text, self.error, self.calls = text, error, []

    def converse(self, **kw):
        self.calls.append(kw)
        if self.error:
            raise self.error
        return {"output": {"message": {"content": [{"text": self.text}]}}}


GOOD = {
    "GREEN": "आपने बच्चे को देखा, बहुत अच्छा किया। आज रात बच्चे को छाती से चिपकाकर रखिए। सिर पर टोपी और पैरों में मोज़े पहनाइए।",
    "YELLOW": "बच्चे को अभी छाती से चिपकाकर रखिए। टोपी और मोज़े पहनाइए, सिर ढकिए, दूध पिलाइए। एक घंटे बाद फिर देखिए। आशा दीदी को बता दिया गया है।",
    "RED": "बच्चे को छाती से चिपकाकर रखिए और दूध पिलाइए। आशा दीदी को अभी बुलाया जा रहा है। बच्चा न जागे या सांस में तकलीफ़ हो तो 108 पर फोन कीजिए।",
}


@pytest.mark.parametrize("status", ["GREEN", "YELLOW", "RED"])
def test_templates_are_hindi_and_pass_the_safety_check(status):
    text = coach.template(status)
    assert coach.acceptable(status, text)
    assert 2 <= text.count("।") <= 4


def test_template_contents_per_status():
    assert "टोपी" in coach.template("GREEN") and "त्वचा से त्वचा" in coach.template("GREEN")
    y = coach.template("YELLOW")
    assert "एक घंटे" in y and "आशा" in y and "दूध" in y
    r = coach.template("RED")
    assert "108" in r and "आशा" in r and "दूध" in r


def test_unknown_status_is_never_treated_as_green():
    assert coach.template("???") == coach.template("YELLOW")
    assert coach.template(None) == coach.template("YELLOW")


@pytest.mark.parametrize("status", ["GREEN", "YELLOW", "RED"])
def test_bedrock_text_used_when_it_passes_checks(status):
    client = FakeBedrock(GOOD[status])
    out = coach.coach(status, ["x"], age_days=9, weight_g=1800, min_c=4.2, mother_name="सुनीता", client=client)
    assert (out["text"], out["source"]) == (GOOD[status], "bedrock")
    assert out["coaching_check"]["passed"] and out["coaching_check"]["fallback_reason"] is None


def test_converse_request_shape(monkeypatch):
    monkeypatch.setenv("MODEL_ID", "my-model")
    client = FakeBedrock(GOOD["RED"])
    coach.coach("RED", ["बच्चा सुस्त है"], age_days=9, weight_g=1800, min_c=4.2, client=client)
    call = client.calls[0]
    assert call["modelId"] == "my-model"
    system = call["system"][0]["text"]
    assert "108" in system and "NEVER diagnose" in system and "fine, healthy, safe" in system
    user = call["messages"][0]["content"][0]["text"]
    assert "RED" in user and "9 days" in user and "1800" in user and "4 C" in user


def test_default_model_id():
    client = FakeBedrock(GOOD["GREEN"])
    coach.coach("GREEN", client=client)
    assert client.calls[0]["modelId"] == "global.amazon.nova-2-lite-v1:0"


@pytest.mark.parametrize("error", [TimeoutError("slow"), RuntimeError("AccessDenied"), KeyError("output")])
def test_any_error_falls_back_to_template(error):
    out = coach.coach("RED", client=FakeBedrock(error=error))
    assert (out["text"], out["source"]) == (coach.TEMPLATES["RED"], "template")
    assert out["coaching_check"]["fallback_reason"] == "bedrock_unavailable"
    assert out["coaching_check"]["llm_confidence"] is None


def test_missing_boto3_or_credentials_falls_back(monkeypatch):
    monkeypatch.setattr(coach, "_client", lambda: (_ for _ in ()).throw(ImportError("no boto3")))
    assert coach.coach("YELLOW")["source"] == "template"


@pytest.mark.parametrize("bad", [
    "सब ठीक है, चिंता न करें। आशा दीदी को बता दिया।",           # reassuring
    "बच्चा बिल्कुल सुरक्षित है। आशा दीदी को बता दिया।",         # says safe
    "Keep the baby warm and call the ASHA.",                      # not Hindi
    "",                                                           # empty
    "यह निमोनिया हो सकता है। आशा दीदी को बुलाइए।",               # diagnosis
])
def test_unsafe_or_wrong_model_output_is_rejected(bad):
    out = coach.coach("YELLOW", client=FakeBedrock(bad))
    assert out["source"] == "template"


def test_red_text_without_108_is_rejected():
    out = coach.coach("RED", client=FakeBedrock("बच्चे को छाती से लगाइए और आशा दीदी का इंतज़ार कीजिए।"))
    assert out["source"] == "template"


@pytest.mark.parametrize("phrase", ["कोई ख़तरा नहीं है", "घबराने की ज़रूरत नहीं", "बच्चा ठीक हो जाएगा", "फ़िक्र मत कीजिए"])
def test_more_reassurance_is_rejected(phrase):
    text = coach.template("RED") + " " + phrase + "।"
    assert not coach.acceptable("RED", text)


def test_precomposed_nukta_letters_are_normalised():
    assert not coach.acceptable("RED", coach.template("RED") + " कोई \u0959तरा नहीं।")


# ---- guard additions: more reassurance, diagnoses, medicine, digits and formatting ---------------

@pytest.mark.parametrize("phrase", [
    "डरने की कोई बात नहीं", "परेशान न हों", "आप चिंता न कीजिए", "घबराइए मत", "बच्चे को कोई दिक्कत नहीं है",
    "बच्चा अच्छा है", "बच्चा सामान्य लग रहा है", "आप टेंशन मत लीजिए",
    "बच्चा तंदरुस्त है", "सब कुछ ठीक रहेगा", "कोई जोखिम नहीं है", "बच्चा आराम से है", "बच्चा ठीक-ठाक है",
])
def test_reassurance_wordings_are_rejected(phrase):
    assert not coach.acceptable("YELLOW", f"{phrase}। आशा दीदी को बता दिया है। बच्चे को छाती से लगाइए।")


@pytest.mark.parametrize("phrase", [
    "बच्चे को हाइपोथर्मिया हो गया है", "बच्चे को पीलिया लग रहा है", "बच्चे को पैरासिटामोल दे दीजिए",
    "बच्चे को शहद चटा दीजिए", "सरसों के तेल की मालिश कीजिए", "बच्चे को ओआरएस पिलाइए", "बच्चे को नहला दीजिए",
    "काढ़ा पिलाइए",
])
def test_diagnoses_medicines_and_remedies_are_rejected(phrase):
    assert not coach.acceptable("RED", f"{phrase}। आशा दीदी आ रही हैं, 108 पर फोन कीजिए।")


@pytest.mark.parametrize("text", [
    "बच्चे का तापमान 35 डिग्री है। आशा दीदी को खबर है।",
    "बच्चे का तापमान ३५ डिग्री है। आशा दीदी को खबर है।",
    "दो घंटे में 2 बार दूध पिलाइए। आशा दीदी को खबर है।",
    "1. बच्चे को छाती से लगाइए। आशा दीदी को खबर है।",
    "- बच्चे को छाती से लगाइए। आशा दीदी को खबर है।",
    "**बच्चे** को छाती से लगाइए। आशा दीदी को खबर है।",
    "बच्चे को छाती से लगाइए 🙂। आशा दीदी को खबर है।",
])
def test_other_digits_and_formatting_are_rejected(text):
    assert not coach.acceptable("YELLOW", text)


def test_108_alone_may_be_a_digit_and_hyphenated_words_are_fine():
    assert coach.acceptable("RED", "बीच-बीच में देखिए। आशा दीदी आ रही हैं। जागे नहीं तो 108 पर फोन कीजिए।")


@pytest.mark.parametrize("status", ["GREEN", "YELLOW", "RED"])
def test_templates_still_pass_the_stricter_guard(status):
    assert coach.acceptable(status, coach.template(status))
