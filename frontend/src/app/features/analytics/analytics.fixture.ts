// Test-only isolated source DTO; no DEV capture.
import { AnalyticsRead } from './analytics.model';
export const analyticsFixture:AnalyticsRead = {
  "scope": {
    "company_id": 1,
    "site_id": null,
    "equipment_id": null
  },
  "period": {
    "start_time": "2026-12-12T00:00:00Z",
    "end_time": "2026-12-13T00:00:00Z",
    "calculated_at": "2026-12-14T16:18:56.100747Z"
  },
  "equipment": {
    "total": 3,
    "operational": 3,
    "maintenance": 0,
    "out_of_service": 0,
    "other": 0,
    "distribution": [
      {
        "value": "operational",
        "count": 3
      }
    ],
    "operational_ratio": {
      "numerator": 3,
      "denominator": 3,
      "percentage": 100.0
    }
  },
  "signals": {
    "total": 3,
    "anomaly": 1,
    "action_required": 0,
    "insufficient_data": 2
  },
  "alerts": {
    "total": 1,
    "new": 1,
    "acknowledged": 0,
    "acknowledgement_ratio": {
      "numerator": 0,
      "denominator": 1,
      "percentage": 0.0
    },
    "acknowledgement_delay": {
      "value": null,
      "valid_values": 0,
      "eligible_records": 0,
      "coverage": {
        "numerator": 0,
        "denominator": 0,
        "percentage": null
      },
      "unit": "seconds"
    },
    "severity": [
      {
        "value": "UNAVAILABLE",
        "count": 1
      }
    ],
    "daily": [
      {
        "date": "2026-12-12",
        "count": 1
      }
    ]
  },
  "maintenance": {
    "open": {
      "total": 0,
      "planned": 0,
      "in_progress": 0,
      "other": 0,
      "priorities": {
        "total": 0,
        "low": 0,
        "medium": 0,
        "high": 0,
        "critical": 0,
        "other": 0,
        "distribution": []
      }
    },
    "overdue": {
      "overdue": 0,
      "planned_without_planned_at": 0
    },
    "completed": {
      "total": 0,
      "completed_without_completed_at": 0,
      "types": {
        "total": 0,
        "preventive": 0,
        "corrective": 0,
        "predictive": 0,
        "other": 0,
        "distribution": []
      }
    },
    "corrective": {
      "corrective_completed": 0,
      "completed_total": 0,
      "ratio": {
        "numerator": 0,
        "denominator": 0,
        "percentage": null
      }
    },
    "duration": {
      "value": null,
      "valid_values": 0,
      "eligible_records": 0,
      "coverage": {
        "numerator": 0,
        "denominator": 0,
        "percentage": null
      },
      "unit": "seconds"
    },
    "r102_conversion": {
      "numerator": 0,
      "denominator": 0,
      "percentage": null
    },
    "daily": [
      {
        "date": "2026-12-12",
        "count": 0
      }
    ]
  },
  "effectiveness": {
    "completed_total": 0,
    "eligible": 0,
    "evaluated": 0,
    "not_evaluated": 0,
    "coverage": {
      "numerator": 0,
      "denominator": 0,
      "percentage": null
    },
    "outcomes": [
      {
        "value": "EFFECTIVE",
        "count": 0
      },
      {
        "value": "PARTIALLY_EFFECTIVE",
        "count": 0
      },
      {
        "value": "INEFFECTIVE",
        "count": 0
      },
      {
        "value": "INSUFFICIENT_DATA",
        "count": 0
      }
    ],
    "global_effectiveness_rate": null,
    "interpretation": "Dernière évaluation connue par intervention éligible terminée dans la période ; aucune comparaison globale d’efficacité ni causalité démontrée."
  },
  "documentation": {
    "downtime": {
      "total_minutes": 0.0,
      "total_hours": 0.0,
      "coverage": {
        "valid_values": 0,
        "eligible_records": 0,
        "ratio": {
          "numerator": 0,
          "denominator": 0,
          "percentage": null
        }
      }
    },
    "cost_coverage": {
      "valid_values": 0,
      "eligible_records": 0,
      "ratio": {
        "numerator": 0,
        "denominator": 0,
        "percentage": null
      }
    },
    "currency": null
  },
  "data": {
    "sensor_coverage": {
      "equipments_total": 3,
      "equipments_with_active_sensor": 2,
      "coverage": {
        "numerator": 2,
        "denominator": 3,
        "percentage": 66.66666666666666
      }
    },
    "activity": {
      "measurements_total": 2,
      "active_sensors_total": 2,
      "active_sensors_with_measurement": 2,
      "active_sensors_reporting_ratio": {
        "numerator": 2,
        "denominator": 2,
        "percentage": 100.0
      }
    },
    "quality": {
      "total": 2,
      "good": 2,
      "suspect": 0,
      "bad": 0,
      "missing": 0,
      "estimated": 0,
      "other": 0,
      "distribution": [
        {
          "value": "good",
          "count": 2
        }
      ],
      "good_ratio": {
        "numerator": 2,
        "denominator": 2,
        "percentage": 100.0
      }
    },
    "analysis_coverage": {
      "numerator": 1,
      "denominator": 2,
      "percentage": 50.0
    },
    "provenance": [
      {
        "value": "SYNTHETIC",
        "count": 0
      },
      {
        "value": "DECLARED_NON_SYNTHETIC",
        "count": 0
      },
      {
        "value": "UNKNOWN",
        "count": 1
      }
    ]
  },
  "ranking": [
    {
      "id": 1,
      "name": "Pump 1",
      "code": "E1",
      "site_id": 1,
      "alerts": 1
    }
  ],
  "ranked_equipment_total": 1,
  "ranking_limit": 20,
  "sites": [
    {
      "id": 1,
      "name": "Site 1"
    }
  ],
  "equipments": [
    {
      "id": 1,
      "name": "Pump 1",
      "site_id": 1
    },
    {
      "id": 2,
      "name": "Pump 2",
      "site_id": 1
    },
    {
      "id": 3,
      "name": "Pump 3",
      "site_id": 1
    }
  ],
  "limitations": [
    "Les états équipement, signaux et interventions ouvertes sont actuels, indépendamment de la période.",
    "Anomalie et action requise peuvent se recouper ; absence d’analyse ne signifie pas absence d’anomalie.",
    "Alertes : cohorte de première détection enregistrée ; acquittement actuel. Durées : dossiers qualifiés uniquement, pas MTTR.",
    "R102 : cohorte de recommandations enregistrées pendant la période, décision et lien actuels.",
    "Arrêts déclarés potentiellement chevauchants ; coût monétaire non affiché faute de devise commune.",
    "Provenance : comptage des preuves analysées, non des anomalies physiques ; une déclaration non synthétique n’atteste pas son authenticité.",
    "Dernières évaluations lues sans recalcul ; données synthétiques, qualification industrielle et causalité non démontrées.",
    "Le taux d’observations anormales est différé ; MTBF, MTTR, ROI, disponibilité réelle et scores prédictifs sont exclus."
  ]
};
