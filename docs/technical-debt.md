# Technical debt

Measured debt, with the reproduction for each figure. Items are ranked by what they cost
a user of the domain, not by implementation effort.

## SysML v2 domain coverage

Measured 2026-11-15 at `3fb9004` (converter tests), against `sysmlpy`'s SysML v2 grammar
classes as the universe of definition/usage types.

### What is covered

| Layer | Count | Note |
|---|---|---|
| Resource kinds routed | 65 | 130 route classes, `List` + `Item` per kind |
| Definition/usage types routed | 46 of 74 | 62% of the metamodel's definition/usage types |
| Classes the seeder can populate | 23 | 31% — **the real ingest limit** |
| Resource classes defined | 66 | 2 unrouted: `SysMLNamespace`, `SysMLType` |
| Vocabulary terms | 528 | 523 unique; 5 duplicated |

HTTP verbs: every routed kind supports collection `GET`/`POST` and item `GET`/`DELETE`;
only `element` and `relationship` accept `PUT`. That is a deliberate-looking append-only
posture but nothing documents it as such.

### The gap, grouped

28 definition/usage types are not routed. They cluster, which is why the total
understates the damage to a client.

| Area | Types | Consequence |
|---|---|---|
| Metadata | `MetadataDefinition`, `MetadataUsage` | **Whole area absent.** Metadata is SysML v2's sanctioned annotation mechanism, including for traceability. The vocabulary lists both terms; no resource class exists. |
| Requirement specializations | `SatisfyRequirementUsage`, `VerifyRequirementUsage`, `RequirementConstraintUsage`, `ObjectiveRequirementUsage`, `AssertConstraintUsage` | Satisfy/verify are how v2 records that a requirement is met. A thread cannot express compliance on the model side. |
| Action/state specializations | `PerformActionUsage`, `PerformedActionUsage`, `StateActionUsage`, `StateAcceptActionUsage`, `StateAssignmentActionUsage`, `StateSendActionUsage`, `EffectBehaviorUsage` | Behaviour is routed as `actionUsage`/`stateUsage` only; specializations degrade to the parent kind. |
| Transitions | `TransitionUsage`, `TargetTransitionUsage` | State machines lose their edges. |
| Individuals and portions | `IndividualDefinition`, `IndividualUsage`, `PortionUsage` | Individual occurrences and temporal portions unsupported. |
| Interaction | `InteractionDefinition`, `InteractionUsage` | Unsupported. |
| Views | `ViewRenderingUsage` | Rendering is routed under the older name. |
| Misc | `SubjectUsage`, `EndFeatureUsage`, `DefaultReferenceUsage` | Unsupported. |

### Two of the gaps are naming drift, not missing work

`FlowDefinition` / `FlowUsage` are routed; SysML v2.0 names these
`FlowConnectionDefinition` / `FlowConnectionUsage`, and the vocabulary contains no
`FlowConnection` term at all. `RenderingDefinition` / `RenderingUsage` have the same
problem against `ViewRendering*`. A v2 model's flows are therefore served under names the
specification no longer uses, which is worse than serving nothing: the response looks
correct.

### Routing is wider than ingest

The seeder's type map has 23 entries. A model element of an unrouted or unseeded kind
falls back to `Usage` or `Element`: the resource exists, answers queries, and has lost its
specific type. This is why the vehicle fixture converts to 51 resources with no
`ActionUsage` among them, despite actions being routed. Anyone judging coverage from the
route table alone will overstate it.

### Also unmodelled: the KerML layer

`Import`, `Membership`, `Annotation`/`Comment`, `Specialization`, `Typing`, `Subsetting`,
`Redefinition`, `Multiplicity`, `Conjugation`, and the expression kinds are carried as
properties on resources, not as resources. That is a defensible choice for a join
interface; it is not stated anywhere, so it reads as an oversight.

### Ranked work items

Each with the acceptance check that says it is done.

1. **Rename flow and rendering kinds to the v2.0 names** (`FlowConnection*`,
   `ViewRendering*`), keeping the old paths as aliases. Acceptance: a model with flows
   round-trips with the v2.0 type names; old paths still answer.
2. **`MetadataDefinition` / `MetadataUsage`**: resource class, route entry, seeder
   mapping, vocabulary term already present. Acceptance: a model with metadata usages
   seeds and serves them as metadata, not as generic `Usage`.
3. **`TransitionUsage` / `TargetTransitionUsage`.** Acceptance: a state machine's
   transitions appear as relationships with source and target.
4. **`SatisfyRequirementUsage` / `VerifyRequirementUsage` /
   `RequirementConstraintUsage`.** Acceptance: a satisfy relationship resolves to the
   requirement and the element that satisfies it.
5. **`IndividualDefinition` / `IndividualUsage` / `PortionUsage`.**
6. **Route `Namespace` and `Type`** — the classes already exist, so this is a map entry.
7. **`PUT` on all kinds, or document append-only as the contract.** Acceptance: either
   the verb matrix is uniform, or the README says why it is not.
8. **De-duplicate the 5 vocabulary terms** (`StateUsage`, `FlowUsage`,
   `ownedEnumeration`, `stateDefinition`, `viewDefinition`).

### Reproduction

```sh
# routed kinds and verbs
grep -oE "'[a-zA-Z]+':\s*SysML[a-zA-Z]+," app/api/adapter/namespaces/sysml/routes.py

# universe of definition/usage types (from the parser)
python - <<'PY'
import re, pathlib
g = pathlib.Path.home() / "proj/sysmlpy/src/sysmlpy/grammar/classes.py"
names = set(re.findall(r"^class\s+([A-Z]\w+)", g.read_text(), re.M))
print(sorted(n for n in names if re.search(r"(Definition|Usage)$", n)))
PY
```

`tests/unit/test_sysml_coverage.py` pins the current 46/74 and the documented gap list, so
this register cannot silently drift from the code.
