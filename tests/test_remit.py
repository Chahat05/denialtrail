from pathlib import Path

import pytest

from denialtrail import analyze, appeal, remit, store

EX = Path(__file__).parent.parent / "examples" / "remit_synthetic.835"


def test_parse_835_lines_and_causes():
    lines = remit.parse_835(EX.read_text())
    assert [(l["clm_id"], l["hcpcs"]) for l in lines][:2] == [("887723387430462", "97012"), ("887723387430462", "97124")]
    causes = [remit.cause(l) for l in lines]
    assert causes[0] == ("medical_necessity", "CO-50")
    assert causes[1] == (None, None)                 # paid line with CO-45 and PR-2 is not a denial
    assert causes[2] == ("duplicate", "OA-18")
    assert causes[3] == ("invalid_data", "CO-16")


def test_rarc_ma120_means_clia():
    l = {"paid": 0, "adjustments": [{"group": "CO", "carc": "16", "amount": 20}], "rarc": ["MA120"]}
    assert remit.cause(l) == ("clia", "MA120")


@pytest.fixture(scope="module")
def remit_home(tmp_path_factory):
    h = store.home(tmp_path_factory.mktemp("remit"))
    store.load(h)
    r = store.load_remit(h, EX)
    assert r == {"service_lines": 5, "matched": 5, "denials": 4}
    return h


def test_remit_cause_wins_and_disagreement_is_shown(remit_home):
    con = store.connect(remit_home, read_only=True)
    ev = analyze.claim(con, "887233389282840")
    l4 = ev["lines"][3]
    assert (l4["cause"], l4["cause_source"], l4["remit_code"], l4["remit_disagrees"]) == ("medical_necessity", "remit", "CO-50", True)
    s = analyze.summary(con)
    src = {r["cause_source"]: r for r in s["cause_source"]["rows"]}
    assert src["remit"]["lines"] == 4 and src["remit"]["disagree"] == 2


def test_letter_checked_against_remit_reason(remit_home):
    ev = analyze.claim(store.connect(remit_home, read_only=True), "887233389282840")
    r = appeal.check("The line was denied as non-covered.", ev, 4)
    assert r["sentences"][0]["verdict"] == "CONTRADICTED"
    r = appeal.check("The line was denied as not medically necessary.", ev, 4)
    assert r["sentences"][0]["verdict"] == "SUPPORTED"
