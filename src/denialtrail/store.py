"""Load CMS DE-SynPUF carrier claims (the wide CSV CMS publishes) into DuckDB as one row per claim line."""
from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
import urllib.request
import zipfile
from importlib import resources
from pathlib import Path

import duckdb

from . import codes

BUNDLED = "synpuf_carrier_1A_500bene.csv.gz"
SAMPLES = {
    # Full carrier sample 1A from CMS (2008-2010, about 2.37M claims). Downloaded once, hash checked.
    "1A": ("https://downloads.cms.gov/files/DE1_0_2008_to_2010_Carrier_Claims_Sample_1A.zip",
           "4b4038b5f6cd9c524fa3a655a3f467aef01af56c3cae0f08902a35a9945bed97"),
}


def home(path: str | os.PathLike | None = None) -> Path:
    h = Path(path or os.environ.get("DENIALTRAIL_HOME") or ".denialtrail")
    h.mkdir(parents=True, exist_ok=True)
    return h


def db_path(h: Path) -> Path:
    return h / "denialtrail.duckdb"


def connect(h: Path, read_only: bool = False) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(db_path(h)), read_only=read_only)
    con.execute("SET enable_progress_bar=false")
    return con


def bundled_path() -> Path:
    return Path(str(resources.files("denialtrail") / "data" / BUNDLED))


def _sha256(p: Path) -> str:
    d = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            d.update(chunk)
    return d.hexdigest()


def fetch_sample(name: str, h: Path) -> Path:
    url, sha = SAMPLES[name]
    z = h / Path(url).name
    if not z.exists() or _sha256(z) != sha:
        tmp = z.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        got = _sha256(tmp)
        if got != sha:
            tmp.unlink()
            raise RuntimeError(f"sha256 mismatch for {url}: {got}")
        tmp.rename(z)
    csv = h / zipfile.ZipFile(z).namelist()[0]
    if not csv.exists():
        zipfile.ZipFile(z).extract(csv.name, h)
    return csv


def _lines_sql(src: str) -> str:
    dx = ", ".join(f"NULLIF(ICD9_DGNS_CD_{i}, '')" for i in range(1, 9))
    parts = []
    for i in range(1, 14):
        parts.append(f"""SELECT DESYNPUF_ID AS bene, CLM_ID AS clm_id,
  strptime(CLM_FROM_DT, '%Y%m%d')::DATE AS from_dt, strptime(CLM_THRU_DT, '%Y%m%d')::DATE AS thru_dt,
  {i} AS line_num, NULLIF(PRF_PHYSN_NPI_{i}, '') AS npi, NULLIF(TAX_NUM_{i}, '') AS tin,
  NULLIF(HCPCS_CD_{i}, '') AS hcpcs,
  TRY_CAST(NULLIF(LINE_ALOWD_CHRG_AMT_{i}, '') AS DECIMAL(12,2)) AS allowed,
  TRY_CAST(NULLIF(LINE_NCH_PMT_AMT_{i}, '') AS DECIMAL(12,2)) AS paid,
  TRY_CAST(NULLIF(LINE_BENE_PTB_DDCTBL_AMT_{i}, '') AS DECIMAL(12,2)) AS deductible,
  TRY_CAST(NULLIF(LINE_COINSRNC_AMT_{i}, '') AS DECIMAL(12,2)) AS coinsurance,
  TRY_CAST(NULLIF(LINE_BENE_PRMRY_PYR_PD_AMT_{i}, '') AS DECIMAL(12,2)) AS primary_payer_paid,
  NULLIF(LINE_PRCSG_IND_CD_{i}, '') AS prcsg, NULLIF(LINE_ICD9_DGNS_CD_{i}, '') AS line_dx,
  list_filter([{dx}], lambda x: x IS NOT NULL) AS claim_dx
FROM {src} WHERE NULLIF(HCPCS_CD_{i}, '') IS NOT NULL OR NULLIF(LINE_PRCSG_IND_CD_{i}, '') IS NOT NULL""")
    return "\nUNION ALL\n".join(parts)


def create_views(con: duckdb.DuckDBPyConnection) -> None:
    """`lines`: one row per claim line with a status and a root cause. The cause comes from an 835 remit CARC when one
    was loaded for that line (cause_source = 'remit'), otherwise from the processing-code crosswalk."""
    has_remit = con.execute("SELECT count(*) FROM information_schema.tables WHERE table_name = 'remit'").fetchone()[0]
    remit_join = ("LEFT JOIN (SELECT clm_id, hcpcs, dos, any_value(cause) AS remit_cause, any_value(code) AS remit_code "
                  "FROM remit WHERE cause IS NOT NULL GROUP BY ALL) r ON r.clm_id = c.clm_id AND r.hcpcs = c.hcpcs AND r.dos = c.from_dt"
                  if has_remit else "LEFT JOIN (SELECT NULL::VARCHAR AS remit_cause, NULL::VARCHAR AS remit_code) r ON false")
    con.execute(f"""CREATE OR REPLACE VIEW lines AS SELECT c.*,
  CASE WHEN r.remit_cause IS NOT NULL AND coalesce(c.allowed, 0) = 0 AND coalesce(c.paid, 0) = 0 THEN 'denied'
       WHEN c.prcsg IS NULL THEN 'no_code'
       WHEN c.prcsg IN ('A','R','S') AND c.allowed > 0 THEN 'allowed'
       WHEN c.prcsg IN ('A','R','S') THEN 'code_allowed_amount_zero'
       WHEN coalesce(c.allowed, 0) = 0 AND coalesce(c.paid, 0) = 0 THEN 'denied'
       ELSE 'code_denied_but_money' END AS status,
  coalesce(r.remit_cause, CASE WHEN {codes.case_sql('c.prcsg')} IS NOT NULL AND {codes.REPORTING_SQL.format(c='c.hcpcs')}
                               THEN 'reporting_only' ELSE {codes.case_sql('c.prcsg')} END) AS cause,
  CASE WHEN r.remit_cause IS NOT NULL THEN 'remit' WHEN c.prcsg NOT IN ('A','R','S') THEN 'crosswalk' END AS cause_source,
  r.remit_code AS remit_code,
  CASE WHEN r.remit_cause IS NOT NULL AND {codes.case_sql('c.prcsg')} IS NOT NULL
        AND r.remit_cause <> {codes.case_sql('c.prcsg')} THEN true ELSE false END AS remit_disagrees
FROM claim_lines c {remit_join}""")


def load_remit(h: Path, path: Path) -> dict:
    from . import remit
    lines = remit.parse_835(Path(path).read_text())
    con = connect(h)
    con.execute("""CREATE TABLE IF NOT EXISTS remit (clm_id VARCHAR, hcpcs VARCHAR, dos DATE, modifiers VARCHAR[],
        paid DECIMAL(12,2), carcs VARCHAR[], rarcs VARCHAR[], cause VARCHAR, code VARCHAR, source VARCHAR)""")
    n = 0
    for l in lines:
        cause, code = remit.cause(l)
        con.execute("INSERT INTO remit VALUES (?,?,?,?,?,?,?,?,?,?)",
                    [l["clm_id"], l["hcpcs"], l["dos"], l["modifiers"], l["paid"],
                     [f"{a['group']}-{a['carc']}" for a in l["adjustments"]], l["rarc"], cause, code, str(path)])
        n += 1
    create_views(con)
    matched = con.execute("SELECT count(*) FROM remit r WHERE EXISTS (SELECT 1 FROM claim_lines c WHERE c.clm_id = r.clm_id "
                          "AND c.hcpcs = r.hcpcs AND c.from_dt = r.dos)").fetchone()[0]
    con.close()
    return {"service_lines": n, "matched": matched, "denials": sum(1 for l in lines if remit.cause(l)[0])}


def load(h: Path, csv: Path | None = None, sample: str | None = None) -> dict:
    """Load a DE-SynPUF carrier CSV (plain or .gz). Default: the bundled 500-beneficiary extract."""
    if sample:
        csv = fetch_sample(sample, h)
        source = f"CMS DE-SynPUF carrier sample {sample} (sha256 checked)"
    elif csv is None:
        csv = bundled_path()
        source = "bundled extract: first 500 beneficiaries of CMS DE-SynPUF carrier sample 1A"
    else:
        source = str(csv)
    tmp = db_path(h).with_suffix(".loading")
    if tmp.exists():
        tmp.unlink()
    con = duckdb.connect(str(tmp))
    con.execute("SET enable_progress_bar=false")
    path = str(csv).replace("'", "''")
    con.execute(f"CREATE TABLE raw_claims AS SELECT * FROM read_csv('{path}', all_varchar=true, header=true)")
    con.execute("CREATE TABLE claim_lines AS " + _lines_sql("raw_claims"))
    con.execute("DROP TABLE raw_claims")
    create_views(con)
    con.execute("CREATE TABLE meta AS SELECT ? AS source, current_timestamp AS loaded_at", [source])
    n = con.execute("SELECT count(*), count(DISTINCT clm_id), count(DISTINCT bene), min(from_dt), max(thru_dt) FROM claim_lines").fetchone()
    con.close()
    if db_path(h).exists():
        db_path(h).unlink()
    tmp.rename(db_path(h))
    return {"source": source, "lines": n[0], "claims": n[1], "beneficiaries": n[2], "first": str(n[3]), "last": str(n[4])}
