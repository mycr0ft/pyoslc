# Technical debt

Measured debt, with the reproduction for each figure. Items are ranked by what they cost
a user of the domain, not by implementation effort.

## SysML v2 domain coverage

Measured 2026-11-15 at `3fb9004` (converter tests), against `sysmlpy`'s SysML v2 grammar
classes as the universe of definition/usage types.

### What is covered

| Layer | Count | Note |
|---|---|---|
| Resource kinds routed | 77 | path entries 81 (4 are v2.0 aliases); `List` + `Item` per class |
| Definition/usage types routed | 56 of 74 | 76% |
| Classes the seeder can populate | 81 | all 77 resource classes plus 4 v2.0 alias names |
| Resource classes defined | 77 | all routed |
| Vocabulary terms | 529 | all unique |

Two counts look wrong until you know the hierarchy: `/oslc/sysml/namespace` returns every
resource (142 in the Saturn V seed) and `/oslc/sysml/type` almost every one (138), because
`Namespace` is a supertype of every element and `Type` of everything below it. The filter
is `isinstance`, so the collections are large by construction, not by leak.

HTTP verbs: every routed kind supports collection `GET`/`POST` and item `GET`/`DELETE`;
only `element` and `relationship` accept `PUT`. That is a deliberate-looking append-only
posture but nothing documents it as such.

### The gap, grouped

28 definition/usage types are not routed. They cluster, which is why the total
understates the damage to a client.

| Area | Types | Consequence |
|---|---|---|
| ~~Metadata~~ | ~~`MetadataDefinition`, `MetadataUsage`~~ | **DONE 2026-11-15.** Resource classes emitting their own `rdf:type` and `annotatedElement`, routes with POST, seeder keys, and a behavioural test that a metadata usage keeps its type and its annotated element. |
| Requirement specializations | ~~`SatisfyRequirementUsage`, `VerifyRequirementUsage`, `RequirementConstraintUsage`~~ (done) · `ObjectiveRequirementUsage`, `AssertConstraintUsage` (open) | Satisfy and verify are how v2 records that a requirement is met. The three that carry the claim now exist; the two remaining are the objective and assertion variants. |
| Action/state specializations | `PerformActionUsage`, `PerformedActionUsage`, `StateActionUsage`, `StateAcceptActionUsage`, `StateAssignmentActionUsage`, `StateSendActionUsage`, `EffectBehaviorUsage` | Behaviour is routed as `actionUsage`/`stateUsage` only; specializations degrade to the parent kind. |
| ~~Transitions~~ | ~~`TransitionUsage`, `TargetTransitionUsage`~~ | **DONE 2026-11-15.** Resource classes carrying source, target, trigger, guard and effect; routes with POST; seeder keys; four tests, including one that a non-URI guard stays a literal and one that a target transition keeps both types. |
| ~~Individuals and portions~~ | ~~`IndividualDefinition`, `IndividualUsage`, `PortionUsage`~~ | **DONE 2026-11-15.** Specific types emitted; `PortionUsage` carries `portionKind` through the parent, which encodes it as an enumeration URI — the subclass normalises the value and refuses to emit it twice. |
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

### Routing and ingest now agree (was: routing wider than ingest)

The seeder's type map had 23 entries against 65 routed kinds, and a model element of an
unseeded kind fell back to `Usage` or `Element`: the resource existed, answered queries,
and had lost its specific type. That is why the vehicle fixture converted to 51 resources
with no `ActionUsage` among them despite actions being routed.

**Fixed 2026-11-15:** the map now carries all 67 resource classes plus the 4 v2.0 alias
names (71 entries). The remaining coverage question is no longer the ingest path but the
28 definition/usage types that have no resource class at all.

### Also unmodelled: the KerML layer

`Import`, `Membership`, `Annotation`/`Comment`, `Specialization`, `Typing`, `Subsetting`,
`Redefinition`, `Multiplicity`, `Conjugation`, and the expression kinds are carried as
properties on resources, not as resources. That is a defensible choice for a join
interface; it is not stated anywhere, so it reads as an oversight.

### Ranked work items

Each with the acceptance check that says it is done. Status as of 2026-11-15.

1. **Rename flow and rendering kinds to the v2.0 names** (`FlowConnection*`,
   `ViewRendering*`), keeping the old paths as aliases. Acceptance: a model with flows
   round-trips with the v2.0 type names; old paths still answer.
   **PARTIAL.** The paths now exist and both answer
   (`/flowConnectionDefinition`, `/flowConnectionUsage`, `/viewRenderingDefinition`,
   `/viewRenderingUsage`), vocab terms added (`FlowConnection*`, `ViewRendering*`,
   `SuccessionFlowConnection*`), and the seeder accepts the v2.0 type names. What remains
   is canonicality: they alias onto `SysMLFlowDefinition` / `SysMLRenderingDefinition`, so
   `rdf:type` still emits the draft term. Fixing that means new resource classes and a
   migration note for clients reading the type.
2. ~~**`MetadataDefinition` / `MetadataUsage`**~~ — **DONE.** Resource classes
   (`SysMLMetadataDefinition`, `SysMLMetadataUsage`) emitting their own `rdf:type`, the
   latter also carrying `annotatedElement`; `/oslc/sysml/metadataDefinition` and
   `/metadataUsage` with GET on list and item, POST on list, DELETE on item; seeder keys
   for both; vocabulary terms were already present. Acceptance met and pinned by
   `tests/unit/test_sysml_metadata.py`: a metadata usage created through the API is served
   with `rdf:type` MetadataUsage and its annotated element, so it no longer degrades to
   generic `Usage` and an annotation can no longer lose what it annotates.
3. ~~**`TransitionUsage` / `TargetTransitionUsage`**~~ — **DONE.** `SysMLTransitionUsage`
   with source, target, trigger, guard and effect (URIRefs when they look like element
   references, literals otherwise, so a guard expression survives), `SysMLTargetTransitionUsage`
   keeping both types; routes, request models, parsers, seeder keys. Parented on `Usage`,
   not on a finer metaclass: the exact parent was not read out of the specification, and
   guessing it would be invention. Acceptance met and pinned by
   `tests/unit/test_sysml_transitions.py`.
4. ~~**`SatisfyRequirementUsage` / `VerifyRequirementUsage` /
   `RequirementConstraintUsage`**~~ — **DONE.** A shared `_RequirementClaimUsage` base
   carries both halves of a compliance claim, with the property names the specification
   uses on each side (`satisfyingElement`/`satisfiedRequirement` versus
   `verifyingElement`/`verifiedRequirement`) so satisfy and verify stay distinguishable — a
   satisfied requirement is a claim, a verified one is a claim with evidence behind it, and
   collapsing them is how a thread loses the difference. `RequirementConstraintUsage`
   carries `constrainedRequirement` and `requirementConstraintKind`. Routes, request
   models, parsers, seeder keys; four tests including one that verify does not reuse the
   satisfy vocabulary. Still open in this area: `ObjectiveRequirementUsage`,
   `AssertConstraintUsage`.
5. ~~**`IndividualDefinition` / `IndividualUsage` / `PortionUsage`**~~ — **DONE.** No
   invented properties: the specific `rdf:type` is the payload, except `PortionUsage`,
   where `portionKind` decides whether a portion is a snapshot or a timeslice and therefore
   whether it can be placed on a timeline. That property is owned by
   `SysMLOccurrenceUsage`, which encodes it as a URI to the enumeration literal, so this
   subclass normalises the value on the way in and converts back on the way out rather than
   emitting a second, differently-shaped triple. Pinned by
   `tests/unit/test_sysml_individuals.py`, including an assertion that exactly one
   `portionKind` triple is emitted.
6. ~~**Route `Namespace` and `Type`**~~ — **DONE.** Two route classes each (list GET, item
   GET/DELETE), path-map entries, registration. POST withheld: no request model exists,
   and inventing one would be debt of a different kind. Note the collections are large by
   construction (Namespace is a supertype of everything).
7. ~~**`PUT` on all kinds, or document append-only as the contract**~~ — **DONE**, by
   documentation. `docs/sysml-domain-contract.md` states the append-only position, why
   editing an assertion destroys the evidence it carries, and that PUT on anything other
   than `element` and `relationship` returning 405 is deliberate. Pinned by
   `tests/unit/test_sysml_verbs.py`: every kind readable, PUT set exactly those two kinds,
   POST exempt set exactly `namespace` and `type`, and no creatable kind without DELETE.
   Implementing PUT on 71 kinds was rejected as new debt wearing the costume of old debt.
8. ~~**De-duplicate the 5 vocabulary terms**~~ — **DONE.** `StateUsage`, `FlowUsage`,
   `ownedEnumeration`, `stateDefinition`, `viewDefinition` each appeared twice; 528 terms
   became 523 unique, then 529 with the v2.0 additions. All 529 unique.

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

## OSLC SysML draft alignment

Measured 2026-11-15. The draft's namespaces are `open-services.net/ns/sysmlv2#` for SysML
and `ns/kerml#` for KerML; this domain serves SysML v2's own vocabulary
(`omg.org/spec/sysml/vocabulary#`).

**Vocabulary difference: CLOSED.** Every SysML-typed resource is now also typed in the draft
namespace, so a client written to either recognises it. Done at serialisation time in
`draft_vocabulary.add_draft_typing` rather than in 77 resource classes, because the kinds and
their names are identical and only the namespace differed. The mirroring count is reported in
the `X-SysML-Draft-Types` header (767 triples on the seeded `/element` collection) so a client
can see it happened rather than take a document's word for it. Pinned by
`tests/unit/test_sysml_draft_vocabulary.py`.

**Conformance: a self-check, not a certification.** `conformance.check()` runs 28 clauses over
four collections: identity (`dcterms:identifier`), a SysML v2 type, the mirrored draft type,
the advertised `Oslc-Core-Version`, JSON-LD parseability, and resource-count agreement between
the two renderings. All 28 pass. It is deliberately not a claim of conformance: the service
still advertises OSLC Core 2.0 shapes rather than the draft's conformance clauses, and KerML
resources are not served at all.

Two defects surfaced while writing the check, both worth recording because both inflate
results:

- the first version tested whether a namespace *string* appeared in a resource block, which
  counts a property prefix as a type and so passed on resources carrying no type at all. It
  now reads `rdf:type` triples.
- `/element` did not mirror the draft type, because `SysMLElementList` / `SysMLElementItem`
  carried their own copy of the serialisation path instead of delegating to the shared
  helpers. The copy is the defect. Both now delegate, and the `PUT` that the delegation first
  dropped was caught by `test_sysml_verbs.py` rather than by a reviewer.
