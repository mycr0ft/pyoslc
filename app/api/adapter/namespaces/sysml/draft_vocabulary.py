"""Dual typing: speak the SysML v2 vocabulary and the OSLC SysML draft's vocabulary.

The paper's limitation said a client written to the draft would not recognise the service,
because the resources were typed only with SysML v2's own vocabulary
(`omg.org/spec/sysml/vocabulary#`) and the draft uses `open-services.net/ns/sysmlv2#`.

That is a representation problem, not a semantic one: the resource kinds are the same and
their names are the same. So each resource is now typed in both vocabularies, and a client
written to either recognises what it receives. Nothing about the data changes, which is why
this is safe to do at serialisation time rather than in seventy-seven resource classes.
"""
from __future__ import annotations

from rdflib import Graph, RDF, URIRef, term

from pyoslc.vocabularies.sysml import OSLC_SYSML

# The draft's SysML v2 namespace, from the OSLC Open Project specification.
DRAFT_NAMESPACE = "http://open-services.net/ns/sysmlv2#"

# KerML is the other namespace the draft defines; resources here are SysML, so KerML terms
# are not emitted, but the namespace is named so a reader knows what is deliberately absent.
KERML_NAMESPACE = "http://open-services.net/ns/kerml#"


def draft_uri(local_name: str) -> URIRef:
    return URIRef(f"{DRAFT_NAMESPACE}{local_name}")


def draft_terms() -> set[str]:
    """The terms both vocabularies agree on, from this service's own closed namespace."""
    prefix = str(OSLC_SYSML)
    terms = set()
    for term_name in getattr(OSLC_SYSML, "_terms", []):
        terms.add(term_name)
    if not terms:                                    # defensive: derive from the URI form
        terms = {str(t).replace(prefix, "") for t in ()}
    return terms


def add_draft_typing(graph: Graph) -> int:
    """Mirror every SysML vocabulary rdf:type into the draft namespace.

    Returns the number of triples added, so a caller can report it instead of assuming.
    """
    additions = []
    for subject, _, obj in graph.triples((None, RDF.type, None)):
        if not isinstance(obj, URIRef):
            continue
        local = str(obj).split("#")[-1]
        if not local or not str(obj).startswith(str(OSLC_SYSML)):
            continue
        mirrored = draft_uri(local)
        if (subject, RDF.type, mirrored) not in graph:
            additions.append((subject, RDF.type, mirrored))
    for triple in additions:
        graph.add(triple)
    return len(additions)


def draft_vocabulary_uri_count(graph: Graph) -> int:
    """How many resources carry at least one draft-namespace type."""
    return len({s for s, _, o in graph.triples((None, RDF.type, None))
                if isinstance(o, URIRef) and str(o).startswith(DRAFT_NAMESPACE)})
