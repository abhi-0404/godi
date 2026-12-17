import pytest

from godi.rules import GREEN, RED, YELLOW, triage


def test_all_good_is_green():
    t = triage(feet="warm", feeding="good", lethargic=False, temp_c=36.8)
    assert t.status == GREEN and t.reasons == []


def test_all_good_without_thermometer_is_green():
    assert triage(feet="warm", feeding="good", lethargic=False).status == GREEN


def test_cold_feet_but_feeding_is_yellow():
    t = triage(feet="cold", feeding="good", lethargic=False)
    assert t.status == YELLOW and "feet_cold" in t.reasons


def test_poor_feeding_alone_is_red():
    assert triage(feet="warm", feeding="poor").status == RED


def test_cold_feet_and_poor_feeding_is_red():
    t = triage(feet="cold", feeding="poor")
    assert t.status == RED and "feeding_poor" in t.reasons


def test_lethargic_is_red_even_if_rest_ok():
    assert triage(feet="warm", feeding="good", lethargic=True).status == RED


@pytest.mark.parametrize("temp,status", [
    (35.4, RED), (35.5, YELLOW), (36.4, YELLOW), (36.5, GREEN), (37.4, GREEN), (37.5, RED),
])
def test_temperature_boundaries(temp, status):
    assert triage(feet="warm", feeding="good", lethargic=False, temp_c=temp).status == status


def test_low_temp_overrides_warm_feet():
    assert triage(feet="warm", feeding="good", lethargic=False, temp_c=34.0).status == RED


@pytest.mark.parametrize("bad", [25, 45, "abc", -1])
def test_implausible_temperature_is_flagged_never_green(bad):
    t = triage(feet="warm", feeding="good", lethargic=False, temp_c=bad)
    assert t.status == YELLOW and "temp_invalid" in t.reasons and t.temp_c is None


def test_unknown_answers_never_reassure():
    t = triage()
    assert t.status == YELLOW
    assert {"feet_unknown", "feeding_unknown"} <= set(t.reasons)


def test_garbage_values_treated_as_unknown():
    assert triage(feet="hot??", feeding="GOOD").status == YELLOW  # feet unknown


def test_case_insensitive_inputs():
    assert triage(feet=" WARM ", feeding="Good", lethargic=False).status == GREEN


def test_temperature_string_number_accepted():
    assert triage(feet="warm", feeding="good", lethargic=False, temp_c="35.0").status == RED


def test_reasons_have_hindi_text():
    t = triage(feet="cold", feeding="poor", temp_c=35.0)
    assert len(t.reasons_hi) == len(t.reasons) and all(t.reasons_hi)


def test_unanswered_lethargy_never_reassures():
    t = triage(feet="warm", feeding="good", temp_c=36.8)
    assert t.status == YELLOW and "lethargy_unknown" in t.reasons


@pytest.mark.parametrize("odd", ["true", "yes", 1, "false", 0])
def test_non_boolean_lethargy_is_never_read_as_no(odd):
    assert triage(feet="warm", feeding="good", lethargic=odd, temp_c=36.8).status == RED


def test_lethargy_explicit_no_allows_green():
    assert triage(feet="warm", feeding="good", lethargic=False, temp_c=36.8).status == GREEN
