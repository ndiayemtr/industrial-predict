# PI-ML-06-FIX-01 — Arbitrage du protocole temporel Backblaze

## Clôture validée — 18 décembre 2026

FIX-01 est clôturé avec PI-ML-06 et FIX-02. Le protocole B a été validé humainement
puis exécuté : conformité méthodologique acquise, modèle/seuil actuels non qualifiés
opérationnellement. Aucune qualification client ni activation applicative.
Le caractère adaptatif des frontières et les limites confirmatoires ci-dessous
restent inchangés. Améliorations Failure Risk différées ; prochaine mission
PI-ML-07 Health Score, non commencée. [Rapport final consolidé](pi-ml-06-backblaze-failure-risk.md).
La décision proposée ci-dessous est conservée comme historique de l'arbitrage.

## Décision proposée — 17 décembre 2026

**GO complet pour une expérimentation méthodologique sur le protocole B,
sous validation humaine du protocole avant tout entraînement.** Ce GO porte
sur la faisabilité : aucun modèle n'est entraîné ou calibré, aucune performance
n'est mesurée, aucune qualification industrielle client n'est acquise.

Protocole B recommandé : **janvier–mai / juin–juillet / août–septembre /
octobre–décembre**, sur le seul ST3000DM001. Il conserve **291 / 344 / 398 / 134
événements distincts** après fenêtres complètes et purge. Les minima restent
**100 / 50 / 50 / 50**. Les événements sont distincts par disque ; leur
indépendance statistique n'est pas démontrée.

Le protocole A proposé par l'utilisateur est également faisable, avec
203 / 196 / 504 / 266 événements. B privilégie un apprentissage plus long, incluant
mai avec des SMART complets et une population encore importante, tout en conservant
trois mois calendaires et 134 événements pour le test. Le coût de ce choix est
un test moins précis que celui d'A. Aucun de ces choix ne repose sur une
performance ML. Les dérives et l'adaptation des frontières restent explicites.

Le GO limité de PI-ML-06 reste exact pour son découpage nominal ; il n'est pas
réécrit rétrospectivement. **Le test révisé n'est pas un test confirmatoire demeuré
aveugle : ses frontières sont adaptées après examen des événements de 2014.**
Il restera séparé des ajustements de modèles et chronologiquement postérieur.

## Périmètre ciblé, traçabilité et méthode

Branche conservée : `codex/pi-ml-06-backblaze-failure-risk` ; référence
`main = 674aca8b35e2459d3af48630c905ffbdb079001d`. Le rapport, le code, les tests
et les artefacts PI-ML-06 sont réutilisés sans modifier le protocole original.
Les réserves PI-ML-04 et PI-ML-05 ne sont ni réauditées ni levées.

Entrées : `D:/integration/industrial-predict/experiments/pi-ml-06/run-01/`.
Les 315 archives numériques qualifiées fournissent les décisions complètes.
Une lecture progressive ciblée des champs de suivi ST3000DM001 sert aux
populations, mouvements et états mensuels. Pour restituer les décisions
anciennement purgées des 30 juin, 31 août et 31 octobre, seuls leurs huit snapshots
SMART nécessaires sont relus : 24 journées, avec les six attributs déjà retenus.
Aucun autre modèle n'est relu dans les données brutes : sa comparaison utilise
uniquement les statistiques et événements de qualification existants.

La censure et les features sont celles de PI-ML-06 : même série et capacité,
premier marqueur à J+1 exact, exclusion à partir du premier marqueur,
`log1p` et présence binaire du brut 188, J et sept jours antérieurs complets,
aucun futur dans les features. Absence d'attribut ou de relevé ≠ zéro.
La cadence reste un relevé journalier sans heure ni délai horaire garanti.

La simple concaténation des anciennes partitions serait erronée : elle laisserait
des trous aux anciennes frontières et conserverait des labels franchissant les
nouvelles. Le nouvel inventaire restitue les anciennes journées admissibles,
puis applique indépendamment les nouvelles purges J/J+1. Les effectifs nominaux
399/504/237/29 et les nombres d'observations sont retrouvés exactement.

## 1. Déséquilibre mensuel mesuré

### Population et marqueurs

« Population » = séries distinctes observées au moins une fois dans le mois,
et non population continuellement suivie. « Début → fin » = snapshots du premier
et dernier jour calendaire. Les snapshots peuvent inclure des lignes après
marqueur, qui sont exclues du corpus prédictif.

| Mois | Population | Début → fin | Snapshots / jours-disque observés | Marqueurs enregistrés | Marqueurs / 1000 snapshots |
|---|---:|---:|---:|---:|---:|
| Janvier | 4252 | 4248 → 4184 | 130827 | 78 | 0,596 |
| Février | 4232 | 4174 → 4177 | 116711 | 59 | 0,506 |
| Mars | 4173 | 4171 → 4074 | 127520 | 98 | 0,769 |
| Avril | 4078 | 4073 → 3987 | 120728 | 91 | 0,754 |
| Mai | 4017 | 3985 → 3938 | 122836 | 93 | 0,757 |
| Juin | 3942 | 3937 → 3781 | 111777 | 122 | 1,091 |
| Juillet | 3820 | 3781 → 3360 | 113145 | 244 | 2,157 |
| Août | 3358 | 3358 → 2863 | 96991 | 274 | 2,825 |
| Septembre | 2863 | 2863 → 2375 | 77140 | 130 | 1,685 |
| Octobre | 2244 | 2243 → 1358 | 51185 | 115 | 2,247 |
| Novembre | 1358 | 1358 → 1257 | 36943 | 28 | 0,758 |
| Décembre | 1256 | 1256 → 1163 | 36356 | 16 | 0,440 |

Ce taux descriptif compte des marqueurs par snapshot disponible. Ce n'est ni un
taux de panne physique, ni une probabilité client, ni un hazard avec censure
indépendante, ni un AFR annualisé.

### Apparitions, absences et dernières observations

Les premières apparitions excluent les 4248 disques déjà présents au 1er janvier.
Les dernières observations sont qualifiées par la fin du corpus : elles sont
terminales **dans 2014**, sans prouver un retrait physique. Les 1163 disques vus
au 31 décembre sont en fin de suivi et ne sont pas comptés comme disparus.

| Mois | Premières apparitions | Réapparitions après un trou, occurrences | Absences au relevé du lendemain, occurrences | Dernières observations avant le 31/12 | Dont aucun marqueur dans 2014 |
|---|---:|---:|---:|---:|---:|
| Janvier | 4 | 2 | 80 | 78 | 0 |
| Février | 58 | 3 | 64 | 60 | 4 |
| Mars | 1 | 53 | 152 | 100 | 1 |
| Avril | 5 | 9 | 103 | 93 | 0 |
| Mai | 32 | 11 | 91 | 77 | 0 |
| Juin | 2 | 2010 | 2172 | 122 | 0 |
| Juillet | 0 | 95 | 513 | 462 | 229 |
| Août | 0 | 9 | 504 | 495 | 299 |
| Septembre | 0 | 9 | 629 | 619 | 426 |
| Octobre | 0 | 4 | 889 | 886 | 729 |
| Novembre | 0 | 1360 | 1462 | 102 | 74 |
| Décembre | 0 | 1 | 94 | 93 | 77 |
| **Total** | **102** | **3566** | **6753** | **3187** | **1839** |

Les mouvements entre snapshots comptent aussi des trous de collecte : ils ne sont
pas des interventions, retraits ou remises en service confirmés. En particulier,
l'absence globale du 2 novembre entraîne une réapparition apparente du parc au
snapshot suivant. Juin comporte également de nombreux trous de suivi ; ce tableau
ne leur attribue aucune cause industrielle. Une sortie terminale avec marqueur
antérieur peut survenir dans un mois différent de celui du marqueur.

### Jours-équipement admissibles et exclusions du protocole nominal

Ordre exclusif de comptage : exclu à partir du marqueur, censuré si J+1 absent,
purgé si le label franchit une frontière, fenêtre incomplète, puis décision
éligible. Chaque snapshot appartient à un seul état. Les positifs de ce tableau
sont rattachés au **mois de décision J**, ce qui est nécessaire pour le dénominateur
des jours-équipement ; les marqueurs du tableau précédent sont datés à **J+1**.

| Mois J | Jours-équipement admissibles | Positifs J+1 | Positifs / 1000 décisions | Exclus | Censurés | Purgés | Fenêtre incomplète |
|---|---:|---:|---:|---:|---:|---:|---:|
| Janvier | 0 | 0 | N/A | 78 | 2 | 0 | 130747 |
| Février | 33630 | 21 | 0,624 | 86 | 8 | 0 | 82987 |
| Mars | 127149 | 114 | 0,897 | 168 | 52 | 0 | 151 |
| Avril | 120331 | 68 | 0,565 | 103 | 10 | 0 | 284 |
| Mai | 122461 | 91 | 0,743 | 172 | 13 | 0 | 190 |
| Juin | 93356 | 105 | 1,125 | 446 | 1934 | 3774 | 12267 |
| Juillet | 111934 | 234 | 2,091 | 544 | 280 | 0 | 387 |
| Août | 91335 | 270 | 2,956 | 2547 | 305 | 2758 | 46 |
| Septembre | 74990 | 132 | 1,760 | 1685 | 433 | 0 | 32 |
| Octobre | 48424 | 105 | 2,168 | 652 | 732 | 1358 | 19 |
| Novembre | 26486 | 14 | 0,529 | 28 | 1434 | 0 | 8995 |
| Décembre | 35092 | 15 | 0,427 | 16 | 1241 | 0 | 7 |
| **Total** | **885188** | **1169** | | **6525** | **6444** | **7890** | **236112** |

SMART 12/187/188/198 sont presque absents en janvier et partiellement présents en
février ; leur couverture devient complète en mars pour ce modèle. La première
décision complète apparaît le 7 février. Les fenêtres gardent sept jours
calendaires, y compris lors des interruptions : aucun historique n'est compressé.

### Événements éligibles par mois du marqueur

| Mois J+1 | Enregistrés | Éligibles, nominal | Sans snapshot J | À une frontière | Fenêtre incomplète |
|---|---:|---:|---:|---:|---:|
| Janvier | 78 | 0 | 3 | 0 | 75 |
| Février | 59 | 21 | 1 | 0 | 37 |
| Mars | 98 | 95 | 1 | 0 | 2 |
| Avril | 91 | 87 | 3 | 0 | 1 |
| Mai | 93 | 88 | 3 | 0 | 2 |
| Juin | 122 | 108 | 5 | 0 | 9 |
| Juillet | 244 | 231 | 2 | 8 | 3 |
| Août | 274 | 273 | 0 | 0 | 1 |
| Septembre | 130 | 123 | 1 | 5 | 1 |
| Octobre | 115 | 114 | 0 | 0 | 1 |
| Novembre | 28 | 13 | 1 | 0 | 14 |
| Décembre | 16 | 16 | 0 | 0 | 0 |
| **Total** | **1348** | **1169** | **20** | **13** | **146** |

### Pourquoi 29 événements au test nominal ?

**44 marqueurs en novembre–décembre − 1 sans J − 14 sans fenêtre = 29.**

- Le marqueur du **3 novembre** n'a pas de J observé : le CSV du 2 novembre est
  vide. Ce cas est censuré, jamais négatif.
- **Treize** marqueurs des **4, 5, 9 et 10 novembre** ont moins de huit snapshots
  consécutifs avant l'événement après le trou du 2 novembre. Leurs décisions
  prédictives ne disposent pas de J et de sept jours précédents complets.
- **Un autre** marqueur du **24 novembre** n'a que quatre jours consécutifs
  précédents : interruption distincte, non imputable au seul 2 novembre.
- Restent 13 événements datés en novembre et 16 en décembre. Les décisions
  éligibles du test commencent le 10 novembre ; celles du 31 décembre sont
  censurées, sans J+1 disponible. Aucune frontière nominale ne retire un événement
  de ce modèle en novembre–décembre.

Cette décomposition précise la mention globale de « 14 fenêtres incomplètes »
du rapport initial : toutes ne sont pas causées par le fichier vide du 2 novembre.
La baisse ne vient donc pas seulement de la purge. Le volume de disques observés
diminue et les taux descriptifs eux-mêmes baissent après octobre.

**Faits :** aucune première apparition après juin ; 1839 sorties terminales sans
marqueur, dont 1155 en septembre–octobre ; population fortement réduite en fin
d'année ; couverture perturbée en début novembre. **Hypothèses :** sorties liées
à une politique de migration/retrait, sélection de survivants, changement de
composition ou de pratiques d'exploitation. Les CSV ne permettent pas de
quantifier ces causes ni de conclure à une amélioration intrinsèque du matériel.

Contexte documentaire, distinct des mesures locales : Backblaze décrit au
printemps 2014 une politique de migration, retrait et test des disques d'un Pod
lorsqu'un ST3000DM001 présente une défaillance. Cela rend crédibles des retraits
collectifs et une censure informative, sans identifier le motif de chaque série
locale. Les périmètres et comptes de cet article ne remplacent pas ceux des CSV.
[Backblaze, analyse des 3 To, 15 avril 2015](https://www.backblaze.com/blog/3tb-hard-drive-failure/).

## 2. Origine et portée du garde-fou

| Partition | Minimum inchangé |
|---|---:|
| Apprentissage | 100 événements éligibles |
| Validation | 50 |
| Calibration | 50 |
| Test | 50 |

Origine : **choix conservateur de Codex pendant la phase A PI-ML-06**, explicite
dans `experiments/backblaze_failure_risk.py`, `run-metadata.json` et le rapport
initial, avant tout ajustement ou résultat ML. Il n'était pas une exigence chiffrée
fournie par l'utilisateur, une norme scientifique ni un calcul de puissance lié
à une précision ou un coût métier. Aucun préenregistrement externe n'est attesté.

Justification : éviter une sélection et une calibration dominées par quelques
événements et rendre envisageable un calibrateur sigmoïde simple à deux paramètres.
Il s'agit d'un **filtre de faisabilité nécessaire dans ce protocole, non suffisant
pour prouver la qualité d'un modèle**, d'un seuil, d'une calibration ou d'une forêt.
Il ne dispense pas de limiter la complexité et de quantifier l'incertitude.

Illustration théorique, sans performance supposée : la demi-largeur maximale d'un
intervalle de Wilson bilatéral à 95 % vaut environ 17,10 points pour n=29,
13,36 pour n=50, 9,62 pour n=100, 8,35 pour n=134 et 5,97 pour n=266. Cela suppose
des essais Bernoulli indépendants et ne constitue **pas** un intervalle de rappel
mesuré. En présence de corrélation, la précision réelle peut être plus faible.
[NIST, intervalles de proportions](https://itl.nist.gov/div898/handbook/prc/section2/prc241.htm).

Le nombre de positifs n'informe pas à lui seul la précision, qui dépend aussi des
fausses alertes. Des centaines de milliers de négatifs corrélés ne garantissent
pas l'estimation des probabilités rares. Les effectifs dans les tranches de
calibration et les incertitudes sur Brier/AP devront être rapportés séparément.

## 3. Comparaison des trois protocoles, sans performance ML

Les noms de mois désignent les **dates de décision J**. La date d'événement J+1
doit rester dans la même partition. Tous les comptes sont calculés avec le même
contrat, la même fenêtre et la même prévalence naturelle ; aucun rééquilibrage.

| Protocole | Partition, mois J | Observations éligibles | Événements distincts | Prévalence | Disques éligibles |
|---|---|---:|---:|---:|---:|
| Nominal | Train jan.–juin | 496927 | 399 | 0,08029 % | 4230 |
| Nominal | Validation juil.–août | 203269 | 504 | 0,24795 % | 3769 |
| Nominal | Calibration sept.–oct. | 123414 | 237 | 0,19204 % | 2753 |
| Nominal | Test nov.–déc. | 61578 | **29** | 0,04709 % | 1270 |
| A | Train jan.–avr. | 277129 | 203 | 0,07325 % | 4196 |
| A | Validation mai–juin | 215817 | 196 | 0,09082 % | 4019 |
| A | Calibration juil.–août | 203269 | 504 | 0,24795 % | 3769 |
| A | Test sept.–déc. | 186350 | 266 | 0,14274 % | 2753 |
| **B** | **Train jan.–mai** | **399665** | **291** | **0,07281 %** | **4214** |
| **B** | **Validation juin–juil.** | **205733** | **344** | **0,16721 %** | **3919** |
| **B** | **Calibration août–sept.** | **166880** | **398** | **0,23849 %** | **3327** |
| **B** | **Test oct.–déc.** | **111360** | **134** | **0,12033 %** | **2074** |

La population brute par mois est dans le premier tableau. « Disques éligibles »
compte les séries ayant au moins une décision admissible dans la partition,
pas la population initiale ni une cohorte fermée. Pour B, validation/calibration/
test comptent respectivement 3903/3311/2067 disques déjà éligibles en apprentissage,
sur 3919/3327/2074 : la généralisation visée porte principalement sur des disques
connus, pas sur des équipements ou modèles nouveaux.

### Exclusions exhaustives par partition

Le total d'une ligne ci-dessous, ajouté aux observations éligibles, donne les
snapshots bruts de sa partition. La purge est prioritaire sur le contrôle de
complétude pour les lignes dont le label est connu ; elle ne masque pas une
réduction de l'exigence d'historique.

| Protocole / partition | Snapshots bruts | Exclus, marqueur atteint | Censurés J+1 absent | Labels purgés | Fenêtre incomplète |
|---|---:|---:|---:|---:|---:|
| Nominal train | 730399 | 1053 | 2019 | 3774 | 226626 |
| Nominal validation | 210136 | 3091 | 585 | 2758 | 433 |
| Nominal calibration | 128325 | 2337 | 1165 | 1358 | 51 |
| Nominal test | 73299 | 44 | 2675 | 0 | 9002 |
| A train | 495786 | 435 | 72 | 3984 | 214166 |
| A validation | 234613 | 618 | 1947 | 3774 | 12457 |
| A calibration | 210136 | 3091 | 585 | 2758 | 433 |
| A test | 201624 | 2381 | 3840 | 0 | 9053 |
| B train | 618622 | 607 | 85 | 3920 | 214345 |
| B validation | 224922 | 990 | 2214 | 3331 | 12654 |
| B calibration | 174131 | 4232 | 738 | 2202 | 79 |
| B test | 124484 | 696 | 3407 | 0 | 9021 |

| Protocole | Décisions frontalières purgées | Parmi les fenêtres complètes : lignes / événements purgés | Garde-fou |
|---|---|---|---|
| Nominal | 30/06, 31/08, 31/10 | 7886 / 13 | Test sous le minimum |
| A | 30/04, 30/06, 31/08 | 10509 / 13 | Quatre minima atteints |
| B | 31/05, 31/07, 30/09 | 9436 / 15 | Quatre minima atteints |

Les nombres de labels connus purgés sont légèrement supérieurs : certains ont
une fenêtre incomplète de toute façon. B purge 3/3/9 positifs complets aux trois
frontières. Le 31 décembre est censuré, non purgé avec un label connu. Aucun
événement positif n'est partagé entre partitions ; seuls les jours strictement
passés peuvent franchir une frontière comme historique déjà disponible à J.

### Stabilité et indépendance

- **Nominal :** calibration de 237 événements possible en principe, mais test
  très court en pratique (10/11–30/12) et 29 événements ; GO limité inchangé.
- **A :** train réel 07/02–29/04, validation 01/05–29/06, calibration 01/07–30/08,
  test 01/09–30/12. Plus d'événements au test, apprentissage plus court et période
  initiale fortement affectée par le déploiement des SMART. La calibration au pic
  juillet–août est suivie d'une baisse de prévalence au test.
- **B :** train réel 07/02–30/05, validation 01/06–30/07, calibration 01/08–29/09,
  test 01/10–30/12. Davantage d'apprentissage après la couverture SMART complète,
  calibration séparée de 398 événements et test de 134. Prévalence divisée par
  environ deux entre calibration et test : une calibration transférable reste
  une hypothèse à évaluer, pas une conséquence du découpage.

Les événements B sont concentrés sur **70 / 55 / 42 / 36 dates distinctes**,
avec au maximum **21 / 38 / 40 / 24 événements le même jour**. Les 24 événements
d'un jour représentent 17,9 % des 134 du test. L'indépendance par disque n'élimine
pas les opérations communes ou les corrélations de Pod non renseignées.
Les futurs intervalles devront au minimum regrouper par disque et compléter
l'analyse par blocs temporels, en signalant le faible nombre de blocs et l'absence
d'identifiants de Pod. Aucune inférence i.i.d. sur les lignes quotidiennes.

La révision est **adaptative sur les effectifs et leur répartition temporelle**.
Les événements de tout 2014 ont déjà été inspectés ; même sans résultats ML,
cela interdit de présenter le futur test comme une confirmation externe aveugle.
La séparation chronologique et l'absence d'ajustement sur le test restent
réalisables. La suite devra figer B avant tout fit, limiter les essais, conserver
le test hors sélection de modèle/seuil/transformation et n'ouvrir ses métriques
qu'après gel des décisions. Il faudra publier les résultats défavorables aussi,
sans choisir après coup entre A et B sur leurs performances.

## 4. Autres modèles et regroupements possibles

Comparaison tirée des statistiques existantes, sans nouvelle qualification de ces
modèles. Comptes A/B ci-dessous : événements à J+1 avec identité et snapshot J,
**avant** l'exigence de huit snapshots SMART complets ; ce sont des bornes
supérieures et non des corpus d'entraînement qualifiés.

| Modèle | Marqueurs annuels | Jan.–juin / juil.–août / sept.–oct. / nov.–déc., candidats | A, candidats | B, candidats |
|---|---:|---|---|---|
| ST3000DM001 | 1348 | 525 / 508 / 239 / 43 | 318 / 207 / 508 / 282 | 408 / 356 / 400 / 149 |
| ST4000DM000 | 237 | 102 / 28 / 41 / 55 | 77 / 22 / 28 / 96 | 96 / 21 / 34 / 75 |
| ST31500541AS | 162 | 73 / 26 / 31 / 28 | 45 / 26 / 26 / 59 | 61 / 29 / 33 / 36 |
| ST31500341AS | 91 | 44 / 17 / 14 / 12 | 29 / 15 / 17 / 27 | 37 / 18 / 13 / 19 |

Les minima exigent au moins **250 événements annuels utilisables** pour quatre
partitions disjointes. ST4000DM000, deuxième modèle le plus événementiel, ne
possède que 237 marqueurs avant toute exclusion ; tous les autres en ont moins.
**Aucun autre modèle isolé ne peut donc satisfaire le garde-fou inchangé en 2014**,
quelles que soient les frontières. L'éligibilité SMART ne pourrait qu'en réduire
les effectifs. Le profil annuel du ST4000DM000 est plus réparti, mais sa faible
validation/calibration ne résout pas le problème à protocole homogène identique.

Couverture des six attributs existants :

- ST3000DM001, ST31500541AS et ST31500341AS : les six sont complets à partir
  de mars ; données 12/187/188/198 structurellement manquantes au début de l'année.
- ST4000DM000 : après mars, couverture mensuelle minimale ≈99,859 % pour
  12/187/188/198 et ≈99,998 % pour 5/197 ; deux identités à capacité incohérente
  restent exclues. Complétude élevée ne signifie pas échelle identique aux 3 To.
- Hitachi HDS722020ALA330 : 187/188 entièrement absents sur la période ; 50
  marqueurs seulement. HGST/Hitachi et WDC ne peuvent recevoir mécaniquement les
  six mêmes features : les absences ne sont jamais transformées en zéro.

Une expérimentation regroupant plusieurs modèles Seagate serait envisageable
après justification des représentations SMART, traitement explicite du modèle et
du firmware inconnu, normalisation ajustée en apprentissage et évaluation/calibration
conditionnelles. Le brut 188 reste un indicateur, pas un compteur homogène supposé.
La dérive de proportions entre modèles peut invalider une calibration agrégée.
Le regroupement pourrait masquer des sous-groupes trop petits et ne rendrait pas
les modèles physiquement interchangeables. Il n'est pas nécessaire pour B et
n'est ni qualifié, ni recommandé comme raccourci dans cette mission.

## 5. Extension à 2015

**Aucune extension nécessaire pour la faisabilité expérimentale B ; aucun
téléchargement, inventaire ou audit de 2015 n'est effectué.** Il n'est donc pas
nécessaire de rechercher davantage de données pour franchir le garde-fou 2014.

Si l'objectif devient une confirmation sur une période non utilisée pour choisir
les frontières, 2014 déjà examiné ne suffit pas à la fournir : une extension
2015 serait un candidat, sous mission distincte. Elle devrait fournir le suivi
continu des mêmes séries autour de décembre/janvier, les snapshots du lendemain,
les mêmes attributs réellement disponibles et les dates de marqueurs, retraits,
retours et éventuelles interventions. La disponibilité d'événements en nombre
suffisant n'est pas établie ici. Une campagne de retrait du modèle peut prolonger
la censure informative ; 2015 ne garantit ni plus de pannes exploitables ni des
conditions stables. Les nouvelles séries/modèles et les variations de schéma
devraient être contrôlés sans réajuster le modèle au test confirmatoire.

## 6. Protocole final soumis à validation humaine

1. Conserver ST3000DM001, les six attributs, les 30 features et l'historique de
   sept jours ; cible premier marqueur opérationnel au relevé J+1 exact.
2. Figer **B** : bornes droites exclues `01/06`, `01/08`, `01/10`, `01/01/2015` ;
   purger J=`31/05`, `31/07`, `30/09` et censurer le dernier jour sans futur.
3. Conserver exclusions et négatifs avec suivi vérifié, sans compléter les trous,
   convertir les disparitions en pannes ou diminuer les minima.
4. Après validation humaine seulement : transformations ajustées sur train,
   modèles comparés sur validation, calibration exclusivement août–septembre,
   gel du seuil/protocole avant les métriques du test octobre–décembre.
5. Déclarer l'expérience adaptative, la dérive et la dépendance ; publier
   l'incertitude, les résultats mensuels et les comparaisons aux règles SMART
   utilisées pour les retraits. Aucune conclusion de panne physique ou client.

**Décision : GO complet méthodologique pour B proposé, pas autorisation immédiate
d'entraînement. Validation humaine attendue.** Une calibration efficace, une bonne
performance et une transférabilité ne peuvent être décidées avant les résultats.
Pour une validation confirmatoire strictement indépendante de la révision des
frontières, le GO n'est pas acquis avec ce seul 2014 déjà inspecté.

## 7. Vérifications et livrables

Analyse reproductible : `experiments/backblaze_temporal_protocol_review.py`.
Le script n'ajuste aucun estimateur et ne modifie pas `PARTITIONS` dans l'adaptateur
original. Contrôles analytiques exécutés : empreintes des entrées, concordance
des labels avec les archives, reproduction exacte du nominal, somme exhaustive
des états et absence de partage d'un positif entre partitions. Les 20 tests
PI-ML-06 restent des résultats historiques préservés ; aucune nouvelle suite,
aucun test global ou build n'est lancé pour cet arbitrage descriptif.

Sorties nouvelles hors Git :
`D:/integration/industrial-predict/experiments/pi-ml-06-fix-01/protocol-review-01/`,
avec `review.json`, `event-exclusions.json` et un manifeste/provenance de clôture.
Les événements détaillés et identifiants restent dans ces artefacts externes.
Le répertoire `run-01` de PI-ML-06 est conservé sans modification.

```powershell
backend/.venv/Scripts/python.exe -B -m experiments.backblaze_temporal_protocol_review --data D:/integration/industrial-predict/datasets/Backblaze-2014 --qualified D:/integration/industrial-predict/experiments/pi-ml-06/run-01 --output <nouveau-repertoire-hors-Git>
```

Fichiers ajoutés : ce rapport et le script d'analyse. Statut projet et roadmap
complétés pour pointer vers l'arbitrage ; tous les travaux PI-ML-06 existants
sont conservés. Branche et références Git inchangées, aucune consolidation.
DEV/ADMIN ne sont pas modifiés ; aucun entraînement, calibration, import en base,
Computer Use, téléchargement, commit, merge ou push. Les travaux Health Score,
RUL et Predictive Insights ne sont pas commencés.
