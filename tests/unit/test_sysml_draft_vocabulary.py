"""Dual typing and the conformance self-check, pinned.

Two claims the paper now makes:
  1  every SysML-typed resource also carries the OSLC SysML draft's type, so a client written
     to the draft recognises what the service serves;
  2  the self-check over identity, typing, Core headers and rendering agreement passes, and
     its count is what the paper reports.

Pinning the *clause set* rather than a bare number: if a clause is added or the check starts
failing, the suite says so before a reviewer does.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from app.api.adapter.namespaces.sysml import conformance as C  # noqa: E402
from app.api.adapter.namespaces.sysml.draft_vocabulary import (  # noqa: E402
    DRAFT_NAMESPACE, add_draft_typing, draft_uri,
)
from rdflib import Graph, RDF, URIRef  # noqa: E402
from pyoslc.vocabularies.sysml import OSLC_SYSML  # noqa: E402


@pytest.fixture(scope="module")
def client():
    app = create_app(Config)
    app.testing = True
    with app.test_client() as c:
        yield c


def test_draft_uri_is_the_specifications_namespace():
    assert draft_uri("PartUsage") == URIRef("http://open-services.net/ns/sysmlv2#PartUsage")
    assert DRAFT_NAMESPACE.endswith("#")


def test_mirroring_adds_the_draft_type_for_every_sysml_type():
    g = Graph()
    subject = URIRef("urn:example:1")
    g.add((subject, RDF.type, OSLC_SYSML.PartUsage))
    g.add((subject, RDF.type, OSLC_SYSML.Usage))
    added = add_draft_typing(g)
    assert added == 2
    assert (subject, RDF.type, draft_uri("PartUsage")) in g
    assert (subject, RDF.type, draft_uri("Usage")) in g
    # a type outside the SysML vocabulary is not mirrored
    g.add((subject, RDF.type, URIRef("http://open-services.net/ns/am#Resource")))
    assert add_draft_typing(g) == 0


def test_served_resources_are_typed_in_both_vocabularies(client):
    body = client.get("/oslc/sysml/element",
                      headers={"Accept": "application/rdf+xml"}).get_data(as_text=True)
    blocks = C._descriptions(body)
    typed = [d for d in blocks if any(u.startswith(C.SYSMLV2) for u in C._types(d))]
    assert typed, "the element collection served nothing typed"
    unmirrored = [d for d in typed if not any(u.startswith(C.DRAFT) for u in C._types(d))]
    assert not unmirrored, f"{len(unmirrored)} resources lack the draft type"


def test_the_service_reports_how_many_types_it_mirrored(client):
    r = client.get("/oslc/sysml/partUsage", headers={"Accept": "application/rdf+xml"})
    mirrored = r.headers.get("X-SysML-Draft-Types")
    assert mirrored is not None and int(mirrored) > 0, mirrored


def test_self_check_passes_and_covers_the_stated_clauses(client):
    summary = C.summarise(C.check(client))
    failed = [r for r in summary["clauses"] if not r["passed"]]
    assert not failed, C.format_report(summary)
    # the clause families the paper names must actually be present in the check
    clauses = " ".join(r["clause"] for r in summary["clauses"])
    for family in ("dcterms:identifier", "draft type", "OSLC Core version",
                   "renderings agree"):
        assert family in clauses, f"the check no longer tests {family}"
    assert summary["checks"] >= 20, summary["checks"]


def test_check_would_catch_a_missing_draft_type():
    """A check that cannot fail is not a check: point it at a stub that omits the type."""
    class NoDraftType:
        status_code = 200
        headers = {"Oslc-Core-Version": "2.0"}

        def get_data(self, as_text=False):
            return ('<?xml version="1.0"?><rdf:RDF><rdf:Description rdf:about="urn:x">'
                    f'<rdf:type rdf:resource="{C.SYSMLV2}PartUsage"/>'
                    '<dcterms:identifier>urn:x</dcterms:identifier>'
                    '</rdf:Description></rdf:RDF>')

    class Stub:
        def get(self, url, headers=None):
            return NoDraftType()

    summary = C.summarise(C.check(Stub(), kinds=("element",)))
    assert summary["failed"] >= 1
    assert any("draft type" in r["clause"] for r in summary["clauses"] if not r["passed"])
