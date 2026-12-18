# PI-ML-06 — Failure Risk, Backblaze Drive Stats 2014

## Clôture PI-ML-06, FIX-01 et FIX-02 — validation humaine du 18 décembre 2026

**Résultats Backblaze validés dans leur périmètre méthodologique : GO pour la
conformité méthodologique sur données réelles ; NO-GO pour la qualification
opérationnelle du modèle et du seuil actuels.** Aucune qualification industrielle
client ni activation applicative n'est acquise ou autorisée. Les améliorations
futures de Failure Risk sont **différées**.

PI-ML-06 est clôturé avec sa qualification de corpus, son arbitrage FIX-01 et son
expérience B. FIX-02 est clôturé comme diagnostic en lecture seule, sans nouveau
modèle, recalibrage ou seuil. Les détails et résultats positifs/négatifs ci-dessous
sont conservés. Le test 2014 reste chronologique et séparé des ajustements, mais
ses frontières adaptées après examen des événements interdisent de le présenter
comme entièrement aveugle ou confirmatoire. Il ne pourra servir de jeu de sélection
à une amélioration guidée par ses résultats.

**20 tests ciblés de qualification et 12 nouveaux tests de phase B réussis** lors
des missions antérieures ; aucune exécution supplémentaire lors de la clôture.
Les 15 tests historiques PI-ML-04, ses composants et résultats synthétiques sont
également préservés, sans levée de leurs réserves scientifiques/provenance/licence.

Consolidation autorisée en deux commits cohérents, code/tests puis documentation,
intégration exclusive `main --ff-only`, publication GitHub sans force et contrôle
final des références et des deux worktrees. Code/tests consolidés dans `20b1082`.
Aucun dataset, modèle, matrice ou
artefact expérimental volumineux n'entre dans Git : les manifestes et empreintes
restent référencés dans les répertoires expérimentaux hors dépôt. Les anciennes
empreintes documentaires décrivent leurs snapshots historiques et ne sont pas
réécrites à chaque évolution du présent rapport.

**Prochaine mission : PI-ML-07 — Health Score**, à engager uniquement sur nouvelle
instruction humaine ; aucun travail PI-ML-07 n'est commencé. DEV et ADMIN sont
préservés, la branche expérimentale est conservée. Aucune campagne ML, recette
navigateur, base, migration, build, publication applicative ou action DevOps.

### FIX-02 — conclusions essentielles du diagnostic validé

Lecture des métriques, scores et paramètres sauvegardés après contrôle des
empreintes, sans entraînement, calibration, changement de seuil ou écriture
d'artefact. Les paramètres expérimentaux ont été lus pour interprétation ; aucune
importance globale ou corrélation n'est présentée comme une preuve de causalité.

- **Sélection conforme, discrimination limitée pour une cible rare.** AP de
  validation logistique 0,02342270 contre 0,01567350 pour la forêt. Au test, AP
  0,02156327 et ROC-AUC 0,854412 : classement non trivial, mais aucune validation
  d'utilité métier ou de fiabilité des probabilités. Les scores d'apprentissage
  ne sont pas persistés ; aucun diagnostic de surapprentissage train/validation
  n'est établi à partir d'un écart de métriques indisponible.
- **Seuil très sélectif, cohérent avec le critère choisi.** Le maximum de F1 sur
  validation retient déjà seulement 29/344 événements. Seuil brut immuable
  0,9969469904899597, équivalent calibré 0,05604751547395289. Sur validation seule,
  un seuil descriptif de 0,90 donnerait 37,21 % de rappel, 1,85 % de précision et
  6787 faux positifs, contre 8,43 %, 6,89 % et 392 au seuil retenu. Il ne s'agit
  pas d'une nouvelle décision opérationnelle et aucun seuil alternatif n'est
  recherché sur le test.
- **La calibration ne corrige pas le rappel au seuil transporté.** Elle conserve
  les alertes, réduit le Brier brut, mais son très faible avantage sur le naïf
  n'est pas établi par les intervalles appariés. Moyenne calibrée test 0,00181448
  contre fréquence observée 0,00120330 ; la queue ≥ 0,1 ne contient que 13 lignes
  et un événement. Une probabilité absolue fiable n'est pas démontrée.
- **Redondances et rareté de certaines variations.** Les cinq déclinaisons de
  SMART 197 et 198 sont identiques dans les matrices examinées ; la différence
  J/J−1 est redondante avec ses deux niveaux. Corrélation SMART 12 courant/moyenne
  passée > 0,9989. Huit variations non nulles seulement de l'indicateur 188 dans
  les 100410 lignes de train utilisées. Les coefficients standardisés opposés
  de SMART 12 (J −2,3955, lag −2,3989, moyenne +4,9827) s'interprètent conjointement.
  L'importance d'impureté RF cumulée de 187 est 35,46 %, sans portée causale.
- **Changement de distribution documenté, contribution non isolée.** Prévalence
  naturelle 0,07281/0,16721/0,23849/0,12033 % dans les quatre partitions ; réduction
  du parc et sorties sans marqueur. Dans les matrices disponibles, la présence
  de 187 passe de 27,45 % en validation à 13,70 % au test. Les distributions de
  features excluent les trois anciennes journées de purge non persistées comme
  matrices complètes : couverture 201962/205733, 164123/166880 et 110002/111360
  lignes pour validation/calibration/test. Ces statistiques ne sont pas présentées
  comme un examen exhaustif de toutes leurs features.
- **Cible et précurseurs : hypothèses, pas causalités démontrées.** Les trois
  détections et 64 faux positifs journaliers du modèle sont tous dans l'état 187
  déjà positif ; zéro détection parmi les 49 événements avec 187 nul. Reconnaître
  un état dégradé ne suffit pas à prévoir le jour du marqueur opérationnel, dont
  le calendrier de retrait n'est pas renseigné. Ce constat ne prouve pas l'absence
  de tout signal précurseur, ni une panne physique irréversible.

Les deux pistes examinées sont **différées sans mise en œuvre** : définir une
politique de décision métier sur développement (rappel/coût/budget d'alertes),
et comparer une représentation parcimonieuse préspécifiée des signaux. Une future
amélioration guidée par 2014 nécessitera une nouvelle évaluation indépendante,
avec corpus et protocole qualifiés avant de soutenir des conclusions confirmatoires.
2015 n'est ni téléchargé ni qualifié par ce diagnostic ou cette consolidation.

Les détails de la phase B et les historiques de qualification suivants restent
les preuves de l'expérience ; leurs mentions d'attente de validation sont datées
et remplacées, pour le statut courant, par la décision de clôture ci-dessus.

## Phase B — résultats sur le protocole B validé humainement

**17 décembre 2026 — expérimentation méthodologique exécutée conformément au
protocole ; NO-GO pour conclure à un Failure Risk fiable en exploitation à partir
du modèle/seuil obtenus.** La méthode est reproductible et le test temporel est
réalisé, mais le modèle sélectionné ne détecte que **3 des 134 événements**.
Le code est testé et le modèle est entraîné/exécutable hors ligne : cela ne
constitue ni une utilité métier validée sur Backblaze, ni une qualification client,
ni une autorisation d'activation applicative.

PI-ML-06 et FIX-01 sont validés humainement dans leur périmètre méthodologique ;
**B est officiellement retenu**. Cette section actualise le résultat courant.
Les sections suivantes conservent le rapport de qualification et son GO limité
historique sur l'ancien découpage, sans les réécrire.

### Protocole, population et intégrité de l'évaluation

ST3000DM001 uniquement ; prédire le premier marqueur opérationnel `failure=1`
au jour calendaire J+1 avec les informations de J. Même éligibilité, exclusion
à partir du marqueur, censure des suivis absents, historique J et J−7…J−1 complet,
six attributs SMART et 30 features. Aucun identifiant, date future ou dernier jour
de suivi comme feature. Aucune imputation des trous ou des absences à zéro.

| Partition B | Observations naturelles | Événements distincts | Prévalence naturelle | Disques | Observations utilisées |
|---|---:|---:|---:|---:|---:|
| Train janvier–mai | 399665 | 291 | 0,072811 % | 4214 | 100410 |
| Validation juin–juillet | 205733 | 344 | 0,167207 % | 3919 | 205733 |
| Calibration août–septembre | 166880 | 398 | 0,238495 % | 3327 | 166880 |
| Test octobre–décembre | 111360 | 134 | 0,120330 % | 2074 | 111360 |

Minima 100/50/50/50 inchangés. Purge J=`31/05`, `31/07`, `30/09` ; fin de corpus
censurée au 31 décembre. Les archives PI-ML-06 sont réutilisées et seules les
trois anciennes dates purgées `30/06`, `31/08`, `31/10` sont reconstruites depuis
leurs huit snapshots SMART et leur suivi J+1. Les effectifs B sont vérifiés
exactement contre FIX-01 avant tout fit. Aucun positif n'est partagé entre
partitions. Les observations par disque restent dépendantes.

**Réserve conservée : les frontières temporelles ont été révisées après examen
de la distribution des événements. Le test final reste chronologique et séparé
de l'entraînement, mais ne constitue pas une évaluation confirmatoire entièrement
aveugle.** Population, cible, fenêtres et frontières ne sont plus modifiées selon
les performances. Les données du test ne servent ni au scaler, ni au fit,
ni à la sélection du modèle ou du seuil, ni au calibrateur.

### Configurations gelées et réutilisation

La mémoire disponible au démarrage est d'environ 0,82 Go. Les négatifs de train
sont retenus par tirage de Bernoulli de probabilité 0,25, seed **42**, dans
l'ordre chronologique des archives. Les **291 positifs sont tous conservés** :
100119 négatifs + 291 positifs = 100410 observations ; prévalence échantillonnée
0,289812 %. Aucun sous-échantillonnage sur validation/calibration/test.

Le `StandardScaler` est ajusté sur ce seul train échantillonné ; pas d'imputation,
car les fenêtres sont complètes. `class_weight=balanced` est conservé pour les
deux classifieurs. Ces choix déforment les probabilités brutes ; elles ne sont
pas interprétées comme des risques absolus. Le calibrateur utilise la prévalence
naturelle de sa partition dédiée. Aucun poids ou seuil Azure n'est transféré.

| Candidat | Configuration / durée de fit |
|---|---|
| Naïf | Probabilité constante 291/399665 = 0,000728109792 ; aucun fit |
| SMART | Règle à J : brut SMART 187 > 0 ; aucun fit |
| Logistique existante | C=1, `lbfgs`, max_iter=1000, balanced, seed 42 ; **0,640 s** |
| Forêt existante | 80 arbres, profondeur max. 12, feuille min. 10, sqrt, balanced, seed 42, n_jobs=2 ; **2,750 s** |
| Calibrateur de la logistique | Sigmoïde sur logit brut borné [1e−6,1−1e−6], C=1e6, max_iter=1000, seed 42 ; **0,078 s** |

Un fit par classifieur, aucun balayage d'hyperparamètres. BLAS/OMP/MKL/NumExpr
limités à deux threads par bibliothèque. Durée du pipeline jusqu'aux métriques :
**14,453 s**, hors figure et contrôles de clôture. Versions : Python 3.12.10,
Pandas 3.0.6, NumPy 2.5.3, scikit-learn 1.9.1, joblib 1.6.0. Les paramètres
effectifs complets sont sauvegardés dans `decisions-before-test.json`.

Réutilisation : classifieurs et évaluateur historiques, fonctions PI-ML-04 de
sélection de seuil, métriques, logit, fiabilité, empreintes et JSON ; fonctions
Backblaze de labels/fenêtres et propriétaire temporel B ; matrices et statistiques
qualifiées. Le label horaire/réparation Azure et son regroupement 24 h ne sont
pas appliqués à la cadence journalière Backblaze.

### Sélection exclusivement sur validation

Critère préétabli : AP de validation maximale entre logistique et forêt,
logistique en cas d'égalité exacte. Le seuil de chaque candidat probabiliste
maximise F1 sur validation, seuil le plus élevé en cas d'égalité.

| Candidat | AP validation | Précision | Rappel | F1 | Seuil brut |
|---|---:|---:|---:|---:|---:|
| **Logistique retenue** | **0,02342270** | 0,068884 | 0,084302 | 0,075817 | 0,99694699049 |
| Forêt | 0,01567350 | 0,059666 | 0,072674 | 0,065531 | 0,87310307785 |
| Naïf | 0,00167207 | 0,001672 | 1 | 0,003339 | 0,00072810979 |
| SMART 187 | 0,00432179 | 0,004939 | 0,811047 | 0,009818 | score binaire ≥ 0,5 |

La règle SMART est défendable comme comparaison opérationnelle : Backblaze
documente un remplacement programmé lorsque 187 devient positif. Elle peut
donc reproduire une partie des critères de la cible, et ne représente pas une
annotation indépendante de défaillance physique.
[Backblaze, SMART, novembre 2014](https://www.backblaze.com/blog/hard-drive-smart-stats/).
Son score binaire permet AP/ROC-AUC et métriques d'alerte, **pas une probabilité
calibrée** : aucun Brier probabiliste ou courbe de calibration n'est revendiqué
pour cette règle. Les autres attributs de retrait ne reçoivent pas un seuil
opérationnel arbitrairement inventé.

Pour le naïf constant, le maximum de F1 sur validation choisit l'état « toujours
en alerte ». Cela explique son rappel 100 % et ses très nombreux faux positifs ;
ce n'est pas une politique exploitable. Son Brier demeure celui de la probabilité
constante, indépendamment de cette décision binaire.

Calibration exclusive août–septembre : pente **0,5022091866**, intercept
**−5,7309489250**. Le seuil brut retenu est transporté par cette sigmoïde en
**0,05604751547**, sans nouvelle recherche de seuil. Modèles, calibrateur et
décisions sont gelés dans `decisions-before-test.json` **avant le premier scoring
du test**. Le fichier reste inchangé et les alertes brutes/calibrées sont
vérifiées identiques. La forêt ne remplace pas la logistique après consultation
des résultats. Aucun fit n'est réalisé après ouverture du test.

### Comparaison finale — 111360 décisions, 134 positifs, 111226 négatifs

| Candidat | Précision | Rappel | F1 | AP | ROC-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Naïf constant | 0,001203 | 1 | 0,002404 | 0,00120330 | 0,500000 | 0,0012020825 |
| SMART 187 > 0 | 0,005572 | 0,634328 | 0,011047 | 0,00397446 | 0,748970 | N/A, règle |
| Logistique brute | 0,044776 | 0,022388 | 0,029851 | 0,02156327 | 0,854412 | 0,0615151078 |
| Forêt brute | 0,010989 | 0,007463 | 0,008889 | 0,00930597 | 0,719089 | 0,0262047811 |
| **Logistique calibrée** | **0,044776** | **0,022388** | **0,029851** | **0,02156327** | **0,854412** | **0,0012007728** |

| Candidat | TN | FP | FN | TP |
|---|---:|---:|---:|---:|
| Naïf | 0 | 111226 | 0 | 134 |
| SMART 187 | 96056 | 15170 | 49 | 85 |
| Logistique brute/calibrée | 111162 | 64 | 131 | 3 |
| Forêt | 111136 | 90 | 133 | 1 |

La logistique présente un signal de classement supérieur aux deux baselines
en AP sur ce test. Cela ne suffit pas à valider une probabilité ou une politique
d'alerte : au seuil gelé, le rappel n'est que **2,24 %**. Les intervalles AP/ROC-AUC
ne sont pas estimés ici ; aucune supériorité statistique n'est affirmée sur ces
seuls scores ponctuels. L'accuracy serait trompeuse avec cette rareté d'événements.

### Calibration : correction forte du brut, fiabilité non démontrée

Sur août–septembre, Brier brut **0,0976490602**, puis **0,0023806242** après
calibration. Ce dernier est un résultat **sur la partition ayant ajusté le
calibrateur**, pas une validation indépendante de sa qualité.

Le test mesure son transfert : Brier **0,0012007728**, contre **0,0012020825**
pour la constante naïve ; différence calibré−naïf **−0,00000130960**. L'amélioration
ponctuelle est très faible et les deux sensibilités bootstrap appariées couvrent
zéro : par disque **[−0,0000232981 ; +0,0000310093]**, par blocs de sept jours
**[−0,0000179743 ; +0,0000090998]**. Aucun gain de Brier établi sur la baseline
constante n'est revendiqué.

La probabilité calibrée moyenne vaut **0,00181448**, contre une fréquence observée
de **0,00120330**. Les groupes de scores montrent une surestimation dans de nombreux
groupes bas et une sous-estimation dans le groupe supérieur. Seules **13 lignes**
ont une probabilité calibrée ≥ 0,1, pour un événement : cette queue est trop peu
documentée pour valider des probabilités élevées. Ni la baisse du Brier brut,
ni la courbe ne suffisent à qualifier le risque absolu.

Courbe exportée hors Git :
[PNG](D:/integration/industrial-predict/experiments/pi-ml-06/phase-b-run-02/calibration.png),
[SVG](D:/integration/industrial-predict/experiments/pi-ml-06/phase-b-run-02/calibration.svg).
Les axes/groupements diffèrent volontairement : brut en classes de largeur fixe,
calibré en groupes de scores quantiles sans séparation artificielle des égalités.
Les valeurs des deux groupements sont conservées dans `metrics.json`. Les
quantiles agrègent la queue rare ; ils ne la valident pas. Aucun intervalle i.i.d.
par bin n'est tracé.

### Évaluation événementielle et exposition

Regroupement fixé avant test : une alerte persistante constitue un épisode tant
que ses décisions positives sont quotidiennes et consécutives pour le même disque.
Une décision négative ou un trou d'éligibilité ferme l'épisode. L'événement est
détecté si l'alerte est active à son unique J admissible. Un épisode sans tel
positif est une fausse alerte. La précision ci-dessus reste **par décision**,
et ne doit pas être recalculée implicitement en TP/épisodes.

| Candidat | Événements évaluables | Détectés / manqués | Épisodes d'alerte | Faux épisodes | Faux épisodes / 1000 jours-équipement |
|---|---:|---:|---:|---:|---:|
| Naïf | 134 | 134 / 0 | 3347 | 3213 | 28,85237 |
| SMART 187 | 134 | 85 / 49 | 582 | 497 | 4,46300 |
| Logistique brute/calibrée | 134 | **3 / 131** | 19 | 16 | **0,14368** |
| Forêt | 134 | 1 / 133 | 13 | 12 | 0,10776 |

Exposition commune : **111360 jours-équipement éligibles**, sans compter les jours
censurés/exclus. Les 159 marqueurs datés octobre–décembre comprennent **134 épisodes
entièrement évaluables et 25 exclus** : 9 aux frontières, 15 à historique incomplet,
1 sans snapshot J. Ils ne sont pas ajoutés aux 131 événements manqués par le modèle.

Pour toute détection, le dernier snapshot d'alerte admissible précède le marqueur
d'**un relevé / jour calendaire par construction de la cible**. Aucune précision
horaire de 24 h, avance physique, date de première dégradation ou durée d'anticipation
réellement gagnée n'est démontrée. Une alerte persistante peut avoir commencé bien
plus tôt ; le matching ne prouve pas l'apparition d'un nouveau signal à J.

### Incertitude et reproduction de la politique SMART

Bootstrap percentile conditionnel au modèle figé, 1000 répétitions, seed 4201 :

| Mesure logistique calibrée | Par trajectoire de disque, 2074 unités | Sensibilité blocs calendaires de 7 jours, 13 unités |
|---|---|---|
| Rappel événementiel | [0 ; 0,05000] | [0 ; 0,05480] |
| Précision par décision | [0 ; 0,16667] | [0 ; 0,08512] |
| Brier | [0,00099653 ; 0,00141511] | [0,00049810 ; 0,00204763] |
| Faux épisodes / 1000 jours-équipement | [0,06248 ; 0,24079] | Non estimé pour ce regroupement traversant les blocs |

Ces intervalles à 95 % nominaux ne couvrent ni l'incertitude d'apprentissage,
ni une nouvelle population ; les effets de Pod sont inconnus et l'indépendance
des treize blocs n'est pas établie. Ce sont deux sensibilités séparées, pas une
garantie conjointe de couverture. La précision n'est définie que pour les tirages
avec alerte. La comparaison Brier appariée est une extension descriptive après
scoring, sans sélection ni refit ; elle ne sert à aucune décision de modèle.

| État au jour J | Décisions test | Événements | Détectés par la logistique |
|---|---:|---:|---:|
| SMART 187 positif | 15255 | 85 | 3 |
| SMART 187 nul | 96105 | 49 | 0 |
| Au moins un des cinq SMART de retrait positif | 99811 | 130 | 3 |
| Les cinq SMART de retrait nuls | 11549 | 4 | 0 |

Les **trois détections et les 64 faux positifs journaliers du modèle** se situent
tous dans l'état où 187 est déjà positif. Le modèle se comporte donc au seuil
gelé comme un filtre très sélectif de signaux de retrait déjà présents : aucune
détection additionnelle parmi les 49 événements avec 187 nul n'est démontrée.
Cela est compatible avec une reproduction partielle de la politique opérationnelle,
sans prouver causalement quelle feature explique le classement. Aucune ablation,
nouvelle recherche de seuil ou correction après test n'est effectuée.

### Conclusion scientifique, vérifications et livrables

**GO pour la conformité de l'exécution méthodologique sur données réelles
Backblaze ; NO-GO pour qualifier le modèle/seuil actuel comme Failure Risk fiable.**
L'expérience montre un classement non trivial, mais une très faible sensibilité
au seuil figé, une valeur additionnelle non démontrée vis-à-vis des signaux SMART
pour les événements sans signal existant, et une calibration dont le gain sur le
naïf n'est pas établi. Le protocole temporel est réalisable ; le résultat ne doit
pas être présenté comme une validation de performance métier.

Aucun minimum de rappel métier n'avait été fixé : le NO-GO signifie ici que la
fiabilité et la valeur opérationnelle ne sont pas démontrées, et non l'échec à
un seuil d'acceptation métier inventé après consultation du test.

Les limites de marqueur opérationnel, retraits informatifs, firmware/Pod inconnus,
équipements majoritairement connus, copie locale non authentifiée et conditions
spécifiques d'utilisation Backblaze restent ouvertes. Toutes les réserves PI-ML-04
et les trois blocages PI-ML-05 sont conservés. Aucun résultat Azure n'est recherché
ou transféré. Qualification industrielle client et activation applicative restent
hors autorisation.

**12 nouveaux tests ciblés réussis**, sans réexécuter les 20 tests historiques :

```powershell
backend/.venv/Scripts/python.exe -B -m unittest discover -s tests/backblaze_failure_risk -p test_phase_b.py -v
```

Ils portent sur le contrat B et sa sérialisation, refus d'une frontière modifiée,
regroupement persistant des alertes, trous, décisions négatives, isolation des
disques, doublons, unicité des événements, absence d'alerte, égalités de scores
et reproductibilité du bootstrap. La première vérification d'import a corrigé
une syntaxe avant exécution. Une tentative préliminaire s'est arrêtée avant fit
sur une comparaison listes JSON/tuples Python ; les dates concordaient. Ce
contrôle corrigé est testé. `phase-b-run-01` ne contient que le protocole pré-fit,
sans modèle ou prédiction ; **`phase-b-run-02` est l'unique campagne entraînée**.

Fichiers ajoutés : `experiments/backblaze_failure_risk_train.py`,
`experiments/backblaze_failure_risk_results.py`,
`tests/backblaze_failure_risk/test_phase_b.py`. Rapport présent, statut projet et
roadmap actualisés ; adaptateurs, tests et rapport FIX-01 précédents préservés.

Nouveaux artefacts hors Git :
`D:/integration/industrial-predict/experiments/pi-ml-06/phase-b-run-02/` :
protocole avant fit, partitions, décisions avant test, métriques, métadonnées
numériques, scores figés, deux modèles et un calibrateur expérimentaux, courbes,
diagnostics descriptifs, preuves d'intégrité et manifeste. Les modèles sont
réservés à l'expérience hors ligne ; aucun registre ou runtime applicatif ne les
charge. Les artefacts historiques ne sont jamais désérialisés comme modèles.

Reproduction sur un **nouveau répertoire de sortie** avec les versions indiquées,
les sources et artefacts qualifiés, seed 42 et bibliothèques limitées à deux threads :

```powershell
backend/.venv/Scripts/python.exe -B -m experiments.backblaze_failure_risk_train --data D:/integration/industrial-predict/datasets/Backblaze-2014 --qualified D:/integration/industrial-predict/experiments/pi-ml-06/run-01 --reviewed D:/integration/industrial-predict/experiments/pi-ml-06-fix-01/protocol-review-01 --output <nouveau-repertoire-hors-Git>
backend/.venv/Scripts/python.exe -B -m experiments.backblaze_failure_risk_results <meme-repertoire>
```

Les 365 CSV et le fichier annexe, les 324 artefacts PI-ML-06 et les artefacts
FIX-01 font l'objet d'une vérification SHA-256 de clôture. Les nouvelles empreintes
et versions sont référencées dans le manifeste externe. Les documents de projet
peuvent évoluer ; les empreintes documentaires des anciens manifestes restent
les références de leurs snapshots historiques et ne sont pas réécrites.

Branche conservée, `HEAD/main/origin/main = 674aca8b35e2459d3af48630c905ffbdb079001d`.
Modifications non committées, validation humaine requise avant consolidation Git.
Aucun commit, merge, push, téléchargement, accès base, build, changement DEV,
Angular/FastAPI ou ADMIN, déploiement, chantier DevOps ou début de Health Score,
RUL ou Predictive Insights. Une éventuelle nouvelle mission devra préenregistrer
son objectif de seuil/coût métier et son évaluation ; le test actuel ne doit pas
être réutilisé comme cible d'optimisation. Aucun nouvel entraînement n'est lancé
dans cette perspective.

---

## Historique conservé — qualification initiale avant validation du protocole B

## Périmètre et statut

**Bilan du 17 décembre 2026 : phase A achevée, GO limité ; arrêt avant entraînement
et calibration.** Le protocole homogène ne conserve que 29 événements au test.
Rapport et modifications en attente de validation humaine, sans consolidation Git.

Mission autorisée sur données réelles de disques Backblaze, entièrement hors
runtime Angular/FastAPI et hors base de données. Référence de départ :
`main`, `674aca8b35e2459d3af48630c905ffbdb079001d` ; branche dédiée
`codex/pi-ml-06-backblaze-failure-risk`. Aucune consolidation Git n'est autorisée
avant validation humaine du présent travail.

La phase A qualifie le corpus et les fenêtres J/J+1 avant tout ajustement de
modèle. Seul un GO complet expérimental peut ouvrir la phase B. Les résultats
ne constituent ni qualification industrielle des équipements clients, ni
autorisation d'activer un modèle dans l'application.

## Provenance et nature de la cible

Source documentaire : [Backblaze, Hard Drive Test Data](https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data).
Les fichiers locaux ont été acquis par l'utilisateur ; aucun téléchargement de
données supplémentaire n'est effectué. Sans archive d'origine et empreinte
officielle de référence vérifiable, les SHA-256 établissent l'identité des octets
locaux et leur stabilité, pas l'authenticité de leur acquisition.

Conditions publiées : attribution à Backblaze, responsabilité de l'utilisateur,
vente possible de travaux dérivés mais pas des données elles-mêmes. Ce sont des
conditions spécifiques, pas une licence MIT/CC supposée. Le
[README publié par Backblaze](https://huggingface.co/datasets/backblaze/Drive_Stats/blob/main/README.md)
identifie la licence comme « other » et décrit, pour 2013–2014, 80 colonnes SMART
brutes/normalisées en plus des cinq champs d'identification/cible.

Le [billet Backblaze de novembre 2014](https://www.backblaze.com/blog/hard-drive-smart-stats/)
définit une défaillance comme un retrait/remplacement pour arrêt de fonctionnement
ou signes de défaillance prochaine. SMART intervient donc dans la construction
opérationnelle de la cible. Il ne s'agit pas d'une annotation indépendante de panne
physique irréversible. Le [dictionnaire Backblaze](https://www.backblaze.com/blog/storing-and-querying-analytical-data-in-backblaze-b2/)
décrit `failure=1` comme le dernier jour opérationnel avant défaillance. Aucune
heure de panne, de mesure, de décision ou de disponibilité n'est fournie.

## Contrat expérimental temporel

- À J, le snapshot journalier est supposé intégralement disponible pour décider
  avant celui de J+1. Cette convention ne démontre pas une disponibilité réelle
  à une heure donnée ; l'anticipation s'exprime en un relevé/jour calendaire.
- Positif : snapshot admissible à J et premier `failure=1` du même disque à la
  date exacte J+1, avec modèle/capacité cohérents.
- Négatif : même suivi vérifié à J+1 avec `failure=0`. Cela signifie absence
  d'événement enregistré à J+1, pas absence certaine de dégradation physique.
- Censuré : pas de relevé J+1, disparition, fin de corpus ou identité future
  incompatible. Une disparition n'est jamais transformée en panne ou négatif.
- Exclu : identité incohérente, capacité invalide, événement déjà enregistré à J
  ou auparavant. Les réapparitions après défaillance ne créent pas de nouveaux
  épisodes indépendants. Les contrôles rétrospectifs d'identité sont des critères
  de qualité d'analyse, jamais des features ; ils peuvent induire une sélection.
- Une fenêtre de features complète exige J et les sept jours calendaires
  précédents. Les fenêtres incomplètes sont écartées du corpus de modélisation,
  sans imputer zéro aux valeurs manquantes ni rapprocher des relevés espacés.

Partitions nominales, bornes de droite exclues : janvier–juin apprentissage,
juillet–août validation, septembre–octobre calibration, novembre–décembre test.
J et J+1 doivent appartenir à la même partition : décisions des 30 juin,
31 août et 31 octobre purgées ; 31 décembre sans futur observé. Un événement
frontalier peut donc rester hors évaluation. Un même événement ne peut appartenir
à plusieurs partitions. Les features peuvent utiliser un historique antérieur
à une frontière s'il est déjà connu à J.

## SMART et périmètre homogène

Le modèle `ST3000DM001` est fixé avant entraînement et avant consultation de
performances finales. Ce périmètre évite de supposer des échelles identiques entre
fabricants ; il ne représente pas tous les disques. Le choix s'appuie sur la
présence d'un parc substantiel et la couverture constatée en développement,
pas sur un classement de performances du test.

Attributs étudiés : 5 (secteurs réalloués), 187 (erreurs non corrigibles),
197 (secteurs en attente), 198 (erreurs hors ligne), 12 (cycles d'alimentation)
et présence non nulle de 188 (timeouts). Les cinq attributs de retrait sont
documentés par Backblaze en 2014 ; le brut 188 potentiellement encodé est réduit
à un indicateur, sans le traiter comme une durée ou un compteur scalaire.
Les valeurs normalisées ne sont pas présumées comparables entre modèles et ne
sont pas utilisées dans cette expérience homogène. Le firmware n'est pas connu.

Features v1 : `log1p` des cinq compteurs et de l'indicateur 188, valeur courante J,
lag J−1, différence J/J−1 et moyenne/écart-type population sur J−7…J−1 :
30 colonnes, sans série, date future, dernier jour de suivi ou calcul sur J+1.
Le numéro de série ne sert qu'aux jointures, contrôles, regroupements et mesures
de dépendance. La température et les encodages bruts d'autres SMART ne sont pas
interprétés arbitrairement.

Les colonnes présentes ne garantissent pas la disponibilité des attributs : le
1er janvier, pour les 4248 `ST3000DM001`, 5/197 sont renseignés mais 12/187/188/198
sont absents. Le 31 janvier, ces quatre derniers attributs ne sont renseignés
que pour 44 des 4184 disques. L'éligibilité finale doit donc être mesurée après
cette exclusion structurelle et l'exigence d'historique complet.

Budget événementiel exploratoire fixé avant ajustement : au moins 100 événements
éligibles en apprentissage et 50 dans chacune des trois autres partitions. Ce
garde-fou rend envisageable une calibration logistique à deux paramètres et une
évaluation distincte ; il ne démontre pas une puissance statistique suffisante
pour un objectif industriel. Les effectifs et intervalles d'incertitude priment
sur ce seul seuil. Si une partition n'atteint pas ce budget après exclusions,
l'expérience s'arrête avant entraînement, sans déplacer les frontières pour
obtenir artificiellement un GO.

## Réutilisation et isolation

`experiments/backblaze_failure_risk.py` réutilise les fonctions utilitaires
PI-ML-04 (`require`, `digest`, `write_json`). Le contrat Azure horaire et ses
conventions de réparation ne sont pas transposés à Backblaze. Les adaptations
journalières conservent explicitement les trous calendaires et les identités.
Les composants historiques, les données et les résultats PI-ML-04 restent intacts.
Ses 15 tests sont des résultats historiques, pas une nouvelle recette de PI-ML-06.
PI-ML-05 reste un NO-GO sans entraînement, avec ses trois blocages conservés.

Données : `D:/integration/industrial-predict/datasets/Backblaze-2014/`.
Artefacts : `D:/integration/industrial-predict/experiments/pi-ml-06/run-01/`.
Lecture Pandas progressive, aucun PostgreSQL, SQLite, DuckDB ou autre import en
base ; aucun Parquet nécessaire. Les CSV, matrices, identités détaillées et
artefacts volumineux restent hors Git. Mémoire disponible initiale environ 1,1 Gio
sur 15,8 Gio : aucune concaténation de toutes les données brutes.

## Inventaire mesuré — 17 décembre 2026

| Contrôle | Résultat local |
|---|---:|
| CSV journaliers nommés du 01/01 au 31/12/2014 | 365 |
| Jours contenant effectivement des observations | 364 |
| Taille cumulée des CSV | 3 020 515 879 octets |
| Fichier supplémentaire | `.DS_Store`, 28 676 octets |
| Observations / séries distinctes / modèles distincts | 12 582 414 / 47 793 / 81 |
| Lignes `failure=1` / disques concernés | 2 205 / 2 205 |
| Répétitions du marqueur sur un même disque | 0 |
| Doublons série/date, dates incompatibles, cibles hors 0/1 | 0 |
| Identités changeant de capacité / de modèle | 4 / 0, hors périmètre ST3000DM001 |
| Capacités non positives / valeurs SMART négatives | 0 / 0 |
| Interruptions internes de suivi / jours-disque manquants internes | 62 924 / 299 352 |
| Nouveaux disques après le 1er janvier | 20 570 |
| Dernière observation avant le 31 décembre | 6 580 disques |
| Dont disparition sans défaillance enregistrée | 4 375 disques |
| Disques encore observés après leur marqueur `failure=1` | 383 |
| Observations postérieures à ce marqueur | 5 292 |
| Plus grand DataFrame brut journalier, mémoire Pandas profonde | 35 118 119 octets |

Le CSV du **2 novembre contient seulement l'en-tête** (1407 octets). La cadence
nominale est journalière, sans heure ni fuseau établis ; 365 noms de fichiers
ne démontrent donc ni 365 snapshots complets ni une couverture complète par
disque. Les interruptions internes ne comptent pas les jours avant apparition
ou après disparition. Aucune durée d'exposition industrielle réelle n'est déduite
du seul calendrier.

Le contrôle détaillé retrouve deux séries ST4000DM000 et deux HGST HMS5C4040ALE640
avec capacités changeantes, dont des valeurs incompatibles avec leurs capacités
initiales de 4 To (jusqu'à 600332565813390450 octets). Aucun changement de modèle
n'est observé pour ces identités. Aucun facteur correctif ou réaffectation de série
n'est supposé ; les quatre séries sont exclues en entier. Détail daté hors Git
dans `identity-variants.json`.

Les 85 colonnes sont identiques dans tous les fichiers : cinq champs de base et
40 paires SMART brut/normalisé. Identifiants/modèles textuels, date textuelle ISO,
capacité/cible numériques entières sur les fichiers non vides ; SMART numériques
avec des types Pandas entiers ou flottants selon les valeurs manquantes. Les
unités physiques des SMART ne sont pas fournies universellement par ces CSV :
brut fabricant, normalisé sans unité et selon l'échelle fabricant. Aucun attribut
n'est entièrement absent à l'échelle du parc, mais les absences par modèle et
période sont importantes. Couverture globale brute : 5/9/197 = 100 %, 194 ≈
99,997 %, 187/188 ≈ 40,080 %, 198 ≈ 90,370 %. Ce ne sont pas des garanties de
comparabilité entre modèles.

Le lecteur a initialement arrêté sur l'inférence `object` du fichier vide, puis
la préparation sur une affectation vide refusée par Pandas 3. Les deux cas ont été
corrigés sans changer les données : fichier vide = zéro observation, jour courant
vide = zéro décision. Les tests de non-régression correspondants passent. La
reprise vérifie à l'identique les tableaux partiels déjà écrits, sans les écraser.

### Distribution des marqueurs enregistrés

| Mois | Observations, parc entier | Événements, parc entier | Événements ST3000DM001 |
|---|---:|---:|---:|
| Janvier | 856 291 | 173 | 78 |
| Février | 813 145 | 100 | 59 |
| Mars | 948 537 | 161 | 98 |
| Avril | 961 734 | 153 | 91 |
| Mai | 1 030 734 | 171 | 93 |
| Juin | 1 004 116 | 174 | 122 |
| Juillet | 1 106 014 | 317 | 244 |
| Août | 1 128 621 | 336 | 274 |
| Septembre | 1 103 790 | 201 | 130 |
| Octobre | 1 184 209 | 184 | 115 |
| Novembre | 1 164 749 | 124 | 28 |
| Décembre | 1 280 474 | 111 | 16 |
| **Total** | **12 582 414** | **2 205** | **1 348** |

Principaux modèles par nombre d'événements : ST3000DM001 1348 ; ST4000DM000 237 ;
ST31500541AS 162 ; ST31500341AS 91 ; Hitachi HDS722020ALA330 50 ; WDC WD30EFRX 44.
Les 75 autres modèles totalisent 273 marqueurs. La distribution exhaustive des
81 modèles et de leurs douze mois figure dans `qualification.json`, hors Git.

### Qualification des épisodes

Les 2205 marqueurs sont uniques par série/date et par disque, mais l'indépendance
statistique entre disques n'est pas démontrée : matériel, lots, Storage Pods ou
opérations communs ne sont pas renseignés. 53 événements n'ont pas de snapshot
immédiatement précédent ; 4 autres concernent les identités incohérentes. Il reste
**2148 événements J+1 candidats** avant fenêtres de features, dont 20 purgés aux
frontières et 896 / 635 / 374 / 223 dans les partitions nominales du parc entier.
Ce ne sont pas les dénominateurs d'un modèle multimarque entraîné.

Pour les 2205 événements, couverture consécutive avant le marqueur : aucun jour
pour 53, un à sept jours pour 144, au moins huit pour 2008. Cette couverture de
présence ne garantit pas la complétude des attributs SMART.

La contradiction avec la convention « dernier jour opérationnel » doit rester
visible : **383 marqueurs ne correspondent pas au dernier snapshot local**.
Le dernier relevé survient de 1 à 64 jours calendaires plus tard, médiane 13 jours
sur ces seuls disques. Sans journal d'intervention, impossible de distinguer
réintégration, annulation de retrait ou autre cause. Aucun marqueur n'est corrigé
ou déplacé ; toute observation au marqueur ou après lui est exclue. La cible
défendable reste le premier marqueur opérationnel enregistré, avec cette réserve,
et non une date de panne physique certaine.

## Périmètre ST3000DM001 et partitions finales

4350 disques, 1 142 159 observations, 1348 premiers marqueurs. 340 de ces disques
sont observés après le marqueur. 3187 ont leur dernière observation avant fin
décembre, dont 1839 sans marqueur ; le parc passe de 4248 disques au 1er janvier à
1163 au 31 décembre, avec 102 apparitions au cours de l'année. Les raisons de ces
sorties ne sont pas annotées. Leur censure peut être informative : on ne suppose
pas une disparition indépendante du risque.

SMART 12/187/188/198 sont renseignés sur seulement 0,034 % des observations de
janvier et 54,070 % de février pour ce modèle, puis 100 % de mars à décembre.
5/197 sont complets sur toute l'année. La première décision ayant huit snapshots
complets apparaît le 7 février ; cela ne signifie pas que tout le parc devient
éligible à cette date.

| Partition nominale | Décisions effectivement éligibles | Observations | Positifs / événements | Négatifs | Prévalence | Disques |
|---|---|---:|---:|---:|---:|---:|
| Apprentissage jan.–juin | 07/02–29/06 | 496 927 | 399 | 496 528 | 0,08029 % | 4230 |
| Validation juil.–août | 01/07–30/08 | 203 269 | 504 | 202 765 | 0,24795 % | 3769 |
| Calibration sept.–oct. | 01/09–30/10 | 123 414 | 237 | 123 177 | 0,19204 % | 2753 |
| Test nov.–déc. | 10/11–30/12 | 61 578 | 29 | 61 549 | 0,04709 % | 1270 |
| **Total** | | **885 188** | **1169** | **884 019** | | |

Toutes les séries éligibles en validation/calibration/test sont déjà présentes
dans le corpus d'apprentissage éligible : il s'agirait d'une généralisation
temporelle sur équipements connus. Leurs événements sont en revanche distincts :
un premier marqueur unique par disque, une seule décision positive J−1 admissible
et une seule partition propriétaire. Les 885188 observations ne sont pas autant
d'expériences indépendantes.

Comptabilité exhaustive des **1 142 159** observations du modèle :

| État prioritaire | Observations |
|---|---:|
| Exclues : marqueur en cours ou antérieur | 6525 |
| Censurées : suivi J+1 indisponible | 6444 |
| Labels connus mais purgés aux frontières | 7890 |
| Labels connus mais features/historique incomplets | 236 112 |
| Éligibles positifs ou négatifs | 885 188 |

Comptabilité des **1348 événements** du modèle : 20 sans snapshot J immédiatement
précédent, 13 aux frontières, 146 sans fenêtre de features complète et 1169
évaluables selon le protocole. Aucun n'est relabellisé négatif. Sur les 44 marqueurs
de novembre–décembre, un n'a pas de J immédiatement précédent ; 43 seraient des
cibles J+1 candidates mais 14 perdent leur fenêtre complète. Le test final ne
représenterait donc que **29 événements**, et aucun jour de décision avant le
10 novembre. Les exclusions événementielles ne sont pas des événements manqués
par un modèle : aucun modèle n'a été entraîné.

## Décision — GO limité, arrêt avant phase B

La construction supervisée d'une cible opérationnelle journalière est possible.
La lecture progressive, la censure, les fenêtres causales et la purge sont
réalisables ; les 237 événements de calibration permettraient d'étudier une
calibration indépendante, avec les réserves de dérive et de dépendance ci-dessus.

**Le GO complet n'est pas retenu pour le périmètre homogène et les partitions
fixés. La phase B n'est pas exécutée.** Le test ne dispose que de 29 événements,
contre le budget exploratoire préalablement fixé à 50. Un seul événement
représenterait environ 3,45 points de rappel ; cette faible granularité, la perte
du début novembre et la forte évolution du parc limitent l'évaluation finale.
Le budget de 50 est un garde-fou conservateur de ce protocole, pas une frontière
mathématique universelle entre expérience possible et impossible. Une évaluation
sur 29 événements pourrait être exploratoire sous un protocole explicitement
révisé ; elle n'est pas automatiquement autorisée par ce GO limité.

Ce n'est **pas un NO-GO général du corpus Backblaze** : le parc entier a davantage
d'événements, mais leur regroupement ne garantit ni homogénéité SMART ni calibration
par modèle. À titre de faisabilité avant fenêtres : ST4000DM000 compte seulement
102/28/41/55 événements J+1 dans les quatre partitions ; ST31500541AS 73/26/31/28.
Passer à ces modèles ou les mélanger pour augmenter le seul test ne résout pas
automatiquement la comparabilité, la calibration et la dérive de composition.

Aucun déplacement de frontière, réduction de fenêtre, ajout de modèle ou
sous-échantillonnage n'a été appliqué pour obtenir un GO. Aucune régression,
forêt, baseline prédictive, sélection de seuil, calibration ou évaluation de modèle
n'est exécutée. AP, ROC-AUC, Brier, précision/rappel/F1, courbe de calibration,
événements détectés/manqués et taux de fausses alertes sont **non mesurés**, pas
égaux à zéro. L'anticipation d'un relevé est la définition de la cible et non une
performance observée.

## Réserves et arbitrage recommandé

Les SMART 5/187/188/197/198 participent aux décisions de retrait de Backblaze.
Une future bonne performance pourrait principalement reproduire cette politique,
notamment `187 > 0`, sans prévoir une panne indépendante des mesures. Il faudrait
comparer explicitement les règles documentées et analyser les résultats avec et
sans signal déjà présent, sans extrapoler à une dégradation physique cachée.

Restent non vérifiables : heure et disponibilité des mesures, mécanisme exact de
chaque marqueur, interventions/réintégrations, raisons des sorties, firmware,
effets de lot/Pod, authenticité de la copie acquise et transposabilité hors parc.
La calibration d'une probabilité industrielle client et l'activation applicative
ne sont acquises à aucun titre. Les réserves PI-ML-04 et les trois blocages
SCADA-EDP PI-ML-05 sont conservés sans réévaluation ni levée.

**Prochaine mission minimale proposée : arbitrer puis préenregistrer un protocole
Backblaze révisé avant tout entraînement.** Soit accepter explicitement une
évaluation exploratoire sur 29 événements avec forte incertitude, soit qualifier
un regroupement de modèles avec représentations et calibration conditionnelles
défendables, soit étendre ultérieurement le suivi du même modèle avec une acquisition
séparément autorisée. Aucun de ces choix n'est engagé ici. Un déplacement de dates
ou une réduction d'historique ne doivent pas servir seulement à atteindre un quota.
L'entraînement n'est pas la prochaine action automatiquement autorisée.

## Vérification, fichiers et artefacts

**20 tests ciblés réussis**, commande :

```powershell
backend/.venv/Scripts/python.exe -B -m unittest discover -s tests/backblaze_failure_risk -v
```

Fixtures artificielles limitées aux tests : identités, schéma, dates, doublons,
cible 0/1, conservation des NaN, fichier vide, jour J/J+1 vide, jointures sans mélange
de disques, censure, exclusion après événement, frontières/purge, lag/delta,
fenêtre strictement passée et interruption non comprimée. La reprise complète
compare exactement les valeurs et types des tableaux précédemment produits ;
elle ne compare aucune
performance ML. Aucun test global, build ou entraînement n'est exécuté.

Fichiers de cette mission :

- `experiments/backblaze_failure_risk.py` : qualification, préparation descriptive
  des fenêtres et contrôle final des sources ; aucun estimateur ajusté.
- `tests/backblaze_failure_risk/test_qualification.py` : tests du nouvel adaptateur.
- `docs/pi-ml-06-backblaze-failure-risk.md` : présent rapport.
- `docs/project-status.md` et `docs/roadmap.md` : statut courant, historique conservé.

Artefacts hors Git, sous `D:/integration/industrial-predict/experiments/pi-ml-06/run-01/` :
`source-manifest.json` (365 empreintes, tailles, types, lignes), `qualification.json`,
`events.json`, `drive-followup.json`, `smart-coverage.json`, `eligibility.json`,
`identity-variants.json`, `source-integrity.json`, `run-metadata.json`,
`artifact-manifest.json` et 315 archives numériques quotidiennes `daily/*.npz`.
Ces dernières contiennent les features, labels, identifiants de jointure encodés
et jours ; lecture `allow_pickle=False`, sans sérialisation de modèle. Les
empreintes individuelles et tailles sont référencées dans le manifeste externe.

Environnement effectivement utilisé : Python 3.12.10, Pandas 3.0.6, NumPy 2.5.3,
scikit-learn 1.9.1, joblib 1.6.0, psutil 7.2.2. Les 324 fichiers d'artefacts
référencés représentent 21 865 471 octets avant ajout du manifeste lui-même
(valeur d'inventaire à la clôture, les métadonnées peuvent varier avec une
reproduction). Aucune archive de modèle entraîné n'est présente.

Reproduction, avec un nouveau répertoire de sortie vide hors dépôt :

```powershell
backend/.venv/Scripts/python.exe -B -m experiments.backblaze_failure_risk --data D:/integration/industrial-predict/datasets/Backblaze-2014 --output <nouveau-repertoire-hors-Git>
backend/.venv/Scripts/python.exe -B -m experiments.backblaze_failure_risk --data D:/integration/industrial-predict/datasets/Backblaze-2014 --output <meme-repertoire> --prepare
backend/.venv/Scripts/python.exe -B -m experiments.backblaze_failure_risk --data D:/integration/industrial-predict/datasets/Backblaze-2014 --output <meme-repertoire> --verify
```

Traitement déterministe, sans seed de modèle ou partition aléatoire ; aucun tirage
de négatifs n'est effectué. Prévalence naturelle dans les quatre partitions.
Le script ne propose aucun point d'entrée d'entraînement. Données brutes et fichier
annexe contrôlés par SHA-256 après préparation. Aucun artefact historique ML
n'est désérialisé. Les classifieurs, poids et seuils Azure ne sont pas utilisés.

Statut Git final : branche dédiée non consolidée, `main` et
`origin/main` inchangés à la référence de départ ; ADMIN conservé à `d87acb2`.
Les nouveaux fichiers et mises à jour documentaires restent à valider humainement.
DEV n'est ni démarré, ni arrêté, ni redémarré ; aucun accès base, changement
Angular/FastAPI, déploiement, téléchargement, commit, merge ou push.
