"""Smoke-test the routes added for the technical-debt items: namespace, type, v2.0 aliases."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from app.api.adapter.namespaces.sysml.seeder import seed_saturn_v  # noqa: E402


def main():
    app = create_app(Config)
    with app.test_client() as c:
        seed_saturn_v()
        paths = [
            "/oslc/sysml/namespace",
            "/oslc/sysml/type",
            "/oslc/sysml/flowDefinition",
            "/oslc/sysml/flowConnectionDefinition",
            "/oslc/sysml/flowConnectionUsage",
            "/oslc/sysml/renderingDefinition",
            "/oslc/sysml/viewRenderingDefinition",
            "/oslc/sysml/viewRenderingUsage",
            "/oslc/sysml/partUsage",
        ]
        ok = True
        for p in paths:
            r = c.get(p, headers={"Accept": "application/rdf+xml"})
            body = r.get_data(as_text=True)
            n = body.count("<rdf:Description")
            status = "ok" if r.status_code == 200 else f"HTTP {r.status_code}"
            ok = ok and r.status_code == 200
            print(f"  {p:44s} {status:8s} {n:3d} resources")
        # an item route on a routed class must answer, not 404
        r = c.get("/oslc/sysml/namespace/nonexistent", headers={"Accept": "application/rdf+xml"})
        print(f"  {'/oslc/sysml/namespace/nonexistent':44s} HTTP {r.status_code} (404 expected: routed, no such id)")
        print("\n  all collections answered:", ok)
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
