"""Tests for the .sysml -> OSLC converter.

Two defects reached a shipped example model and neither showed up in any test:

  * the element walk used `for child in elem`, which raises TypeError on classes
    that do not implement __iter__ (Binding was the first one hit), aborting the
    walk and silently truncating the collected resources;
  * no SysMLRelationship resources were emitted at all, so /oslc/sysml/relationship
    served an empty collection for every model.

These tests pin both behaviours against a model that contains a binding.
"""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..",
                               "examples", "saturn_v"))

pytest.importorskip("sysmlpy")

from convert_sysml_to_oslc import convert_sysml_to_oslc  # noqa: E402

MODEL = """
package ConverterTest {
    part def Axle;
    part def Vehicle {
        part front : Axle;
        part rear : Axle;
        connection link connect front to rear;
        attribute rawA;
        attribute rawB;
        binding b bind rawA = rawB;
        part trailer : Trailer;
    }
    part def Trailer;
}
"""

# `Trailer` is declared AFTER the binding in source order. The original defect
# aborted the walk at the binding, so everything declared later vanished without an
# error — asserting only on Vehicle/Axle would pass on the broken converter. This
# marker is what makes truncation observable.


def _convert(tmp_path):
    src = tmp_path / "model"
    src.mkdir()
    (src / "m.sysml").write_text(MODEL)
    out = tmp_path / "m.json"
    entries = convert_sysml_to_oslc(str(src), str(out))
    return json.loads(out.read_text()), entries


def test_walk_survives_non_iterable_elements(tmp_path):
    """A model containing a Binding must convert to the END, not abort part-way."""
    entries, _ = _convert(tmp_path)
    names = {e.get("declared_name") for e in entries}
    assert "Vehicle" in names and "Axle" in names
    # declared after the binding: absent if the walk aborted there
    assert "Trailer" in names, (
        "conversion stopped before elements declared after the binding — the walk "
        "aborted on a non-iterable element")


def test_relationship_resources_are_emitted(tmp_path):
    entries, _ = _convert(tmp_path)
    rels = [e for e in entries if e.get("type") == "SysMLRelationship"]
    kinds = {r.get("relationship_kind") for r in rels}
    assert "connection" in kinds
    assert "binding" in kinds


def test_relationship_endpoints_resolve_to_resource_ids(tmp_path):
    entries, _ = _convert(tmp_path)
    ids = {e["identifier"] for e in entries}
    rels = [e for e in entries if e.get("type") == "SysMLRelationship"]
    resolved = [r for r in rels if r.get("source") and r.get("target")]
    assert resolved, "no relationship resolved both endpoints"
    for r in resolved:
        assert r["source"][0] in ids
        assert r["target"][0] in ids
