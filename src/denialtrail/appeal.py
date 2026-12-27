"""Check an appeal letter, sentence by sentence, against the claim record.

Each sentence gets one verdict:
  SUPPORTED     every checkable fact in it matches the claim record
  CONTRADICTED  at least one fact disagrees with the record (wrong date, a code not on the claim, the wrong
                denial reason, "no other insurance" when a primary payer paid, ...)
  UNSUPPORTED   it states something the claim record can't show (clinical facts, documents, authorizations,
                calls, billed charges, units, policy citations). Not necessarily false: it needs an attachment
                or a person to confirm it before the letter goes out.
  NO_FACTS      no factual statement (greetings, requests, sign-offs)

Deterministic: regular expressions and the claim lines. No model involved. What it can't read, it says.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from decimal import Decimal

from . import codes

LEFTOVER_MIN = 3  # content words the record can't account for before a sentence counts as unsupported
ORDER = {"CONTRADICTED": 3, "UNSUPPORTED": 2, "SUPPORTED": 1, "NO_FACTS": 0}


@dataclass
class Finding:
    kind: str
    text: str
    verdict: str
    why: str


@dataclass
class Sentence:
    n: int
    text: str
    verdict: str = "NO_FACTS"
    findings: list[Finding] = field(default_factory=list)

    @property
    def flagged(self) -> bool:
        return self.verdict in ("CONTRADICTED", "UNSUPPORTED")


# ---------------------------------------------------------------- the claim record, as sets of checkable facts

class Record:
    def __init__(self, ev: dict, line: int | None = None):
        self.ev = ev
        lines = ev["lines"]
        denied = [l for l in lines if l["status"] == "denied"] or [l for l in lines if l["cause"]]
        if line is not None:
            match = [l for l in lines if l["line_num"] == line]
            if not match:
                raise KeyError(f"claim {ev['clm_id']} has no line {line}")
            self.target = match[0]
        else:
            self.target = denied[0] if denied else lines[0]
        self.clm_id = ev["clm_id"]
        self.bene = ev["bene"]
        self.from_dt = date.fromisoformat(ev["from_dt"])
        self.thru_dt = date.fromisoformat(ev["thru_dt"])
        self.hcpcs = {l["hcpcs"] for l in lines if l["hcpcs"]}
        self.dx = {_norm_dx(d) for l in lines for d in (l["claim_dx"] + ([l["line_dx"]] if l["line_dx"] else []))}
        self.npi = {l["npi"] for l in lines if l["npi"]}
        self.tin = {l["tin"] for l in lines if l["tin"]}
        self.line_nums = {l["line_num"] for l in lines}
        amts: set[Decimal] = set()
        for col in ("allowed", "paid", "deductible", "coinsurance", "primary_payer_paid"):
            vals = [Decimal(str(l[col])) for l in lines if l[col] is not None]
            amts.update(vals)
            amts.add(sum(vals, Decimal(0)))
        self.amounts = amts
        self.has_primary = any((l["primary_payer_paid"] or 0) > 0 for l in lines) or self.target["cause"] == "other_payer"
        t = self.target
        self.cause = t["cause"]
        same_claim = [l for l in lines if l is not t and l["hcpcs"] == t["hcpcs"]]
        elsewhere = [s for s in ev["same_service_elsewhere"] if s["hcpcs"] == t["hcpcs"] and s["from_dt"] == ev["from_dt"]]
        self.twins = [f"claim {self.clm_id} line {l['line_num']}" for l in same_claim] + \
                     [f"claim {s['clm_id']} line {s['line_num']} ({s['status']})" for s in elsewhere]

    def line(self, n: int | None) -> dict:
        return next((l for l in self.ev["lines"] if l["line_num"] == n), self.target)

    def cause_label(self, line: dict | None = None) -> str:
        t = line or self.target
        if not t["cause"]:
            return f"line {t['line_num']} allowed (code {t['prcsg']})"
        if t.get("cause_source") == "remit":
            return f"line {t['line_num']}: {codes.ROOT_CAUSES[t['cause']].label} (835 {t['remit_code']})"
        return f"line {t['line_num']}: {codes.ROOT_CAUSES[t['cause']].label} (code {t['prcsg']})"


def icd9(d: str | None) -> str:
    """ICD-9 as written on a letter: 7220 -> 722.0, V5861 -> V58.61, E8889 -> E888.9."""
    if not d:
        return "(none on the line)"
    d = d.replace(".", "")
    cut = 4 if d.startswith("E") else 3
    return d if len(d) <= cut else d[:cut] + "." + d[cut:]


def _norm_dx(d: str) -> str:
    return d.replace(".", "").strip().upper()


# ---------------------------------------------------------------- patterns

MONTHS = "jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
DATE_RES = [
    (re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"), "ymd"),
    (re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b"), "mdy"),
    (re.compile(rf"\b({MONTHS})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", re.I), "Mdy"),
    (re.compile(rf"\b(\d{{1,2}})\s+({MONTHS})\.?,?\s+(\d{{4}})\b", re.I), "dMy"),
]
MONEY = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{2}))?")
CLAIM_ID = re.compile(r"\b\d{15}\b")
CLAIM_REF = re.compile(r"\bclaim\s*(?:number|no\.?|#|id|control number|icn)?\s*:?\s*#?\s*([A-Z0-9][A-Z0-9-]{5,})\b", re.I)
BENE = re.compile(r"\b[0-9A-F]{16}\b")
BENE_REF = re.compile(r"\b(?:MBI|HICN|medicare (?:id|number|beneficiary identifier)|member id|beneficiary id)\s*(?:number|#)?\s*:?\s*([A-Z0-9][A-Z0-9-]{5,})\b", re.I)
NPI = re.compile(r"\bNPI\b\D{0,12}(\d{10})\b|\b(\d{10})\b")
TIN = re.compile(r"\b(?:TIN|tax id(?:entification)?(?: number)?|EIN)\b\D{0,12}(\d{2}-?\d{7})\b", re.I)
PRCSG_REF = re.compile(r"\b(?:processed with|processing(?: indicator)?|indicator) code ([^\s(),.]{1,2})(?: \(([^)]*)\))?", re.I)
LINE_REF = re.compile(r"\bline\s+(?:item\s+)?#?(\d{1,2})\b", re.I)
CODE = re.compile(r"\b([A-V]\d{4}|\d{4}[0-9A-Z]|V\d{2}(?:\.\d{1,2})?|E\d{3}(?:\.\d)?|\d{3}\.\d{1,2}|\d{3,5})\b")
DX_CTX = re.compile(r"\b(icd|diagnos[ie]s|dx)\b", re.I)
PROC_CTX = re.compile(r"\b(cpt|hcpcs|procedure|service code|billed code)\b", re.I)

REASONS = {
    "duplicate": r"duplicat\w*|\b(?:OA|CO)-18\b",
    "medical_necessity": r"medical(?:ly)? (?:un)?necess\w*|not reasonable and necessary|\bCO-50\b",
    "non_covered": r"non-?covered|not a covered|not covered|\b(?:CO|PR)-96\b|\bCO-204\b",
    "other_payer": r"other (?:insurance|payer|coverage)|primary (?:payer|insurance|insurer)|coordination of benefits|\bMSP\b|secondary payer|\bCO-22\b",
    "clia": r"\bCLIA\b|\bMA120\b|\bB7\b",
    "invalid_data": r"missing information|invalid data|lacks information|billing error|\bCO-16\b",
    "bundled": r"bundl\w*|included in (?:the )?(?:payment|allowance)|\bCO-97\b",
    "benefits_exhausted": r"benefits? (?:maximum|exhausted|limit)|\b(?:CO|PR)-119\b",
    "reporting_only": r"reporting[- ]only|quality (?:reporting|data) code|\bCO-246\b",
}
DENIAL_CTX = re.compile(r"\b(denied|denial|rejected|disallowed|reason code|not paid|non-?payment|deni\w+)\b", re.I)
CLINICAL_NECESSITY = re.compile(r"\b(?:is|was|were|are|be)\s+(?:clearly\s+|fully\s+|entirely\s+)?medically necessary|"
                                r"medical necessity (?:is|was|has been)\s+(?:clearly\s+)?(?:documented|established|supported|met|shown)|"
                                r"necessary (?:for|to) (?:treat|diagnose|manage|evaluate)", re.I)
NO_OTHER_INS = re.compile(r"no other (?:health )?(?:insurance|coverage|payer|insurer)|medicare (?:is|was|remains) (?:the |his |her |their )?primary|"
                          r"medicare (?:is|was|remains|should be) (?:therefore |still |actually |clearly )?(?:the )?(?:patient'?s |his |her |their )?primary|no primary (?:payer|insurance|insurer)(?! amount)|not covered by (?:any )?other|sole (?:payer|insurer)|"
                          r"does not have (?:any )?other (?:insurance|coverage)", re.I)
ONCE = re.compile(r"\b(?:only|just) (?:billed|submitted|performed|provided|rendered) once|\bbilled only once|\bsubmitted only once|"
                  r"\bonly once\b|not a duplicate|no other claim|no duplicate|was not previously (?:billed|submitted|paid)|"
                  r"never (?:billed|submitted|paid) before|first and only|no other line|\bthe only \w+(?: \w+)? (?:billed|submitted)|"
                  r"\bno other \w+(?: \w+)? (?:was|were|has been) (?:billed|submitted)", re.I)
DISTINCT = re.compile(r"\b(?:separate|distinct)\b(?: and (?:separate|distinct))? (?:service|procedure|encounter|visit)", re.I)
NOT_PAID = re.compile(r"no payment (?:was|has been) (?:made|received|issued)|was not paid|were not paid|nothing was paid|"
                      r"paid \$0|received no payment|remains unpaid|unpaid", re.I)

NEEDS = [
    ("clinical documentation", r"\bchart\b|progress notes?|medical records?|clinical notes?|operative report|"
     r"\bdocumented\b(?! on the (?:claim|line))|documentation|\bresults?\b|\blog\b|"
     r"\b(?:interpretation|operative|pathology|radiology|lab|progress|consult\w*) reports?\b|\breports? (?:is|are|was|were) (?:enclosed|attached|included)|"
     r"physician'?s order|\bordered\b|referral|signed order"),
    ("clinical history", r"symptom\w*|history of|\bfailed\b|conservative|diagnosed with|presented with|complain\w*|"
     r"\bpain\b|treatment plan|\bsevere\b|\bacute\b|\bchronic\b|worsen\w*|exacerbat\w*|shortness of breath|"
     r"blood pressure|follow-?up|at risk|\brisk of\b|deteriorat\w*|\bstable\b|unstable"),
    ("a prior authorization record", r"prior auth\w*|pre-?auth\w*|authorization (?:number|was obtained|on file)|precertif\w*|pre-?approv\w*"),
    ("a signed ABN", r"\bABN\b|advance beneficiary notice|waiver of liability"),
    ("units, modifiers or time, which this claim file doesn't carry", r"\b(?:\d+|first|second|third|another|additional|extra|one|two|three)\s+units?\b|\bunits? of service\b|\bmodifier\b|\b\d+\s+minutes\b|"
     r"\bunits? of service\b"),
    ("a call or correspondence record", r"\bcalled\b|\bspoke\b|\bphone\b|telephone|representative|reference number|"
     r"\btold (?:us|me)\b|\badvised\b|\bconfirmed (?:by|with)\b"),
    ("the attachment itself", r"\benclosed\b|\battached\b|attachment|please find|\bincluded for\b|for your review|\bon file\b|copy of"),
    ("patient demographics, which this claim file doesn't carry", r"date of birth|\bDOB\b|\bborn\b|years? old|\baged? \d"),
    ("a corrected claim, which this file can't show", r"resubmit\w*|corrected claim|corrected the claim"),
    ("a provider or patient name, which this claim file doesn't carry", r"\b(?:Dr|Mr|Mrs|Ms)\.? [A-Z][a-z]+"),
    ("filing dates, which this claim file doesn't carry", r"\btimely\b|within the \d+|\bdays? of (?:the|receipt)|"
     r"appeal (?:window|deadline)|\bfiled (?:on|within)\b|\bsubmitted on\b"),
    ("provider credentials", r"board[- ]certified|\blicensed\b|credential\w*|certificate|accredit\w*"),
    ("a person to judge it; the claim can't show a denial was wrong", r"\bin error\b|incorrectly|erroneous\w*|wrongly|mistakenly|"
     r"should (?:not )?have been (?:paid|denied|allowed|covered)|should be (?:paid|covered|allowed)"),
    ("a coverage judgment; a code on the claim can't show it supports the service",
     r"\bsupports? (?:the|this|that) (?:service|procedure|test|injection|visit|claim|line)\b|\bjustif(?:y|ies|ied)\b"),
    ("a policy citation check", r"\bLCD\b|\bNCD\b|coverage determination|\bpolicy\b|guideline\w*|(?:processing|policy|benefit) manual|manual (?:section|chapter)|"
     r"per medicare|medicare covers|is a covered (?:service|benefit)"),
    ("place of service, which this claim file doesn't carry", r"place of service|\bPOS\b|\binpatient\b|\boutpatient\b|"
     r"emergency (?:room|department)|\bin the office\b|skilled nursing"),
]
NEEDS = [(n, re.compile(p, re.I)) for n, p in NEEDS]
NON_DOS_CTX = re.compile(r"\b(dated|received|notice|remittance|remit|EOB|MSN|letter|signed|filed|submitted|called|spoke|"
                         r"birth|born|issued|mailed|sent|postmarked|appeal)\b", re.I)
REASONING = re.compile(r"\b(?:because|due to|in order to|so that|which is why|to (?:monitor|evaluate|rule out|assess|treat|check|confirm))\b", re.I)
CLAIM_DATED = re.compile(r"\bclaim\b[^.]{0,60}\bdated\b", re.I)
DOS_CTX = re.compile(r"\b(service|services|DOS|visit|seen|performed|rendered|provided|treated|encounter|procedure|test)\b", re.I)


# Words a sentence may use without needing evidence: claim vocabulary, appeal boilerplate, function words.
# Anything else left over (after facts and code descriptions are taken out) is content the claim can't back.
VOCAB = set("""
a an the and or but of to for in on at by with from as is are was were be been being has have had do does did
this that these those it its we our us you your i my me he she his her they their them who whom which what
also any all each both same other another only just not no nor so than then there here such very more most
will would should could may might can must shall please kindly thank thanks you sincerely regards respectfully
best dear sir madam hello hi re subject unit department contractor reviewer reviewers concern team office
claim claims line lines cpt hcpcs icd code codes diagnosis diagnoses dx date dates service services dos
denied denial denials deny denying denies paid pay payment payments allowed allowance amount amounts medicare
patient patients beneficiary npi provider rendering tax tin id number letter request requests requesting
requested reconsider reconsideration redetermination appeal appealing appeals accept process processed reprocess
reprocessing review reviewed decision writing write reverse regarding help convenience earliest appreciate look
forward favorable reason given insurance primary payer payers secondary duplicate non covered coverage necessity
medical medically necessary unnecessary lack missing information record records show shows showed update
coordination benefits listed carries carry included include includes billed submitted performed provided
rendered matching match visit visits partially fully full partial received made issued correctly paid
even though although already itself still however therefore thus while when after before since once
because ask asks asked reprocessed processing day days one two three first second done behalf practice submitting
""".split())
WORD = re.compile(r"[A-Za-z][A-Za-z'-]+")


def _leftover(scrub: str, code_spans: list[tuple[int, int]]) -> list[str]:
    toks = [(m.start(), m.group(0).lower().strip("'-")) for m in WORD.finditer(scrub)]
    near = set()
    for a, b in code_spans:  # up to 5 words either side of a procedure code are its description
        before = [i for i, (pos, _) in enumerate(toks) if pos < a][-5:]
        after = [i for i, (pos, _) in enumerate(toks) if pos >= b][:5]
        near.update(before + after)
    return [w for i, (_, w) in enumerate(toks) if i not in near and len(w) > 2 and w not in VOCAB
            and not w.endswith("'s") and w.rstrip("s") not in VOCAB]


# ---------------------------------------------------------------- sentence splitting

ABBR = re.compile(r"\b(Dr|Mr|Mrs|Ms|No|St|Inc|Jr|Sr|e\.g|i\.e|vs|approx|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.$", re.I)


def split_sentences(text: str) -> list[str]:
    out = []
    for para in re.split(r"\n\s*\n|\n(?=\s*(?:Re:|RE:|Subject:|Dear|Sincerely|Regards|Thank you|To whom))", text):
        para = " ".join(l.strip() for l in para.strip().splitlines() if l.strip())
        if not para:
            continue
        buf = ""
        for piece in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])", para):
            buf = (buf + " " + piece).strip() if buf else piece
            if ABBR.search(buf):
                continue
            out.append(buf)
            buf = ""
        if buf:
            out.append(buf)
    return out


# ---------------------------------------------------------------- checking

def _parse_date(m: re.Match, kind: str) -> date | None:
    try:
        if kind == "ymd":
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if kind == "mdy":
            y = int(m.group(3))
            y = y + 2000 if y < 100 else y
            return date(y, int(m.group(1)), int(m.group(2)))
        if kind == "Mdy":
            return datetime.strptime(f"{m.group(1)[:3]} {m.group(2)} {m.group(3)}", "%b %d %Y").date()
        return datetime.strptime(f"{m.group(2)[:3]} {m.group(1)} {m.group(3)}", "%b %d %Y").date()
    except ValueError:
        return None


def _window(s: str, start: int, words: int = 6) -> str:
    return " ".join(s[:start].split()[-words:])


def check_sentence(s: str, rec: Record) -> list[Finding]:
    f: list[Finding] = []
    scrub = s  # facts already read are blanked out so later patterns don't read them again

    def blank(a: int, b: int) -> None:
        nonlocal scrub
        scrub = scrub[:a] + " " * (b - a) + scrub[b:]

    # dates
    for rx, kind in DATE_RES:
        for m in rx.finditer(scrub):
            d = _parse_date(m, kind)
            blank(*m.span())
            if d is None:
                f.append(Finding("date", m.group(0), "CONTRADICTED", "not a real calendar date"))
                continue
            w = _window(s, m.start())
            claim_dated = CLAIM_DATED.search(s[:m.start()]) and not re.search(r"notice|letter|remit|EOB|MSN", w, re.I)
            if NON_DOS_CTX.search(w) and not DOS_CTX.search(w) and not claim_dated:
                f.append(Finding("date", m.group(0), "UNSUPPORTED", "this date isn't a date of service, and the claim file only holds service dates"))
            elif rec.from_dt <= d <= rec.thru_dt:
                f.append(Finding("date", m.group(0), "SUPPORTED", f"date of service {rec.from_dt}" + (f" to {rec.thru_dt}" if rec.thru_dt != rec.from_dt else "")))
            else:
                f.append(Finding("date", m.group(0), "CONTRADICTED", f"the claim's date of service is {rec.from_dt}" + (f" to {rec.thru_dt}" if rec.thru_dt != rec.from_dt else "")))

    # money
    for m in MONEY.finditer(scrub):
        amt = Decimal(m.group(1).replace(",", "") + "." + (m.group(2) or "00"))
        w = _window(s, m.start(), 5)
        blank(*m.span())
        if re.search(r"\b(billed|charges?|charged|submitted|fee)\b", w, re.I):
            f.append(Finding("amount", m.group(0), "UNSUPPORTED", "billed charges aren't in this claim file"))
        elif re.search(r"\b(expected|expect|owed|owe|rate|should|schedule|entitled)\b", w, re.I) and amt not in rec.amounts:
            f.append(Finding("amount", m.group(0), "UNSUPPORTED", "an expected or contracted amount isn't in the claim; it needs the fee schedule"))
        elif amt in rec.amounts:
            f.append(Finding("amount", m.group(0), "SUPPORTED", "matches an amount on the claim"))
        else:
            f.append(Finding("amount", m.group(0), "CONTRADICTED", "no allowed, paid, deductible, coinsurance or primary payer amount on this claim (or their totals) is " + m.group(0)))

    # identifiers
    for m in CLAIM_ID.finditer(scrub):
        blank(*m.span())
        ok = m.group(0) == rec.clm_id
        f.append(Finding("claim id", m.group(0), "SUPPORTED" if ok else "CONTRADICTED", "this claim" if ok else f"this claim is {rec.clm_id}"))
    for m in CLAIM_REF.finditer(scrub):
        tok = m.group(1)
        if any(c.isdigit() for c in tok):
            blank(*m.span(1))
            f.append(Finding("claim id", tok, "CONTRADICTED", f"this claim is {rec.clm_id}"))
    for m in BENE.finditer(scrub):
        blank(*m.span())
        ok = m.group(0) == rec.bene
        f.append(Finding("beneficiary", m.group(0), "SUPPORTED" if ok else "CONTRADICTED", "this patient" if ok else f"the claim's beneficiary id is {rec.bene}"))
    for m in BENE_REF.finditer(scrub):
        tok = m.group(1)
        if any(c.isdigit() for c in tok):
            blank(*m.span(1))
            f.append(Finding("beneficiary", tok, "UNSUPPORTED", "the synthetic file only carries its own beneficiary id, not an MBI or member id"))
    for m in TIN.finditer(scrub):
        tok = m.group(1).replace("-", "")
        blank(*m.span())
        ok = tok in rec.tin
        f.append(Finding("tax id", m.group(1), "SUPPORTED" if ok else "CONTRADICTED", "a TIN on the claim" if ok else "not a TIN on this claim"))
    for m in NPI.finditer(scrub):
        tok = m.group(1) or m.group(2)
        blank(*m.span())
        ok = tok in rec.npi
        f.append(Finding("npi", tok, "SUPPORTED" if ok else "CONTRADICTED", "an NPI on the claim" if ok else "not an NPI on this claim"))
    for m in PRCSG_REF.finditer(scrub):
        codes_on_claim = {l["prcsg"] for l in rec.ev["lines"] if l["prcsg"]}
        blank(*m.span())
        ok = m.group(1) in codes_on_claim and (not m.group(2) or m.group(2) == codes.PRCSG.get(m.group(1)))
        f.append(Finding("processing code", m.group(0), "SUPPORTED" if ok else "CONTRADICTED",
                         "matches the claim" if ok else f"processing codes on the claim: {', '.join(sorted(codes_on_claim))}"))
    for m in LINE_REF.finditer(scrub):
        n = int(m.group(1))
        blank(*m.span())
        ok = n in rec.line_nums
        f.append(Finding("line", m.group(0), "SUPPORTED" if ok else "CONTRADICTED", "a line on the claim" if ok else f"the claim has lines {sorted(rec.line_nums)}"))

    # procedure and diagnosis codes
    proc_spans: list[tuple[int, int]] = []
    for m in CODE.finditer(scrub):
        tok = m.group(1)
        w = _window(s, m.start(), 8)
        is_dx_ctx, is_proc_ctx = bool(DX_CTX.search(w)), bool(PROC_CTX.search(w))
        looks_proc = bool(re.fullmatch(r"[A-V]\d{4}|\d{4}[0-9A-Z]", tok))
        if is_dx_ctx and (not is_proc_ctx or DX_CTX.search(" ".join(w.split()[-3:]))):
            ok = _norm_dx(tok) in rec.dx
            f.append(Finding("diagnosis", tok, "SUPPORTED" if ok else "CONTRADICTED", "on the claim" if ok else f"claim diagnoses are {', '.join(sorted(rec.dx))}"))
        elif looks_proc:
            proc_spans.append(m.span())
            if tok in rec.hcpcs:
                f.append(Finding("procedure", tok, "SUPPORTED", "on the claim"))
            elif _norm_dx(tok) in rec.dx and not is_proc_ctx:
                f.append(Finding("diagnosis", tok, "SUPPORTED", "on the claim"))
            else:
                f.append(Finding("procedure", tok, "CONTRADICTED", f"claim HCPCS codes are {', '.join(sorted(rec.hcpcs))}"))
        else:
            continue
        blank(*m.span())

    # denial reason
    reason_spans = []
    if DENIAL_CTX.search(s):
        for cause, pat in REASONS.items():
            for m in re.finditer(pat, s, re.I):
                if cause == "medical_necessity" and CLINICAL_NECESSITY.search(s[max(0, m.start() - 12):m.end() + 3]):
                    continue
                reason_spans.append((m.span(), cause, m.group(0)))
        named = {c for _, c, _ in reason_spans}
        # a sentence about one other line ("Line 2 was denied as ...") is checked against that line; a line named
        # after the verb ("denied as a duplicate of line 3") is the object, not the subject
        verb_at = DENIAL_CTX.search(s).start()
        refs = {int(m.group(1)) for m in LINE_REF.finditer(s) if m.start() < verb_at} & rec.line_nums
        ln = rec.line(next(iter(refs))) if len(refs) == 1 else rec.target
        for cause in named:
            text = next(t for _, c, t in reason_spans if c == cause)
            if ln["cause"] is None:
                f.append(Finding("denial reason", text, "CONTRADICTED", f"the record shows {rec.cause_label(ln)}"))
            elif ln["cause"] in ("other_unknown", "denied_unspecified", "not_in_codebook", "physician_ownership", "carc_other") or \
                    (ln["cause"] == "reporting_only" and codes.cause_for(ln["prcsg"]) in ("other_unknown", "denied_unspecified", "not_in_codebook")):
                f.append(Finding("denial reason", text, "UNSUPPORTED", f"record: {rec.cause_label(ln)}; the claim file doesn't say why"))
            elif cause == ln["cause"] or (ln.get("cause_source") != "remit" and cause == codes.cause_for(ln["prcsg"])):
                f.append(Finding("denial reason", text, "SUPPORTED", f"record: {rec.cause_label(ln)}"))
            else:
                f.append(Finding("denial reason", text, "CONTRADICTED", f"record: {rec.cause_label(ln)}"))

    # assertions the record can check
    if NO_OTHER_INS.search(s):
        m = NO_OTHER_INS.search(s)
        if rec.has_primary:
            f.append(Finding("other insurance", m.group(0), "CONTRADICTED", "the claim shows another payer (primary payer amount or an MSP code)"))
        else:
            f.append(Finding("other insurance", m.group(0), "SUPPORTED", "no primary payer amount or MSP code on the claim"))
    if ONCE.search(s):
        m = ONCE.search(s)
        if rec.twins:
            f.append(Finding("billed once", m.group(0), "CONTRADICTED", "same patient, HCPCS and date also on " + "; ".join(rec.twins[:3])))
        else:
            f.append(Finding("billed once", m.group(0), "SUPPORTED", "no other line for this HCPCS, patient and date in the loaded claims"))
    if DISTINCT.search(s):
        m = DISTINCT.search(s)
        f.append(Finding("distinct service", m.group(0), "UNSUPPORTED", "needs documentation that it was a separate service"
                         + (" (the record has the same code on " + "; ".join(rec.twins[:2]) + ")" if rec.twins else "")))
    if NOT_PAID.search(s):
        m = NOT_PAID.search(s)
        refs = {int(x) for x in LINE_REF.findall(s)} & rec.line_nums
        ln = rec.line(next(iter(refs))) if len(refs) == 1 else rec.target
        paid = ln["paid"] or 0
        if paid == 0:
            f.append(Finding("payment", m.group(0), "SUPPORTED", f"line {ln['line_num']} paid $0"))
        else:
            f.append(Finding("payment", m.group(0), "CONTRADICTED", f"line {ln['line_num']} shows ${paid:.2f} paid"))

    # statements the claim file can't show
    cn = CLINICAL_NECESSITY.search(s)
    if cn:
        f.append(Finding("needs", cn.group(0), "UNSUPPORTED", "needs clinical documentation; a claim can't show medical necessity"))
    for need, rx in NEEDS:
        m = rx.search(s)
        if m and need == "clinical history" and re.fullmatch(r"diagnosed with|diagnosis of", m.group(0), re.I) \
                and any(x.kind == "diagnosis" and x.verdict == "SUPPORTED" for x in f) and not rx.search(s[m.end():]):
            continue  # "diagnosed with X, ICD-9 nnn" is backed by the diagnosis code on the claim
        if m and not any(a <= m.start() < b for (a, b), _, _ in reason_spans):
            f.append(Finding("needs", m.group(0), "UNSUPPORTED", f"needs {need}"))
    if REASONING.search(s) and not DENIAL_CTX.search(s) and not any(x.verdict == "UNSUPPORTED" for x in f):
        f.append(Finding("needs", REASONING.search(s).group(0), "UNSUPPORTED", "gives a clinical or operational reason the claim can't show"))
    if not any(x.verdict in ("UNSUPPORTED", "CONTRADICTED") for x in f):
        # blank the reason phrases too, then see what content is left that nothing above accounted for
        for (a, b), _, _ in reason_spans:
            blank(a, b)
        for rx in (NO_OTHER_INS, ONCE, NOT_PAID, DISTINCT):
            for m in rx.finditer(scrub):
                blank(*m.span())
        rest = _leftover(scrub, proc_spans)
        if len(rest) >= LEFTOVER_MIN:
            f.append(Finding("unchecked content", " ".join(rest[:6]), "UNSUPPORTED",
                             "says more than the claim record holds; a person should confirm these words"))
    return f


def check(letter: str, ev: dict, line: int | None = None) -> dict:
    rec = Record(ev, line)
    out = []
    for i, s in enumerate(split_sentences(letter), 1):
        fs = check_sentence(s, rec)
        v = max((x.verdict for x in fs), key=lambda k: ORDER[k], default="NO_FACTS")
        out.append(Sentence(i, s, v, fs))
    counts = {k: sum(1 for x in out if x.verdict == k) for k in ORDER}
    return {"clm_id": rec.clm_id, "line": rec.target["line_num"], "record": rec.cause_label(),
            "sentences": [asdict(x) | {"flagged": x.flagged} for x in out], "counts": counts,
            "flagged": sum(1 for x in out if x.flagged)}


# ---------------------------------------------------------------- a letter written only from the record

def draft(ev: dict, line: int | None = None) -> dict:
    rec = Record(ev, line)
    t = rec.target
    dos = rec.from_dt.isoformat()
    s = [f"Re: request for redetermination, claim {rec.clm_id}, line {t['line_num']}.",
         f"Beneficiary {rec.bene}, date of service {dos}.",
         f"Line {t['line_num']} for HCPCS {t['hcpcs']} was processed with code {t['prcsg']} ({codes.PRCSG.get(t['prcsg'], 'not in codebook')}).",
         ]
    if t["line_dx"]:
        s.append(f"The line points to ICD-9 diagnosis {icd9(t['line_dx'])}, which is also listed on the claim." if _norm_dx(t["line_dx"]) in {_norm_dx(d) for d in t["claim_dx"]}
                 else f"The line points to ICD-9 diagnosis {icd9(t['line_dx'])}.")
    attach: list[str] = []
    if rec.cause == "duplicate":
        if rec.twins:
            s.append("The same service for this patient on this date also appears on " + "; ".join(rec.twins[:2]) + ".")
            attach.append("a reason to send this at all: the same service appears again for this date, so this may be a true duplicate with nothing to recover")
        else:
            s.append(f"In the claims on file there is no other line for this patient, this HCPCS and {dos}.")
            attach.append("records showing this was a separate service (and the modifier that says so)")
    elif rec.cause == "medical_necessity":
        attach.append(f"clinical notes for {dos} supporting diagnosis {icd9(t['line_dx'])} for HCPCS {t['hcpcs']}")
    elif rec.cause == "other_payer":
        pp = max((Decimal(str(l["primary_payer_paid"] or 0)) for l in ev["lines"]), default=Decimal(0))
        s.append(f"The claim shows a primary payer amount of ${pp:.2f}.")
        attach.append("the primary payer's EOB, or proof that Medicare is primary for this date")
    elif rec.cause == "clia":
        attach.append("the lab's CLIA certificate number (corrected claim, not an appeal)")
    elif rec.cause == "reporting_only":
        attach.append("a reason to appeal at all: this is a reporting-only quality code, which isn't paid")
    elif rec.cause in ("non_covered", "benefits_exhausted", "bundled"):
        attach.append("a reason this line should be paid; the record points to a write-off or patient responsibility")
    else:
        attach.append("the 835 remit for this line, since the claim file doesn't say why it was denied")
    s.append("We ask that this line be reconsidered.")
    return {"clm_id": rec.clm_id, "line": t["line_num"], "letter": "\n".join(s), "attach_before_sending": attach}
