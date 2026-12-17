"""Preview of suggested voice-parser fixes, applied in memory only (voice.py is NOT modified).

Run:  cd src/backend; uv run --offline python -m evals.voice_fixes_preview
It patches the compiled patterns inside godi.voice at runtime, re-runs evals.voice_parser_eval and the
To check the existing unit tests still pass with the patched patterns:
  uv run --offline pytest -q -p evals._patch_plugin tests/test_voice.py
The lead can copy the pattern strings below into voice.py.
Every pattern is written with the same helpers voice.py uses (_re / _fold), so Unicode folding matches.
"""

import re

from godi import voice
from godi.voice import _fold, _re

from . import voice_parser_eval as ev
from ._common import ensure_utf8, write_result

# 1. More spellings of "not" (Awadhi / Bhojpuri). Replaces voice._NAHI.
NAHI = (r"(?:नह[ीि]ं?|नाह[ीि]ं?|नइं?|नइखे|नइखी|नैखे|नैखी|नाहीं?|nahi|nahin|nahee|nhi|naahi|"
        r"\bnot\b|\bno\b|\bnever\b)")
FILL = voice._FILL
WORD_REST = voice._WORD_REST
DB = voice._DB


def build():
    """Return a dict of replacement module attributes."""
    n = NAHI
    poor = [_re(p) for p in (
        rf"{n}\s*(?:पी|पि|चूस|चुस|ले\s*र)",
        r"(?:nahi|nahin|nhi|naahi)\s*(?:pi|pee|peet|chus|le\b)",
        rf"(?:दूध|दुध|स्तनपान|फीड|doodh|dudh|milk|feed)\s*(?:भी\s*)?(?:पी\s*)?{n}",
        rf"(?:पी|पि|चूस|चुस|pi|pee|chus){WORD_REST}\s*{FILL}{n}",
        r"(?:कम|थोडा|kam|thoda)\s*(?:ही\s*|hi\s*)?(?:दूध\s*|doodh\s*|milk\s*)?(?:पी|पि|pi|pee)",
        r"\bnot\s+(?:feeding|feed|drinking|drink|sucking|suck|taking|eating|latching|breastfeeding)",
        r"\bno\s+(?:feeding|milk)\b",
        r"\brefus\w*|\bwon'?t\s+(?:feed|drink|eat|suck)|\b(?:stopped|stop)\s+(?:feeding|drinking)",
        r"\bpoor(?:ly)?\s+feed|\bfeed\w*\s+(?:poor|badly|bad|less)",
        # NEW: "drinks less" word order, can't latch / pull, barely / only once
        r"(?:पीना|पीने|पिना|दूध\s*पीना)\s*(?:कम|बंद|बन्द)",
        rf"(?:खींच|खीच|पकड़|पकड|मुंह\s*में\s*ले|चूस){WORD_REST}\s*{FILL}{n}",
        r"\b(?:barely|hardly)\s+(?:feed|fed|drink|drank|suck|sucked|taking)",
        r"\bonly\s+fed\s+(?:once|twice)|\bfed\s+(?:only\s+)?(?:once|twice)\s+since",
        r"\b(?:cannot|can'?t|unable\s+to)\s+(?:latch|suck|feed|drink)",
    )]
    good = [_re(p) for p in (
        r"(?:पी|पि)\s*(?:रहा|रही|रहे)",
        r"(?:पीता|पीती|पीते|पिया|पिलाया|चूस\s*रहा|चूस\s*रही|चूसता|चूसती)",
        r"\b(?:pi|pee)\s*(?:raha|rahi|rahe)\b",
        r"\b(?:peeta|peeti|peete|piya|piyaa|pilaya)\b",
        r"\b(?:feeding|feeds|drinking|sucking|breastfeeding|breastfed|feeds\s+well)\b",
        # NEW: Awadhi / Bhojpuri "pee-yat / pee-yata", and English past tense
        r"(?:पियत|पीयत|पियता|पीयता|पियेला|पीएला)",
        r"\b(?:sucked|latched|fed\s+well|drank|drinks)\b",
    )]
    lethargy_phrase = [_re(p) for p in (
        rf"{DB}(?:उठ|जाग|जग|हिल|होश|रो|रोता|रोती|हरकत|आंख){WORD_REST}\s*{FILL}{n}",
        rf"{n}\s*(?:उठ|जाग|जग|हिल|रो\b|रोता|रोती|आंख)",
        r"\bnot\s+(?:waking|wake|responding|moving|crying|active|alert)",
        r"\bwon'?t\s+wake|\bdoesn'?t\s+(?:wake|respond|move|cry)|\bunresponsive|\bunconscious|\blimp\b|\bfloppy",
        r"\b(?:uth|jag|jaag|hil|hosh)\w*\s*(?:(?:raha|rahi|rahe|hai|hain)\s*){0,2}(?:nahi|nahin|nhi|naahi)",
        r"(?:nahi|nahin|nhi|naahi)\s*(?:uth|jag|jaag|hil|ro\b)",
        r"बेहोश|बेजान|निढाल|\bbehosh\b|\bnidhal\b",
        # NEW: "sleeps a lot / all day" (Hindi + dialect)
        rf"(?:बहुत|ज़्यादा|ज्यादा|दिन\s*भर|पूरा\s*दिन|सारा\s*दिन|हर\s*समय){WORD_REST}?\s*(?:सोत|सोव|सो\s*रह|सोए|सोया)",
        r"\b(?:bahut|zyada|jyada|din\s*bhar)\s+(?:sota|soti|so\s*raha|so\s*rahi|sovat)",
    )]
    return {
        "_NAHI": n,
        "_POOR_FEEDING": poor,
        "_GOOD_FEEDING": good,
        "_LETHARGY_PHRASE": lethargy_phrase,
        "_AFTER_NEGATION": _re(rf"\s*(?:(?:बहुत|बिल्कुल|bilkul|bahut|very)\s*)?{FILL}{n}"),
        # NEW: "बरफ" (no halant) as cold
        "_COLD": _re(rf"ठ(?:ं|ण्|न्)?[डढ][ऀ-ॿ]*|\bth+a+n+d\w*|\bcold\b|\bchill\w*|\bfreez\w*|\bice\b|{DB}बर्?फ|\bbaraf"),
    }


# 2. Temperature: Fahrenheit by word, and do not read ages/durations as a temperature.
EXTRA_TENS = [
    (r"सत्तानवे|सत्तानबे|\bsattanabe\b|\bsattanve\b", "97"),
    (r"छियानवे|छियानबे|छानवे|\bchhiyanve\b|\bchhiyanbe\b", "96"),
    (r"अट्ठानवे|अठानवे|अट्ठानबे|\baththanve\b|\bathanve\b", "98"),
    (r"निन्यानवे|निन्यानबे|\bninyanve\b|\bninyanbe\b", "99"),
    (r"(?<![ऀ-ॿ])सौ(?![ऀ-ॿ])|\bsau\b|\bhundred\b", "100"),
]
NUMBER = re.compile(
    _fold(r"(?<![\d.,])(\d{2,3})(?:[.,](\d{1,2}))?(?!\d)"
          r"(?!\s*(?:दिन|घंटे|घण्टे|घंटा|हफ्ते|हफ़्ते|महीने|साल|किलो|ग्राम|बजे|din\b|ghante|ghanta|hafte|mahine|"
          r"kg\b|gram|hours?\b|hrs?\b|days?\b|weeks?\b|months?\b|%))"))


def apply():
    repl = build()
    saved = {k: getattr(voice, k) for k in list(repl) + ["_TENS_WORDS", "_NUMBER"]}
    for k, v in repl.items():
        setattr(voice, k, v)
    voice._TENS_WORDS = list(voice._TENS_WORDS) + [(_re(p), v) for p, v in EXTRA_TENS]
    voice._NUMBER = NUMBER
    return saved


def restore(saved):
    for k, v in saved.items():
        setattr(voice, k, v)


def main():
    ensure_utf8()
    rows = ev.load()
    before = ev.summarize(ev.evaluate(rows))
    saved = apply()
    try:
        after_res = ev.evaluate(rows)
        after = ev.summarize(after_res)
    finally:
        restore(saved)

    def line(tag, s):
        sf = s["safety"]
        return (f"{tag}: all-fields {s['all_fields_correct']['pct']}%  feeding {s['per_field']['feeding']['accuracy_pct']}%  "
                f"lethargic {s['per_field']['lethargic']['accuracy_pct']}%  feet {s['per_field']['feet']['accuracy_pct']}%  "
                f"temp {s['per_field']['temp_c']['accuracy_pct']}%  danger-sign recall {sf['danger_sign_recall_pct']}%  "
                f"missed RED {sf['downstream_missed_red']}  false alarms "
                f"{sf['false_alarm_poor_feeding'] + sf['false_alarm_lethargy'] + sf['false_alarm_cold']}")

    print(line("current   ", before))
    print(line("with fixes", after))
    for f in after["failures"]["all_mismatches"]:
        print("STILL", f["id"], f["text"], "| expected", f["expected"], "| got", f["got"])
    path = write_result("voice_fixes_preview", {
        "eval": "voice_fixes_preview",
        "note": "suggested patterns applied in memory only; voice.py unchanged",
        "before": {"all_fields_pct": before["all_fields_correct"]["pct"], "per_field": before["per_field"], "safety": before["safety"]},
        "after": {"all_fields_pct": after["all_fields_correct"]["pct"], "per_field": after["per_field"], "safety": after["safety"]},
        "remaining_mismatches": after["failures"]["all_mismatches"],
    })
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
