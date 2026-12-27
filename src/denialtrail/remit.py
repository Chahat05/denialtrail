"""Read an X12 835 remittance (the ERA a practice gets back) for the CARC/RARC on each service line.

Medicare research files carry a processing code, not the remit's adjustment reason. When a practice has the 835,
the CARC on it is the better answer, so denialtrail uses it first and keeps the processing-code crosswalk as the
fallback. Only the segments needed are read: CLP (claim), SVC (service line), DTM*472 (service date), CAS
(adjustments) and LQ*HE (remark codes). Anything else is skipped.
"""
from __future__ import annotations

from datetime import date

# CARC -> root cause. Adjustments that are not denials (contractual write-down, deductible, coinsurance, copay)
# map to None and are ignored when deciding why a line was denied.
CARC_CAUSE = {"50": "medical_necessity", "18": "duplicate", "22": "other_payer", "23": "other_payer",
              "109": "other_payer", "16": "invalid_data", "B7": "clia", "96": "non_covered", "204": "non_covered",
              "97": "bundled", "119": "benefits_exhausted", "45": None, "1": None, "2": None, "3": None}
RARC_CAUSE = {"MA120": "clia"}


def parse_835(text: str) -> list[dict]:
    seg_term = "~" if "~" in text else "\n"
    segs = [s.strip() for s in text.split(seg_term) if s.strip()]
    out: list[dict] = []
    clm = None
    cur = None
    for s in segs:
        e = s.split("*")
        tag = e[0]
        if tag == "CLP":
            clm = e[1]
            cur = None
        elif tag == "SVC" and clm:
            comp = e[1].split(":")
            cur = {"clm_id": clm, "hcpcs": comp[1] if len(comp) > 1 else comp[0], "modifiers": comp[2:],
                   "charge": float(e[2] or 0), "paid": float(e[3] or 0), "dos": None, "adjustments": [], "rarc": []}
            out.append(cur)
        elif tag == "DTM" and cur is not None and e[1] == "472":
            d = e[2]
            cur["dos"] = date(int(d[:4]), int(d[4:6]), int(d[6:8]))
        elif tag == "CAS" and cur is not None:
            grp = e[1]
            for i in range(2, len(e) - 1, 3):
                if e[i]:
                    cur["adjustments"].append({"group": grp, "carc": e[i], "amount": float(e[i + 1] or 0)})
        elif tag == "LQ" and cur is not None and e[1] == "HE":
            cur["rarc"].append(e[2])
    return out


def cause(line: dict) -> tuple[str | None, str | None]:
    """(root cause, the code that decided it) for one parsed service line; (None, None) if it wasn't denied."""
    for r in line["rarc"]:
        if r in RARC_CAUSE:
            return RARC_CAUSE[r], r
    denial = [a for a in line["adjustments"] if CARC_CAUSE.get(a["carc"], "unknown") is not None]
    if line["paid"] > 0 or not denial:
        return None, None
    a = max(denial, key=lambda x: x["amount"])
    return CARC_CAUSE.get(a["carc"], "carc_other"), f"{a['group']}-{a['carc']}"
