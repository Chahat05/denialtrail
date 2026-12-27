import csv
import gzip

import pytest

from denialtrail import store


def _header():
    with gzip.open(store.bundled_path(), "rt") as f:
        return next(csv.reader(f))


def claim_row(header, bene, clm, dt, lines, dx=("4019",)):
    """lines: list of dicts with hcpcs, prcsg, allowed, paid and optional primary, line_dx, npi."""
    r = {h: "" for h in header}
    r.update(DESYNPUF_ID=bene, CLM_ID=clm, CLM_FROM_DT=dt, CLM_THRU_DT=dt)
    for i, d in enumerate(dx, 1):
        r[f"ICD9_DGNS_CD_{i}"] = d
    for i, l in enumerate(lines, 1):
        r[f"HCPCS_CD_{i}"] = l["hcpcs"]
        r[f"LINE_PRCSG_IND_CD_{i}"] = l["prcsg"]
        r[f"LINE_ALOWD_CHRG_AMT_{i}"] = str(l["allowed"])
        r[f"LINE_NCH_PMT_AMT_{i}"] = str(l["paid"])
        r[f"LINE_BENE_PRMRY_PYR_PD_AMT_{i}"] = str(l.get("primary", 0))
        r[f"LINE_BENE_PTB_DDCTBL_AMT_{i}"] = "0"
        r[f"LINE_COINSRNC_AMT_{i}"] = "0"
        r[f"LINE_ICD9_DGNS_CD_{i}"] = l.get("line_dx", dx[0])
        r[f"PRF_PHYSN_NPI_{i}"] = l.get("npi", "1234567890")
        r[f"TAX_NUM_{i}"] = "123456789"
    return r


def known_rows(header):
    """Known answer, 2 patients:
    C1 (P1, 2009-03-14): 99213 allowed $50; 80061 denied M (duplicate) with a paid twin on C2; 97012 denied N.
    C2 (P1, 2009-03-14): 80061 allowed $20 (the twin).
    C3 (P2, 2009-05-01): 99214 MSP code 'T' denied, primary payer paid $30 on line 2; 85025 allowed $10 primary $30.
    C4 (P2, 2009-06-01): 84443 code L (CLIA) with $40 allowed (a conflict: code denied, money > 0); 36415 code A with $0.
    C5 (P2, 2009-07-01): 92250 denied C; 80053 denied M with no twin.
    HCPCS 99213 needs 20 allowed lines for an estimate: C6..C25 give 20 more allowed 99213 at $60.
    """
    rows = [
        claim_row(header, "P1", "100000000000001", "20090314", [
            dict(hcpcs="99213", prcsg="A", allowed=50, paid=40),
            dict(hcpcs="80061", prcsg="M", allowed=0, paid=0),
            dict(hcpcs="97012", prcsg="N", allowed=0, paid=0, line_dx="7220")], dx=("7220", "4019")),
        claim_row(header, "P1", "100000000000002", "20090314", [dict(hcpcs="80061", prcsg="A", allowed=20, paid=20)]),
        claim_row(header, "P2", "100000000000003", "20090501", [
            dict(hcpcs="99214", prcsg="T", allowed=0, paid=0),
            dict(hcpcs="85025", prcsg="A", allowed=10, paid=10, primary=30)]),
        claim_row(header, "P2", "100000000000004", "20090601", [
            dict(hcpcs="84443", prcsg="L", allowed=40, paid=30),
            dict(hcpcs="36415", prcsg="A", allowed=0, paid=0)]),
        claim_row(header, "P2", "100000000000005", "20090701", [
            dict(hcpcs="92250", prcsg="C", allowed=0, paid=0),
            dict(hcpcs="80053", prcsg="M", allowed=0, paid=0)]),
    ]
    for i in range(20):
        rows.append(claim_row(header, "P3", f"2000000000000{i:02d}", "20090801", [dict(hcpcs="99213", prcsg="A", allowed=60, paid=48)]))
    return rows


@pytest.fixture(scope="session")
def known_home(tmp_path_factory):
    d = tmp_path_factory.mktemp("known")
    header = _header()
    p = d / "known.csv"
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(known_rows(header))
    h = store.home(d / "home")
    store.load(h, p)
    return h


@pytest.fixture(scope="session")
def sample_home(tmp_path_factory):
    h = store.home(tmp_path_factory.mktemp("sample"))
    store.load(h)
    return h
