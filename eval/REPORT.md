# denialtrail evaluation report

Synthetic data only (CMS DE-SynPUF). The letters are synthetic and were written by me. Not legal, billing or medical advice.

## What is measured

The appeal checker reads a letter about one denied claim line and gives each sentence a verdict:
SUPPORTED, CONTRADICTED (the claim record says otherwise), UNSUPPORTED (the record can't show it, so it needs
an attachment or a person) or NO_FACTS. A sentence that is CONTRADICTED or UNSUPPORTED is **flagged**.

The costly error is a **miss**: a false or unbacked sentence that goes out in an appeal with nothing flagging it.
A false flag costs a reviewer a few seconds. So the headline number is flag recall, with precision next to it.

Each set is six appeal letters written the way a model tends to draft them (polite, confident, mixing record
facts with clinical claims, attachments, policy and a few wrong facts), each about a real claim in the bundled
extract. Every sentence is labeled S, C, U or N by hand.

## Protocol: freeze, write new letters, run once, publish, then fix

The same person wrote the rules and the labels, which is the easy way to fool yourself. So before each held-out
set the checker was frozen (hashes in `eval/FREEZE.md`) and committed, then the new letters and labels were
written and committed, and only then was the checker run on them. That first run is kept unedited
(`eval/heldout*_first_run.md`). Fixes come after, so each set is clean exactly once.

| step | letters / sentences | flag recall, first run | flag precision, first run | contradictions caught |
|---|---|---|---|---|
| dev (rules written while reading these) | 6 / 54 | 85.0% (17/20) | 94.4% (1 false flag) | 6/6 |
| held-out 1 (after freeze 1) | 6 / 53 | **65.2% (15/23)** | 100% (0) | 4/4 |
| held-out 2 (after freeze 2) | 6 / 52 | **80.0% (12/15)** | 66.7% (6) | 1/2 |
| held-out 3 (after freeze 3) | 6 / 48 | **92.9% (13/14)** | 68.4% (6) | 3/4 |

Pooled over the three held-out first runs: flag recall 76.9% (40/52), precision 76.9% (40 of 52 flags right).

**What the first runs say.** Keyword rules alone did not travel: held-out 1 missed 8 of 23 sentences that
should have been flagged (a provider's name, "second unit", "the patient retired in 2007", a corrected claim,
"included for your review"). After that I added one structural rule: once the checkable facts, procedure-code
descriptions and ordinary claim vocabulary are taken out of a sentence, three or more content words left over
make it UNSUPPORTED. Recall on new letters went up (80.0%, then 92.9%) and precision went down (6 false flags on
each of the next two sets, mostly plain descriptions like "lumbar spine x-rays" or "seven lab tests"). That is the
trade I chose on purpose: a reviewer glancing at an extra flag is cheap, a false sentence in an appeal is not.

The miss on held-out 3 was a contradiction worded in a way no rule covered yet ("This was the only visit billed
for this patient on that date", when another claim had the same visit that day). It is fixed now, but the next
new wording will find the next gap. Sets this small (14 to 23 sentences that should be flagged) give rough numbers.

## Current behaviour (every set has now been seen and fixed)

These are fitted numbers. They show what the code does today, not how it will do on the next letter.

| set | flag recall | flag precision | detail |
|---|---|---|---|
| dev | 100% (20/20) | 100% | `eval/current_dev.md` |
| held-out 1 | 100% (23/23) | 95.8% (1 false flag) | `eval/current_heldout1.md` |
| held-out 2 | 100% (15/15) | 93.8% (1) | `eval/current_heldout2.md` |
| held-out 3 | 100% (14/14) | 82.4% (3) | `eval/current_heldout3.md` |

`tests/test_appeal.py` fails if any labeled flag is missed again.

## Known limits of the checker

- It reads facts with patterns. A sentence that states something false in words it has never seen, with no
  date, code, amount or id in it, can still pass. The leftover-words rule catches many of these, not all.
- It can't check a code's description ("CPT 92250, fundus photography") because CPT descriptors aren't in the
  data. Descriptions next to a code are allowed; a description on its own gets flagged.
- "Supported" means the claim file agrees. The claim file is synthetic and has no billed charges, units,
  modifiers, place of service, names or dates other than service dates, so anything about those is UNSUPPORTED.

## Root-cause grouping: what can and can't be checked

There is no ground truth for why a SynPUF line was denied: the file carries only the Medicare processing code.
So instead of an accuracy number, `denialtrail why` reports how often a second field agrees with the code.
On the full carrier sample 1A (4,694,502 lines, 2,370,667 claims, 49,278 patients):

| check | result |
|---|---|
| lines whose processing code says denied but allowed or paid is above $0 (real carrier files don't do this) | 313,017 of 626,796 denial-coded lines (49.9%) |
| lines coded allowed with $0 allowed | 682,354 |
| denied lines that are reporting-only quality codes (CPT II ####F, G8xxx), which are never paid | 61,983 of 313,779 (19.8%) |
| duplicates (code M) with a paid line for the same patient, HCPCS and date | 471 of 5,669 (8.3%) |
| MSP lines (another payer primary) where the claim shows a primary payer amount | 47 of 2,729 (1.7%) |
| CLIA denials on a lab HCPCS (80000-89999) | 436 of 1,111 (39.2%) |

Read these as a statement about the synthetic data: DE-SynPUF synthesizes fields separately, so they don't hang
together the way real claims do. denialtrail shows the disagreement and won't call a line denied unless the code
and the money agree. With real remits, the CARC on the 835 decides the cause (`denialtrail remit`).
