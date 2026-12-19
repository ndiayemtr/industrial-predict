# PI-ML-07-A — Qualification descriptive de la condition observable

Livraison PI-ML-07-A validée humainement. La clôture officielle de PI-ML-07
prend effet avec la publication et la vérification de l'identité de
`main` local, `origin/main` et de la branche `main` sur GitHub.
La branche `codex/pi-ml-07-a`, issue de
`d554c13a16f89e5cfad136b7137e27d861e1fe71`, est conservée.

## Contrat livré

Le GET `/api/v1/equipment-monitoring/{equipment_id}` ajoute
`observable_condition` versionné `pi-ml-07-a-v1`. Les champs historiques du
détail, la liste, les KPI, les permissions et le périmètre entreprise sont
préservés. Les contrats sont définis dans
[equipment_monitoring.py](../backend/app/schemas/equipment_monitoring.py)
et restent réutilisables par PI-01.

| Champ | Règle |
| --- | --- |
| `evaluated_at` | Référence UTC unique du détail. Les dates de mesure et d'enregistrement postérieures sont exclues de la projection descriptive. |
| `data_coverage` | Capteurs pris en charge, avec mesure, avec témoin admissible, rapportés aux capteurs installés. Dernières mesures analysées rapportées aux capteurs avec mesure. Chaque couverture contient numérateur, dénominateur et ratio, nul au sens JSON si le dénominateur est zéro. Les effectifs par qualité déclarée concernent les dernières mesures. |
| `sensors[].latest_measurement` et `latest_analyzed_measurement` | Identifiant, date de mesure, âge en secondes, qualité déclarée et finitude. L'observation la plus récente prime sur une ancienne cible enregistrée plus tard. À date égale, l'identifiant de mesure départage les observations. |
| `sensors[].condition` | `STATISTICAL_DEVIATION`, `NO_DEVIATION_OBSERVED` ou `INDETERMINATE`. Une conclusion descriptive exige une dernière mesure analysée, un profil thermique en °C, une cible finie de qualité `good` et des témoins concordants. Les motifs de l'indétermination sont fournis. |
| `sensors[].evidence` | Distingue absence de mesure, absence de témoin admissible, dernière cible analysée historique et dernière mesure analysée. Les témoins de la dernière cible analysée sont identifiés par source et ID. Les effectifs total, avec alerte et sur des cibles plus anciennes ainsi que la divergence précèdent la limite de 20 témoins par capteur. L'historique EM-01 reste accessible dans les champs existants. |
| `maintenance_context` | Indicateur d'action EM-01 et totaux des recommandations/interventions. Le détail et les statuts restent dans les listes existantes. La clôture d'une intervention peut changer l'indicateur d'action, sans changer la condition observable. L'acquittement AL-01 n'est pas une entrée. |

Le [service EM-01](../backend/app/services/equipment_monitoring.py) réutilise
les sélections de mesures et la projection P101/R102. Deux lectures en lots
complètent le détail. Elles ne dépendent pas des limites d'affichage historiques
des 100 mesures par capteur et des 20 analyses par équipement.

Les témoins proviennent de prédictions `anomaly/statistical_deviation` aux
versions P101 reconnues, ou d'instantanés R102 `COMPUTED` exposant un
`protocol_version` reconnu. Les rattachements entreprise/équipement/capteur/
mesure restent contrôlés. Une prédiction expose `predicted_at` et sa date
d'enregistrement `created_at`. R102 expose `recorded_at` et laisse
`predicted_at` nul. Aucune date de calcul n'est reconstruite.

Le marquage distingue synthétique, déclaré non synthétique et indéterminé.
Chaque témoin conserve les motifs qui empêchent un usage opérationnel.
Aujourd'hui, l'éligibilité opérationnelle est toujours fausse et la fraîcheur
`NOT_QUALIFIED`. Les états descriptifs restent consultables, y compris pour
des données synthétiques, avec leur provenance affichable dans les preuves.
Les résultats P101 non conservés, abstentions et rejets ne sont pas
reconstruits à partir de l'absence d'un témoin.

## Décision et limites

**GO pour la qualification descriptive de la condition observable.**
**NO-GO pour le Health Score numérique opérationnel.** La formule 40/30/15/15
et ses seuils restent historiques. Failure Risk, RUL et les Health Scores
historiques sont exclus de la projection et les POST de calcul gardent leur 503.
Les rapports [PI-ML-04](pi-ml-04-failure-risk.md), [PI-ML-05](pi-ml-05-edp-failure-risk.md)
et [PI-ML-06](pi-ml-06-backblaze-failure-risk.md) conservent leurs conclusions et
réserves. Aucun entraînement, score global, migration, endpoint ni activation.

Une qualification industrielle exigerait des sources physiques traçables, les
dates de disponibilité et unités historiques attestées, des fenêtres et
cadences par usage, des règles de fraîcheur et de couverture validées par le
métier, des conditions de fonctionnement comparables et des critères de
performance et de décision fixés avant évaluation indépendante. Les mesures
présentes en base ne démontrent pas à elles seules leur disponibilité historique.
La couverture décrit le périmètre de capteurs, sans mesurer la continuité de
collecte ni la santé physique.

La livraison ne qualifie ni PostgreSQL ni un usage industriel. La qualification
PostgreSQL du contrat et des lectures est à prévoir dans PI-01 avant toute
activation opérationnelle. L'ouverture de PI-ML-08 reste une décision distincte.

Les réserves de provenance/licence, données synthétiques, causalité, efficacité
physique, restauration, recette multi-comptes et multi-entreprises exhaustive
et autres réserves historiques EM-01/AL-01/R102.5 restent ouvertes. La campagne
isolée et la validation humaine de la livraison conservent chacune leur périmètre.

## Vérification ciblée

**52 tests ciblés réussis en 40,96 s.** La validation automatisée se limite
à SQLite isolé et aux doubles de session ASGI. Aucun test relancé pour la clôture.
Les 732 avertissements concernent les usages existants de `datetime.utcnow`
dans les valeurs par défaut SQLAlchemy. La première tentative sous le bac à
sable a été interrompue pendant les contrôles ASGI. La campagne achevée a
utilisé l'autorisation d'exécution adaptée au harnais.

- `tests/core/test_equipment_monitoring.py`
- `tests/core/test_alerts.py`
- `tests/b2b_runtime/test_professional_predictions.py`
- `tests/b2b_runtime/test_runtime.py::test_other_generators_remain_closed`

Exemples effectivement vérifiés. Sans capteur, la couverture vaut
`{numerator: 0, denominator: 0, ratio: null}`. Une mesure #21 sans témoin et
une mesure #20 analysée donnent `HISTORICAL_ONLY` puis `INDETERMINATE`,
même si une preuve plus ancienne a été enregistrée après celle de #20.
Un ensemble de 22 témoins dont 21 avec alerte reste contradictoire alors que
les 20 témoins renvoyés portent tous une alerte. Un second capteur absent du
bloc historique de 20 analyses reste compté dans la couverture.

Les POST historiques Health Score et RUL répondent 503 dans le harnais.
Les suites historiques Health Score, le build et la recette navigateur n'ont
pas été exécutés. Aucune exécution PostgreSQL, activation DEV ou opération ADMIN.
