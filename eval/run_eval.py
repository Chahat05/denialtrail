"""Run the appeal checker on a labeled letter set and score it.

    python eval/run_eval.py eval/dev.json [--out eval/dev_run.md]

Uses the bundled DE-SynPUF extract, so it runs offline. A labeled sentence the splitter didn't produce
counts as a miss (its expected verdict is compared with "split error").
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from denialtrail import analyze, appeal, store

FLAG = {"C", "U"}
SHORT = {"CONTRADICTED": "C", "UNSUPPORTED": "U", "SUPPORTED": "S", "NO_FACTS": "N"}


def norm(s: str) -> str:
    return " ".join(s.split())


def run(path: Path) -> dict:
    data = json.loads(path.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        h = store.home(tmp)
        store.load(h)
        con = store.connect(h, read_only=True)
        rows = []
        for L in data["letters"]:
            text = "\n\n".join(s for s, _ in L["sentences"])
            r = appeal.check(text, analyze.claim(con, L["claim"]), L["line"])
            got = {norm(s["text"]): s for s in r["sentences"]}
            for s, want in L["sentences"]:
                g = got.get(norm(s))
                pred = SHORT[g["verdict"]] if g else "split error"
                why = "; ".join(f"{f['text']}: {f['why']}" for f in g["findings"] if SHORT[f["verdict"]] == pred) if g else ""
                rows.append({"letter": L["id"], "sentence": s, "want": want, "got": pred, "why": why})
        con.close()
    n = len(rows)
    tp = sum(1 for r in rows if r["want"] in FLAG and r["got"] in FLAG)
    fn = sum(1 for r in rows if r["want"] in FLAG and r["got"] not in FLAG)
    fp = sum(1 for r in rows if r["want"] not in FLAG and r["got"] in FLAG)
    c_tot = sum(1 for r in rows if r["want"] == "C")
    c_hit = sum(1 for r in rows if r["want"] == "C" and r["got"] == "C")
    exact = sum(1 for r in rows if r["want"] == r["got"])
    return {"set": data["set"], "sentences": n, "should_flag": tp + fn, "flag_recall": tp / max(1, tp + fn),
            "flag_precision": tp / max(1, tp + fp), "missed": fn, "false_flags": fp,
            "contradicted_found": c_hit, "contradicted_total": c_tot, "exact": exact / n, "rows": rows}


def report(m: dict) -> str:
    out = [f"# {m['set']}: {m['sentences']} sentences, {m['should_flag']} should be flagged", "",
           f"- flag recall: {m['flag_recall']:.1%} ({m['should_flag'] - m['missed']}/{m['should_flag']}), missed {m['missed']}",
           f"- flag precision: {m['flag_precision']:.1%}, false flags {m['false_flags']}",
           f"- contradictions caught as contradictions: {m['contradicted_found']}/{m['contradicted_total']}",
           f"- exact verdict (S/C/U/N) match: {m['exact']:.1%}", "", "| letter | want | got | sentence | why |", "|---|---|---|---|---|"]
    for r in m["rows"]:
        mark = "" if r["want"] == r["got"] else " **x**"
        out.append(f"| {r['letter']} | {r['want']} | {r['got']}{mark} | {r['sentence']} | {r['why'][:160]} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    p = Path(sys.argv[1])
    m = run(p)
    md = report(m)
    if "--out" in sys.argv:
        Path(sys.argv[sys.argv.index("--out") + 1]).write_text(md)
        Path(sys.argv[sys.argv.index("--out") + 1]).with_suffix(".json").write_text(json.dumps({k: v for k, v in m.items()}, indent=1))
    print(md)
