# dev: 54 sentences, 20 should be flagged

- flag recall: 100.0% (20/20), missed 0
- flag precision: 100.0%, false flags 0
- contradictions caught as contradictions: 5/6
- exact verdict (S/C/U/N) match: 98.1%

| letter | want | got | sentence | why |
|---|---|---|---|---|
| D1 | N | N | Dear Medicare Redetermination Unit, |  |
| D1 | S | S | We are writing to appeal the denial of claim 887723387430462 for services provided on January 24, 2009. | January 24, 2009: date of service 2009-01-24; 887723387430462: this claim |
| D1 | S | S | Line 4, CPT 97012 (mechanical traction), was denied as not medically necessary. | Line 4: a line on the claim; 97012: on the claim; medically necessary: record: medical necessity (code N) |
| D1 | U | U | The patient has a documented history of lumbar disc displacement with radiating pain that failed six weeks of conservative therapy. | documented: needs clinical documentation; history of: needs clinical history |
| D1 | U | U | The treating physician, NPI 4335644251, ordered traction as part of a structured treatment plan. | ordered: needs clinical documentation; treatment plan: needs clinical history |
| D1 | S | S | The line carries ICD-9 diagnosis 722.0. | 722.0: on the claim |
| D1 | U | U | Traction was billed at $85.00 for this date of service. | $85.00: billed charges aren't in this claim file (only allowed, paid, deductible, coinsurance, primary payer) |
| D1 | S | S | Medicare is the patient's primary insurance for this visit. | Medicare is the patient's primary: no primary payer amount or MSP code on the claim |
| D1 | U | U | Progress notes and the plan of care are enclosed. | Progress notes: needs clinical documentation; enclosed: needs the attachment itself |
| D1 | N | N | We respectfully request that you reverse the denial and reprocess the line for payment. |  |
| D1 | N | N | Sincerely, |  |
| D2 | N | N | To whom it may concern: |  |
| D2 | S | S | This letter requests reconsideration of claim 887023386214341 for beneficiary 003661BEC7CFF115. | 887023386214341: this claim; 003661BEC7CFF115: this patient |
| D2 | S | S | The office visit, CPT 99213, on 07/06/2010 was denied as a duplicate. | 07/06/2010: date of service 2010-07-06; 99213: on the claim; duplicate: record: duplicate line (code M) |
| D2 | C | C | This visit was billed only once and is not a duplicate of any other service. | billed only once: same patient, HCPCS and date also on claim 887023386214341 line 3 |
| D2 | U | U | The patient was seen for a separate problem later the same day, which is why modifier 25 should apply. | modifier: needs units, modifiers or time, which this claim file doesn't carry |
| D2 | S | S | The claim also included J1040, which was paid. | J1040: on the claim |
| D2 | S | S | The diagnosis on the claim was 286.9. | 286.9: on the claim |
| D2 | S | S | No payment was received for the denied line. | No payment was received: line 1 paid $0 |
| D2 | N | N | Please reprocess this line at your earliest convenience. |  |
| D2 | N | N | Thank you. |  |
| D3 | S | S | Re: appeal for claim 887093386611605, date of service August 7, 2010. | August 7, 2010: date of service 2010-08-07; 887093386611605: this claim |
| D3 | S | S | Line 1 for CPT 99213 was denied because Medicare records show another payer is primary. | Line 1: a line on the claim; 99213: on the claim; other payer: record: another payer is primary (MSP) (code T) |
| D3 | C | C | The patient has no other insurance and Medicare should be billed as primary. | no other insurance: the claim shows another payer (primary payer amount or an MSP code) |
| D3 | U | U | Our billing staff called the Medicare contact center and a representative confirmed the coverage on file was out of date. | called: needs a call or correspondence record; on file: needs the attachment itself |
| D3 | S | S | The patient's hypertension, ICD-9 401.9, was managed at this visit. | 401.9: on the claim |
| D3 | S | S | A lab panel, CPT 80053, was also performed and paid. | 80053: on the claim |
| D3 | C | U **x** | We ask that line 1 be paid in full at the Medicare rate of $65.00. | $65.00: an expected or contracted amount isn't in the claim; it needs the fee schedule |
| D3 | N | N | Best regards, |  |
| D4 | N | N | Dear Reviewer, |  |
| D4 | S | S | Claim 887803387285359 included a thyroid test, CPT 84443, on 2/27/2009. | 2/27/2009: date of service 2009-02-27; 887803387285359: this claim; 84443: on the claim |
| D4 | S | S | The line was denied for a missing CLIA number. | CLIA: record: CLIA certification (code L) |
| D4 | U | U | Our laboratory holds a valid CLIA certificate, number 05D1234567. | certificate: needs provider credentials |
| D4 | U | U | The test was ordered to monitor the patient's thyroid function. | ordered: needs clinical documentation |
| D4 | C | C | The diagnosis code for the test was 244.9. | 244.9: claim diagnoses are 2724, 4019, 71590 |
| D4 | S | S | The rendering provider NPI is 1770846928 and our tax ID is 78-2542170. | 78-2542170: a TIN on the claim; 1770846928: an NPI on the claim |
| D4 | C | C | The comprehensive metabolic panel on line 1 was paid $42.00. | $42.00: no allowed, paid, deductible, coinsurance or primary payer amount on this claim (or their totals) is $42.00 |
| D4 | N | N | Please accept this corrected information and reprocess the claim. |  |
| D5 | S | S | We are requesting a redetermination for claim 887903388436991, line 4. | 887903388436991: this claim; line 4: a line on the claim |
| D5 | S | S | The lipid panel, CPT 80061, performed on March 4, 2008 was denied as a duplicate service. | March 4, 2008: date of service 2008-03-04; 80061: on the claim; duplicate: record: duplicate line (code M) |
| D5 | C | C | Our records show this test was not previously billed for this date. | was not previously billed: same patient, HCPCS and date also on claim 887903388436991 line 2 |
| D5 | U | U | The patient is diabetic, ICD-9 250.02, and lipid monitoring is required by clinical guidelines. | guidelines: needs a policy citation check |
| D5 | U | U | The test was repeated because the first specimen was hemolyzed. | because: gives a clinical or operational reason the claim can't show |
| D5 | S | S | Medicare paid $10.00 for the metabolic panel on this claim. | $10.00: matches an amount on the claim |
| D5 | N | N | We appreciate your review. |  |
| D6 | N | N | Dear Medicare Contractor, |  |
| D6 | S | S | We are appealing the denial of fundus photography, CPT 92250, on claim 887233389282840 dated 11/17/2009. | 11/17/2009: date of service 2009-11-17; 887233389282840: this claim; 92250: on the claim |
| D6 | S | S | The service was denied as non-covered. | non-covered: record: non-covered service (code C) |
| D6 | U | U | Fundus photography is a covered benefit for patients with glaucoma under Medicare policy. | is a covered benefit: needs a policy citation check |
| D6 | U | U | The patient's diagnosis of open-angle glaucoma, ICD-9 365.11, was documented at the visit. | documented: needs clinical documentation |
| D6 | U | U | An ABN was not required because the service is routinely covered. | ABN: needs a signed ABN |
| D6 | S | S | The eye exam on the same date, CPT 92012, was allowed at $70.00. | $70.00: matches an amount on the claim; 92012: on the claim |
| D6 | U | U | The drug on line 2, J9035, was also denied in error. | in error: needs a person to judge it; the claim can't show a denial was wrong |
| D6 | N | N | Please reconsider this decision. |  |
