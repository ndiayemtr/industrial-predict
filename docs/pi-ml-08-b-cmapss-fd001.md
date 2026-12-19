# PI-ML-08-B — Qualification de NASA C-MAPSS FD001

**GO méthodologique pour un entraînement expérimental local, sous réserve d'une
nouvelle autorisation humaine. NO-GO opérationnel.** FD001 est admissible pour
étudier une durée restante en cycles dans son scénario simulé. Ce lot ne produit
ni modèle entraîné ni résultat prédictif.

Branche `codex/pi-ml-08-rul`, base `main` à
`a24d63dc45bfcc18eb4618ee9b050828d4968f79`.

## Acquisition et qualification

L'archive officielle a été acquise le 19 décembre 2026 auprès de
[NASA Open Data](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data),
ressource [CMAPSSData.zip](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data/resource/5224bcd1-ad61-490b-93b9-2817288accb8).
Le lien S3 du catalogue PCoE a renvoyé HTTP 403. Le lien du portail NASA
`https://data.nasa.gov/docs/legacy/CMAPSSData.zip` a livré le ZIP en HTTPS
après redirection vers le stockage NASA. Le ZIP reste dans le dossier temporaire
local `industrial-predict-pi-ml-08-b`, hors Git. Le
[manifeste](../experiments/cmapss_fd001_manifest.json) enregistre la source, les
empreintes, les effectifs et les identifiants des partitions.

Le ZIP compte **12 425 978 octets**, le CRC de ses membres passe, et son SHA-256
local est `74bef434a34db25c7bf72e668ea4cd52afe5f2cf8e44367c55a82bfd91a5a34f`.
Le contrôle de chaîne repose sur le point d'accès NASA, HTTPS et l'intégrité ZIP.
Ce SHA-256 fige la copie reçue. Aucune empreinte de référence publiée par NASA
n'a été identifiée. L'ETag HTTP est une métadonnée de provenance.

NASA indique « License not specified » pour la ressource. Le
[PCoE](https://www.nasa.gov/ames/intelligent-systems/pcoe/datasets/) diffuse ces
jeux pour le développement de méthodes de pronostic, demande d'en créditer
la source et indique que les utilisateurs assument le risque de leur usage.
L'expérience proposée reste locale et méthodologique. La redistribution de la
donnée et la réutilisation commerciale exigent une clarification des droits.
Attribution retenue : A. Saxena et K. Goebel, *Turbofan Engine Degradation
Simulation Data Set*, NASA Prognostics Data Repository, NASA Ames, 2008.

| Vérification | Train officiel | Test officiel |
| --- | ---: | ---: |
| Moteurs selon le README et les fichiers | 100 | 100 |
| Lignes | 20 631 | 13 096 |
| Cycles observés par moteur, min–max | 128–362 | 31–303 |
| Champs manquants ou non finis | 0 | 0 |
| Cycles manquants, dupliqués ou hors ordre | 0 | 0 |

Chaque ligne contient 26 champs : ID moteur, cycle, trois réglages, 21
mesures. Les séries commencent au cycle 1 et progressent par pas de 1.
Le README identifie un régime au niveau de la mer et un mode de dégradation
du compresseur haute pression. L'unité de la cible est le cycle. Le README ne
fournit pas de dictionnaire d'unités physiques par canal. Les valeurs capteurs
restent dans l'échelle NASA et aucune conversion en heures n'est définie.
Les sept canaux constants dans le train officiel sont signalés par le manifeste.
Ce constat descriptif ne sélectionne aucune variable.

Les 100 entrées du vecteur officiel sont des entiers positifs, une par moteur.
La ligne `i` s'aligne sur le moteur test `i` selon la convention du corpus.
Ce contrôle est structurel. Il ne reconstitue pas indépendamment la fin de vie
au-delà du préfixe. Aucun label individuel, résumé de valeurs cibles ou résultat
prédictif du test officiel n'est exporté dans ce lot.

Le dépôt distingue les clés `(train, id)` et `(official_test, id)` puisque les
numéros 1 à 100 sont réutilisés. Le README documente des moteurs distincts.
Le script vérifie en plus qu'aucune trajectoire d'un ensemble n'est la copie
exacte d'un préfixe de l'autre. Ce contrôle ne démontre pas une indépendance
physique ou une indépendance des mécanismes du simulateur.

## Protocole figé v1

**Cible et partitions.** Pour le train complet, `RUL_cycles = T_terminal - t`.
Le dernier cycle vaut zéro et sert à définir la cible. Il n'entre pas dans les
décisions d'apprentissage ou de validation. Aucun plafonnement de la cible.
Le test officiel est évalué au dernier cycle visible avec le label NASA de
ce moteur. Son dernier cycle visible n'est pas un cycle terminal.

Le manifeste fixe les identifiants **50 apprentissage / 15 validation /
20 calibration / 15 test interne**. Le classement SHA-256 de la chaîne ASCII
`FD001:801:<id>` puis la découpe par effectifs fixent les groupes. Le script
vérifie leur disjonction et leur exhaustivité. Les 100 moteurs officiels restent
hors de ces partitions et n'entrent dans aucune préparation d'apprentissage.

**Décisions et features.** Apprentissage aux cycles 30, 35, 40, etc., tant que
le moteur reste en service. Validation, calibration et test interne utilisent
chacun un seul préfixe par moteur. Son âge est `40 + entier % 81`, où
`entier` est formé par les huit premiers octets, en ordre big-endian, du
SHA-256 ASCII `FD001:802:<id>`. Cette règle n'utilise ni la durée totale ni la
fraction de vie. Si le moteur n'atteint pas cette décision en service, conserver
le motif d'inéligibilité et ne pas remplacer le préfixe. Le contrôle structurel
confirme 15/20/15 préfixes disponibles.

La liste positive contient 67 colonnes dans l'ordre déclaré par le script :
le cycle courant, les trois réglages courants, puis, pour chacun des 21
capteurs, la valeur courante, la moyenne des 30 derniers cycles et la différence
entre la dernière et la première valeur de cette fenêtre inclusive. Les
mesures du cycle courant sont supposées disponibles à la fin de ce cycle dans
le simulateur. Aucune attestation de latence réelle n'est déduite. L'unité
identifiée, l'âge terminal, les labels, les données après (t) et les
statistiques de trajectoire complète restent en dehors de `X`.

**Candidats.** Médiane constante des exemples d'apprentissage et médiane des
`T_terminal - t` parmi les moteurs d'apprentissage encore en service à `t`.
Les deux candidats sont Ridge (`alpha=10`, normalisation ajustée sur
l'apprentissage seul) et forêt aléatoire (200 arbres, profondeur 8, feuille
minimale 10, `max_features=sqrt`, graine 42). Les classes historiques fournissent
les estimateurs médiane et forêt. L'expérience réutilise aussi les définitions
MAE et RMSE de l'évaluateur historique, avec agrégation par moteur. Les fabriques
créent des estimateurs non ajustés. Le script n'exécute aucun `fit` ou `predict`.
Pour les candidats, ramener les prédictions ponctuelles négatives à zéro et
conserver les fractions de cycle pour les métriques.

**Sélection.** Choisir séparément la meilleure baseline et le meilleur candidat
par MAE moyen par moteur en validation, sur les mêmes décisions admissibles.
À égalité entre candidats, préférer le biais positif moyen le plus faible,
puis Ridge. À égalité entre baselines, retenir la médiane constante. Figer les
deux choix, les données d'apprentissage et la politique d'abstention avant la
calibration. Aucun réajustement sur validation, calibration ou test.

**Calibration à 90 %.** Sur 20 moteurs dédiés, calculer un résidu absolu par
préfixe et prendre l'ordre `ceil((n + 1) × 0,90)` dans les résidus croissants.
Pour 20 résidus, prendre le 19e sans interpolation. Exiger au moins 18 résidus
valides et un rang fini. L'intervalle est
`[max(0, estimation − q), estimation + q]`. L'intervalle nominal est marginal
sous hypothèse d'échangeabilité des moteurs et du mécanisme de préfixe. Le
retrait des intervalles trop larges peut modifier la couverture des prédictions
émises. Le test officiel a une règle de troncature potentiellement différente :
sa couverture est une observation empirique, sans garantie nominale transférée.

**Abstention.** Fenêtre incomplète, valeurs invalides, protocole ou unité
hors FD001, aucun moteur d'apprentissage encore en service à l'âge courant,
prévision ou intervalle non fini, calibration insuffisante, ou intervalle
d'une largeur supérieure à 120 cycles. Consigner le motif pour chaque
décision. Publier les taux sur tous les moteurs prévus et calculer la
comparaison candidat/baseline sur les mêmes moteurs servis. Reporter aussi
la performance de la baseline sur toutes ses décisions admissibles afin de
rendre visible l'effet de cette sélection.

## Règles d'évaluation et de décision

Figer les sorties par moteur sur le test officiel avant de les joindre au
vecteur de vérité. Le vecteur a été lu pour les contrôles de format et
d'alignement durant cette mission. Il reste réservé à une évaluation finale
unique et n'est pas utilisé pour modifier le protocole. Le test interne reste
séparé du test officiel. Un échec ne donne pas lieu à ajustement sur ces jeux.

| Critère | Seuil de passage expérimental |
| --- | --- |
| Gain principal, test officiel | `1 − MAE_candidat / MAE_baseline ≥ 10 %` sur les mêmes moteurs servis, un préfixe par moteur. L'IC percentile bilatéral à 95 % de la différence appariée `MAE_baseline − MAE_candidat` doit avoir une borne inférieure strictement positive. Bootstrap sur moteurs, 10 000 réplications, graine 803. Si MAE baseline nul, gain relatif non démontrable. |
| Surestimation près du terminal, test officiel | Parmi les prédictions émises avec RUL réel ≤ 30 cycles : au moins 10 cas, biais signé moyen ≤ +5 cycles et au plus 20 % d'erreurs strictement supérieures à +15 cycles. |
| Couverture des intervalles | Au moins 85 % des vérités dans les intervalles émis, séparément sur le test interne et le test officiel. Préciser numérateurs, dénominateurs et IC binomial de Wilson à 95 %. |
| Abstention | Au plus 1 moteur sur 15 au test interne et 10 sur 100 au test officiel. |

Rapporter aussi MAE, RMSE, biais signé, largeur médiane et au 90e percentile
et résultats par tranches de RUL réel 0–30, 31–90 et >90 cycles. Rendre
visibles les effectifs par tranche, les abstentions et les limites de
comparaison. Un garde-fou non vérifiable ou non atteint empêche de déclarer
le candidat qualifié sur FD001. Les seuils sont des règles de cette expérience
et ne constituent pas des seuils métier industriels.

Les scores n'ont qu'une observation par moteur dans chaque évaluation finale.
Un moteur change un taux interne de 6,7 points et un taux de calibration de
5 points. Le test public n'est pas un test terrain aveugle. Les petits
sous-groupes, l'incertitude du bootstrap et le régime unique limitent les
conclusions. Les censures naturelles, remplacements préventifs, causes
concurrentes et variations de charge réelles restent à qualifier sur un corpus
distinct avant toute proposition opérationnelle.

## Vérification et état de livraison

Le [script de qualification](../experiments/cmapss_fd001.py) lit le ZIP local
sans extraire ni exporter les données. Le manifeste contient uniquement des
métadonnées, des agrégats structurels et les partitions. Les
[tests ciblés](../tests/test_cmapss_fd001_qualification.py) exercent le
partitionnement, les rejets de format, la causalité à préfixe constant,
l'alignement des labels et une préparation qui lit exclusivement le train officiel.
**8 tests réussis en 0,55 s.** Aucune métrique prédictive n'a été calculée.

API, Angular, garde 503 historique, Failure Risk et Health Score préservés.
Aucun chargement Joblib, accès PostgreSQL, changement DEV/ADMIN, build, commit,
merge ou push. La suite requiert une autorisation humaine distincte.
