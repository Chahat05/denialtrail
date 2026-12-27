"""Code tables.

Line processing indicator values are copied from the ResDAC/CCW code table for LINE_PRCSG_IND_CD
(https://www.resdac.org/sites/default/files/Line%20Processing%20Indicator%20Code%20Code%20Table%20%28FFS%29.txt).

The crosswalk from a processing indicator to a root cause and a likely CARC/RARC is mine. Medicare
carrier research files carry the processing indicator, not the 835's CARC/RARC, so the CARC column is
"what a remit for this kind of denial usually says", not a value read from the data. CARC/RARC wording
here is a short paraphrase; the official text is at https://x12.org/codes/claim-adjustment-reason-codes
and https://x12.org/codes/remittance-advice-remark-codes.
"""
from __future__ import annotations

from dataclasses import dataclass

PRCSG = {
    "A": "Allowed",
    "B": "Benefits exhausted",
    "C": "Non-covered care",
    "D": "Denied (from BMAD)",
    "E": "MSP cost avoided, first claim development",
    "F": "MSP cost avoided, trauma code development",
    "G": "MSP cost avoided, secondary claims investigation",
    "H": "MSP cost avoided, self reports",
    "I": "Invalid data",
    "J": "MSP cost avoided, 411.25",
    "K": "MSP cost avoided, insurer voluntary reporting",
    "L": "CLIA",
    "M": "Multiple submittal, duplicate line item",
    "N": "Medically unnecessary",
    "O": "Other",
    "P": "Physician ownership denial",
    "Q": "MSP cost avoided (contractor #88888), voluntary agreement",
    "R": "Reprocessed, adjusted on later reprocessing",
    "S": "Secondary payer",
    "T": "MSP cost avoided, IEQ contractor",
    "U": "MSP cost avoided, HMO rate cell adjustment",
    "V": "MSP cost avoided, litigation settlement",
    "X": "MSP cost avoided, generic",
    "Y": "MSP cost avoided, IRS/SSA data match",
    "Z": "Bundled test, no payment",
    "!": "MSP cost avoided, COB contractor ('00')",
    "@": "MSP cost avoided, BC/BS voluntary agreements ('12')",
    "#": "MSP cost avoided, Office of Personnel Management ('13')",
    "$": "MSP cost avoided, workers' comp datamatch ('14')",
    "*": "MSP cost avoided, workers' comp insurer VDSA ('15')",
    "(": "MSP cost avoided, liability insurer VDSA ('16')",
    ")": "MSP cost avoided, no-fault insurer VDSA ('17')",
    "+": "MSP cost avoided, PBM data sharing agreement ('18')",
    "<": "MSP cost avoided, MIR group health plan ('21')",
    ">": "MSP cost avoided, MIR non-group health plan ('22')",
    "%": "MSP cost avoided, RAC California ('25')",
    "&": "MSP cost avoided, RAC Florida ('26')",
}
for two in ("00", "12", "13", "14", "15", "16", "17", "18", "21", "22", "25", "26"):
    PRCSG[two] = "MSP cost avoided ('" + two + "')"

# CCW guidance: keep lines where the indicator is A, R or S as accepted; everything else is a denied line.
ACCEPTED = ("A", "R", "S")
MSP = tuple(k for k, v in PRCSG.items() if v.startswith("MSP"))


@dataclass(frozen=True)
class RootCause:
    key: str
    label: str
    carc: str          # likely CARC(/RARC) on a remit; a crosswalk, not read from the data
    path: str          # appeal | resubmit | rebill | write_off | unknown
    next_step: str


ROOT_CAUSES = {
    "medical_necessity": RootCause("medical_necessity", "medical necessity", "CO-50",
                                   "appeal", "appeal with the clinical notes that support the diagnosis on the line; the claim alone can't prove it"),
    "duplicate": RootCause("duplicate", "duplicate line", "OA-18",
                           "appeal", "if a paid twin exists it's a true duplicate (no money); if not, check it was a distinct service and correct or appeal"),
    "other_payer": RootCause("other_payer", "another payer is primary (MSP)", "CO-22",
                             "rebill", "bill the primary payer first, then Medicare as secondary"),
    "clia": RootCause("clia", "CLIA certification", "CO-16 + MA120 (or B7)",
                      "resubmit", "add or correct the CLIA number and resubmit"),
    "invalid_data": RootCause("invalid_data", "invalid data on the claim", "CO-16",
                              "resubmit", "correct the field and resubmit"),
    "non_covered": RootCause("non_covered", "non-covered service", "CO-96 / PR-96",
                             "write_off", "patient responsibility only with a valid signed ABN, which the claim data can't show"),
    "bundled": RootCause("bundled", "bundled into another service", "CO-97",
                         "write_off", "check modifiers before appealing; usually paid inside another line"),
    "benefits_exhausted": RootCause("benefits_exhausted", "benefits exhausted", "PR-119",
                                    "write_off", "rarely recoverable from this payer"),
    "physician_ownership": RootCause("physician_ownership", "physician ownership", "unmapped",
                                     "unknown", "pull the remit for the actual reason"),
    "denied_unspecified": RootCause("denied_unspecified", "denied, reason not given", "unknown",
                                    "unknown", "the data doesn't say why; pull the 835 remit for the CARC/RARC"),
    "other_unknown": RootCause("other_unknown", "'Other' (reason not in the data)", "unknown",
                               "unknown", "the data doesn't say why; pull the 835 remit for the CARC/RARC"),
    "reporting_only": RootCause("reporting_only", "reporting-only quality code", "CO-246",
                                "none", "nothing to recover: CPT II (####F) and G8xxx codes report quality data and aren't paid"),
    "carc_other": RootCause("carc_other", "a remit CARC this tool doesn't group", "see remit",
                            "unknown", "read the CARC/RARC on the remit"),
    "not_in_codebook": RootCause("not_in_codebook", "code not in the CMS codebook", "unknown",
                                 "unknown", "the processing code isn't a documented value; treat as unknown"),
}

INDICATOR_TO_CAUSE = {"N": "medical_necessity", "M": "duplicate", "L": "clia", "I": "invalid_data",
                      "C": "non_covered", "Z": "bundled", "B": "benefits_exhausted", "P": "physician_ownership",
                      "D": "denied_unspecified", "O": "other_unknown"}
for k in MSP:
    INDICATOR_TO_CAUSE[k] = "other_payer"

REPORTING_SQL = "(regexp_matches(coalesce({c}, ''), '^[0-9]{{4}}F$') OR regexp_matches(coalesce({c}, ''), '^G8[0-9]{{3}}$'))"
ORDER = ["reporting_only", "medical_necessity", "duplicate", "clia", "invalid_data", "other_payer", "non_covered", "bundled",
         "benefits_exhausted", "physician_ownership", "denied_unspecified", "other_unknown", "carc_other", "not_in_codebook"]


def cause_for(indicator: str | None) -> str | None:
    if indicator is None or indicator in ACCEPTED:
        return None
    return INDICATOR_TO_CAUSE.get(indicator, "not_in_codebook")


def case_sql(col: str = "prcsg") -> str:
    """SQL CASE mapping a processing indicator to a root-cause key (NULL for accepted lines)."""
    parts = [f"WHEN {col} IS NULL OR {col} IN ('A','R','S') THEN NULL"]
    by_cause: dict[str, list[str]] = {}
    for ind, cause in INDICATOR_TO_CAUSE.items():
        by_cause.setdefault(cause, []).append(ind)
    for cause, inds in by_cause.items():
        lit = ",".join("'" + i.replace("'", "''") + "'" for i in sorted(inds))
        parts.append(f"WHEN {col} IN ({lit}) THEN '{cause}'")
    return "CASE " + " ".join(parts) + " ELSE 'not_in_codebook' END"
