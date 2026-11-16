import json
import logging
import os

from app.api.adapter.namespaces.sysml.repository import get_sysml_repository
from pyoslc.resources.domains.sysml import (
    SysMLElement,
    SysMLRelationship,
    SysMLNamespace,
    SysMLType,
    SysMLPackage,
    SysMLDefinition,
    SysMLUsage,
    SysMLItemDefinition,
    SysMLItemUsage,
    SysMLPartDefinition,
    SysMLPartUsage,
    SysMLPortDefinition,
    SysMLPortUsage,
    SysMLRequirementDefinition,
    SysMLRequirementUsage,
    SysMLAttributeDefinition,
    SysMLAttributeUsage,
    SysMLConnectionDefinition,
    SysMLConnectionUsage,
    SysMLInterfaceDefinition,
    SysMLInterfaceUsage,
    SysMLAllocationDefinition,
    SysMLAllocationUsage,
    SysMLActionDefinition,
    SysMLActionUsage,
    SysMLAnalysisCaseDefinition,
    SysMLAnalysisCaseUsage,
    SysMLBehavior,
    SysMLBindingConnectorAsUsage,
    SysMLCalculationDefinition,
    SysMLCalculationUsage,
    SysMLCaseDefinition,
    SysMLCaseUsage,
    SysMLClass,
    SysMLClassifier,
    SysMLConcernDefinition,
    SysMLConcernUsage,
    SysMLConjugatedPortDefinition,
    SysMLConnectorAsUsage,
    SysMLConstraintDefinition,
    SysMLConstraintUsage,
    SysMLDataType,
    SysMLEnumerationDefinition,
    SysMLEnumerationUsage,
    SysMLFeature,
    SysMLIndividualDefinition,
    SysMLIndividualUsage,
    SysMLPortionUsage,
    SysMLSatisfyRequirementUsage,
    SysMLVerifyRequirementUsage,
    SysMLRequirementConstraintUsage,
    SysMLTransitionUsage,
    SysMLTargetTransitionUsage,
    SysMLMetadataDefinition,
    SysMLMetadataUsage,
    SysMLFlowDefinition,
    SysMLFlowUsage,
    SysMLFunction,
    SysMLLibraryPackage,
    SysMLOccurrenceDefinition,
    SysMLOccurrenceUsage,
    SysMLPredicate,
    SysMLReferenceUsage,
    SysMLRenderingDefinition,
    SysMLRenderingUsage,
    SysMLStateDefinition,
    SysMLStateUsage,
    SysMLStructure,
    SysMLSuccessionAsUsage,
    SysMLUseCaseDefinition,
    SysMLUseCaseUsage,
    SysMLVerificationCaseDefinition,
    SysMLVerificationCaseUsage,
    SysMLViewDefinition,
    SysMLViewUsage,
    SysMLViewpointDefinition,
    SysMLViewpointUsage,
)

logger = logging.getLogger(__name__)

_TYPE_MAP = {
    'SysMLElement': SysMLElement,
    'SysMLRelationship': SysMLRelationship,
    'SysMLNamespace': SysMLNamespace,
    'SysMLType': SysMLType,
    'SysMLPackage': SysMLPackage,
    'SysMLDefinition': SysMLDefinition,
    'SysMLUsage': SysMLUsage,
    'SysMLItemDefinition': SysMLItemDefinition,
    'SysMLItemUsage': SysMLItemUsage,
    'SysMLPartDefinition': SysMLPartDefinition,
    'SysMLPartUsage': SysMLPartUsage,
    'SysMLPortDefinition': SysMLPortDefinition,
    'SysMLPortUsage': SysMLPortUsage,
    'SysMLRequirementDefinition': SysMLRequirementDefinition,
    'SysMLRequirementUsage': SysMLRequirementUsage,
    'SysMLAttributeDefinition': SysMLAttributeDefinition,
    'SysMLAttributeUsage': SysMLAttributeUsage,
    'SysMLConnectionDefinition': SysMLConnectionDefinition,
    'SysMLConnectionUsage': SysMLConnectionUsage,
    'SysMLInterfaceDefinition': SysMLInterfaceDefinition,
    'SysMLInterfaceUsage': SysMLInterfaceUsage,
    'SysMLAllocationDefinition': SysMLAllocationDefinition,
    'SysMLAllocationUsage': SysMLAllocationUsage,
    # SysML v2.0 names for the draft names still modelled above
    'SysMLIndividualDefinition': SysMLIndividualDefinition,
    'SysMLIndividualUsage': SysMLIndividualUsage,
    'SysMLPortionUsage': SysMLPortionUsage,
    'SysMLSatisfyRequirementUsage': SysMLSatisfyRequirementUsage,
    'SysMLVerifyRequirementUsage': SysMLVerifyRequirementUsage,
    'SysMLRequirementConstraintUsage': SysMLRequirementConstraintUsage,
    'SysMLTransitionUsage': SysMLTransitionUsage,
    'SysMLTargetTransitionUsage': SysMLTargetTransitionUsage,
    'SysMLMetadataDefinition': SysMLMetadataDefinition,
    'SysMLMetadataUsage': SysMLMetadataUsage,
    'SysMLFlowConnectionDefinition': SysMLFlowDefinition,
    'SysMLFlowConnectionUsage': SysMLFlowUsage,
    'SysMLViewRenderingDefinition': SysMLRenderingDefinition,
    'SysMLViewRenderingUsage': SysMLRenderingUsage,
    'SysMLActionDefinition': SysMLActionDefinition,
    'SysMLActionUsage': SysMLActionUsage,
    'SysMLAnalysisCaseDefinition': SysMLAnalysisCaseDefinition,
    'SysMLAnalysisCaseUsage': SysMLAnalysisCaseUsage,
    'SysMLBehavior': SysMLBehavior,
    'SysMLBindingConnectorAsUsage': SysMLBindingConnectorAsUsage,
    'SysMLCalculationDefinition': SysMLCalculationDefinition,
    'SysMLCalculationUsage': SysMLCalculationUsage,
    'SysMLCaseDefinition': SysMLCaseDefinition,
    'SysMLCaseUsage': SysMLCaseUsage,
    'SysMLClass': SysMLClass,
    'SysMLClassifier': SysMLClassifier,
    'SysMLConcernDefinition': SysMLConcernDefinition,
    'SysMLConcernUsage': SysMLConcernUsage,
    'SysMLConjugatedPortDefinition': SysMLConjugatedPortDefinition,
    'SysMLConnectorAsUsage': SysMLConnectorAsUsage,
    'SysMLConstraintDefinition': SysMLConstraintDefinition,
    'SysMLConstraintUsage': SysMLConstraintUsage,
    'SysMLDataType': SysMLDataType,
    'SysMLEnumerationDefinition': SysMLEnumerationDefinition,
    'SysMLEnumerationUsage': SysMLEnumerationUsage,
    'SysMLFeature': SysMLFeature,
    'SysMLFlowDefinition': SysMLFlowDefinition,
    'SysMLFlowUsage': SysMLFlowUsage,
    'SysMLFunction': SysMLFunction,
    'SysMLLibraryPackage': SysMLLibraryPackage,
    'SysMLOccurrenceDefinition': SysMLOccurrenceDefinition,
    'SysMLOccurrenceUsage': SysMLOccurrenceUsage,
    'SysMLPredicate': SysMLPredicate,
    'SysMLReferenceUsage': SysMLReferenceUsage,
    'SysMLRenderingDefinition': SysMLRenderingDefinition,
    'SysMLRenderingUsage': SysMLRenderingUsage,
    'SysMLStateDefinition': SysMLStateDefinition,
    'SysMLStateUsage': SysMLStateUsage,
    'SysMLStructure': SysMLStructure,
    'SysMLSuccessionAsUsage': SysMLSuccessionAsUsage,
    'SysMLUseCaseDefinition': SysMLUseCaseDefinition,
    'SysMLUseCaseUsage': SysMLUseCaseUsage,
    'SysMLVerificationCaseDefinition': SysMLVerificationCaseDefinition,
    'SysMLVerificationCaseUsage': SysMLVerificationCaseUsage,
    'SysMLViewDefinition': SysMLViewDefinition,
    'SysMLViewUsage': SysMLViewUsage,
    'SysMLViewpointDefinition': SysMLViewpointDefinition,
    'SysMLViewpointUsage': SysMLViewpointUsage,
    # resource classes without a model kind yet; listed so the gap is visible
    # rather than silently skipped (docs/technical-debt.md item 2)
}

_seeded = False


def seed_saturn_v(model_path=None):
    global _seeded
    if _seeded:
        return

    if model_path is None:
        base_dir = os.path.abspath(os.path.dirname(__file__))
        model_path = os.path.join(
            base_dir, '..', '..', '..', '..', '..',
            'examples', 'saturn_v', 'saturn_v.json'
        )
        model_path = os.path.normpath(model_path)

    if not os.path.exists(model_path):
        logger.warning('Saturn V model file not found at %s', model_path)
        return

    with open(model_path, 'r', encoding='utf-8') as f:
        elements = json.load(f)

    repo = get_sysml_repository()

    for entry in elements:
        type_name = entry.pop('type', None)
        if not type_name:
            logger.warning('Skipping element without type field: %s', entry.get('identifier'))
            continue

        resource_class = _TYPE_MAP.get(type_name)
        if not resource_class:
            logger.warning('Unknown SysML type %s, skipping', type_name)
            continue

        identifier = entry.get('identifier')
        if not identifier:
            logger.warning('Skipping element without identifier: %s', type_name)
            continue

        existing = repo.find(identifier)
        if existing:
            continue

        resource = resource_class()
        resource.from_json(entry)
        repo.create(resource)

    _seeded = True
    logger.info('Seeded %d SysML elements from Saturn V model', len(elements))
