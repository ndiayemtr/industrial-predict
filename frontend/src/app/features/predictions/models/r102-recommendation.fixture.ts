// Explicit test fixture; never used by the application.
import { MaintenanceRecommendation } from './r102-recommendation.model';

export const r102Fixture: MaintenanceRecommendation = {
  rule_id: 'R102-THERMAL-P101', rule_version: '1.0.0', status: 'RECOMMENDED', reason: 'P101_THERMAL_ALERT',
  title: 'Vérifier l’anomalie thermique', explanation: 'Écart statistique P101 à vérifier.', priority: null,
  actions: [{ title: 'Vérifier la mesure', justification: 'Confirmer la mesure avant toute conclusion.' }],
  limits: ['Aucun diagnostic de panne.', 'Données synthétiques de recette.'],
  evidence: { protocol_version: 'p101-dev-stat-v1', equipment_id: 12, sensor_id: 20,
    target_measurement_id: 30, reference_ids: [1,2,3,4,5,6,7,8,9,10],
    statistics: { mean: 65, sample_std: 1, absolute_deviation: 5, threshold: 3 },
    input_sha256: 'a'.repeat(64), details_sha256: 'b'.repeat(64) },
  provenance: { source_id: 'test double', declaration_ref: 'test-manifest', synthetic: true,
    evidence: [{ kind: 'source_manifest', reference: 'test-manifest', sha256: 'c'.repeat(64) }] },
};
