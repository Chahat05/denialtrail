"""Group denied claim lines by root cause. Every number comes from one saved SQL statement (a query id)."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

import duckdb

from . import codes

MIN_N = 20  # an HCPCS code needs at least this many allowed lines before its median is used as a value estimate

MEDIANS = f"""medians AS (
  SELECT hcpcs, median(allowed) AS est, count(*) AS n FROM lines
  WHERE status = 'allowed' AND hcpcs IS NOT NULL AND NOT {codes.REPORTING_SQL.format(c='hcpcs')}
  GROUP BY hcpcs HAVING count(*) >= {MIN_N})"""

TWIN = """EXISTS (SELECT 1 FROM lines b WHERE b.bene = l.bene AND b.hcpcs = l.hcpcs AND b.from_dt = l.from_dt
            AND b.status = 'allowed' AND NOT (b.clm_id = l.clm_id AND b.line_num = l.line_num))"""
PRIMARY_ON_CLAIM = """EXISTS (SELECT 1 FROM lines p WHERE p.clm_id = l.clm_id AND p.primary_payer_paid > 0)"""
LAB = "regexp_matches(coalesce(l.hcpcs, ''), '^8[0-9]{4}$')"

# what "corroborated by another field" means for each cause; None = no field in the data can check it
CORROBORATION = {
    "duplicate": (TWIN, "a paid line with the same patient, HCPCS and date exists"),
    "other_payer": (PRIMARY_ON_CLAIM, "the claim shows a primary payer amount above $0"),
    "clia": (LAB, "the HCPCS is a lab code (80000-89999)"),
    "bundled": (LAB, "the HCPCS is a lab code (80000-89999)"),
}


def _f(x: Any) -> Any:
    return float(x) if isinstance(x, Decimal) else x


class Ledger:
    """Runs SQL and keeps every statement, so each number can be printed and re-run by id."""

    def __init__(self, con: duckdb.DuckDBPyConnection):
        self.con = con
        self.queries: list[dict] = []

    def q(self, title: str, sql: str) -> tuple[str, list[dict]]:
        qid = f"q{len(self.queries) + 1}"
        cur = self.con.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = [{c: _f(v) for c, v in zip(cols, r)} for r in cur.fetchall()]
        self.queries.append({"id": qid, "title": title, "sql": sql.strip(), "rows": len(rows)})
        return qid, rows


def summary(con: duckdb.DuckDBPyConnection, top: int = 5) -> dict:
    led = Ledger(con)
    out: dict[str, Any] = {}
    q, rows = led.q("scope", "SELECT count(*) AS lines, count(DISTINCT clm_id) AS claims, count(DISTINCT bene) AS patients, "
                    "min(from_dt)::VARCHAR AS first, max(thru_dt)::VARCHAR AS last, (SELECT source FROM meta) AS source FROM lines")
    out["scope"] = rows[0] | {"q": q}

    q, rows = led.q("line status: processing code vs allowed amount",
                    "SELECT status, count(*) AS lines, sum(allowed) AS allowed FROM lines GROUP BY status ORDER BY lines DESC")
    out["status"] = {"q": q, "rows": {r["status"]: {"lines": r["lines"], "allowed": r["allowed"]} for r in rows}}

    corr_cases = " ".join(f"WHEN '{k}' THEN ({sql})" for k, (sql, _) in CORROBORATION.items())
    q, rows = led.q("root causes of denied lines (code says denied AND allowed = paid = $0)", f"""
WITH {MEDIANS}
SELECT l.cause, count(*) AS lines, count(DISTINCT l.clm_id) AS claims,
       sum(m.est) AS est_value, count(m.est) AS lines_with_estimate,
       sum(CASE WHEN (CASE l.cause {corr_cases} ELSE NULL END) THEN 1 ELSE 0 END) AS corroborated
FROM lines l LEFT JOIN medians m USING (hcpcs)
WHERE l.status = 'denied' GROUP BY l.cause ORDER BY lines DESC""")
    causes = []
    for r in rows:
        rc = codes.ROOT_CAUSES[r["cause"]]
        c = CORROBORATION.get(r["cause"])
        causes.append(r | {"label": rc.label, "carc": rc.carc, "path": rc.path, "next_step": rc.next_step,
                           "corroboration": c[1] if c else None,
                           "corroborated": r["corroborated"] if c else None})
    out["causes"] = {"q": q, "rows": causes}

    q, rows = led.q("where each denied line's cause came from",
                    "SELECT cause_source, count(*) AS lines, sum(CASE WHEN remit_disagrees THEN 1 ELSE 0 END) AS disagree "
                    "FROM lines WHERE status = 'denied' GROUP BY 1 ORDER BY 1")
    out["cause_source"] = {"q": q, "rows": rows}

    q, rows = led.q("value estimate basis", f"WITH {MEDIANS} SELECT count(*) AS hcpcs_codes, min(n) AS min_n FROM medians")
    out["estimate"] = {"q": q, "hcpcs_codes": rows[0]["hcpcs_codes"], "min_n": MIN_N,
                       "rule": f"median allowed amount of allowed lines with the same HCPCS (codes with {MIN_N}+ lines)"}

    q, rows = led.q("by path", f"""
WITH {MEDIANS}, d AS (SELECT l.*, m.est, {TWIN} AS twin FROM lines l LEFT JOIN medians m USING (hcpcs) WHERE l.status = 'denied')
SELECT CASE WHEN cause = 'duplicate' AND twin THEN 'write_off' ELSE {_path_case()} END AS path,
       count(*) AS lines, sum(est) AS est_value FROM d GROUP BY 1 ORDER BY lines DESC""")
    out["paths"] = {"q": q, "rows": rows}

    q, rows = led.q("worklist: denied lines worth working, by estimated value", f"""
WITH {MEDIANS}
SELECT l.clm_id, l.line_num, l.from_dt::VARCHAR AS dos, l.hcpcs, l.prcsg, l.cause, l.line_dx, m.est AS est_value
FROM lines l JOIN medians m USING (hcpcs)
WHERE l.status = 'denied' AND l.cause IN ('medical_necessity','duplicate','clia','invalid_data','other_payer')
  AND NOT (l.cause = 'duplicate' AND {TWIN})
ORDER BY m.est DESC, l.clm_id, l.line_num LIMIT {int(top)}""")
    out["worklist"] = {"q": q, "rows": rows}

    q, rows = led.q("conflicts: code says denied but allowed or paid > $0, by code",
                    "SELECT prcsg, cause, count(*) AS lines, sum(allowed) AS allowed, sum(paid) AS paid FROM lines "
                    "WHERE status = 'code_denied_but_money' GROUP BY ALL ORDER BY lines DESC")
    out["conflicts"] = {"q": q, "rows": rows}
    out["queries"] = led.queries
    return out


def _path_case() -> str:
    whens = " ".join(f"WHEN '{k}' THEN '{v.path}'" for k, v in codes.ROOT_CAUSES.items())
    return f"CASE cause {whens} END"


def claim(con: duckdb.DuckDBPyConnection, clm_id: str) -> dict:
    """Every line of one claim, with the evidence fields an appeal can lean on."""
    led = Ledger(con)
    cid = clm_id.replace("'", "''")
    q, rows = led.q("claim lines", f"""
WITH {MEDIANS}
SELECT l.bene, l.clm_id, l.from_dt::VARCHAR AS from_dt, l.thru_dt::VARCHAR AS thru_dt, l.line_num, l.npi, l.tin,
       l.hcpcs, l.allowed, l.paid, l.deductible, l.coinsurance, l.primary_payer_paid, l.prcsg, l.status, l.cause,
       l.line_dx, l.claim_dx, l.cause_source, l.remit_code, l.remit_disagrees, m.est AS est_value, m.n AS est_n,
       CASE WHEN l.cause = 'duplicate' THEN {TWIN} END AS paid_twin
FROM lines l LEFT JOIN medians m USING (hcpcs) WHERE l.clm_id = '{cid}' ORDER BY l.line_num""")
    if not rows:
        raise KeyError(f"no claim {clm_id}")
    for r in rows:
        r["claim_dx"] = list(r["claim_dx"] or [])
        r["prcsg_label"] = codes.PRCSG.get(r["prcsg"], "not in codebook") if r["prcsg"] else None
    bene, dos = rows[0]["bene"], rows[0]["from_dt"]
    q2, same_day = led.q("same patient, same HCPCS and date on other lines", f"""
SELECT l.clm_id, l.line_num, l.from_dt::VARCHAR AS from_dt, l.hcpcs, l.status, l.prcsg, l.allowed
FROM lines l WHERE l.bene = '{bene}' AND l.clm_id <> '{cid}'
  AND (l.hcpcs, l.from_dt) IN (SELECT hcpcs, from_dt FROM lines WHERE clm_id = '{cid}')
ORDER BY l.from_dt, l.clm_id, l.line_num""")
    return {"clm_id": clm_id, "bene": bene, "from_dt": dos, "thru_dt": rows[0]["thru_dt"], "lines": rows,
            "lines_q": q, "same_service_elsewhere": same_day, "same_service_q": q2, "queries": led.queries}
