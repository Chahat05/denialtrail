# denialtrail

**Why were these claims denied, what do we do about each one, and does the appeal say anything the claim can't back up?**
denialtrail groups denied claim lines by root cause with the claim lines as evidence, writes an appeal only from
what the record holds, and checks any appeal letter (yours or a model's) sentence by sentence against the claim.

Deterministic. Runs on a laptop. No API keys. CLI plus an MCP server for agents. Synthetic CMS data only.

![demo](docs/demo.gif)

## The appeal check

A model-drafted appeal reads well and is easy to trust. This one has a wrong date of service, the wrong denial
reason, clinical claims the claim can't show, and a billed charge that isn't in the file:

```text
$ denialtrail check examples/appeal_887723387430462.txt --claim 887723387430462 --line 4
checking the letter against claim 887723387430462, line 4: medical necessity (code N)

   1              Dear Medicare Redetermination Unit,
   2 CONTRADICTED We are writing to appeal the denial of line 4 on claim 887723387430462 for mechanical traction
                  (CPT 97012) provided on 01/25/2009.
                  -> "01/25/2009": the claim's date of service is 2009-01-24
   3 CONTRADICTED The line was denied as a duplicate service.
                  -> "duplicate": record: line 4: medical necessity (code N)
   4 UNSUPPORTED  The patient has a documented history of lumbar disc displacement that failed six weeks of
                  conservative therapy, and traction is medically necessary to restore function.
                  -> "is medically necessary": needs clinical documentation; a claim can't show medical
                     necessity
                  -> "documented": needs clinical documentation
                  -> "history of": needs clinical history
   5 UNSUPPORTED  The diagnosis on the claim, ICD-9 722.0, supports the service.
                  -> "supports the service": needs a coverage judgment; a code on the claim can't show it
                     supports the service
   6 ok           The patient has no other insurance, and Medicare paid $20.00 for the massage therapy on line
                  5.
   7 UNSUPPORTED  Traction was billed at $85.00, and the progress notes are enclosed.
                  -> "$85.00": billed charges aren't in this claim file
                  -> "progress notes": needs clinical documentation
                  -> "enclosed": needs the attachment itself
   8 ok           We respectfully request that you reprocess line 4 for payment.
   9              Sincerely,

5 of 9 sentences need a fix before this goes out: 2 contradicted by the claim,
3 the claim can't back up. 2 match the record.
```

CONTRADICTED means the claim record says otherwise. UNSUPPORTED means the record can't show it, so it needs an
attachment or a person before it goes out. The exit code is 1 when anything is flagged, so it can sit in front of
whatever sends appeals.

On new letters it had never seen, run once after each rule freeze, it flagged 65.2%, then 80.0%, then 92.9% of
the sentences that needed a flag, with 0, 6 and 6 false flags. The method and every first run are in
[eval/REPORT.md](eval/REPORT.md).

## Denials by root cause

Real output on the bundled extract (500 synthetic patients from CMS DE-SynPUF carrier sample 1A). Nothing below is edited:

```text
$ denialtrail load
loaded 50,331 claim lines (25,159 claims, 500 patients, 2008-01-01 to 2010-12-31) from bundled extract: first 500 beneficiaries of CMS DE-SynPUF carrier sample 1A

$ denialtrail why
denialtrail: why were these claims denied?   25,159 claims, 500 patients, 2008-01-01 to 2010-12-31   [q1]
  source: bundled extract: first 500 beneficiaries of CMS DE-SynPUF carrier sample 1A

Line status, processing code vs allowed amount   [q2]
  allowed                                 36,340
  denied by code, $0 allowed and paid      3,394   <- grouped below
  conflict: code denied, money > $0        3,316   not counted as denials
  conflict: code allowed, $0 allowed       7,281   not counted either

Root causes of 3,394 denied lines   [q3]   est. value = median allowed for the same HCPCS [q5]
  root cause                          lines      est. $  likely CARC           next step            2nd field agrees
  non-covered service                 1,353     $34,205  CO-96 / PR-96         write off / patient  -
  'Other' (reason not in the data)    1,152     $28,390  unknown               unknown: pull remit  -
  reporting-only quality code           723           -  CO-246                nothing to recover   -
  duplicate line                         58      $1,310  OA-18                 appeal               9/58
  medical necessity                      55      $1,095  CO-50                 appeal               -
  another payer is primary (MSP)         33      $1,040  CO-22                 rebill other payer   1/33
  CLIA certification                     17        $435  CO-16 + MA120 (or B7) fix + resubmit       5/17
  benefits exhausted                      2         $70  PR-119                write off / patient  -
  bundled into another service            1           -  CO-97                 write off / patient  0/1
  likely CARC is a crosswalk from the Medicare processing code, not read from a remit

By next step (a duplicate with a paid twin counts as a write-off)   [q6]
  write off / patient      1,365 lines     $34,505
  unknown: pull remit      1,152 lines     $28,390
  nothing to recover         723 lines           -
  appeal                     104 lines      $2,175
  rebill other payer          33 lines      $1,040
  fix + resubmit              17 lines        $435

Work these first (appeal, fix or rebill; duplicates with a paid twin left out)   [q7]
  claim 887673386226619 line 1  2009-09-19  A0428  another payer is primary (MSP)  no line dx   est $100
  claim 887013387311717 line 1  2008-10-21  99222  medical necessity               dx 78651     est $70
  claim 887093386106667 line 1  2008-09-17  99253  another payer is primary (MSP)  no line dx   est $70
  claim 887463385517212 line 1  2010-05-13  99204  another payer is primary (MSP)  dx 55090     est $70
  claim 887473388918460 line 1  2009-06-01  99232  duplicate line                  dx 45340     est $70

careful: 3,316 lines carry a denial code but an allowed or paid amount above $0 [q8], most often code O (1,688).
  In real Medicare carrier files a denied line has $0 allowed (UMN RDSH guide). DE-SynPUF synthesizes
  fields separately, so they disagree here. denialtrail won't call those lines denials.

8 queries. See one: denialtrail sql q3
```

Every `[qN]` is one SQL statement, saved word for word: `denialtrail sql q3` prints it.

What it does with the data:

- **A line counts as denied only when the processing code and the money agree.** The CCW guidance keeps lines
  coded A, R or S as accepted; anything else is a denial code. In real Medicare carrier files a denied line has $0
  allowed. DE-SynPUF synthesizes each field on its own, so 3,316 lines here carry a denial code and money anyway.
  denialtrail names them and leaves them out instead of sending someone to appeal a line that was paid.
- **Reporting-only codes aren't money.** CPT Category II (`####F`) and G8xxx quality codes are sent to report
  quality data and are never paid (today's remits say CARC 246). They are 723 of the 3,394 denied lines here and
  19.8% on the full sample. denialtrail puts them in their own bucket with no value, so they don't swell the
  "denied dollars" or crowd the worklist.
- **Each cause gets a next step**: appeal, fix and resubmit, rebill another payer, write off, or "pull the remit"
  when the file doesn't say why (code O, "Other", is the biggest bucket here and in real data).
- **A second field checks the code where one exists**: a duplicate with a paid twin is a true duplicate with
  nothing to recover (9 of 58 here); an MSP denial should show a primary payer amount (1 of 33 does); a CLIA
  denial should be on a lab code (5 of 17 are). Medical necessity has no field that can check it, so it says "-".
- **Value is an estimate and says how**: the median allowed amount of allowed lines with the same HCPCS, only for
  codes with 20 or more of them. SynPUF rounds amounts to $10, so the dollars are small and coarse.
- **The worklist leaves out true duplicates** and puts the lines worth working first.

On the full carrier sample 1A (4.7M lines, 2.37M claims, 49,278 patients) the same command takes about 15 seconds
once loaded; the numbers are in [eval/REPORT.md](eval/REPORT.md).

## With a real remit, the 835 decides

Medicare research files carry a processing code, not the CARC/RARC a practice sees on its ERA. When you have the
835, load it and its CARC/RARC decides the cause for matching lines (claim id, HCPCS, service date). When the
remit and the processing code disagree, both are shown:

```text
$ denialtrail draft 887723387430462 --line 4
Re: request for redetermination, claim 887723387430462, line 4.
Beneficiary 0002F28CE057345B, date of service 2009-01-24.
Line 4 for HCPCS 97012 was processed with code N (Medically unnecessary).
The line points to ICD-9 diagnosis 722.0.
We ask that this line be reconsidered.

attach before sending (the claim can't supply these):
  - clinical notes for 2009-01-24 supporting diagnosis 722.0 for HCPCS 97012

$ denialtrail remit examples/remit_synthetic.835
read 5 service lines from examples/remit_synthetic.835: 5 match a loaded claim line, 4 are denials by CARC/RARC

$ denialtrail claim 887233389282840
claim 887233389282840   patient 002D423A942D9005   date of service 2009-11-17   [q1]
  claim diagnoses: 36552

  ln HCPCS  code status                       allowed    paid  deduct  coins  primary  line dx   NPI
  1  92012  A    allowed                       $70.00  $60.00  $60.00 $10.00    $0.00  36511     6585316279
  2  J9035  C    denied: non-covered servic     $0.00   $0.00   $0.00  $0.00    $0.00  36511     6585316279
  3  G8447  O    denied: reporting-only qua     $0.00   $0.00   $0.00  $0.00    $0.00  36511     6585316279
  4  92250  C    denied: medical necessity      $0.00   $0.00   $0.00  $0.00    $0.00  36511     6585316279
  line 2: C = Non-covered care; likely CO-96 / PR-96; next: patient responsibility only with a valid signed ABN, which the claim data can't show
  line 3: O = Other; likely CO-246; next: nothing to recover: CPT II (####F) and G8xxx codes report quality data and aren't paid
  line 4: 835 says CO-50 (processing code C = Non-covered care disagrees); next: appeal with the clinical notes that support the diagnosis on the line; the claim alone can't prove it
```

The 835 in `examples/` is synthetic (made up for these claim ids). The reader handles CLP, SVC, DTM*472, CAS and
LQ*HE; it ignores contractual and patient-responsibility adjustments (CARC 45, 1, 2, 3) when deciding why a line
was denied, and RARC MA120 means a CLIA problem whatever the CARC says.

## Quickstart

```bash
git clone https://github.com/Chahat05/denialtrail && cd denialtrail
pip install -e ".[mcp]"

denialtrail load                       # bundled 500-patient extract, offline
# or: denialtrail load --sample 1A     # full CMS carrier sample 1A, 113 MB zip, sha256-checked
denialtrail why
denialtrail claim 887723387430462
denialtrail check examples/appeal_887723387430462.txt --claim 887723387430462 --line 4
denialtrail draft 887723387430462 --line 4
denialtrail remit examples/remit_synthetic.835
denialtrail sql q3
```

## MCP server

```json
{
  "mcpServers": {
    "denialtrail": { "command": "denialtrail-mcp", "args": ["--home", "/path/to/.denialtrail"] }
  }
}
```

Tools, all read-only: `denial_summary`, `claim_evidence`, `draft_appeal`, `check_appeal`. The server instructions
tell an agent to check every letter before a person sends it, to fix or drop any flagged sentence, and never to
invent the evidence an UNSUPPORTED sentence needs. There is no tool that sends or submits anything.

## How the checker decides

- **Facts it reads and checks**: dates (several formats; a date that isn't a service date, like a remittance date,
  is UNSUPPORTED), dollar amounts (against allowed, paid, deductible, coinsurance, primary payer and their claim
  totals; billed charges and "expected" amounts aren't in the file), claim id, beneficiary id, NPI, TIN, line
  numbers, HCPCS/CPT codes, ICD-9 codes (with or without the dot), the processing code, the denial reason (against
  the remit CARC or the processing code), "no other insurance", "billed only once", "no payment was made".
- **Statements it knows a claim can't show**: clinical history and necessity, documents and attachments, orders,
  prior authorization, ABNs, units and modifiers, calls with the payer, policy citations, names, place of service,
  filing dates, "denied in error".
- **Leftover words**: after all of that, a sentence with three or more content words that nothing accounted for is
  UNSUPPORTED. This is the rule that moved recall on new letters, and the main source of false flags.
- **The draft** uses only record facts and lists what a person must attach. `tests/test_appeal.py` checks that a
  draft for every root cause in the sample passes the checker with zero flags.

## Tests

```bash
pip install -e ".[dev]" && pytest
```

29 tests: a hand-built claims file with a known answer (denied vs conflicting lines, a duplicate with a paid twin,
an MSP line with a primary payer amount, the $0-allowed line), every saved query re-run, the SQL crosswalk matching
the Python one for every code, the bundled sample's counts, the checker on dates, codes, amounts, reasons and
assertions, a clean draft for every root cause, no labeled flag missed on any eval set, the 835 reader (paid lines
with CO-45 are not denials, MA120 means CLIA, the remit wins and a disagreement is shown), the CLI exit codes, the
MCP tools and the stdio server end to end.

## Limits

- Synthetic data. DE-SynPUF is Medicare fee-for-service with one payer, made so fields don't link back to people,
  which also means they don't agree with each other the way real claims do. Per-payer patterns and real recovery
  rates can't be shown on it.
- The CARC column is a crosswalk from the Medicare processing code, not a remit value, unless an 835 was loaded.
- The checker is rules, not a model. It catches the kinds of mistakes it was built and tested on; see the
  held-out first runs for how it does on new wording.
- No CPT descriptors (they're licensed), so a code's description can't be checked.
- The value estimate ignores modifiers, place of service and payer contracts.

## Data and codes

- Claims: [CMS 2008-2010 Data Entrepreneurs' Synthetic Public Use File (DE-SynPUF)](https://www.cms.gov/data-research/statistics-trends-and-reports/medicare-claims-synthetic-public-use-files/cms-2008-2010-data-entrepreneurs-synthetic-public-use-file-de-synpuf),
  carrier claims sample 1A. A 500-patient extract is bundled (`src/denialtrail/data/`); the full file is downloaded
  and sha256-checked. US government work.
- Processing codes: [ResDAC code table for LINE_PRCSG_IND_CD](https://www.resdac.org/cms-data/variables/line-processing-indicator-code).
- Denied-line definition: [UMN Research Data Support Hub, Identifying Claim Denials in Medicare FFS files](https://rdsh.umn.edu/article/identifying-claim-denials-medicare-fee-service-research-identifiable-files).
- CARC/RARC: short paraphrases only; the official lists are at [x12.org](https://x12.org/codes/claim-adjustment-reason-codes).

This project is independent and not affiliated with CMS, X12 or any payer. No real patient data, no PHI.

`docs/demo.gif` is rendered from the real output of the commands in `docs/demo.sh` by `docs/make_gif.py`.

## License

MIT
