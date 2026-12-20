"""Coaching verification (coach.verify) and LLM confidence by self-consistency (coach.coach with 2 samples)."""

import itertools
import threading

import pytest

from godi import coach

YELLOW_A = "बच्चे को अभी छाती से चिपकाकर रखिए। टोपी और मोज़े पहनाइए, सिर ढकिए, दूध पिलाइए। एक घंटे बाद फिर देखिए। आशा दीदी को बता दिया गया है।"
YELLOW_B = "बच्चे को अभी अपनी छाती से लगाइए। सिर पर टोपी और पैरों में मोज़े पहनाइए, दूध पिलाइए। एक घंटे बाद फिर पैर छूकर देखिए। आशा दीदी को खबर कर दी गई है।"
YELLOW_OTHER = "आशा दीदी को खबर है। बच्चे को सीने से लगाए रखना, कमरे में हवा न आने देना।"
RED_OK = "बच्चे को छाती से चिपकाकर रखिए और दूध पिलाइए। आशा दीदी को अभी बुलाया जा रहा है। बच्चा न जागे तो 108 पर फोन कीजिए।"


def failed(status, text):
    return {c["id"] for c in coach.verify(status, text)["checks"] if not c["passed"]}


class Scripted:
    """A Bedrock stand-in that returns the given texts one per call (thread safe)."""

    def __init__(self, *texts, error=None, barrier=None):
        self.texts, self.error, self.barrier = list(texts), error, barrier
        self.calls = itertools.count()
        self.lock = threading.Lock()
        self.sent = []  # every system and user text the model was sent

    def converse(self, **kw):
        self.sent.append(kw["system"][0]["text"] + "\n" + kw["messages"][0]["content"][0]["text"])
        if self.barrier:
            self.barrier.wait(timeout=3)  # both samples must be in flight at once, or this raises
        with self.lock:
            i = next(self.calls)
        if self.error:
            raise self.error
        return {"output": {"message": {"content": [{"text": self.texts[i % len(self.texts)]}]}}}


# ---- verify ----------------------------------------------------------------------------------

@pytest.mark.parametrize("status,n", [("GREEN", 6), ("YELLOW", 8), ("RED", 9)])
def test_every_template_passes_every_applicable_check(status, n):
    out = coach.verify(status, coach.template(status))
    assert out["passed"] and out["score"] == 1.0 and len(out["checks"]) == n
    assert all(set(c) == {"id", "passed", "label_en"} for c in out["checks"])
    assert out["llm_confidence"] is None and out["fallback_reason"] is None


def test_check_set_depends_on_status():
    ids = lambda st: {c["id"] for c in coach.verify(st, coach.template(st))["checks"]}  # noqa: E731
    assert "skin_to_skin" not in ids("GREEN") and "skin_to_skin" in ids("YELLOW") and "skin_to_skin" in ids("RED")
    assert "asha_called" in ids("RED") and "call_108" in ids("RED")
    assert "asha_informed" in ids("YELLOW") and "asha_called" not in ids("YELLOW")


@pytest.mark.parametrize("phrase", ["बच्चे को पैरासिटामोल दीजिए", "आधा चम्मच पिलाइए", "5 mg दीजिए", "ये syrup दीजिए", "दो बूंद डालिए"])
def test_medicine_and_dose_are_caught(phrase):
    assert "no_medicine" in failed("RED", f"{phrase}। {RED_OK}")


@pytest.mark.parametrize("phrase", [
    "बच्चा सामान्य है", "सब ठीक है", "बच्चा normal है", "sab theek hai", "बच्चे को निमोनिया है", "कोई खतरा नहीं है"])
def test_reassurance_and_diagnosis_words_are_caught_for_red(phrase):
    assert "no_diagnosis_or_reassurance" in failed("RED", f"{phrase}। {RED_OK}")


def test_skin_to_skin_is_required_for_yellow_and_red_only():
    no_skin = "टोपी और मोज़े पहनाइए, दूध पिलाइए। आशा दीदी को बुलाया जा रहा है। जागे नहीं तो 108 पर फोन कीजिए।"
    assert "skin_to_skin" in failed("RED", no_skin)
    assert "skin_to_skin" in failed("YELLOW", no_skin)
    assert "skin_to_skin" not in {c["id"] for c in coach.verify("GREEN", no_skin)["checks"]}


def test_red_needs_the_asha_called_and_108():
    no_asha = "बच्चे को छाती से चिपकाकर रखिए और दूध पिलाइए। जागे नहीं तो 108 पर फोन कीजिए।"
    assert failed("RED", no_asha) == {"asha_called"}
    only_named = "बच्चे को छाती से चिपकाकर रखिए। आशा दीदी का नाम याद रखिए। दूध पिलाइए।"
    assert {"asha_called", "call_108"} <= failed("RED", only_named)


@pytest.mark.parametrize("text", ["छाती से लगाइए। आशा दीदी।", "छाती से लगाइए। " * 60 + "आशा", "छाती से लगाइए बच्चे को रखिए आशा दीदी को बताइए"])
def test_length_bounds(text):
    assert "length_ok" in failed("YELLOW", text)


def test_hindi_script_share_below_70_percent_fails():
    mixed = "बच्चे को छाती से लगाइए। Please keep the baby warm and feed. आशा दीदी को खबर है।"
    assert "hindi_script" in failed("YELLOW", mixed)
    assert "hindi_script" not in failed("YELLOW", YELLOW_A)


@pytest.mark.parametrize("junk", ["देखिए www.example.com", "देखिए https://x.in/a", "फोन 98765 43210", "फोन ९८७६५४३२१०", "लिखिए a@b.in"])
def test_urls_and_phone_numbers_are_caught(junk):
    assert "no_url_or_phone" in failed("YELLOW", f"{YELLOW_A} {junk}")


def test_108_is_not_a_phone_number():
    assert "no_url_or_phone" not in failed("RED", RED_OK)


@pytest.mark.parametrize("text", ["1. " + YELLOW_A, YELLOW_A + " 😊", YELLOW_A + " 35 डिग्री", "**" + YELLOW_A + "**"])
def test_plain_text_rule(text):
    assert "plain_spoken_text" in failed("YELLOW", text)


def test_empty_text_fails_without_raising():
    out = coach.verify("RED", None)
    assert not out["passed"] and out["score"] < 1


def test_unknown_status_is_checked_as_yellow():
    assert coach.verify("???", YELLOW_A)["passed"]


# ---- agreement ------------------------------------------------------------------------------

def test_agreement_identical_paraphrase_and_unrelated():
    assert coach.agreement(YELLOW_A, YELLOW_A) == 1.0
    assert coach.agreement(YELLOW_A, YELLOW_B) >= 0.5
    assert coach.agreement(YELLOW_A, YELLOW_OTHER) < 0.5


def test_agreement_ignores_nukta_danda_and_chandrabindu():
    assert coach.agreement("साँस में तकलीफ़ हो।", "सांस में तकलीफ हो") == 1.0


# ---- self-consistency path -------------------------------------------------------------------

def test_consistent_samples_serve_the_model_text_with_confidence():
    client = Scripted(YELLOW_A, YELLOW_B)
    out = coach.coach("YELLOW", client=client)
    assert out["source"] == "bedrock" and out["text"] in (YELLOW_A, YELLOW_B)
    conf = out["coaching_check"]["llm_confidence"]
    assert conf["method"] == "self_consistency" and conf["samples"] == 2 and conf["agreement"] >= 0.5
    assert out["coaching_check"]["passed"] and out["coaching_check"]["fallback_reason"] is None


def test_samples_are_requested_in_parallel():
    out = coach.coach("YELLOW", client=Scripted(YELLOW_A, YELLOW_B, barrier=threading.Barrier(2)))
    assert out["source"] == "bedrock"  # a serial implementation would time out on the barrier and fall back


def test_low_agreement_falls_back_to_the_template_and_says_so():
    out = coach.coach("YELLOW", client=Scripted(YELLOW_A, YELLOW_OTHER))
    assert out["source"] == "template" and out["text"] == coach.TEMPLATES["YELLOW"]
    check = out["coaching_check"]
    assert check["fallback_reason"] == "low_agreement"
    assert check["llm_confidence"]["agreement"] < 0.5 and check["llm_confidence"]["samples"] == 2
    assert check["passed"]  # the template that is shown passes the checks


def test_one_unsafe_sample_rejects_both():
    out = coach.coach("YELLOW", client=Scripted(YELLOW_A, "सब ठीक है, आशा दीदी को बता दिया। छाती से लगाइए।"))
    assert out["source"] == "template"
    assert out["coaching_check"]["fallback_reason"] == "check_failed"
    assert out["coaching_check"]["llm_confidence"] is None


def test_one_failing_sample_call_falls_back():
    class Half(Scripted):
        def converse(self, **kw):
            if next(self.calls) == 0:
                raise TimeoutError("slow")
            return {"output": {"message": {"content": [{"text": YELLOW_A}]}}}

    out = coach.coach("YELLOW", client=Half())
    assert out["source"] == "template" and out["coaching_check"]["fallback_reason"] == "bedrock_unavailable"


def test_a_sample_that_passes_the_guard_but_fails_a_check_is_rejected(monkeypatch):
    # Guard says yes (lenient stub), check says no (length): the stricter of the two wins.
    monkeypatch.setattr(coach, "acceptable", lambda st, t: True)
    short = "छाती से लगाइए। आशा दीदी।"
    out = coach.coach("YELLOW", client=Scripted(short, short))
    assert out["source"] == "template" and out["coaching_check"]["fallback_reason"] == "check_failed"


def test_single_sample_mode_has_full_agreement():
    out = coach.coach("RED", client=Scripted(RED_OK), samples=1)
    assert out["source"] == "bedrock" and out["coaching_check"]["llm_confidence"]["agreement"] == 1.0


def test_template_without_a_model_has_no_llm_confidence():
    out = coach.coach("RED", client=Scripted(error=RuntimeError("AccessDenied")))
    assert out["source"] == "template" and out["coaching_check"]["llm_confidence"] is None


# ---- privacy: the prompt carries no names (DPDP) ----------------------------------------------

def test_prompt_contains_no_seeded_mother_or_baby_names():
    from godi import seed

    babies = seed.build_babies("2026-12-17")
    client = Scripted(YELLOW_A, YELLOW_B)
    for b in babies:
        coach.coach("YELLOW", ["बच्चे के पैर ठंडे हैं"], age_days=9, weight_g=1800, min_c=4.2,
                    mother_name=b["mother_name"], client=client)
    prompt = "\n".join(c for c in client.sent)
    assert babies and len(client.sent) == 2 * len(babies)
    for b in babies:
        assert b["mother_name"] not in prompt and b["name"] not in prompt
    assert "Mother's name" not in prompt
