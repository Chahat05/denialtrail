"""denialtrail command line."""
from __future__ import annotations

import argparse
import json
import sys
import textwrap
from pathlib import Path

from . import __version__, analyze, appeal, codes, store

PATH_LABEL = {"none": "nothing to recover", "appeal": "appeal", "resubmit": "fix + resubmit", "rebill": "rebill other payer",
              "write_off": "write off / patient", "unknown": "unknown: pull remit"}


def money(x) -> str:
    return "-" if x is None else f"${x:,.0f}" if abs(x) >= 1000 else f"${x:,.2f}"


def dollars(x) -> str:
    return "-" if x is None else f"${x:,.0f}"


def render_summary(s: dict, top: int) -> str:
    sc, st = s["scope"], s["status"]["rows"]
    g = lambda k: st.get(k, {"lines": 0, "allowed": 0})
    out = [f"denialtrail: why were these claims denied?   {sc['claims']:,} claims, {sc['patients']:,} patients, "
           f"{sc['first']} to {sc['last']}   [{sc['q']}]",
           f"  source: {sc['source']}", "",
           f"Line status, processing code vs allowed amount   [{s['status']['q']}]",
           f"  {'allowed':<36}{g('allowed')['lines']:>10,}",
           f"  {'denied by code, $0 allowed and paid':<36}{g('denied')['lines']:>10,}   <- grouped below",
           f"  {'conflict: code denied, money > $0':<36}{g('code_denied_but_money')['lines']:>10,}   not counted as denials",
           f"  {'conflict: code allowed, $0 allowed':<36}{g('code_allowed_amount_zero')['lines']:>10,}   not counted either", ""]
    est = s["estimate"]
    out.append(f"Root causes of {g('denied')['lines']:,} denied lines   [{s['causes']['q']}]   est. value = "
               f"median allowed for the same HCPCS [{est['q']}]")
    out.append(f"  {'root cause':<33}{'lines':>8}{'est. $':>12}  {'likely CARC':<22}{'next step':<21}2nd field agrees")
    for r in s["causes"]["rows"]:
        corr = "-" if r["corroborated"] is None else f"{r['corroborated']}/{r['lines']}"
        out.append(f"  {r['label'][:32]:<33}{r['lines']:>8,}{dollars(r['est_value']):>12}  {r['carc'][:21]:<22}"
                   f"{PATH_LABEL[r['path']]:<21}{corr}")
    src = {r["cause_source"]: r for r in s["cause_source"]["rows"]}
    if "remit" in src:
        out.append(f"  cause from an 835 remit CARC on {src['remit']['lines']:,} lines ({src['remit']['disagree']} disagree with the "
                   f"processing code), crosswalk on the rest   [{s['cause_source']['q']}]")
    out.append("  likely CARC is a crosswalk from the Medicare processing code, not read from a remit")
    out.append("")
    out.append(f"By next step (a duplicate with a paid twin counts as a write-off)   [{s['paths']['q']}]")
    for r in s["paths"]["rows"]:
        out.append(f"  {PATH_LABEL[r['path']]:<22}{r['lines']:>8,} lines{dollars(r['est_value']):>12}")
    out.append("")
    out.append(f"Work these first (appeal, fix or rebill; duplicates with a paid twin left out)   [{s['worklist']['q']}]")
    for r in s["worklist"]["rows"][:top]:
        dx = f"dx {r['line_dx']}" if r["line_dx"] else "no line dx"
        out.append(f"  claim {r['clm_id']} line {r['line_num']}  {r['dos']}  {r['hcpcs']:<6} {codes.ROOT_CAUSES[r['cause']].label:<32}"
                   f"{dx:<12} est {dollars(r['est_value'])}")
    out.append("")
    conf = s["conflicts"]["rows"]
    tot = sum(r["lines"] for r in conf)
    if tot:
        worst = conf[0]
        out.append(f"careful: {tot:,} lines carry a denial code but an allowed or paid amount above $0 [{s['conflicts']['q']}], "
                   f"most often code {worst['prcsg']} ({worst['lines']:,}).")
        out.append("  In real Medicare carrier files a denied line has $0 allowed (UMN RDSH guide). DE-SynPUF synthesizes")
        out.append("  fields separately, so they disagree here. denialtrail won't call those lines denials.")
    out.append("")
    out.append(f"{len(s['queries'])} queries. See one: denialtrail sql q3")
    return "\n".join(out)


def render_claim(ev: dict) -> str:
    l0 = ev["lines"][0]
    out = [f"claim {ev['clm_id']}   patient {ev['bene']}   date of service {ev['from_dt']}"
           + (f" to {ev['thru_dt']}" if ev["thru_dt"] != ev["from_dt"] else "") + f"   [{ev['lines_q']}]",
           f"  claim diagnoses: {', '.join(l0['claim_dx']) or '-'}", "",
           f"  {'ln':<3}{'HCPCS':<7}{'code':<5}{'status':<27}{'allowed':>9}{'paid':>8}{'deduct':>8}{'coins':>7}{'primary':>9}  line dx   NPI"]
    for l in ev["lines"]:
        st = {"allowed": "allowed", "code_allowed_amount_zero": "allowed, but $0",
              "code_denied_but_money": "conflict: code vs money", "no_code": "-"}.get(l["status"], "")
        if l["status"] == "denied":
            st = f"denied: {codes.ROOT_CAUSES[l['cause']].label}"
        out.append(f"  {l['line_num']:<3}{(l['hcpcs'] or '-'):<7}{(l['prcsg'] or '-'):<5}{st[:26]:<27}{money(l['allowed']):>9}"
                   f"{money(l['paid']):>8}{money(l['deductible']):>8}{money(l['coinsurance']):>7}{money(l['primary_payer_paid']):>9}"
                   f"  {(l['line_dx'] or '-'):<9} {l['npi'] or '-'}")
    for l in ev["lines"]:
        if l["cause"]:
            rc = codes.ROOT_CAUSES[l["cause"]]
            if l["cause_source"] == "remit":
                note = f"835 says {l['remit_code']}" + (f" (processing code {l['prcsg']} = {l['prcsg_label']} disagrees)" if l["remit_disagrees"] else "")
            else:
                note = f"{l['prcsg']} = {l['prcsg_label']}; likely {rc.carc}"
            out.append(f"  line {l['line_num']}: {note}; next: {rc.next_step}")
    if ev["same_service_elsewhere"]:
        out.append(f"  same patient, HCPCS and date elsewhere [{ev['same_service_q']}]: " + "; ".join(
            f"claim {s['clm_id']} line {s['line_num']} {s['hcpcs']} ({s['status']})" for s in ev["same_service_elsewhere"][:4]))
    return "\n".join(out)


MARK = {"CONTRADICTED": "CONTRADICTED", "UNSUPPORTED": "UNSUPPORTED ", "SUPPORTED": "ok          ", "NO_FACTS": "            "}


def render_check(r: dict, width: int = 112) -> str:
    out = [f"checking the letter against claim {r['clm_id']}, {r['record']}", ""]
    for s in r["sentences"]:
        head = f"  {s['n']:>2} {MARK[s['verdict']]} "
        body = textwrap.wrap(s["text"], width - len(head)) or [""]
        out.append(head + body[0])
        out += [" " * len(head) + b for b in body[1:]]
        if s["flagged"]:
            for f in s["findings"]:
                if f["verdict"] == s["verdict"]:
                    for k, w in enumerate(textwrap.wrap(f"-> \"{f['text']}\": {f['why']}", width - len(head))):
                        out.append(" " * (len(head) + (3 if k else 0)) + w)
    c = r["counts"]
    out += ["", f"{r['flagged']} of {len(r['sentences'])} sentences need a fix before this goes out: "
                f"{c['CONTRADICTED']} contradicted by the claim,",
            f"{c['UNSUPPORTED']} the claim can't back up. {c['SUPPORTED']} match the record."]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="denialtrail", description="Group claim denials by root cause, show the claim lines "
                                "behind each, and flag appeal-letter sentences the claim record doesn't support.")
    p.add_argument("--home", help="workspace folder (default .denialtrail or $DENIALTRAIL_HOME)")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    pl = sub.add_parser("load", help="load DE-SynPUF carrier claims (default: bundled 500-patient extract)")
    pl.add_argument("csv", nargs="?", help="a DE-SynPUF carrier claims CSV (.csv or .csv.gz)")
    pl.add_argument("--sample", choices=sorted(store.SAMPLES), help="download a full CMS sample (1A is 113 MB zipped)")
    pr = sub.add_parser("remit", help="read an X12 835 remit; its CARC/RARC then decides the root cause of matching lines")
    pr.add_argument("file")
    pw = sub.add_parser("why", help="denied lines grouped by root cause, with a worklist")
    pw.add_argument("--top", type=int, default=5)
    pw.add_argument("--json", action="store_true")
    pc = sub.add_parser("claim", help="every line of one claim, as evidence")
    pc.add_argument("clm_id")
    pc.add_argument("--json", action="store_true")
    pk = sub.add_parser("check", help="flag appeal-letter sentences the claim record doesn't support")
    pk.add_argument("letter", help="a text file, or - for stdin")
    pk.add_argument("--claim", required=True)
    pk.add_argument("--line", type=int, help="the denied line the letter is about (default: first denied line)")
    pk.add_argument("--json", action="store_true")
    pd = sub.add_parser("draft", help="write an appeal using only facts in the claim record")
    pd.add_argument("clm_id")
    pd.add_argument("--line", type=int)
    pd.add_argument("--json", action="store_true")
    ps = sub.add_parser("sql", help="print the SQL behind a query id from the last `why`")
    ps.add_argument("qid")
    a = p.parse_args(argv)

    h = store.home(a.home)
    if a.cmd == "load":
        r = store.load(h, Path(a.csv) if a.csv else None, a.sample)
        print(f"loaded {r['lines']:,} claim lines ({r['claims']:,} claims, {r['beneficiaries']:,} patients, "
              f"{r['first']} to {r['last']}) from {r['source']}")
        return 0
    if not store.db_path(h).exists():
        store.load(h)
    if a.cmd == "remit":
        r = store.load_remit(h, Path(a.file))
        print(f"read {r['service_lines']} service lines from {a.file}: {r['matched']} match a loaded claim line, "
              f"{r['denials']} are denials by CARC/RARC")
        return 0
    con = store.connect(h, read_only=True)
    try:
        if a.cmd == "why":
            s = analyze.summary(con, a.top)
            (h / "last_queries.json").write_text(json.dumps(s["queries"], indent=1))
            print(json.dumps(s, indent=1, default=str) if a.json else render_summary(s, a.top))
        elif a.cmd == "claim":
            ev = analyze.claim(con, a.clm_id)
            print(json.dumps(ev, indent=1, default=str) if a.json else render_claim(ev))
        elif a.cmd == "check":
            text = sys.stdin.read() if a.letter == "-" else Path(a.letter).read_text()
            r = appeal.check(text, analyze.claim(con, a.claim), a.line)
            print(json.dumps(r, indent=1, default=str) if a.json else render_check(r))
            return 1 if r["flagged"] else 0
        elif a.cmd == "draft":
            d = appeal.draft(analyze.claim(con, a.clm_id), a.line)
            if a.json:
                print(json.dumps(d, indent=1))
            else:
                print(d["letter"])
                print("\nattach before sending (the claim can't supply these):")
                print("\n".join(f"  - {x}" for x in d["attach_before_sending"]))
        elif a.cmd == "sql":
            qf = h / "last_queries.json"
            if not qf.exists():
                analyze_q = analyze.summary(con)["queries"]
            else:
                analyze_q = json.loads(qf.read_text())
            q = next((q for q in analyze_q if q["id"] == a.qid), None)
            if not q:
                print(f"no query {a.qid}", file=sys.stderr)
                return 2
            print(f"-- {q['id']}: {q['title']}\n{q['sql']}")
    except KeyError as e:
        print(str(e).strip("'"), file=sys.stderr)
        return 2
    finally:
        con.close()
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
