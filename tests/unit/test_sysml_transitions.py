"""Behavioural test for the transition pair (docs/technical-debt.md item 3).

A state machine is its edges. Before this work transitions had no resource class at all,
so a state machine seeded through the bridge lost the things that make it traversable.
The assertions below are about edges, not about types existing.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rdflib import Graph, Literal, RDF, URIRef  # noqa: E402

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from pyoslc.resources.domains.sysml import (  # noqa: E402
    SysMLTargetTransitionUsage, SysMLTransitionUsage,
)
from pyoslc.vocabularies.sysml import OSLC_SYSML  # noqa: E402

IDLE = "urn:sysml:state:idle"
RUNNING = "urn:sysml:state:running"
START = "urn:sysml:event:StartEngine"


def test_transition_carries_type_and_both_ends():
    t = SysMLTransitionUsage(identifier="urn:sysml:t:1", title="start",
                             source=[IDLE], target=[RUNNING], trigger=[START])
    g = Graph()
    t.to_rdf(g, "http://example.org/oslc/sysml/transitionUsage")
    subjects = list(g.subjects(RDF.type, OSLC_SYSML.TransitionUsage))
    assert subjects, "a transition must carry its own type"
    s = subjects[0]
    assert (s, OSLC_SYSML.source, URIRef(IDLE)) in g, "edge with no source is not an edge"
    assert (s, OSLC_SYSML.target, URIRef(RUNNING)) in g, "edge with no target is not an edge"


def test_non_uri_properties_stay_literals():
    """A guard is an expression or condition, not necessarily an element reference."""
    t = SysMLTransitionUsage(identifier="urn:sysml:t:2", source=[IDLE], target=[RUNNING],
                             guard=["speed > 10"])
    g = Graph()
    t.to_rdf(g, "http://example.org/oslc/sysml/transitionUsage")
    s = list(g.subjects(RDF.type, OSLC_SYSML.TransitionUsage))[0]
    assert (s, OSLC_SYSML.guard, Literal("speed > 10")) in g


def test_target_transition_keeps_the_transition_type_too():
    t = SysMLTargetTransitionUsage(identifier="urn:sysml:t:3", source=[IDLE], target=[RUNNING])
    g = Graph()
    t.to_rdf(g, "http://example.org/oslc/sysml/targetTransitionUsage")
    types = set(g.objects(None, RDF.type))
    assert OSLC_SYSML.TargetTransitionUsage in types
    assert OSLC_SYSML.TransitionUsage in types, \
        "a target transition is still a transition; both types must survive"


def test_transition_round_trips_through_the_api():
    app = create_app(Config)
    app.testing = True
    with app.test_client() as c:
        created = c.post("/oslc/sysml/transitionUsage", json={
            "identifier": "urn:sysml:t:api-1",
            "title": "press to start",
            "source": [IDLE], "target": [RUNNING], "trigger": [START],
        }, headers={"Content-Type": "application/json"})
        assert created.status_code in (200, 201), created.get_data(as_text=True)[:300]

        body = c.get("/oslc/sysml/transitionUsage",
                     headers={"Accept": "application/rdf+xml"}).get_data(as_text=True)
        assert "TransitionUsage" in body
        assert IDLE in body and RUNNING in body, "the edge lost an end in the round trip"
