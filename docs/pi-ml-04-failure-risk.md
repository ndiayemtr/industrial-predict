# PI-ML-04 — Failure Risk, expérience Azure PdM indépendante

## Validation humaine et consolidation — 16 décembre 2026

**Failure Risk : validation méthodologique expérimentale réussie sur données
synthétiques, sans qualification industrielle ni activation applicative.**
L'utilisateur a validé ce périmètre le 16 décembre 2026 et autorisé sa consolidation
Git. Les résultats, le protocole et les 15 tests ciblés ci-dessous sont ceux de la
campagne du 15 décembre, non relancée. Le code expérimental et ses tests sont
consolidés dans `89aff82` ; aucun composant historique modifié. Documentation :
ce rapport, [statut projet](project-status.md), [roadmap](roadmap.md).

L'achèvement de la consolidation est effectif après commit documentaire, avance
rapide exclusive vers `main`, publication GitHub sans force et identité vérifiée
de `main`, `origin/main` et du hash distant. Branche de développement conservée ;
les deux worktrees sont contrôlés, ADMIN uniquement en lecture et préservé.

Contrôles de consolidation : concordance des partitions et métriques avec
`metrics.json`, dénominateur événementiel 111 entièrement évaluables / trois
partiels et 143959 heures-machine ; empreintes du source entraîné, des cinq CSV
et des artefacts conformes. Aucun nouvel entraînement, test, build, accès base,
déploiement, changement ou redémarrage DEV. Les réserves scientifiques et de
provenance/licence restent intégralement celles de ce rapport.

Les artefacts externes conservés sont consultables ici :
[métriques](</D:/integration/industrial-predict/experiments/pi-ml-04/run-01/metrics.json>),
[manifeste SHA-256](</D:/integration/industrial-predict/experiments/pi-ml-04/run-01/artifacts.json>),
[courbe de calibration](</D:/integration/industrial-predict/experiments/pi-ml-04/run-01/calibration.svg>).
Datasets, modèle expérimental, prédictions, éligibilité et autres résultats
volumineux restent hors Git. Aucun secret ni temporaire dans les fichiers livrés.
Cette consolidation ne démarre aucune mission PI-ML-05, Health Score, RUL ou
Predictive Insights et n'autorise aucune qualification industrielle ou activation.

## Périmètre et protocole fixé avant entraînement

Référence : `main` à `6aa45d49505ffe62673fa3054d669784beac65c6` ; branche
`codex/pi-ml-04-failure-risk`. La livraison initiale interdisait commit, merge ou
push avant validation humaine ; celle-ci est acquise le 16 décembre 2026 pour la
consolidation décrite ci-dessus.
Cette expérience ne touche ni Angular/FastAPI, ni PostgreSQL/SQLite, ni DEV/ADMIN.
Les cinq CSV sont lus directement avec Pandas, sans import en base.

Sources et mécanisme : `experiments/azure_failure_risk.py` ; tests autonomes sous
`tests/azure_failure_risk`, sans fixtures applicatives ou base de données.
Les données brutes restent dans `D:/integration/industrial-predict/datasets/azure-pdm`.
Les résultats et le modèle expérimental vont exclusivement dans un nouveau dossier
extérieur au dépôt et au corpus, sans écrasement d'un résultat précédent.

## Provenance et limites de licence

Le [notebook Microsoft](https://github.com/microsoft/sqlworkshops/blob/master/SQLServerAndAzureMachineLearning/ML%20Services%20for%20SQL%20Server/notebooks/Predictive%20Maintenance%20in%20Python%20Notebook.ipynb)
décrit les cinq tables et la génération par simulation ; les erreurs sont non fatales,
les maintenances des remplacements, et les défaillances des remplacements pour panne.
Les dates d'événements sont arrondies à l'heure. Le dépôt Microsoft présente une
[licence MIT](https://github.com/microsoft/sqlworkshops/blob/master/LICENSE).
Il ne faut pas en déduire une licence authentifiée des copies locales : elles ne
contiennent ni manifeste d'acquisition ni licence locale. Leur origine exacte de
téléchargement et leur identité avec une version amont ne sont pas certifiées.
Les empreintes ci-dessous fixent la version utilisée. Aucune redistribution des CSV.
La documentation publique a été consultée ; aucun dataset supplémentaire téléchargé.

| Fichier | Lignes | SHA-256 |
|---|---:|---|
| PdM_telemetry.csv | 876100 | d957f3c45bb83416b716600da8cffd72f4b6961db89867d9696ad19f7cb1bd4e |
| PdM_errors.csv | 3919 | 9c2a2a010ad77227e2bb0c94e7971bca78810790ddd1f28a8bee4f12c2f62370 |
| PdM_failures.csv | 761 | 0c6c31a4fd52ef2df95ad7c44e8b0c8c32917bcef29ba5a1ba3ba45531ded3b7 |
| PdM_machines.csv | 100 | 5e8e1571c4999bf88abb7cae3925964c218d946fe851a9a100bb3d19330652bc |
| PdM_maint.csv | 3286 | 481ed4e155f609e6ca6130754d2c035453093902a507cce5b3f3e235995f1db6 |

100 machines, 8761 observations chacune, du 01/01/2015 06:00 au 01/01/2016 06:00.
Cadence exactement horaire par machine, sans interruption, doublon machine/date,
valeur absente ou non finie, ni identifiant étranger aux machines.
Les défaillances touchent 98 machines : comp1=192, comp2=259, comp3=131, comp4=179.
Les schémas, types et distributions détaillés sont enregistrés dans `metrics.json`.
Télémétrie : datetime, machineID, volt, rotate, pressure, vibration ; erreurs :
datetime, machineID, errorID ; maintenances : datetime, machineID, comp ;
défaillances : datetime, machineID, failure ; machines : machineID, model, age.
Les horodatages restent sur l'horloge source naïve ; aucun UTC inventé.

## Cible, censure et épisodes

Horizon **24 heures**, pertinent comme anticipation journalière sur une série
horaire complète, sans revendiquer un délai industriel utile. Aucun réglage de
l'horizon sur les résultats. État positif si un début d'épisode est dans `(t,t+24h]`,
négatif si tout l'horizon est suivi sans épisode enregistré, censuré si suivi
insuffisant. Censure/exclusion restent manquantes dans la cible, jamais des zéros.

761 lignes de défaillance donnent 719 couples machine/heure. Les défaillances à
24 heures ou moins d'écart sur une même machine sont fusionnées transitivement
en épisode : un incident proche à 3 h d'écart en début janvier est ainsi regroupé.
Cette convention évite le partage des fenêtres positives de cet incident ; elle
ne démontre pas l'indépendance physique des autres épisodes.

743 défaillances ont un remplacement du même composant à la même heure ; 18,
toutes le 02/01 à 03:00, n'en ont pas. Elles ne deviennent pas des maintenances
fictives : exclusion à partir de leur heure jusqu'au premier remplacement ultérieur
enregistré de ce composant, ou jusqu'à la fin du suivi s'il manque.
Pour les interventions connues, exclusion de l'heure enregistrée et de l'heure
suivante. Le retour ensuite est une **convention de la simulation**, sans mesure
de durée réelle de réparation. L'intervalle complet d'un épisode rapproché est exclu.

## Features et réutilisation

Les moyennes horaires de télémétrie sont utilisées au plus tard à `t-1h`, sans
supposer la disponibilité immédiate de la valeur horodatée `t`. Pour chacun des
quatre canaux : lags 1/3/24 h, moyenne et écart-type sur 6/24 observations passées,
pente sur les 24 points passés, en unité par heure. Les 24 premières heures sont
écartées ; fenêtres causales par machine, sans mélange des unités.

Comptes des cinq types d'erreur sur `[t-24h,t)`, heures depuis le dernier remplacement
strictement antérieur par composant, âge déclaré et quatre indicatrices modèle.
Un remplacement non connu reste manquant ; imputation médiane et indicateur de
manque ajustés uniquement sur l'apprentissage. Âge statique accepté comme attribut
du benchmark, sans prétendre reconstituer l'âge historique réel.
Ni machineID, ni défaillance, ni futur, ni état d'éligibilité ne sont des features.

Réutilisation directe : `LagFeatureBuilder`, `WindowFeatureBuilder`,
`FailureRiskPreparer`, `FailureRiskBaselineClassifier`,
`FailureRiskRandomForestClassifier`, `FailureRiskEvaluator`.
La pente vectorisée est équivalente à `TrendFeatureBuilder` sur cette grille
complète ; un test confronte les deux résultats.
`FailureLabeler` / `FailureRiskDatasetBuilder` ne sont pas appelés : leur cible est
une corrective démarrée, ce qui serait une substitution incorrecte ici.
`TemporalDatasetSplitter` est remplacé dans l'adaptateur par quatre plages de dates
et une purge ; son contrat historique à trois partitions par lignes reste inchangé.

## Partitions, modèles et décisions préalables au test

| Partition | Début inclus | Fin exclue | Couples machine/heure de panne, avant exclusions |
|---|---|---|---:|
| Apprentissage | 01/01/2015 06:00 | 01/07/2015 | 373 |
| Validation/sélection | 01/07/2015 | 01/09/2015 | 120 |
| Calibration | 01/09/2015 | 01/11/2015 | 112 |
| Test final | 01/11/2015 | 01/01/2016 07:00 | 114 |

Purge de chaque observation dont `t+24h >= fin de partition`. Les dernières
24 heures de suivi sont censurées. Une assertion interdit qu'un épisode positif
appartienne à deux partitions. Les observations passées nécessaires aux features
peuvent précéder une frontière : c'est du contexte connu, sans apprentissage sur
les labels futurs. Au moins 30 épisodes représentés sont exigés dans chaque plage.
Les 100 machines sont connues de l'apprentissage ; aucune généralisation vers de
nouvelles machines n'est évaluée. Distribution machine/période conservée en JSON.

Un entraînement logistique et un entraînement forêt, sans recherche exhaustive.
Seed 42 ; logistique historique `class_weight=balanced`, max_iter=1000 ; forêt
80 arbres, profondeur 12, feuille minimale 10, max_features=sqrt, poids balanced,
deux workers. Prétraitement commun imputation puis StandardScaler, train uniquement.
Baseline constante = fréquence des labels positifs d'apprentissage, distincte de
la fréquence des épisodes par heure. Sélection entre les deux classifieurs par
Average Precision de validation ; seuil de chaque modèle au meilleur F1 de
validation, seuil le plus élevé en cas d'égalité. Arrêt si aucun gain d'AP sur
la baseline. Aucun coût métier n'est prétendu optimisé par le F1.

Calibration sigmoïde du logit borné de la probabilité brute du seul modèle retenu,
sur septembre-octobre exclusivement ; pas de poids équilibrés pour le calibrateur.
Pente positive requise. Seuil brut sélectionné sur validation transporté par cette
fonction monotone, donc décisions inchangées ; aucun réglage sur le test final.
Comparaison finale brute/calibrée par Brier et dix bins de fiabilité à largeur fixe.
Le Brier de calibration est un ajustement ; celui du test est une évaluation distincte.

## Mesures événementielles

Premier dépassement du seuil puis délai réfractaire fixe de 24 h par machine,
même si le score baisse entre-temps. Une alarme anticipe un épisode si son début
est dans `(heure_alarme,heure_alarme+24h]`. Un épisode n'est compté qu'une fois.
Seuls les épisodes disposant des 24 décisions horaires préalables éligibles sont
dans le dénominateur événementiel. Les fenêtres positives partielles sont retirées
de cette seule évaluation, sans devenir négatives. Totaux partiels séparés.
Les fausses alarmes sont rapportées pour 1000 heures-machine surveillées ; délai
mesuré depuis la première alarme associée. Les métriques par observation restent
distinctes, avec précision, rappel, F1, AP, ROC-AUC et matrice de confusion.

## Reproduction

Depuis la racine du dépôt, avec le Python existant (aucune installation) :

```powershell
backend/.venv/Scripts/python.exe -B -m unittest discover -s tests/azure_failure_risk -v
backend/.venv/Scripts/python.exe -B -m experiments.azure_failure_risk --data-root D:/integration/industrial-predict/datasets/azure-pdm --output D:/integration/industrial-predict/experiments/pi-ml-04/run-01
backend/.venv/Scripts/python.exe -B -m experiments.azure_failure_risk_plot D:/integration/industrial-predict/experiments/pi-ml-04/run-01
```

Le dossier de sortie doit être absent. Aucun fichier brut modifié ; aucun artefact
de l'application chargé ou remplacé. Les artefacts comprennent modèle expérimental,
prédictions test compressées, éligibilité, épisodes, métriques, fiabilité et manifeste
SHA-256. Versions de dépendances, hash du source et paramètres consignés.

## Résultats du 15 décembre 2026

Campagne unique achevée, `run-01` : une logistique (2,14 s), une forêt (106,06 s),
un ajustement de calibration ; environ 153 s avant écriture des artefacts.
Aucun nouvel entraînement après lecture du test final. 46 features produites,
pas de recherche d'hyperparamètres. Les 18 défaillances sans remplacement concordant
et leur suivi sont exclus selon le contrat, sans réparation inventée.

| Partition après purge/éligibilité | Observations | Positives | Prévalence | Épisodes représentés | Machines avec positif |
|---|---:|---:|---:|---:|---:|
| Apprentissage | 409018 | 7950 | 1,9437 % | 332 | 97 |
| Validation | 145648 | 2772 | 1,9032 % | 120 | 74 |
| Calibration | 143296 | 2652 | 1,8507 % | 112 | 77 |
| Test | 143977 | 2682 | 1,8628 % | 114 | 75 |

100 machines suivies dans chaque partition. 2400 observations purgées par plage ;
2400 premières observations sans historique de 24 h. Ces exclusions se recoupent
avec les états de labels : ne pas additionner les comptes sans déduplication.
718 épisodes agrégés dans le corpus complet. Le détail par machine et période,
les états censurés/exclus et les bornes exactes figurent dans `metrics.json`.

Sur validation : AP naïve 0,01903 ; logistique 0,84324 ; forêt 0,99671.
Forêt retenue sur cette seule comparaison. Seuils bruts sélectionnés : logistique
0,9463213682 ; forêt 0,6640547652. Seuil forêt transporté après calibration :
0,5235026791. La baseline, constante à 0,0194367974, prédit tout positif au seuil
maximisant son F1 de validation ; elle n'est pas artificiellement réglée sur le test.

### Test indépendant : métriques par observation

Average Precision est l'intégrale discrète pondérée par les incréments de rappel
selon `sklearn.metrics.average_precision_score`, pas une aire trapézoïdale PR.

| Modèle | Précision | Rappel | F1 | AP | ROC-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Fréquence naïve | 0,01863 | 1,00000 | 0,03657 | 0,01863 | 0,50000 | 0,0182816 |
| Logistique | 0,72146 | 0,88367 | 0,79437 | 0,81463 | 0,99483 | 0,0217454 |
| Forêt brute | 0,98537 | 0,95451 | 0,96970 | 0,99397 | 0,99977 | 0,0033021 |
| Forêt calibrée | 0,98537 | 0,95451 | 0,96970 | 0,99397 | 0,99977 | 0,0009420 |

Matrices, lignes réelles négatif/positif, colonnes prédites négatif/positif :

| Modèle | TN | FP | FN | TP |
|---|---:|---:|---:|---:|
| Naïf | 0 | 141295 | 0 | 2682 |
| Logistique | 140380 | 915 | 312 | 2370 |
| Forêt brute ou calibrée | 141257 | 38 | 122 | 2560 |

### Test indépendant : épisodes et alertes regroupées

111 épisodes ont les 24 décisions préalables complètes ; trois épisodes partiels
sont exclus du seul dénominateur événementiel. Exposition correspondante :
143959 heures-machine. Les observations partielles restent dans les métriques
par observation précédentes, avec leur nature positive conservée.

| Modèle | Épisodes détectés / éligibles | Manqués | Alarmes | Fausses alarmes | Fausses / 1000 h-machine | Anticipation médiane |
|---|---:|---:|---:|---:|---:|---:|
| Naïf | 111 / 111 | 0 | 6097 | 5986 | 41,58128 | 6 h |
| Logistique | 108 / 111 | 3 | 203 | 95 | 0,65991 | 23 h |
| Forêt brute ou calibrée | 111 / 111 | 0 | 118 | 7 | 0,04862 | 23 h |

Le rappel événementiel de 111/111 est constaté uniquement pour ces épisodes
synthétiques admissibles. Il ne garantit ni 100 % sur les 114 épisodes représentés,
ni une détection de toutes les pannes réelles. La baseline illustre qu'un rappel
élevé isolé ne suffit pas : elle alerte pratiquement en continu.

### Calibration

Sigmoïde ajustée en septembre-octobre : pente du logit 3,1481175968,
intercept -2,0510991287. Sur le test, Brier diminué d'environ 71,5 % par rapport
à la forêt brute. Les décisions sont identiques grâce au transport du seuil,
sans réoptimisation après calibration. La courbe et les comptes par bin sont dans
`calibration.svg`, `calibration.png`, `calibration_raw.csv`, `calibration_sigmoid.csv`.
Les bins intermédiaires calibrés ne contiennent que 34 à 161 observations horaires
dépendantes : les écarts résiduels ne permettent pas d'affirmer une calibration
parfaite. Aucun intervalle de confiance iid ni probabilité fiable client revendiqués.

### Tests, intégrité et livrables

15 tests ciblés réussis, sans application ni base : labels/horizon/censure,
non-substitution de maintenance, défaut de remplacement, épisodes rapprochés,
frontière/purge, refus de trous, futur ajouté/modifié et isolation machines,
features strictement passées, équivalence pente, alarmes/exposition, épisodes
partiels, seuil/métriques et reproductibilité du calibrateur.
La première campagne avait révélé deux erreurs dues à la table d'épisodes vide ;
contrat vide corrigé puis les 15 tests réussis. Aucun cumul des campagnes.
Ni suite globale, ni build, ni test PostgreSQL. La reproductibilité complète est
documentée par configuration/seeds/versions ; la campagne ML entière n'a pas été
répétée pour produire une seconde preuve numérique.

Python 3.12.10, pandas 3.0.6, NumPy 2.5.3, scikit-learn 1.9.1, joblib 1.6.0.
Les cinq empreintes brutes et l'empreinte du source réellement entraîné ont été
revérifiées après exécution ; conformes. Manifestes des artefacts vérifiés.
`experimental_model.joblib` fait environ 5,9 Mo ; `eligibility.csv` environ 38,4 Mo,
les prédictions compressées environ 2,7 Mo, tous hors Git.

Fichiers de livraison dans le dépôt, sans modification des modules partagés :
`experiments/__init__.py`, `experiments/azure_failure_risk.py`,
`experiments/azure_failure_risk_plot.py`,
`tests/azure_failure_risk/test_experiment.py`, ce document.

## Décision et réserves conservées

**GO pour poursuivre la qualification méthodologique expérimentale sur ce corpus
synthétique. NO-GO pour déploiement, qualification industrielle client ou intégration
de ces probabilités dans Predictive Insights.** Validation humaine de cette livraison
acquise le 16 décembre 2026 dans ce seul périmètre ; consolidation Git autorisée,
selon les conditions de contrôle de la section initiale.

Les signaux sont très prédictibles dans cette simulation, notamment à environ un
jour d'avance : ces performances ne prouvent ni la représentativité des mécanismes
de panne ni une acquisition en ligne. Limites : horodatages arrondis et naïfs,
disponibilité historique déclarative, convention de réparation, 18 défauts de
concordance, observations corrélées, une seule chronologie, machines connues et
absence de coûts métier validés. Les données ne justifient pas une efficacité
industrielle, une causalité ou une généralisation à de nouvelles machines.
Les réserves historiques de [statut projet](project-status.md), PI-01 et PI-ML-01
restent ouvertes ; cette expérience n'en lève aucune.
