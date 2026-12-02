// Test-only FastAPI DTO serialized from the existing synthetic recipe (IDs 19–29).
// Generated offline with snapshot_observed_at=2026-12-02T00:00:00Z; not an HTTP capture.
// Keeps backend nulls, three actions, five limits and real serialization of evidence.
export const fastapiRecipeResponse = {
  "equipment_id": 4,
  "target_measurement_id": 29,
  "protocol_version": "p101-dev-stat-v1",
  "persisted": false,
  "provenance_source": "p101-dev-recipe-thermal-20261202",
  "synthetic": true,
  "recommendation": {
    "rule_id": "R102-THERMAL-P101",
    "rule_version": "1.0.0",
    "status": "RECOMMENDED",
    "reason": "P101_THERMAL_ALERT",
    "title": "Vérifier l’anomalie thermique",
    "explanation": "P101 signale un écart absolu de 25 °C à la moyenne des références (40 °C), supérieur à son seuil statistique de 4.47214 °C. Cet écart peut être une hausse ou une baisse ; sa cause reste à vérifier.",
    "priority": null,
    "actions": [
      {
        "title": "Vérifier la mesure et le capteur",
        "justification": "Confirmer la mesure cible avec un moyen adapté et contrôler le montage du capteur avant toute conclusion."
      },
      {
        "title": "Comparer les conditions de fonctionnement",
        "justification": "Comparer charge, environnement et régime aux références P101 : un changement de contexte peut expliquer l’écart."
      },
      {
        "title": "Faire examiner les conditions thermiques par la maintenance",
        "justification": "Si l’écart est confirmé, vérifier refroidissement et ventilation selon les consignes constructeur et de sécurité du site."
      }
    ],
    "limits": [
      "Une anomalie statistique ne constitue ni un diagnostic de panne ni une prédiction de défaillance.",
      "La criticité, la charge et les limites constructeur ne sont pas connues : aucune priorité d’urgence ne peut être déduite.",
      "Instantané rétrospectif : la disponibilité des mesures à la date historique de la cible n’est pas attestée.",
      "Vérification humaine requise. Aucune intervention n’est créée automatiquement.",
      "Données synthétiques de recette : aucune acquisition physique ni conclusion sur un équipement réel."
    ],
    "evidence": {
      "protocol_version": "p101-dev-stat-v1",
      "equipment_id": 4,
      "sensor_id": 5,
      "target_measurement_id": 29,
      "reference_ids": [
        19,
        20,
        21,
        22,
        23,
        24,
        25,
        26,
        27,
        28
      ],
      "statistics": {
        "mean": 40.0,
        "sample_std": 1.4907119849998598,
        "absolute_deviation": 25.0,
        "threshold": 4.47213595499958
      },
      "input_sha256": "3410f38e283738ffc966b67b12e18a65d7c2793f69341bac281ba0a03b90ad01",
      "details_sha256": "ebd508ccb58a5a65348b958b97bafde3c869e64dbf0a6e5d1f4d755dd91b675f"
    },
    "provenance": {
      "source_id": "p101-dev-recipe-thermal-20261202",
      "declaration_ref": "p101-synthetic-recipe-v1",
      "synthetic": true,
      "evidence": [
        {
          "kind": "source_manifest",
          "reference": "p101-dev-recipe-thermal-20261202",
          "sha256": "88a326118d70b71985bb4f92c0bbcc773beaa26cbe9a9122628cc54c1dd2ffe3"
        }
      ],
      "code_revision": null
    }
  },
  "status": "COMPUTED",
  "score": 1,
  "is_alert": true,
  "reference_ids": [
    19,
    20,
    21,
    22,
    23,
    24,
    25,
    26,
    27,
    28
  ],
  "statistics": {
    "mean": 40.0,
    "sample_std": 1.4907119849998598,
    "absolute_deviation": 25.0,
    "threshold": 4.47213595499958
  }
};
