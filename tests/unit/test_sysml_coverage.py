"""Pin the SysML v2 domain's coverage so docs/technical-debt.md cannot drift.

The debt register names 46 of 74 definition/usage types as routed and lists the 28 that
are not. Those numbers are only useful if something fails when they change, so this test
compares the route table against a snapshot of the parser's definition/usage types.

The snapshot is deliberately checked in rather than computed from sysmlpy at test time: a
grammar change upstream should be a deliberate update to this file, not a silent change to
what "covered" means.
"""
import re
from pathlib import Path

ROUTES = Path(__file__).resolve().parents[2] / "app/api/adapter/namespaces/sysml/routes.py"

# sysmlpy grammar classes ending in Definition/Usage, snapshot 2026-11-15
UNIVERSE = [
    "ActionDefinition",
    "ActionUsage",
    "AllocationDefinition",
    "AllocationUsage",
    "AnalysisCaseDefinition",
    "AnalysisCaseUsage",
    "AssertConstraintUsage",
    "AttributeDefinition",
    "AttributeUsage",
    "CalculationDefinition",
    "CalculationUsage",
    "CaseDefinition",
    "CaseUsage",
    "ConcernDefinition",
    "ConcernUsage",
    "ConnectionDefinition",
    "ConnectionUsage",
    "ConstraintDefinition",
    "ConstraintUsage",
    "DefaultReferenceUsage",
    "Definition",
    "EffectBehaviorUsage",
    "EndFeatureUsage",
    "EnumerationDefinition",
    "FlowConnectionDefinition",
    "FlowConnectionUsage",
    "FlowDefinition",
    "IndividualDefinition",
    "IndividualUsage",
    "InteractionDefinition",
    "InteractionUsage",
    "InterfaceDefinition",
    "InterfaceUsage",
    "ItemDefinition",
    "ItemUsage",
    "MetadataDefinition",
    "MetadataUsage",
    "ObjectiveRequirementUsage",
    "OccurrenceDefinition",
    "PartDefinition",
    "PartUsage",
    "PerformActionUsage",
    "PerformedActionUsage",
    "PortDefinition",
    "PortUsage",
    "PortionUsage",
    "ReferenceUsage",
    "RenderingDefinition",
    "RenderingUsage",
    "RequirementConstraintUsage",
    "RequirementDefinition",
    "RequirementUsage",
    "SatisfyRequirementUsage",
    "StateAcceptActionUsage",
    "StateActionUsage",
    "StateAssignmentActionUsage",
    "StateDefinition",
    "StateSendActionUsage",
    "StateUsage",
    "SubjectUsage",
    "SuccessionFlowConnectionUsage",
    "TargetTransitionUsage",
    "TransitionUsage",
    "Usage",
    "UseCaseDefinition",
    "UseCaseUsage",
    "VerificationCaseDefinition",
    "VerificationCaseUsage",
    "VerifyRequirementUsage",
    "ViewDefinition",
    "ViewRenderingUsage",
    "ViewUsage",
    "ViewpointDefinition",
    "ViewpointUsage"
]

# routed today; must equal the register's "covered" figure
COVERED = [
    "ActionDefinition",
    "ActionUsage",
    "AllocationDefinition",
    "AllocationUsage",
    "AnalysisCaseDefinition",
    "AnalysisCaseUsage",
    "AttributeDefinition",
    "AttributeUsage",
    "CalculationDefinition",
    "CalculationUsage",
    "CaseDefinition",
    "CaseUsage",
    "ConcernDefinition",
    "ConcernUsage",
    "ConnectionDefinition",
    "ConnectionUsage",
    "ConstraintDefinition",
    "ConstraintUsage",
    "Definition",
    "EnumerationDefinition",
    "FlowDefinition",
    "InterfaceDefinition",
    "InterfaceUsage",
    "ItemDefinition",
    "ItemUsage",
    "OccurrenceDefinition",
    "PartDefinition",
    "PartUsage",
    "PortDefinition",
    "PortUsage",
    "ReferenceUsage",
    "RenderingDefinition",
    "RenderingUsage",
    "RequirementDefinition",
    "RequirementUsage",
    "StateDefinition",
    "StateUsage",
    "Usage",
    "UseCaseDefinition",
    "UseCaseUsage",
    "VerificationCaseDefinition",
    "VerificationCaseUsage",
    "ViewDefinition",
    "ViewUsage",
    "ViewpointDefinition",
    "ViewpointUsage"
]

# routed nowhere; implementing one of these means editing this list on purpose
UNROUTED = [
    "AssertConstraintUsage",
    "DefaultReferenceUsage",
    "EffectBehaviorUsage",
    "EndFeatureUsage",
    "FlowConnectionDefinition",
    "FlowConnectionUsage",
    "IndividualDefinition",
    "IndividualUsage",
    "InteractionDefinition",
    "InteractionUsage",
    "MetadataDefinition",
    "MetadataUsage",
    "ObjectiveRequirementUsage",
    "PerformActionUsage",
    "PerformedActionUsage",
    "PortionUsage",
    "RequirementConstraintUsage",
    "SatisfyRequirementUsage",
    "StateAcceptActionUsage",
    "StateActionUsage",
    "StateAssignmentActionUsage",
    "StateSendActionUsage",
    "SubjectUsage",
    "SuccessionFlowConnectionUsage",
    "TargetTransitionUsage",
    "TransitionUsage",
    "VerifyRequirementUsage",
    "ViewRenderingUsage"
]


def routed_kinds():
    src = ROUTES.read_text()
    return {cls for _, cls in re.findall(r"'(\w+)':\s*SysML(\w+),", src)}


def test_routed_kind_count_matches_register():
    assert len(routed_kinds()) == 65, (
        "route table changed: update docs/technical-debt.md and this test together")


def test_covered_definition_usage_types():
    got = {t for t in UNIVERSE if t in routed_kinds()}
    assert got == set(COVERED), (
        f"coverage moved. now routed but unlisted: {sorted(got - set(COVERED))}; "
        f"listed but no longer routed: {sorted(set(COVERED) - got)}")


def test_unrouted_list_is_exact():
    got = {t for t in UNIVERSE if t not in routed_kinds()}
    assert got == set(UNROUTED), (
        f"gap list moved. newly routed (remove from debt register): "
        f"{sorted(set(UNROUTED) - got)}; newly unrouted: {sorted(got - set(UNROUTED))}")


def test_seeder_is_narrower_than_routes():
    """The real ingest limit: routing covers more kinds than the seeder can populate."""
    seed = (ROUTES.parent / "seeder.py").read_text()
    seeded = {m for _, m in re.findall(r"['\"](\w+)['\"]:\s*SysML(\w+)", seed)}
    assert len(seeded) == 23, (
        "seeder map changed: docs/technical-debt.md states 23 ingestable classes")
    assert seeded <= routed_kinds() | {"Namespace", "Type"}, (
        "seeder creates a kind that is neither routed nor a known unrouted class")


def test_known_unrouted_classes_are_the_documented_ones():
    """`Namespace` and `Type` have resource classes and no route. Debt item 6.

    When they are routed, this fails: delete them here and in the register.
    """
    seed = (ROUTES.parent / "seeder.py").read_text()
    seeded = {m for _, m in re.findall(r"['\"](\w+)['\"]:\s*SysML(\w+)", seed)}
    unrouted_but_seeded = seeded - routed_kinds()
    assert unrouted_but_seeded == {"Namespace", "Type"}, (
        f"unrouted seeded classes changed: {sorted(unrouted_but_seeded)}")
