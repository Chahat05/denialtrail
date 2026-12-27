import json
import sys

import anyio
import pytest
from mcp import Client

from denialtrail import cli
from denialtrail.mcp_server import build_server


def run(capsys, *args):
    code = cli.main(list(args))
    return code, capsys.readouterr().out


def test_why_and_sql(sample_home, capsys):
    code, out = run(capsys, "--home", str(sample_home), "why")
    assert code == 0 and "Root causes of 3,394 denied lines" in out and "careful:" in out
    code, out = run(capsys, "--home", str(sample_home), "sql", "q3")
    assert out.startswith("-- q3: root causes")


def test_check_exit_code(sample_home, tmp_path, capsys):
    bad = tmp_path / "bad.txt"
    bad.write_text("The service on line 4 was on 01/25/2009. The treatment plan is attached.")
    code, out = run(capsys, "--home", str(sample_home), "check", str(bad), "--claim", "887723387430462", "--line", "4")
    assert code == 1 and "CONTRADICTED" in out and "UNSUPPORTED" in out
    good = tmp_path / "good.txt"
    good.write_text("Line 4, CPT 97012, on 01/24/2009 was denied as not medically necessary.")
    code, out = run(capsys, "--home", str(sample_home), "check", str(good), "--claim", "887723387430462", "--line", "4")
    assert code == 0


def test_draft(sample_home, capsys):
    code, out = run(capsys, "--home", str(sample_home), "draft", "887723387430462", "--line", "4")
    assert "attach before sending" in out and "97012" in out


def _call(h, name, args):
    async def go():
        async with Client(build_server(h)) as c:
            if name is None:
                return [t.name for t in (await c.list_tools()).tools]
            r = await c.call_tool(name, args)
            return json.loads(r.content[0].text)
    return anyio.run(go)


def test_mcp_tools_read_only(sample_home):
    names = set(_call(sample_home, None, None))
    assert names == {"denial_summary", "claim_evidence", "draft_appeal", "check_appeal"}


def test_mcp_check_appeal(sample_home):
    r = _call(sample_home, "check_appeal", {"letter": "The patient has no other insurance.", "clm_id": "887093386611605"})
    assert r["sentences"][0]["verdict"] == "CONTRADICTED"


def test_stdio_server_starts(sample_home):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def go():
        p = StdioServerParameters(command=sys.executable, args=["-m", "denialtrail.mcp_server", "--home", str(sample_home)])
        async with stdio_client(p) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                res = await s.call_tool("claim_evidence", {"clm_id": "887723387430462"})
                return json.loads(res.content[0].text)
    assert anyio.run(go)["bene"] == "0002F28CE057345B"
