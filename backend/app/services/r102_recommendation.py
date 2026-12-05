"""Pure deterministic rule. No SQL, persistence, authorization or new threshold."""
from dataclasses import asdict
from math import isfinite

from app.p101_dev.contracts import Computed, DeclaredProvenance, MODEL_VERSION
from app.schemas.r102_recommendation import MaintenanceRecommendation, RecommendedAction
from app.p101_persistence.canonical import canonical_projection


LIMITS = [
    'Une anomalie statistique ne constitue ni un diagnostic de panne ni une prédiction de défaillance.',
    'La criticité, la charge et les limites constructeur ne sont pas connues : aucune priorité d’urgence ne peut être déduite.',
    'Instantané rétrospectif : la disponibilité des mesures à la date historique de la cible n’est pas attestée.',
    'Vérification humaine requise. Aucune intervention n’est créée automatiquement.',
]


def recommend(result, provenance):
    """Only called after P101's trusted server verification and scoped evaluation."""
    valid_provenance = (type(provenance) is DeclaredProvenance
        and isinstance(provenance.source_id, str) and bool(provenance.source_id.strip())
        and isinstance(provenance.declaration_ref, str) and bool(provenance.declaration_ref.strip())
        and type(provenance.synthetic) is bool and bool(provenance.evidence))
    base = dict(actions=[], limits=list(LIMITS), evidence={},
                provenance=asdict(provenance) if valid_provenance else {})
    if valid_provenance and provenance.synthetic:
        base['limits'].append('Données synthétiques de recette : aucune acquisition physique ni conclusion sur un équipement réel.')

    def unavailable(reason):
        return MaintenanceRecommendation(**base, status='UNAVAILABLE', reason=reason,
            title='Recommandation indisponible',
            explanation='Les données P101 ou leur provenance ne permettent pas une recommandation fiable.')

    if not valid_provenance:
        return unavailable('INVALID_PROVENANCE')
    if type(result) is not Computed:
        return unavailable(getattr(getattr(result, 'code', None), 'value', 'P101_NOT_COMPUTED'))
    stats = asdict(result.statistics)
    if (result.provenance != provenance or result.model_version != MODEL_VERSION
        or result.target.unit != '°C' or len(result.reference_ids) != 10
        or len(set(result.reference_ids)) != 10 or result.target.measurement_id in result.reference_ids
        or not all(type(v) in (int, float) and isfinite(v) for v in stats.values())
        or stats['sample_std'] <= 0 or stats['threshold'] <= 0 or stats['absolute_deviation'] < 0
        or type(result.score) is not int or result.score not in (0, 1)
        or type(result.is_alert) is not bool or result.is_alert != (result.score == 1)
        or result.is_alert != (stats['absolute_deviation'] > stats['threshold'])):
        return unavailable('INCONSISTENT_P101')
    base['evidence'] = dict(protocol_version=result.model_version,
        equipment_id=result.asset.equipment_id, sensor_id=result.asset.sensor_id,
        target_measurement_id=result.target.measurement_id, reference_ids=list(result.reference_ids),
        statistics=stats, input_sha256=result.input_sha256, details_sha256=result.details_sha256)
    # Stable across observation clocks, sensitive to every source row and policy.
    base['evidence']['business_sha256'] = canonical_projection(dict(
        asset=asdict(result.asset), target=asdict(result.target),
        references=[asdict(row) for row in result.references], policy=asdict(result.policy),
        provenance=asdict(provenance), protocol_version=result.model_version,
        rule_id='R102-THERMAL-P101', rule_version='1.0.0'), limit=32768).sha256
    if not result.is_alert:
        return MaintenanceRecommendation(**base, status='NO_ANOMALY', reason='P101_NO_ALERT',
            title='Aucune recommandation thermique',
            explanation='P101 ne signale pas d’anomalie statistique. Cela ne garantit pas l’absence de panne.')
    base['actions'] = [
        RecommendedAction(title='Vérifier la mesure et le capteur',
            justification='Confirmer la mesure cible avec un moyen adapté et contrôler le montage du capteur avant toute conclusion.'),
        RecommendedAction(title='Comparer les conditions de fonctionnement',
            justification='Comparer charge, environnement et régime aux références P101 : un changement de contexte peut expliquer l’écart.'),
        RecommendedAction(title='Faire examiner les conditions thermiques par la maintenance',
            justification='Si l’écart est confirmé, vérifier refroidissement et ventilation selon les consignes constructeur et de sécurité du site.'),
    ]
    return MaintenanceRecommendation(**base, status='RECOMMENDED', reason='P101_THERMAL_ALERT',
        title='Vérifier l’anomalie thermique',
        explanation=f'P101 signale un écart absolu de {stats["absolute_deviation"]:g} °C à la moyenne des références '
                    f'({stats["mean"]:g} °C), supérieur à son seuil statistique de {stats["threshold"]:g} °C. '
                    'Cet écart peut être une hausse ou une baisse ; sa cause reste à vérifier.')
