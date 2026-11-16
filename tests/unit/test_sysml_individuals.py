"""Behavioural test for individuals and portions (docs/technical-debt.md item 5).

These three kinds add no invented properties: the specific rdf:type is the payload,
because a consumer needs to tell an individual definition from a generic occurrence
definition and a snapshot from a timeslice. PortionUsage is the exception - a portion whose
kind is unknown cannot be placed on a timeline at all.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rdflib import Graph, RDF, URIRef  # noqa: E402

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from pyoslc.resources.domains.sysml import (  # noqa: E402
    SysMLIndividualDefinition, SysMLIndividualUsage, SysMLPortionUsage,
)
from pyoslc.vocabularies.sysml import OSLC_SYSML  # noqa: E402


def test_individual_definition_and_usage_carry_their_own_types():
    for cls, rdf_type, path in (
        (SysMLIndividualDefinition, OSLC_SYSML.IndividualDefinition, "individualDefinition"),
        (SysMLIndividualUsage, OSLC_SYSML.IndividualUsage, "individualUsage"),
    ):
        obj = cls(identifier=f"urn:sysml:{path}:1", title="one individual")
        g = Graph()
        obj.to_rdf(g, f"http://example.org/oslc/sysml/{path}")
        assert list(g.subjects(RDF.type, rdf_type)), f"{path} lost its specific type"


def test_portion_usage_keeps_its_kind():
    p = SysMLPortionUsage(identifier="urn:sysml:portion:1", title="morning",
                          portionKind="timeslice")
    g = Graph()
    p.to_rdf(g, "http://example.org/oslc/sysml/portionUsage")
    subject = list(g.subjects(RDF.type, OSLC_SYSML.PortionUsage))[0]
    kinds = [str(o) for o in g.objects(subject, OSLC_SYSML.portionKind)]
    # the parent class emits the enumeration literal as a URI, and only once: a duplicate
    # in the other form would make "which kind is this portion?" ambiguous
    assert len(kinds) == 1, f"portionKind emitted {len(kinds)} times: {kinds}"
    assert kinds[0].rsplit('#', 1)[-1] == "timeslice", kinds


@pytest.fixture(scope="module")
def client():
    app = create_app(Config)
    app.testing = True
    with app.test_client() as c:
        yield c


def test_all_three_round_trip_through_the_api(client):
    cases = [
        ("/oslc/sysml/individualDefinition", {}),
        ("/oslc/sysml/individualUsage", {}),
        ("/oslc/sysml/portionUsage", {"portionKind": "snapshot"}),
    ]
    for path, extra in cases:
        kind = path.rsplit("/", 1)[-1]
        body = {"identifier": f"urn:api:{kind}", "title": kind}
        body.update(extra)
        created = client.post(path, json=body, headers={"Content-Type": "application/json"})
        assert created.status_code in (200, 201), created.get_data(as_text=True)[:300]
        served = client.get(path, headers={"Accept": "application/rdf+xml"}).get_data(as_text=True)
        assert kind in served, f"{kind} lost its type in the round trip"
        for value in extra.values():
            assert value in served
