"""Pin the verb matrix: docs/sysml-domain-contract.md says what the API promises.

The register's item 7 offered two honest closures - implement PUT everywhere, or write
down that the domain is append-only. The second was chosen, so the promise needs a test:
a kind that quietly gains or loses a verb is a contract change, not a detail.
"""
import re
from pathlib import Path

ROUTES = Path(__file__).resolve().parents[2] / "app/api/adapter/namespaces/sysml/routes.py"

PUT_ALLOWED = {"element", "relationship"}
POST_EXEMPT = {"namespace", "type"}      # no request model exists for these two


def verb_matrix():
    """kind -> set of HTTP methods, from the List/Item classes registered per path."""
    src = ROUTES.read_text()
    blocks, cur = {}, None
    for line in src.splitlines():
        m = re.match(r"^class (\w+)\((\w+)\):", line)
        if m:
            cur = m.group(1)
            blocks[cur] = set()
            continue
        m2 = re.match(r"^(\s+)def (get|post|put|delete)\(", line)
        if m2 and cur:
            blocks[cur].add(m2.group(2))

    pairs = re.findall(r"'(\w+)':\s*SysML(\w+),", src)
    matrix = {}
    for path, cls in pairs:
        verbs = blocks.get(f"SysML{cls}List", set()) | blocks.get(f"SysML{cls}Item", set())
        matrix[path] = verbs
    return matrix


def test_every_kind_is_readable():
    missing = [k for k, v in verb_matrix().items() if "get" not in v]
    assert not missing, f"kinds with no read path: {missing}"


def test_put_is_limited_to_the_two_updatable_kinds():
    with_put = {k for k, v in verb_matrix().items() if "put" in v}
    assert with_put == PUT_ALLOWED, (
        f"PUT set changed: {sorted(with_put)}. The domain is append-only by design; "
        f"adding PUT is a contract change and belongs in docs/sysml-domain-contract.md")


def test_only_the_documented_kinds_lack_post():
    without_post = {k for k, v in verb_matrix().items() if "post" not in v}
    assert without_post == POST_EXEMPT, (
        f"POST exempt set changed: {sorted(without_post)}; documented as {sorted(POST_EXEMPT)}")


def test_item_delete_exists_where_list_post_does():
    """Every creatable kind can also be removed administratively."""
    matrix = verb_matrix()
    for kind, verbs in matrix.items():
        if "post" in verbs:
            assert "delete" in verbs, f"{kind} accepts POST but cannot DELETE"
