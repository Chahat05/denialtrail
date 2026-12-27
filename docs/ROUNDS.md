# Review rounds (2026-12-27)

Each round read denialtrail the way a revenue-cycle AI team would read it: a CEO who has worked denials by hand
and knows what a biller needs, and an ML engineer who has to trust it inside an agent loop. Questions: is the
number honest, would a biller act on this, would it hold up on real remits, what breaks, can I read the demo.
A round counts only if it changed behaviour or what a reader understands. Stop rule: two rounds in a row with
nothing meaningful, or 10 rounds.

Before these rounds the appeal checker went through three freeze / new letters / run once cycles. Those first
runs are the honest numbers (flag recall 65.2%, then 80.0%, then 92.9% on letters it had never seen) and live in
`eval/REPORT.md`, with the freezes in `eval/FREEZE.md`.

| round | question asked | what it found | change |
|---|---|---|---|
| 1 | Can you read the GIF and is every "ok" really ok? | Long finding lines were cut off at the frame edge. "ICD-9 722.0 supports the service" passed as ok, but whether a diagnosis supports a service is a coverage judgment (LCD/NCD), not a claim fact. | Findings wrap; "supports the service" / "justifies" now UNSUPPORTED. |
| 2 | Practices work from 835 remits, not Medicare research files. Would this run on their data? | The root cause came only from the Medicare processing code, which no practice sees. | `denialtrail remit file.835` reads CLP/SVC/DTM/CAS/LQ. The remit CARC/RARC decides the cause for matching lines; a disagreement with the processing code is shown; contractual and patient-responsibility adjustments (CARC 45, 1, 2, 3) are not read as denials; RARC MA120 means CLIA. Synthetic example 835 and 4 tests. |
| 3 | Does "denied as X" get checked against the right line? | A sentence about another line ("Line 3 was denied as non-covered") was checked against the line the letter is about. Then "denied as a duplicate of line 3" picked line 3 as the subject. | Reason and payment checks use the line named before the verb; a line named after it is the object. Test added. |
| 4 | Would a biller trust the dollar totals and the worklist? | 723 of 3,394 denied lines in the sample (19.8% of the full file) are CPT II and G8xxx quality-reporting codes that are never paid. They inflated "denied dollars" and could reach the worklist. | New bucket "reporting-only quality code" (today's CARC 246) with no value, kept out of the estimate and the worklist. A letter that repeats the processing code's own reason still counts as supported. |
| 5 | Does it install clean, and is anything private in it? | Wheel built and installed in a fresh venv; load, why and check work from the wheel with the bundled data. No employer names, secrets or real patient data in the repo. | None. |
| 6 | Cold read of the draft, as the person who has to sign it. | The draft wrote ICD-9 as stored ("7220"); a reviewer reads 722.0. | Drafts write ICD-9 with the dot. Test added. |
| 7 | Inside an agent loop: draft, check, fix. | A draft for every root cause in the sample passes the checker with zero flags (already a test); the MCP tools are read-only and none sends anything; the server instructions say to fix or drop flagged sentences and never invent evidence. | None. |
| 8 | Final pass: numbers in the README against REPORT.md and the real output. | README transcripts regenerated from real output; every number in prose matches the output or REPORT.md. | None. |

Stopped after rounds 7 and 8 found nothing meaningful. 29 tests pass.

Open problems a reviewer should know about:

- The checker is patterns plus a leftover-words rule. The next new wording will find the next miss; the held-out
  first runs are the best guide to how often.
- The leftover-words rule costs precision (3 false flags in 17 on the last set, as the code stands now).
- SynPUF fields don't agree with each other (half the denial-coded lines carry money), so root-cause numbers are a
  statement about the synthetic file. Real remit data is the real test.
