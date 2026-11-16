"""Behavioural test for the metadata pair (docs/technical-debt.md item 2).

The claim under test is not "the route answers" but "a metadata usage keeps its own type
and its annotated element". Before this work both kinds were unrouted, so a metadata
usage in a model either fell back to generic Usage or was dropped, and an annotation of
nothing is indistinguishable from no annotation.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from pyoslc.resources.domains.sysml import (  # noqa: E402
    SysMLMetadataDefinition, SysMLMetadataUsage,
)
from pyoslc.vocabularies.sysml import OSLC_SYSML  # noqa: E402
from rdflib import Graph, RDF, URIRef  # noqa: E402

ANNOTATED = "urn:sysml:element:Vehicle"


def test_metadata_usage_emits_its_own_type_and_the_annotated_element():
    usage = SysMLMetadataUsage(identifier="urn:sysml:meta:1",
                               title="review status",
                               annotated_element=[ANNOTATED])
    g = Graph()
    usage.to_rdf(g, "http://example.org/oslc/sysml/metadataUsage")
    # the subject is built from base_url + identifier, so find it rather than guess it
    subjects = list(g.subjects(RDF.type, OSLC_SYSML.MetadataUsage))
    assert subjects, "metadata usage must carry its own type, not the generic Usage type"
    assert any((s, OSLC_SYSML.annotatedElement, URIRef(ANNOTATED)) in g for s in subjects), \
        "an annotation with no annotated element annotates nothing"


def test_metadata_definition_emits_its_own_type():
    d = SysMLMetadataDefinition(identifier="urn:sysml:metaDef:1", title="review status")
    g = Graph()
    d.to_rdf(g, "http://example.org/oslc/sysml/metadataDefinition")
    assert list(g.subjects(RDF.type, OSLC_SYSML.MetadataDefinition)), \
        "metadata definition must carry its own type"


@pytest.fixture(scope="module")
def client():
    app = create_app(Config)
    app.testing = True
    with app.test_client() as c:
        yield c


def test_metadata_usage_round_trips_through_the_api(client):
    created = client.post("/oslc/sysml/metadataUsage", json={
        "identifier": "urn:sysml:meta:api-1",
        "title": "verification note",
        "annotated_element": [ANNOTATED],
    }, headers={"Content-Type": "application/json"})
    assert created.status_code in (200, 201), created.get_data(as_text=True)[:300]

    listed = client.get("/oslc/sysml/metadataUsage",
                        headers={"Accept": "application/rdf+xml"})
    body = listed.get_data(as_text=True)
    assert listed.status_code == 200
    assert "MetadataUsage" in body, "served collection lost the metadata type"
    assert ANNOTATED in body, "served collection lost the annotated element"
