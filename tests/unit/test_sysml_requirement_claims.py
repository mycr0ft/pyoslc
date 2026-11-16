"""Behavioural test for the requirement-claim kinds (docs/technical-debt.md item 4).

A compliance claim has two halves. Without the element that satisfies or verifies, the
claim asserts nothing; without the requirement, it is unanchored. The tests below are
about both halves surviving - not about routes answering.

Satisfy and verify are deliberately kept apart: a satisfied requirement is a claim, a
verified one is a claim with evidence behind it, and collapsing them is how a thread ends
up unable to tell a promise from a test result.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rdflib import Graph, RDF, URIRef  # noqa: E402

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from pyoslc.resources.domains.sysml import (  # noqa: E402
    SysMLRequirementConstraintUsage, SysMLSatisfyRequirementUsage,
    SysMLVerifyRequirementUsage,
)
from pyoslc.vocabularies.sysml import OSLC_SYSML  # noqa: E402

ELEMENT = "urn:sysml:part:Wheel"
REQ = "urn:sysml:requirement:R-001"


def _subject(graph, rdf_type):
    subjects = list(graph.subjects(RDF.type, rdf_type))
    assert subjects, f"no resource carried rdf:type {rdf_type}"
    return subjects[0]


def test_satisfy_keeps_both_halves():
    u = SysMLSatisfyRequirementUsage(identifier="urn:sysml:s:1",
                                     satisfyingElement=[ELEMENT],
                                     satisfiedRequirement=[REQ])
    g = Graph()
    u.to_rdf(g, "http://example.org/oslc/sysml/satisfyRequirementUsage")
    s = _subject(g, OSLC_SYSML.SatisfyRequirementUsage)
    assert (s, OSLC_SYSML.satisfyingElement, URIRef(ELEMENT)) in g, \
        "a satisfy claim with no satisfying element asserts nothing"
    assert (s, OSLC_SYSML.satisfiedRequirement, URIRef(REQ)) in g, \
        "a satisfy claim with no requirement is unanchored"


def test_verify_uses_its_own_properties_not_satisfy_ones():
    u = SysMLVerifyRequirementUsage(identifier="urn:sysml:v:1",
                                    verifyingElement=[ELEMENT],
                                    verifiedRequirement=[REQ])
    g = Graph()
    u.to_rdf(g, "http://example.org/oslc/sysml/verifyRequirementUsage")
    s = _subject(g, OSLC_SYSML.VerifyRequirementUsage)
    assert (s, OSLC_SYSML.verifyingElement, URIRef(ELEMENT)) in g
    assert (s, OSLC_SYSML.verifiedRequirement, URIRef(REQ)) in g
    assert not list(g.objects(s, OSLC_SYSML.satisfyingElement)), \
        "verify must not reuse the satisfy vocabulary; the two claims differ"


def test_requirement_constraint_records_its_kind():
    u = SysMLRequirementConstraintUsage(identifier="urn:sysml:c:1",
                                        constrainedRequirement=[REQ],
                                        requirementConstraintKind="assumed")
    g = Graph()
    u.to_rdf(g, "http://example.org/oslc/sysml/requirementConstraintUsage")
    s = _subject(g, OSLC_SYSML.RequirementConstraintUsage)
    assert (s, OSLC_SYSML.constrainedRequirement, URIRef(REQ)) in g
    assert any(str(o) == "assumed" for o in g.objects(s, OSLC_SYSML.requirementConstraintKind))


@pytest.fixture(scope="module")
def client():
    app = create_app(Config)
    app.testing = True
    with app.test_client() as c:
        yield c


def test_claims_round_trip_through_the_api(client):
    cases = [
        ("/oslc/sysml/satisfyRequirementUsage",
         {"satisfyingElement": [ELEMENT], "satisfiedRequirement": [REQ]}),
        ("/oslc/sysml/verifyRequirementUsage",
         {"verifyingElement": [ELEMENT], "verifiedRequirement": [REQ]}),
    ]
    for path, extra in cases:
        body = {"identifier": f"urn:claim:{path.rsplit('/', 1)[-1]}", "title": "claim"}
        body.update(extra)
        created = client.post(path, json=body, headers={"Content-Type": "application/json"})
        assert created.status_code in (200, 201), created.get_data(as_text=True)[:300]

        served = client.get(path, headers={"Accept": "application/rdf+xml"}).get_data(as_text=True)
        kind = path.rsplit('/', 1)[-1]
        assert kind in served, f"{kind} lost its type in the round trip"
        for values in extra.values():
            assert values[0] in served, f"{kind} lost {values[0]} in the round trip"
