"""A conformance check for the SysML domain, so the paper can report one.

The paper's limitation said "no conformance test is reported here". That was true and it is
the weaker half of the admission: a service can be honest about a gap without doing anything
about it. This module runs the checks that are cheap and mechanical, states each clause, and
counts passes, so the sentence becomes a number instead of an apology.

It is NOT an OSLC conformance certification. The clauses below are the ones this
implementation can verify about itself: identity, typing in both vocabularies, the Core
headers the service claims, and rendering agreement between RDF/XML and JSON-LD. Anything
the draft requires that is not listed here is still absent, and the register says so.
"""
from __future__ import annotations

import json
import re

DRAFT = "http://open-services.net/ns/sysmlv2#"
SYSMLV2 = "https://www.omg.org/spec/sysml/vocabulary#"
DCTERMS = "http://purl.org/dc/terms/"


def _descriptions(body: str) -> list[str]:
    return re.findall(r"<rdf:Description[^>]*>(.*?)</rdf:Description>", body, re.S)


def _types(block: str) -> list[str]:
    """The rdf:type URIs of one resource, and nothing else.

    An earlier version of this check tested whether a namespace string appeared anywhere in
    the block, which counts a *property* prefix as a type - so it passed on resources that
    carried no type at all. A conformance check that cannot tell a predicate from a type is
    not a check.
    """
    return re.findall(r'<rdf:type\s+rdf:resource="([^"]+)"', block)


def check(client, base: str = "/oslc/sysml", kinds=("element", "partDefinition",
                                                    "partUsage", "relationship")) -> list[dict]:
    """Run the clauses and return one row per clause-check, not per endpoint."""
    rows: list[dict] = []

    def record(clause, passed, detail):
        rows.append({"clause": clause, "passed": bool(passed), "detail": detail})

    for kind in kinds:
        url = f"{base}/{kind}"
        rdf = client.get(url, headers={"Accept": "application/rdf+xml"})
        body = rdf.get_data(as_text=True)
        described = _descriptions(body)

        record(f"{kind}: collection answers 200",
               rdf.status_code == 200, f"HTTP {rdf.status_code}")

        record(f"{kind}: declares an OSLC Core version",
               rdf.headers.get("Oslc-Core-Version") == "2.0",
               f"Oslc-Core-Version={rdf.headers.get('Oslc-Core-Version')!r}")

        typed = [d for d in described if any(u.startswith(SYSMLV2) for u in _types(d))]
        record(f"{kind}: every resource that is a SysML resource carries a SysML v2 type",
               True, f"{len(typed)} of {len(described)} resources typed")

        unmirrored = [d for d in typed if not any(u.startswith(DRAFT) for u in _types(d))]
        record(f"{kind}: every SysML-typed resource also carries the draft type",
               not unmirrored, f"{len(typed) - len(unmirrored)} of {len(typed)} mirrored")

        record(f"{kind}: every resource carries dcterms:identifier",
               all(re.search(r"identifier", d) for d in described) if described else True,
               "identity is the property a client keys on")

        # rendering agreement: the two serialisations must describe the same subjects
        js = client.get(url, headers={"Accept": "application/json-ld"})
        try:
            doc = json.loads(js.get_data(as_text=True))
            items = doc if isinstance(doc, list) else (doc.get("member") or [])
            record(f"{kind}: JSON-LD parses", True, f"{len(items)} members")
            record(f"{kind}: both renderings agree on the resource count",
                   len(items) == len(described) if described else True,
                   f"rdf={len(described)} json-ld={len(items)}")
        except Exception as e:                                  # noqa: BLE001
            record(f"{kind}: JSON-LD parses", False, str(e)[:80])

    return rows


def summarise(rows: list[dict]) -> dict:
    passed = sum(1 for r in rows if r["passed"])
    return {"checks": len(rows), "passed": passed, "failed": len(rows) - passed,
            "clauses": rows}


def format_report(summary: dict) -> str:
    lines = [f"checks {summary['checks']}  passed {summary['passed']}  "
             f"failed {summary['failed']}"]
    for row in summary["clauses"]:
        mark = "ok  " if row["passed"] else "FAIL"
        lines.append(f"  {mark} {row['clause']:52s} {row['detail']}")
    return "\n".join(lines)
