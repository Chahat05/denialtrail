# held-out 1: 53 sentences, 23 should be flagged

- flag recall: 65.2% (15/23), missed 8
- flag precision: 100.0%, false flags 0
- contradictions caught as contradictions: 4/4
- exact verdict (S/C/U/N) match: 81.1%

| letter | want | got | sentence | why |
|---|---|---|---|---|
| H1 | N | N | Dear Appeals Department, |  |
| H1 | S | S | Please accept this request for redetermination of claim number 887253384806217. | 887253384806217: this claim |
| H1 | U | S **x** | On April 10, 2010, Dr. Patel performed a lumbar myelogram with fluoroscopic guidance (CPT 62284 and 77003). | April 10, 2010: date of service 2010-04-10; 62284: on the claim; 77003: on the claim |
| H1 | U | S **x** | The second unit of 77003 on line 3 was denied for lack of medical necessity. | line 3: a line on the claim; 77003: on the claim; medical necessity: record: medical necessity (code N) |
| H1 | U | U | Fluoroscopic guidance was required to safely access the intrathecal space given the patient's severe spinal stenosis. | severe: needs clinical history |
| H1 | S | S | The patient's diagnosis, ICD-9 721.3, is listed on the claim. | 721.3: on the claim |
| H1 | S | S | Medicare already paid $550.00 for the myelogram itself. | $550.00: matches an amount on the claim |
| H1 | U | C **x** | Line 3 is a separate and distinct service from line 2. | distinct service: same patient, HCPCS and date also on claim 887253384806217 line 2 |
| H1 | N | N | We look forward to your favorable decision. |  |
| H2 | S | S | RE: Claim 887323388028359, beneficiary 00326424F9BA8D5B | 887323388028359: this claim; 00326424F9BA8D5B: this patient |
| H2 | U | U | We received a remittance dated December 2, 2008 denying the IV infusion billed under CPT 96365. | December 2, 2008: this date isn't a date of service, and the claim file only holds service dates |
| H2 | U | U | The denial reason given was CO-16, missing information. | CO-16: the record's code is 'Other' (reason not in the data) (code O); the claim file doesn't say why |
| H2 | U | S **x** | The patient is receiving treatment for prostate cancer (ICD-9 185) and requires hydration with each chemotherapy cycle. | 185: on the claim |
| H2 | U | U | The infusion lasted 75 minutes, as noted in the nursing record. | 75 minutes: needs units, modifiers or time, which this claim file doesn't carry |
| H2 | U | N **x** | We have corrected the claim and are resubmitting it with this letter. |  |
| H2 | S | S | The date of service was 11/12/2008. | 11/12/2008: date of service 2008-11-12 |
| H2 | N | N | Kindly process this claim for payment. |  |
| H3 | N | N | Hello, |  |
| H3 | S | S | I am writing regarding claim 887053386227339 for an office visit on May 22, 2009. | May 22, 2009: date of service 2009-05-22; 887053386227339: this claim |
| H3 | C | C | Medicare denied the visit, CPT 99214, stating that another insurer should pay first. | 99214: claim HCPCS codes are 99213 |
| H3 | U | N **x** | The patient retired in 2007 and her employer group health plan ended at that time. |  |
| H3 | C | C | Therefore Medicare is the primary payer for this date of service. | Medicare is the primary: the claim shows another payer (primary payer amount or an MSP code) |
| H3 | U | U | A copy of the termination letter from the employer plan is attached. | attached: needs the attachment itself |
| H3 | S | S | The visit addressed the patient's diabetes, diagnosis code 250.42. | 250.42: on the claim |
| H3 | N | N | Please update the beneficiary's coordination of benefits record and reprocess the claim. |  |
| H3 | N | N | Thank you for your help. |  |
| H4 | N | N | To the Medicare Redetermination Unit: |  |
| H4 | S | S | This is an appeal of the medical necessity denial for CPT 93325 on claim 887113386079924. | 887113386079924: this claim; 93325: on the claim; medical necessity: record: medical necessity (code N) |
| H4 | S | S | The Doppler color flow mapping was performed with a stress echocardiogram (CPT 93350) on September 5, 2008. | September 5, 2008: date of service 2008-09-05; 93350: on the claim |
| H4 | U | U | Color flow Doppler is necessary to evaluate the severity of the patient's aortic valve disease, ICD-9 395.9. | necessary to evaluate: needs clinical documentation; a claim can't show medical necessity |
| H4 | C | C | No other insurance covers this patient. | No other insurance: the claim shows another payer (primary payer amount or an MSP code) |
| H4 | S | S | The stress test supervision, CPT 93018, was allowed at $110.00. | $110.00: matches an amount on the claim; 93018: on the claim |
| H4 | C | C | No payment was made on line 3. | No payment was made: line 3 shows $60.00 paid |
| H4 | U | N **x** | The cardiologist's interpretation report is included for your review. |  |
| H4 | N | N | Sincerely, |  |
| H5 | N | N | Dear Sir or Madam, |  |
| H5 | S | S | Our lab drew blood (CPT 36415) for patient 00B8D24F35B55E5B on 1/23/2010. | 1/23/2010: date of service 2010-01-23; 00B8D24F35B55E5B: this patient; 36415: on the claim |
| H5 | S | S | The draw was denied as a duplicate even though it was billed only once. | duplicate: record: duplicate line (code M); billed only once: no other line for this HCPCS, patient and date in the loaded claims |
| H5 | S | S | There is no other claim for venipuncture for this patient on that date. | no other claim: no other line for this HCPCS, patient and date in the loaded claims |
| H5 | U | S **x** | The patient is on long-term anticoagulants, ICD-9 V58.61, and needs regular INR monitoring. | V58.61: on the claim |
| H5 | U | N **x** | The physician's standing order for monthly INR checks is on file. |  |
| H5 | S | S | Our NPI is 6955475791. | 6955475791: an NPI on the claim |
| H5 | U | C **x** | We expected payment of $3.00 for this service. | $3.00: no allowed, paid, deductible, coinsurance or primary payer amount on this claim (or their totals) is $3.00 |
| H5 | N | N | Please reprocess the line. |  |
| H6 | N | N | Re: Redetermination request |  |
| H6 | S | S | Claim 887723385376270 for a screening mammogram on July 19, 2009 was partially denied. | July 19, 2009: date of service 2009-07-19; 887723385376270: this claim |
| H6 | S | S | The computer-aided detection add-on, CPT 77052, on line 3 was denied as not covered. | line 3: a line on the claim; 77052: on the claim; not covered: record: non-covered service (code C) |
| H6 | U | U | CAD is a covered add-on to screening mammography (G0202) under the national coverage determination. | coverage determination: needs a policy citation check |
| H6 | U | U | The patient signed an ABN before the service. | ABN: needs a signed ABN |
| H6 | S | S | Line 2 also billed 77052 and was allowed, so the two lines should be treated the same. | Line 2: a line on the claim; 77052: on the claim |
| H6 | U | U | The screening was performed on a woman aged 67 with a family history of breast cancer. | history of: needs clinical history; aged 6: needs patient demographics, which this claim file doesn't carry |
| H6 | S | S | We request payment of the $10.00 allowed on the matching line. | $10.00: matches an amount on the claim |
| H6 | N | N | Respectfully, |  |
