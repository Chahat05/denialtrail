"""denialtrail MCP server (stdio).

Gives an agent working a denial queue the same four things the CLI gives a person: denials grouped by
root cause, one claim's lines as evidence, an appeal written only from the record, and a sentence-by-sentence
check of any appeal letter (its own or someone else's) against the claim. All read-only. The server never
submits anything; sending an appeal stays with a person.
"""
from __future__ import annotations

import argparse
import os
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from . import __version__, analyze, appeal, store

INSTRUCTIONS = """\
denialtrail works on CMS DE-SynPUF carrier claims (synthetic Medicare data) loaded in DuckDB.
Flow: denial_summary -> claim_evidence for a claim on the worklist -> draft_appeal (only facts from the record,
plus a list of what a person must attach) -> check_appeal on any letter before a person sends it.
Rules for you: never send or submit an appeal; quote numbers with their query id; if check_appeal flags a
sentence, fix it or remove it, then check again. A CONTRADICTED sentence is false per the claim record. An
UNSUPPORTED sentence needs an attachment or a person to confirm it; do not invent that evidence.
"""

_RO = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)


def build_server(home) -> MCPServer:
    mcp = MCPServer(name="denialtrail", title="denialtrail (claim denials, evidence, appeal checks)",
                    instructions=INSTRUCTIONS, version=__version__)

    def con():
        return store.connect(home, read_only=True)

    @mcp.tool(annotations=_RO)
    def denial_summary(top: Annotated[int, Field(ge=1, le=50)] = 10) -> dict[str, Any]:
        """Denied lines grouped by root cause with a likely CARC, next step, estimated value and how many a second
        field corroborates; a worklist of lines worth appealing, fixing or rebilling; lines whose processing code and
        amounts disagree. Every number has a query id; the SQL is in `queries`."""
        c = con()
        try:
            return analyze.summary(c, top)
        finally:
            c.close()

    @mcp.tool(annotations=_RO)
    def claim_evidence(clm_id: Annotated[str, Field(description="CLM_ID from the worklist")]) -> dict[str, Any]:
        """Every line of one claim (codes, amounts, processing code, diagnoses, NPI) plus the same service for the
        same patient and date on other claims."""
        c = con()
        try:
            return analyze.claim(c, clm_id)
        except KeyError as e:
            raise ToolError(str(e)) from e
        finally:
            c.close()

    @mcp.tool(annotations=_RO)
    def draft_appeal(clm_id: str, line: Annotated[int | None, Field(description="denied line; default the first")] = None) -> dict[str, Any]:
        """An appeal letter written only from facts in the claim record, and the list of things a person must attach
        before sending (clinical notes, the primary payer's EOB, ...). It does not invent clinical facts."""
        c = con()
        try:
            return appeal.draft(analyze.claim(c, clm_id), line)
        except KeyError as e:
            raise ToolError(str(e)) from e
        finally:
            c.close()

    @mcp.tool(annotations=_RO)
    def check_appeal(letter: Annotated[str, Field(description="the full letter text")], clm_id: str,
                     line: Annotated[int | None, Field(description="the denied line the letter is about")] = None) -> dict[str, Any]:
        """Check an appeal letter sentence by sentence against the claim: SUPPORTED, CONTRADICTED (the record says
        otherwise), UNSUPPORTED (the record can't show it; needs an attachment or a person) or NO_FACTS. Each flag
        says which fact and why."""
        c = con()
        try:
            return appeal.check(letter, analyze.claim(c, clm_id), line)
        except KeyError as e:
            raise ToolError(str(e)) from e
        finally:
            c.close()

    return mcp


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="denialtrail-mcp", description="denialtrail MCP server (stdio)")
    p.add_argument("--home", default=os.environ.get("DENIALTRAIL_HOME"))
    a = p.parse_args(argv)
    h = store.home(a.home)
    if not store.db_path(h).exists():
        store.load(h)  # bundled 500-patient extract, so it works out of the box
    build_server(h).run("stdio")


if __name__ == "__main__":  # pragma: no cover
    main()
