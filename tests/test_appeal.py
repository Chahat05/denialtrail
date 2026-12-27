import json
from pathlib import Path

import pytest

from denialtrail import analyze, appeal, store

EVAL = Path(__file__).parent.parent / "eval"


def verdicts(letter, ev, line=None):
    return [s["verdict"] for s in appeal.check(letter, ev, line)["sentences"]]


@pytest.fixture(scope="module")
def c1(known_home):
    return analyze.claim(store.connect(known_home, read_only=True), "100000000000001")


@pytest.fixture(scope="module")
def c3(known_home):
    return analyze.claim(store.connect(known_home, read_only=True), "100000000000003")


def test_dates(c1):
    assert verdicts("The service was on March 14, 2009.", c1) == ["SUPPORTED"]
    assert verdicts("The service was on 03/15/2009.", c1) == ["CONTRADICTED"]
    assert verdicts("We received the remittance dated 04/02/2009.", c1) == ["UNSUPPORTED"]
    assert verdicts("The service was on 02/30/2009.", c1) == ["CONTRADICTED"]


def test_codes_and_amounts(c1):
    assert verdicts("Line 1, CPT 99213, was allowed at $50.00.", c1) == ["SUPPORTED"]
    assert verdicts("CPT 99215 was performed.", c1) == ["CONTRADICTED"]
    assert verdicts("The diagnosis was ICD-9 722.0.", c1) == ["SUPPORTED"]
    assert verdicts("The diagnosis was ICD-9 724.2.", c1) == ["CONTRADICTED"]
    assert verdicts("Medicare paid $41.00 for line 1.", c1) == ["CONTRADICTED"]
    assert verdicts("We billed $120.00 for line 1.", c1) == ["UNSUPPORTED"]
    assert verdicts("Line 9 was denied.", c1) == ["CONTRADICTED"]


def test_reason_and_assertions(c1, c3):
    assert verdicts("Line 3 was denied as not medically necessary.", c1, 3) == ["SUPPORTED"]
    assert verdicts("Line 3 was denied as a duplicate.", c1, 3) == ["CONTRADICTED"]
    assert verdicts("This test was billed only once.", c1, 2) == ["CONTRADICTED"]   # paid twin on claim ...002
    assert verdicts("The patient has no other insurance.", c3) == ["CONTRADICTED"]
    assert verdicts("The service was medically necessary.", c1, 3) == ["UNSUPPORTED"]
    assert verdicts("Progress notes are enclosed.", c1) == ["UNSUPPORTED"]
    assert verdicts("Please reconsider this decision.", c1) == ["NO_FACTS"]


def test_reason_unknown_in_record_is_unsupported(sample_home):
    ev = analyze.claim(store.connect(sample_home, read_only=True), "887323388028359")   # code O, line 1
    assert verdicts("The line was denied for missing information.", ev) == ["UNSUPPORTED"]


def test_splitter_keeps_titles_together():
    s = appeal.split_sentences("Dear Team,\n\nOn 4/10/2010, Dr. Patel saw the patient. It went well.\n\nSincerely,")
    assert s == ["Dear Team,", "On 4/10/2010, Dr. Patel saw the patient.", "It went well.", "Sincerely,"]


def test_draft_checks_clean_for_every_cause(sample_home):
    con = store.connect(sample_home, read_only=True)
    rows = con.execute("SELECT DISTINCT ON (cause) clm_id, line_num FROM lines WHERE status = 'denied' "
                       "AND hcpcs IS NOT NULL ORDER BY cause, clm_id").fetchall()
    assert len(rows) >= 6
    for clm, line in rows:
        ev = analyze.claim(con, clm)
        d = appeal.draft(ev, line)
        r = appeal.check(d["letter"], ev, line)
        assert r["flagged"] == 0, (clm, r["sentences"])
        assert d["attach_before_sending"]


@pytest.mark.parametrize("name", ["dev", "heldout1", "heldout2", "heldout3"])
def test_eval_sets_no_missed_flags_now(name):
    """Regression on every labeled set as the code stands (fitted, not a generalization claim; see eval/REPORT.md)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_eval", EVAL / "run_eval.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    r = m.run(EVAL / f"{name}.json")
    assert r["missed"] == 0


def test_sentence_about_another_line_is_checked_against_that_line(sample_home):
    ev = analyze.claim(store.connect(sample_home, read_only=True), "887233389282840")   # line 4 C, line 3 O, line 2 C
    assert verdicts("Line 3 was denied as non-covered.", ev, 4) == ["UNSUPPORTED"]       # line 3's code is 'Other'
    assert verdicts("Line 2 was denied as non-covered.", ev, 4) == ["SUPPORTED"]
    assert verdicts("Line 1 was denied as non-covered.", ev, 4) == ["CONTRADICTED"]      # line 1 was allowed


def test_icd9_display():
    assert (appeal.icd9("7220"), appeal.icd9("V5861"), appeal.icd9("E8889"), appeal.icd9("185")) == ("722.0", "V58.61", "E888.9", "185")
