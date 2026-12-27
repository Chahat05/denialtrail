import pytest

from denialtrail import analyze, codes, store


def by_cause(s):
    return {r["cause"]: r for r in s["causes"]["rows"]}


def test_known_answer_status_and_causes(known_home):
    con = store.connect(known_home, read_only=True)
    s = analyze.summary(con)
    st = s["status"]["rows"]
    assert st["denied"]["lines"] == 5          # 80061 M, 97012 N, 99214 T, 92250 C, 80053 M
    assert st["code_denied_but_money"]["lines"] == 1   # 84443 L with $40 allowed is not called a denial
    assert st["code_allowed_amount_zero"]["lines"] == 1
    c = by_cause(s)
    assert c["duplicate"]["lines"] == 2 and c["duplicate"]["corroborated"] == 1   # one has a paid twin
    assert c["other_payer"]["corroborated"] == 1                                 # primary payer paid $30 on the claim
    assert c["medical_necessity"]["corroborated"] is None                         # nothing in a claim can corroborate it
    assert "clia" not in c
    assert sum(r["lines"] for r in s["causes"]["rows"]) == st["denied"]["lines"]


def test_worklist_skips_true_duplicates_and_needs_an_estimate(known_home):
    con = store.connect(known_home, read_only=True)
    s = analyze.summary(con)
    work = {(r["clm_id"], r["line_num"]) for r in s["worklist"]["rows"]}
    assert ("100000000000001", 2) not in work   # duplicate with a paid twin: no money there
    est = analyze.summary(con)["estimate"]
    assert est["hcpcs_codes"] == 1 and est["min_n"] == 20   # only 99213 has 20+ allowed lines


def test_every_query_id_reruns(sample_home):
    con = store.connect(sample_home, read_only=True)
    s = analyze.summary(con)
    for q in s["queries"]:
        con.execute(q["sql"]).fetchall()
    assert s["causes"]["q"] in {q["id"] for q in s["queries"]}


def test_sample_numbers(sample_home):
    con = store.connect(sample_home, read_only=True)
    s = analyze.summary(con)
    assert s["scope"]["claims"] == 25159 and s["scope"]["patients"] == 500 and s["scope"]["lines"] == 50331
    st = s["status"]["rows"]
    assert st["denied"]["lines"] == 3394
    assert sum(r["lines"] for r in s["causes"]["rows"]) == 3394


def test_sql_case_matches_python_mapping():
    import duckdb
    con = duckdb.connect()
    for ind in list(codes.PRCSG) + ["9", "=", None]:
        got = con.execute(f"SELECT {codes.case_sql('x')} FROM (SELECT ?::VARCHAR AS x)", [ind]).fetchone()[0]
        assert got == codes.cause_for(ind), ind


def test_claim_evidence(known_home):
    con = store.connect(known_home, read_only=True)
    ev = analyze.claim(con, "100000000000001")
    assert [l["line_num"] for l in ev["lines"]] == [1, 2, 3]
    assert ev["lines"][1]["paid_twin"] is True
    assert ev["same_service_elsewhere"][0]["clm_id"] == "100000000000002"
    with pytest.raises(KeyError):
        analyze.claim(con, "nope")


def test_reporting_only_codes_are_not_money(sample_home):
    con = store.connect(sample_home, read_only=True)
    s = analyze.summary(con)
    c = by_cause(s)
    assert c["reporting_only"]["lines"] == 723 and c["reporting_only"]["est_value"] is None
    assert not any(r["hcpcs"].endswith("F") or r["hcpcs"].startswith("G8") for r in s["worklist"]["rows"])
