# Rule freezes

## Freeze 1 (before held-out set 1)

The checker rules were frozen at these hashes and committed before the held-out letters were written.
The held-out letters and their labels were then written and committed, and only after that was the
checker run on them. The first run is kept unedited in `eval/heldout1_first_run.md`.

```
849581e13a17398c0008c83e19fb3fdffd1543c36b0e28634dc18b4d9dabcf93  src/denialtrail/appeal.py
902800e58ea3801cfafd9673a32744c0725f214db33d214ebdbe7e4422f1ba32  src/denialtrail/codes.py
```

## Freeze 2 (before held-out set 2)

After held-out 1 (first run: flag recall 65.2%, 8 missed), the fixes were a few patterns (units, attachments
"included", resubmitting, provider names, expected amounts, "separate and distinct") and one structural rule:
a sentence whose leftover content words (after facts, code descriptions and claim vocabulary are removed)
number 3 or more is UNSUPPORTED. Frozen here, committed, then held-out 2 was written.

```
0d34c9fb334a3fcf519b46101aa9f9b15435e328c55056a7f8d85868d7ced47b  src/denialtrail/appeal.py
902800e58ea3801cfafd9673a32744c0725f214db33d214ebdbe7e4422f1ba32  src/denialtrail/codes.py
```

## Freeze 3 (before held-out set 3)

After held-out 2 (first run: flag recall 80.0%, 3 missed; precision 66.7%, 6 false flags), fixes: "Medicare is
therefore the primary insurer", "results/report/log" as documentation, "should (not) have been denied" as a judgment,
x-ray and "manual therapy" no longer read as documentation or a policy manual, "submitted only once" no longer read
as a filing date, a "diagnosed with" phrase backed by a diagnosis code on the claim is not flagged, and a few
boilerplate words. Frozen here, committed, then held-out 3 was written.

```
86c31c8745534d2950b769f5499a44097a8e22210ca438d631f1fa5b80f1fd0e  src/denialtrail/appeal.py
902800e58ea3801cfafd9673a32744c0725f214db33d214ebdbe7e4422f1ba32  src/denialtrail/codes.py
```
