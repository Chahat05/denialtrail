# held-out 2: 52 sentences, 15 should be flagged

- flag recall: 100.0% (15/15), missed 0
- flag precision: 93.8%, false flags 1
- contradictions caught as contradictions: 2/2
- exact verdict (S/C/U/N) match: 90.4%

| letter | want | got | sentence | why |
|---|---|---|---|---|
| G1 | N | N | Dear Claims Review Team, |  |
| G1 | S | S | We are requesting review of claim 887783386726150, line 2, for date of service 09/19/2009. | 09/19/2009: date of service 2009-09-19; 887783386726150: this claim; line 2: a line on the claim |
| G1 | S | S | The arthrocentesis, CPT 20610, was denied for an invalid CLIA certification number. | 20610: on the claim; CLIA: record: line 2: CLIA certification (code L) |
| G1 | U | U | This procedure is not a laboratory test and does not require CLIA certification. | procedure laboratory test require clia certification: says more than the claim record holds; a person should confirm these words |
| G1 | S | S | The patient was also seen for a CT of the cervical spine, CPT 72125, which Medicare allowed at $100.00. | $100.00: matches an amount on the claim; 72125: on the claim |
| G1 | U | U | The injection was administered to the left knee under ultrasound guidance. | injection administered left knee under ultrasound: says more than the claim record holds; a person should confirm these words |
| G1 | C | C | Diagnosis code 715.16 supports the injection. | 715.16: claim diagnoses are 185, 1985, V0481, V725 |
| G1 | N | S **x** | Please correct the processing and pay line 2. | line 2: a line on the claim |
| G1 | N | N | Regards, |  |
| G2 | N | N | To whom it may concern, |  |
| G2 | S | S | Claim 887593387540399 includes lumbar spine x-rays (CPT 72100) taken on February 15, 2009. | February 15, 2009: date of service 2009-02-15; 887593387540399: this claim; 72100: on the claim |
| G2 | S | U **x** | The x-ray line was denied because Blue Cross Blue Shield was listed as the primary payer. | x-ray blue cross blue shield: says more than the claim record holds; a person should confirm these words |
| G2 | U | C **x** | The patient's Blue Cross coverage terminated on December 31, 2008. | December 31, 2008: the claim's date of service is 2009-02-15 |
| G2 | C | C | Medicare is therefore the primary insurer for this service. | Medicare is therefore the primary: the claim shows another payer (primary payer amount or an MSP code) |
| G2 | S | S | The nerve conduction study, CPT 95925, was paid $100.00 on the same claim. | $100.00: matches an amount on the claim; 95925: on the claim |
| G2 | S | S | Manual therapy on line 1 was paid $180.00. | $180.00: matches an amount on the claim; line 1: a line on the claim |
| G2 | N | N | We ask that the x-ray line be reprocessed with Medicare as primary. |  |
| G2 | N | N | Thank you for your prompt attention. |  |
| G3 | N | N | Hi, |  |
| G3 | S | S | This is about claim 887383386276081 from July 13, 2009. | July 13, 2009: date of service 2009-07-13; 887383386276081: this claim |
| G3 | S | S | The venipuncture on line 2 (CPT 36415) was rejected as a duplicate. | line 2: a line on the claim; 36415: on the claim; duplicate: record: line 2: duplicate line (code M) |
| G3 | S | S | Only one blood draw was done that day, and it was submitted only once. | submitted only once: no other line for this HCPCS, patient and date in the loaded claims |
| G3 | S | S | The lipid panel billed on line 1 was paid $20.00. | $20.00: matches an amount on the claim; line 1: a line on the claim |
| G3 | U | U | The patient's hypothyroidism, ICD-9 244.0, requires lipid monitoring every six months. | hypothyroidism requires lipid monitoring every six: says more than the claim record holds; a person should confirm these words |
| G3 | U | U | Our phlebotomist documented the single draw in the lab log. | documented: needs clinical documentation |
| G3 | N | S **x** | Please pay line 2. | line 2: a line on the claim |
| G4 | N | N | Dear Medicare Appeals, |  |
| G4 | S | S | We disagree with the medical necessity denial on claim 887643389458389. | 887643389458389: this claim; medical necessity: record: line 5: medical necessity (code N) |
| G4 | S | S | The services were provided from May 28 to May 30, 2010. | May 30, 2010: date of service 2010-05-28 to 2010-05-30 |
| G4 | U | U | Line 5, CPT 51797, was a urodynamic test ordered for urinary retention. | ordered: needs clinical documentation |
| G4 | S | S | The patient's diagnosis of nausea with vomiting, ICD-9 787.01, is on the claim. | 787.01: on the claim |
| G4 | U | U | The urologist reviewed the results with the patient on May 29, 2010. | results: needs clinical documentation |
| G4 | S | S | The office visit on line 1 was allowed at $60.00 with a $60.00 deductible. | $60.00: matches an amount on the claim; $60.00: matches an amount on the claim; line 1: a line on the claim |
| G4 | S | N **x** | Medicare has no record of other insurance for this patient. |  |
| G4 | N | N | Please reconsider. |  |
| G5 | S | S | RE: Denied line on claim 887893388710305 | 887893388710305: this claim |
| G5 | S | S | Code 3044F was billed on February 6, 2010 and denied as non-covered. | February 6, 2010: date of service 2010-02-06; 3044F: on the claim; non-covered: record: line 2: reporting-only quality code (code C) |
| G5 | U | U | 3044F is a quality reporting code and should not have been denied. | should not have been denied: needs a person to judge it; the claim can't show a denial was wrong |
| G5 | U | U | It reports that the patient's most recent hemoglobin A1c was below 7 percent. | reports recent hemoglobin below percent: says more than the claim record holds; a person should confirm these words |
| G5 | S | S | The TSH test on line 1, CPT 84443, was allowed at $110.00. | $110.00: matches an amount on the claim; line 1: a line on the claim; 84443: on the claim |
| G5 | S | S | The patient was diagnosed with hypothyroidism, ICD-9 244.9. | 244.9: on the claim |
| G5 | U | U | We were told by a Medicare representative that this code is payable at $0.00. | representative: needs a call or correspondence record |
| G5 | N | N | Kindly reprocess the line. |  |
| G6 | N | N | Dear Reviewer, |  |
| G6 | S | S | Claim 887023386379471 for December 21, 2008 had two lines denied. | December 21, 2008: date of service 2008-12-21; 887023386379471: this claim |
| G6 | U | U | Line 2, code 4048F, was denied as bundled into the joint injection. | bundled: record: line 2: reporting-only quality code (code O); the claim file doesn't say why |
| G6 | S | S | The joint injection itself, CPT 20610, was paid $140.00. | $140.00: matches an amount on the claim; 20610: on the claim |
| G6 | U | U | Line 3 has no procedure code and appears to be a billing error on our side. | procedure appears billing error side: says more than the claim record holds; a person should confirm these words |
| G6 | S | S | The patient has osteoarthritis of the knee, ICD-9 715.16. | 715.16: on the claim |
| G6 | U | U | Our coder confirmed with the payer that 4048F should be paid separately. | confirmed with: needs a call or correspondence record; should be paid: needs a person to judge it; the claim can't show a denial was wrong |
| G6 | N | N | We would appreciate a corrected remittance. |  |
| G6 | N | N | Sincerely, |  |
