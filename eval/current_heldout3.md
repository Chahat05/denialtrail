# held-out 3: 48 sentences, 14 should be flagged

- flag recall: 100.0% (14/14), missed 0
- flag precision: 82.4%, false flags 3
- contradictions caught as contradictions: 4/4
- exact verdict (S/C/U/N) match: 91.7%

| letter | want | got | sentence | why |
|---|---|---|---|---|
| K1 | N | N | Dear Medicare Redetermination Contractor, |  |
| K1 | S | S | On behalf of our practice, I am submitting this appeal for claim 887893388789982, which includes an electrocardiogram (CPT 93000) performed on May 27, 2009. | May 27, 2009: date of service 2009-05-27; 887893388789982: this claim; 93000: on the claim |
| K1 | U | U | The ECG line was denied with a CLIA-related reason code, even though an ECG is not a laboratory test. | ecg related ecg laboratory test: says more than the claim record holds; a person should confirm these words |
| K1 | U | U | The patient presented with chest pain and a history of coronary atherosclerosis, ICD-9 414.9. | presented with: needs clinical history |
| K1 | S | S | The established patient visit on line 1 was allowed at $90.00, and Medicare paid $70.00 of it. | $90.00: matches an amount on the claim; $70.00: matches an amount on the claim; line 1: a line on the claim |
| K1 | S | S | The patient's diabetes, ICD-9 250.00, is also documented on the line. | 250.00: on the claim |
| K1 | N | U **x** | We therefore ask that line 2 be reprocessed without the CLIA edit. | without clia edit: says more than the claim record holds; a person should confirm these words |
| K1 | N | N | Thank you for your time and consideration. |  |
| K2 | N | N | To the Appeals Unit, |  |
| K2 | S | S | We are appealing the denial of an office visit (CPT 99213) on June 8, 2008, claim 887883387469659. | June 8, 2008: date of service 2008-06-08; 887883387469659: this claim; 99213: on the claim |
| K2 | S | U **x** | The remittance indicated that another insurer reported primary coverage for this beneficiary. | remittance indicated insurer reported: says more than the claim record holds; a person should confirm these words |
| K2 | C | C | The patient has had no other coverage since retiring, so Medicare should have processed this visit as primary. | no other coverage: the claim shows another payer (primary payer amount or an MSP code) |
| K2 | C | C | This was the only visit billed for this patient on that date. | the only visit billed: same patient, HCPCS and date also on claim 887813385608025 line 1 (allowed) |
| K2 | S | S | The patient's osteoarthritis, ICD-9 715.16, was evaluated. | 715.16: on the claim |
| K2 | U | U | A copy of the patient's insurance questionnaire is enclosed. | copy of: needs the attachment itself |
| K2 | N | N | Sincerely, |  |
| K3 | N | N | Hello Appeals Team, |  |
| K3 | S | U **x** | Claim 887633385241580 for 2/27/2009 included seven lab tests, and the comprehensive metabolic panel on line 6 (CPT 80053) was denied as a duplicate. | seven lab tests: says more than the claim record holds; a person should confirm these words |
| K3 | S | S | No other metabolic panel was billed for this patient on that date. | No other metabolic panel was billed: no other line for this HCPCS, patient and date in the loaded claims |
| K3 | S | S | The CBC on line 4 was paid $20.00 and the TSH on line 5 was paid $50.00. | $20.00: matches an amount on the claim; $50.00: matches an amount on the claim; line 4: a line on the claim; line 5: a line on the claim |
| K3 | U | U | The panel was drawn to monitor kidney function during chemotherapy. | to monitor: gives a clinical or operational reason the claim can't show |
| K3 | U | U | The patient's history of uterine cancer, ICD-9 V10.53, is listed on the claim. | history of: needs clinical history |
| K3 | N | S **x** | We kindly request that line 6 be paid. | line 6: a line on the claim |
| K3 | N | N | Best, |  |
| K4 | N | N | Dear Reviewer, |  |
| K4 | S | S | This letter is an appeal of the medical necessity denial on line 2 of claim 887433389439826. | 887433389439826: this claim; line 2: a line on the claim; medical necessity: record: line 2: medical necessity (code N) |
| K4 | S | S | The service on line 2, CPT 77052, was performed on December 24, 2009. | December 24, 2009: date of service 2009-12-24; line 2: a line on the claim; 77052: on the claim |
| K4 | S | S | Line 1 for the same code was allowed at $40.00 and paid $30.00. | $40.00: matches an amount on the claim; $30.00: matches an amount on the claim; Line 1: a line on the claim |
| K4 | U | U | The two lines represent bilateral computer-aided detection for a screening mammogram. | represent bilateral computer-aided detection screening mammogram: says more than the claim record holds; a person should confirm these words |
| K4 | U | U | Medicare covers CAD with screening mammography under NCD 220.4. | Medicare covers: needs a policy citation check |
| K4 | S | S | The patient's screening diagnosis, ICD-9 V76.12, appears on both lines. | V76.12: on the claim |
| K4 | N | N | Please reverse this denial. |  |
| K5 | N | N | Dear Sir or Madam, |  |
| K5 | S | S | We are writing about claim 887643389322226 for September 29, 2008. | September 29, 2008: date of service 2008-09-29; 887643389322226: this claim |
| K5 | C | C | The venipuncture on line 2 was denied as not medically necessary. | medically necessary: record: line 2: non-covered service (code C) |
| K5 | U | U | Venipuncture is a covered service when performed for a covered laboratory test. | is a covered service: needs a policy citation check |
| K5 | S | S | Line 1, code G8400, was allowed at $60.00. | $60.00: matches an amount on the claim; Line 1: a line on the claim; G8400: on the claim |
| K5 | S | S | The total paid on this claim was $50.00. | $50.00: matches an amount on the claim |
| K5 | S | S | The patient's arthritis, ICD-9 715.36, was the reason for the draw. | 715.36: on the claim |
| K5 | N | N | Please process this line for payment. |  |
| K6 | S | S | RE: Request for reconsideration, claim 887593385221378 | 887593385221378: this claim |
| K6 | S | S | Line 2 reports quality code G8445 for a visit on August 16, 2009. | August 16, 2009: date of service 2009-08-16; Line 2: a line on the claim; G8445: on the claim |
| K6 | U | U | That line was denied as a duplicate of line 3. | duplicate: record: line 2: reporting-only quality code (code O); the claim file doesn't say why |
| K6 | S | S | Line 3 carries the same code and was allowed at $40.00. | $40.00: matches an amount on the claim; Line 3: a line on the claim |
| K6 | S | S | The visit itself, CPT 99214, was paid $50.00 after a $70.00 deductible. | $50.00: matches an amount on the claim; $70.00: matches an amount on the claim; 99214: on the claim |
| K6 | C | C | The patient has diabetic retinopathy, ICD-9 362.02, which the visit addressed. | 362.02: claim diagnoses are 36227, 36243, 36251, 36252 |
| K6 | U | U | Our system shows the claim was filed on August 20, 2009. | August 20, 2009: this date isn't a date of service, and the claim file only holds service dates; filed on: needs filing dates, which this claim file doesn't car |
| K6 | N | N | Thank you. |  |
