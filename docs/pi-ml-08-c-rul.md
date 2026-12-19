# PI-ML-08-C — Entraînement et évaluation RUL sur NASA C-MAPSS FD001

**Protocole exécuté conformément à PI-ML-08-B. NO-GO prédictif sur FD001
pour le candidat avec sa règle d'émission, et NO-GO opérationnel.**
La forêt retenue s'abstient sur les **115 décisions des deux tests finaux**.
La calibration a produit un rayon de **139,39 cycles**, supérieur à lui seul
à la largeur maximale de **120 cycles**. La qualification des intervalles
n'est pas acquise.

Branche `codex/pi-ml-08-rul`, base `a24d63dc45bfcc18eb4618ee9b050828d4968f79`.
Les quatre livrables de PI-ML-08-B sont conservés à l'identique. Le
[protocole figé](pi-ml-08-b-cmapss-fd001.md) et le
[manifeste du corpus](../experiments/cmapss_fd001_manifest.json) gouvernent
une seule campagne, `pi-ml-08-c-run-01`.

## Entraînement et sélection

Les 50 moteurs d'apprentissage ont fourni 1 694 décisions avant le cycle
terminal. Les 67 features sont le cycle courant, les trois réglages courants
et, pour chaque capteur, sa valeur courante, sa moyenne sur 30 cycles et
son écart entre les extrémités de la fenêtre. Cible non plafonnée en cycles.
Les graines de partition, préfixe, forêt et bootstrap sont respectivement
801, 802, 42 et 803.

La médiane constante a été ajustée sur les décisions d'apprentissage.
La médiane d'âge utilise uniquement les durées terminales des moteurs
d'apprentissage, conditionnées à la survie au cycle courant. Ridge
(`alpha=10`) a ajusté sa normalisation sur les mêmes données d'apprentissage.
La forêt comporte 200 arbres, profondeur 8, feuille minimale 10,
`max_features=sqrt`. Les estimateurs historiques médiane et forêt sont
réutilisés sans leurs contrats en heures.

| Validation, 15 moteurs et 15 décisions communes | MAE | RMSE | Biais signé |
| --- | ---: | ---: | ---: |
| Médiane constante | 51,47 | 73,63 | −40,27 |
| **Médiane d'âge, baseline retenue** | **35,03** | **49,18** | **−10,50** |
| Ridge | 39,33 | 54,13 | −10,86 |
| **Forêt, candidat retenu** | **36,41** | **53,14** | **−12,46** |

Toutes les valeurs du tableau sont en cycles. Le biais est la moyenne
de `prédiction − vérité`. La forêt est le meilleur des deux candidats sur
la validation. Son MAE est supérieur de 3,93 % à celui de la baseline d'âge.
Le critère de gain de 10 % porte sur le test officiel, conformément au protocole.

## Gel, incertitude et tests finaux

Le modèle et la baseline ont été choisis sur la validation. Le rayon
conforme nominal à 90 % a ensuite été déterminé à partir du **19e résidu
absolu ordonné sur 20 moteurs distincts** de calibration, sans interpolation.
La calibration a produit le rayon `q = 139,39292393225676` cycles. Pour une
estimation ponctuelle non négative, la largeur de
`[max(0, estimation − q), estimation + q]` est au moins `q`. La règle
d'abstention s'applique donc même lorsque la borne basse vaut zéro.

| Étape | Heure UTC le 19 décembre 2026 |
| --- | --- |
| Sélection et empreinte de l'artefact | 12:52:03.758692 |
| Gel de la calibration et des règles | 12:52:04.119966 |
| Scellement des sorties des deux tests sans labels | 12:52:04.649507 |
| Ouverture des labels réservés pour le rapprochement | 12:52:04.662372 |

Les empreintes de cette chaîne ont été relues et concordent. Le test interne
utilise un seul préfixe figé par moteur. Le test officiel utilise le dernier
cycle visible de chaque moteur, avec le label NASA correspondant. La
validation de format du vecteur NASA lors de PI-ML-08-B est distincte du
rapprochement effectué ici. Aucun ajustement, remplacement de modèle ou
nouvelle exécution après l'ouverture des résultats finaux.

| Ensemble | Moteurs et décisions prévus | Candidat émis | Abstentions pour largeur | Baseline seule, MAE / RMSE / biais |
| --- | ---: | ---: | ---: | --- |
| Test interne | 15 | 0 | 15 (100 %) | 39,03 / 46,72 / −9,63 |
| Test officiel | 100 | 0 | 100 (100 %) | 28,72 / 36,47 / −2,57 |

Le **dénominateur apparié et celui de la couverture sont nuls** dans les deux
tests. Le MAE, le RMSE, le biais et les surestimations du candidat émis sont
indisponibles. Le gain, les intervalles bootstrap appariés, la couverture
empirique et son intervalle de Wilson ainsi que la médiane et le 90e
percentile des largeurs émises sont indéfinis. Les métriques de la baseline
seule portent sur les 15 ou 100 décisions où elle est disponible.

| Test | RUL réel (cycles) | Prévus / émis | MAE / RMSE / biais de la baseline seule | Surestimations baseline / dont > 15 cycles |
| --- | --- | ---: | --- | ---: |
| Interne | 0–30 | 0 / 0 | — | — |
| Interne | 31–90 | 4 / 0 | 39,50 / 43,88 / +39,50 | 4 / 3 |
| Interne | >90 | 11 / 0 | 38,86 / 47,71 / −27,50 | 3 / 2 |
| Officiel | 0–30 | 25 / 0 | 22,98 / 28,58 / +20,86 | 22 / 13 |
| Officiel | 31–90 | 29 / 0 | 20,02 / 25,72 / −2,29 | 14 / 7 |
| Officiel | >90 | 46 / 0 | 37,32 / 45,07 / −15,47 | 19 / 14 |

Les **plafonds d'abstention échouent** : 15 contre un maximum de 1 sur le
test interne, et 100 contre un maximum de 10 sur le test officiel. Le
gain d'au moins 10 % et son IC apparié, la couverture à 85 %, ainsi que le
biais et les grandes surestimations près du terminal ne sont pas
évaluables sous la règle d'émission. Le minimum de 10 cas émis près du
terminal n'est pas atteint (0 sur 25 présents au test officiel).

## Décision de qualification

| Dimension | Décision et portée |
| --- | --- |
| Validité méthodologique | GO pour l'exécution du protocole figé sur le corpus simulé. Accès aux labels finaux après scellement, séparation par moteur et une seule exécution de l'évaluation. |
| Qualification prédictive FD001 | NO-GO pour la forêt avec la politique d'émission figée. Abstention totale et gain final non estimable. Les performances finales d'une forêt qui émettrait sans appliquer cette règle restent inconnues. |
| Qualification des intervalles | Calibration effectuée, qualification non acquise. Aucun intervalle n'a franchi le seuil de largeur et sa couverture empirique reste non estimable. |
| Qualification industrielle | NO-GO maintenu. Scénario simulé unique, aucune qualification de données physiques, des maintenances préventives, des risques concurrents ou des coûts de décision. |

L'intervalle nominal a une interprétation marginale sous hypothèse
d'échangeabilité, sans garantie individuelle. Vingt trajectoires de
calibration donnent une résolution grossière et un rayon fixé par l'un des
plus grands résidus. Le schéma de troncature public peut différer des
préfixes internes. Le test public est désormais consommé par cette
campagne. Toute amélioration guidée par ces résultats requiert une
nouvelle évaluation indépendante, avec critères préenregistrés.

## Reproduction et préservation

[Runner](../experiments/cmapss_fd001_run.py), [tests ciblés](../tests/test_cmapss_fd001_run.py)
et [manifeste de campagne](../experiments/cmapss_fd001_run_manifest.json).
La commande de reproduction attend le ZIP local vérifié et un répertoire
de sortie neuf hors dépôt, avec `PYTHONPATH=backend` :

```text
backend/.venv/Scripts/python.exe -B -m experiments.cmapss_fd001_run <archive> <sortie-hors-depot>
```

Cette commande réexécute également l'évaluation finale. Elle ne doit pas
servir à sélectionner une amélioration sur les mêmes tests. Environnement :
Python 3.12.10, NumPy 2.5.3, Pandas 3.0.6, scikit-learn 1.9.1, SciPy 1.18.1
et Joblib 1.6.0. Le manifeste donne les paramètres, colonnes, versions
et empreintes. Les artefacts, prédictions individuelles et résultats complets
restent dans le dossier temporaire local
`industrial-predict-pi-ml-08-b/pi-ml-08-c-run-01`, hors Git.

**12 tests ciblés réussis en 14,20 s**, dont les huit tests PI-ML-08-B et quatre
nouveaux cas sur le rang de calibration, les abstentions, les seuils et le gel.
Aucun chargement de l'ancien Joblib, accès PostgreSQL, changement d'API,
d'Angular, de DEV ni d'ADMIN. Le RUL historique en heures et sa garde 503,
Failure Risk, Health Score et EM-01 sont préservés.

## Clôture et suite dans PI-01

Pour PI-01, exposer **RUL non qualifié** avec le motif d'abstention
expérimental si ce contexte est pertinent, sans durée numérique ni intervalle
opérationnel. Conserver la consultation historique en heures et les contrats
observables EM-01. Une future exposition qualifiée exige une décision
métier sur la cible, l'unité, les coûts d'erreur, les données terrain et
les seuils validés, ainsi que la qualification PostgreSQL préalable prévue
pour PI-01.

Les étapes A, B et C ont été validées humainement pour clôture. Les **8 tests
de qualification** ont réussi lors de B. Les **12 tests de campagne** ont
réussi lors de C, dont les huit mêmes cas de qualification. Aucun test ni
entraînement supplémentaire pour la consolidation. La licence FD001 reste
non spécifiée, conformément au [rapport de qualification](pi-ml-08-b-cmapss-fd001.md).

La clôture de PI-ML-08 prend effet après publication de `main` et vérification
de l'identité des trois références Git. La branche `codex/pi-ml-08-rul` est
conservée. PI-01 est la prochaine fonctionnalité prioritaire. Failure Risk
reste non qualifié opérationnellement et Health Score reste descriptif avec
fraîcheur `NOT_QUALIFIED`. La qualification industrielle de Failure Risk,
Health Score et RUL est différée à un pilote adapté.
