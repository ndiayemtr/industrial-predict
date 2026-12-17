# PI-ML-05 — Qualification SCADA-EDP, phase A

## Clôture validée et consolidation documentaire — 17 décembre 2026

**PI-ML-05 clôturé comme étude de qualification, avec NO-GO pour l'entraînement
supervisé SCADA-EDP.** Décision humaine acquise ; phase B non engagée, sans modèle
ou calibration EDP. Les constats, empreintes et tableaux ci-dessous sont ceux de
l'étude initiale et ne sont pas recalculés pendant cette consolidation.

L'objectif de validation Failure Risk sur données industrielles réelles est
maintenu. Le prochain candidat retenu est Backblaze Drive Stats 2014, acquisition
confirmée par l'utilisateur dans
`D:/integration/industrial-predict/datasets/Backblaze-2014/` : **téléchargé, mais
pas encore techniquement qualifié**. PI-ML-06 — Backblaze Failure Risk est la
prochaine mission ; aucun audit de ce corpus ni début de mission dans ce lot.

Consolidation autorisée par un commit documentaire limité à ce rapport,
[project-status.md](project-status.md) et [roadmap.md](roadmap.md), puis intégration
`main --ff-only`, publication GitHub sans force et vérification des hashes ainsi
que de la propreté des deux worktrees. L'achèvement Git est effectif après réussite
de ces opérations ; branche PI-ML-05 conservée. Aucun nouveau développement, test,
build, entraînement, téléchargement ou accès base. DEV et ADMIN préservés.
Les acquis PI-ML-04 et ses réserves scientifiques/provenance/licence restent
intégralement conservés. Datasets et artefacts volumineux restent hors Git.

## Décision du 17 décembre 2026

**NO-GO pour l'entraînement supervisé sur les fichiers locaux actuellement fournis.**
La phase B n'est pas engagée. Aucun modèle entraîné, aucun seuil transféré depuis
Azure, aucune métrique prédictive ou calibration EDP produite. La qualification
décrit des données industrielles publiques préparées ; elle ne constitue ni une
qualification client, ni une activation de Failure Risk dans l'application.

Trois blocages scientifiques : absence de preuve de causalité du filtrage F95/F99
déjà appliqué ; annotations et suivi insuffisants pour définir la cible, les fins
d'incident et les périodes négatives ; nombre de candidats physiques insuffisant
pour quatre partitions avec calibration indépendante crédible.

Référence : `main` à `9070274e03393e50c0b146ba363b02344754e231` ; branche
`codex/pi-ml-05-edp-failure-risk`. ADMIN attendu à `d87acb2`.
Seul ce rapport de qualification est ajouté ; aucun adaptateur expérimental
implémenté pendant l'étude initiale. La validation humaine du NO-GO et de la clôture
est acquise ; le commit et la publication documentaires sont désormais autorisés
selon la section de clôture ci-dessus.

## Méthode et intégrité

Lecture directe et progressive des classeurs locaux avec Pandas et le moteur
openpyxl du Python fourni par l'environnement Codex. Analyses descriptives en
mémoire ; aucune écriture dans les classeurs, aucun import en base, aucun calcul
ML ou téléchargement de données. Les deux images de journaux ont été examinées
visuellement, sans navigateur ni Computer Use. Les pages documentaires publiques
et le notebook de préparation ont été consultés en lecture, sans copie locale.
Le Python applicatif n'a pas été enrichi d'une dépendance Excel.
Environnement de lecture fourni : Python 3.12.14, Pandas 3.0.1, openpyxl 3.1.5.

Répertoire brut : `D:/integration/industrial-predict/datasets/SCADA-EDP/`.

| Fichier | SHA-256 |
|---|---|
| 2016 fault log.png | 7229b209bf193eba0da546726a36759e042cabd13344face86b7050276cb0336 |
| 2017 fault log.png | 7b37392d0a9758c0aaa6a1c07d71c6852d3c42b42473800b760f80f1cef3db30 |
| Combined-Failure-Logbook-2016-2017.xlsx | 4fa7d7761bc6a7b09794a7c7ef8d73bcbf5edcd77cfb04ecc8470dd546640ee2 |
| Combined-MetMast-SCADA-2016-2017.xlsx | 7f3362e88f52f248fc5a7bbb42573daf0baffad929b996299bfeabc58738783d |
| T01_F95.xlsx | 655fb713768651d432bfaf990c3dd4795d522950e86c89a701ef4258cf28801b |
| T01_F99.xlsx | 6bc53a294093e70a2a1dc1a95376a9fd56c7635e0ef5d36a2d2f95d43757c452 |
| T06_F95.xlsx | 67614ab630f271bae146c5b000b9c52a83e074dd28816edf1f255e3cd3b58209 |
| T06_F99.xlsx | 6f372493c862ed1998b9acea25b41007495a1bf14830c246c5a0977a081deba7 |
| T07_F95.xlsx | cd8a8ddd76bc34b18f2573158291389020fa97b3c904408272a0f87fa895fa37 |
| T07_F99.xlsx | f29a0366dfc59c99bcaa3efd9905dca2e160fbd023d2239555ff0f2b8deca6f6 |
| T11_F95.xlsx | b1373f7aa6b852b8c81ffc1cd5d4fcc3ccece6a292024d83bdc37c9ac97c2ccb |
| T11_F99.xlsx | 7b3940e34d48bfe513af6c6cd4ec034ea49d2ac740c8e4c26b095165b5c890f2 |
| Wind Turbines Logs 2017.xlsx | ea55cacb94a930e927acb190909142a7df7ea544109ca986e34e4df9d9356271 |
| Wind-Turbines-Logs-2016.xlsx | 297dc37961aa2ece795f652bfeebe4ac6d47d0d21c6fe8f7a647228763ae3868 |

## Provenance, version et licence

La [fiche Mendeley, version 2](https://data.mendeley.com/datasets/zjxjnjp3xs/2),
DOI `10.17632/zjxjnjp3xs.2`, décrit ces fichiers et annonce CC BY 4.0.
Elle attribue les données d'origine à EDP. Aucun manifeste local d'acquisition,
version du traitement ou contrat de licence n'accompagne les 14 fichiers ; les
empreintes ci-dessus identifient les copies, pas leur identité certifiée à l'amont.

L'[article antérieur sur le corpus EDP](https://www.frontiersin.org/journals/energy-research/articles/10.3389/fenrg.2022.904622/full)
mentionne une licence CC-BY-SA pour la source EDP hors géolocalisation. Cette
différence avec le dépôt dérivé est une réserve de traçabilité à clarifier, sans
inventer de version de licence ni redistribuer les données.

## F95/F99 : signification et admissibilité

La [fiche](https://data.mendeley.com/datasets/zjxjnjp3xs/2) rattache ces suffixes à
deux niveaux de filtrage, 95 % et 99,9 %. L'[article de préparation](https://www.mdpi.com/1996-1073/18/22/5954)
présente 95 % et 99 %, avec regroupement vent-puissance et sélection par distance
statistique. Cette divergence reste ouverte. Les suffixes ne certifient pas une
probabilité de panne, une imputation ou des variables nouvelles.

Le [notebook public](https://github.com/kkijano/wtcbfdp/blob/main/notebook.ipynb)
applique K-Means au tableau chargé puis calcule covariance et statistiques par
groupe ; il ne sépare pas un apprentissage passé d'une application future.
Il propose aussi de réintroduire ou non les puissances négatives. Il n'est pas
prouvé que les copies locales ont été produites exactement par cette révision,
ni que leurs paramètres ont été ajustés sur le passé uniquement.
Il faut donc qualifier l'absence de fuite comme **non démontrée**, et non affirmer
une date de fuite effectivement observée. Un découpage réalisé après ce filtrage
ne rétablit pas cette preuve ; il ne restitue pas les observations supprimées.

Les comparaisons des variantes portent sur timestamps et toutes les valeurs
communes, sans concaténation ni comptage comme observations indépendantes.
Pour chacune des quatre paires, F95 est un sous-ensemble de F99 ; toutes ses
lignes communes sont identiques, sur les 83 colonnes. Aucun changement de valeur
sur les observations communes, aucune sélection de colonne constatée. Cela établit
une sélection de lignes entre variantes ; cela ne prouve pas l'absence d'une
transformation antérieure partagée. Les lignes propres à F99 sont respectivement
308 / 584 / 548 / 706 pour T01/T06/T07/T11. Aucune concaténation n'est réalisée.

## Séries SCADA : constats sur les huit classeurs complets

Une feuille par classeur, de même nom que son fichier sans extension. 83 colonnes :
`Turbine_ID`, `Timestamp` et 81 colonnes numériques. Types après lecture : identifiant
texte, timestamp analysé en UTC depuis les chaînes ISO explicites, valeurs entières
ou flottantes. Les groupes comprennent températures, vitesses, vent/direction,
puissance active/réactive, tension/courant/fréquence, pitch et compteurs de production.
Les noms décrivent des grandeurs, mais les fichiers ne donnent pas un dictionnaire
complet des unités, conventions, capteurs et disponibilité historique : aucune
unité ou équivalence entre compteurs et puissance n'est inventée.

| Fichier/feuille | Lignes | Début UTC | Fin UTC | Timestamps répétés | Cellules absentes | Intervalles >10 min | Intervalle maximal |
|---|---:|---|---|---:|---:|---:|---:|
| T01_F95 | 52085 | 2016-01-01 00:50 | 2017-12-31 23:50 | 12 | 2 | 2955 | 74 h |
| T01_F99 | 52393 | 2016-01-01 00:50 | 2017-12-31 23:50 | 12 | 2 | 2811 | 74 h |
| T06_F95 | 51242 | 2016-01-01 00:50 | 2017-12-31 23:20 | 6 | 0 | 2948 | 283 h 20 |
| T06_F99 | 51826 | 2016-01-01 00:50 | 2017-12-31 23:20 | 6 | 0 | 2554 | 283 h 20 |
| T07_F95 | 52375 | 2016-01-01 00:40 | 2017-12-31 23:50 | 12 | 0 | 2992 | 206 h 40 |
| T07_F99 | 52923 | 2016-01-01 00:40 | 2017-12-31 23:50 | 12 | 0 | 2644 | 206 h 30 |
| T11_F95 | 55763 | 2016-01-01 00:00 | 2017-12-31 23:50 | 12 | 0 | 3421 | 68 h 10 |
| T11_F99 | 56469 | 2016-01-01 00:00 | 2017-12-31 23:50 | 12 | 0 | 2996 | 68 h 10 |

Cadence modale 600 s, mais séries irrégulières après filtrage, et données d'entrée
non toujours triées. Aucun doublon de ligne complète, aucune valeur infinie.
Les timestamps répétés portent donc au moins une valeur divergente : ne pas garder
arbitrairement la première ligne. Les deux cellules absentes de T01 sont dans
`Gen_Bear_Temp_Avg` et `Grd_Prod_CosPhi_Avg`, communes aux deux variantes ; elles ne
représentent pas quatre observations indépendantes. Aucune autre cellule absente.

Les identifiants correspondent aux fichiers, sans T09 dans les huit feuilles.
F95 totalise 211465 lignes et F99 213611 ; ce sont **deux vues du même corpus**.
Aucune ligne n'a `Grd_Prod_Pwr_Avg <= 0` dans ces huit feuilles. Le corpus local
ne permet donc pas de reconstituer les états d'arrêt par ces observations supprimées,
et l'absence d'un timestamp n'est pas une preuve de défaut de collecte brut.

| Turbine | F95 : 2016 / 2017 | F99 : 2016 / 2017 |
|---|---|---|
| T01 | 25309 / 26776 | 25423 / 26970 |
| T06 | 24206 / 27036 | 24506 / 27320 |
| T07 | 25635 / 26740 | 25872 / 27051 |
| T11 | 27667 / 28096 | 28059 / 28410 |

## Événements : nature et admissibilité

Le classeur consolidé contient 28 lignes sans doublon exact ; quatre colonnes :
`Turbine_ID`, `Component`, `Timestamp`, `Remarks`. Les images retrouvent ces
événements (ordre différent) et affichent les offsets UTC. Le classeur porte des
dates Excel naïves : leur interprétation UTC vient de cette concordance, pas d'un
offset présent dans la cellule. Ni début physique, ni fin, ni remise en service
structurée ne sont fournis. Les dates restent des dates de signalement/action.

21 lignes concernent T01/T06/T07/T11 ; sept concernent T09, sans télémétrie locale.
Répartition brute : T01=2, T06=8, T07=7, T09=7, T11=4.
Les dates ci-dessous ne sont jamais substituées à des débuts de panne vérifiés.

Codes : **C** candidat de défaut physique explicite, non encore admissible à
l'entraînement ; **A** alarme/erreur sans panne physique attestée ; **R**
remplacement/réparation sans début de panne ; **S** capteur/traitement capteur ;
**H** hors périmètre faute de SCADA. Tous restent bloqués pour le protocole final.

| Date de la ligne | Turbine | Contenu du journal | Qualification |
|---|---|---|---|
| 2016-03-03 19:00 | T11 | Erreur de circuit électrique générateur | A |
| 2016-04-04 18:53 | T06 | Erreur de régulation du pitch | A |
| 2016-04-30 12:40 | T07 | Température roulement ; capteur remplacé | S |
| 2016-06-07 16:59 | T09 | Température roulement générateur | H |
| 2016-07-10 03:46 | T07 | Température transformateur | A |
| 2016-07-11 19:48 | T06 | Générateur remplacé | R |
| 2016-07-18 02:10 | T01 | Pompe de boîte endommagée | C |
| 2016-07-24 17:01 | T06 | Défaillance capteur température générateur | S |
| 2016-08-22 18:25 | T09 | Température roulement générateur | H |
| 2016-08-23 02:21 | T07 | Température transformateur ; refroidissement réparé | A/R, lien au 10/07 non prouvé |
| 2016-09-04 08:08 | T06 | Erreur température générateur | A |
| 2016-10-02 17:08 | T06 | Refroidissement et capteurs générateur remplacés | R/S |
| 2016-10-11 08:06 | T09 | Boîte réparée | H |
| 2016-10-17 09:19 | T09 | Roulements générateur remplacés | H |
| 2016-10-17 17:44 | T11 | Erreur hydraulique circuit freinage | A |
| 2016-10-27 16:26 | T06 | Générateur remplacé | R |
| 2017-01-25 12:55 | T09 | Roulements générateur remplacés | H |
| 2017-04-26 18:06 | T11 | Erreur hydraulique circuit freinage | A |
| 2017-06-17 11:35 | T07 | Fuite d'huile dans le moyeu | C |
| 2017-08-11 13:14 | T01 | Ventilateur transformateur endommagé | C |
| 2017-08-19 09:47 | T06 | Fuite d'huile dans le moyeu | C |
| 2017-08-20 06:08 | T07 | Roulements générateur endommagés | C, même séquence que le 21/08 |
| 2017-08-21 14:47 | T07 | Générateur endommagé | C, épisode distinct non établi |
| 2017-09-12 15:30 | T11 | Erreur hydraulique circuit freinage | A |
| 2017-09-16 15:46 | T09 | Erreur position pitch | H |
| 2017-10-17 08:38 | T06 | Roulements de boîte endommagés | C |
| 2017-10-18 08:32 | T09 | Bruit de boîte | H |
| 2017-10-19 10:11 | T07 | Fuite d'huile dans le moyeu | C |

Les deux signalements T07 des 20 et 21 août ne sont pas deux essais indépendants.
La publication de préparation les rattache à une séquence avec récupération
estimée le 28/08 à 20:30 ; ce n'est pas une fin de réparation certifiée par le journal.
Les autres liens possibles de maintenance ne sont pas fusionnés arbitrairement.
Ainsi huit lignes physiques candidates représentent **au plus sept séquences**,
avant examen de couverture, de début et de remise en service ; zéro épisode est
admis dans un corpus supervisé final à ce stade.

### Couverture des 21 signalements accessibles dans F99

Comptages descriptifs dans `[date-24h,date)`, non labels ; aucun remplissage.
Le plus grand intervalle inclut les bornes de la fenêtre. Les distances sont
mesurées jusqu'aux observations immédiatement avant/après la date rapportée,
et ne sont pas des durées de panne ou de réparation. F99 est utilisé ici comme
vue descriptive la moins restrictive, sans lui accorder une admissibilité causale.
F95 a été lu et contrôlé séparément ; il n'a jamais été additionné à F99.

| Date / turbine | Mesures avant sur 24 h | Plus grand intervalle (min) | Dernière avant (min) | Première après (min) |
|---|---:|---:|---:|---:|
| 2016-03-03 T11 | 1 | 720 | 720 | 1130 |
| 2016-04-04 T06 | 82 | 550 | 53 | 47 |
| 2016-04-30 T07 | 33 | 1120 | 1120 | 100 |
| 2016-07-10 T07 | 138 | 44 | 6 | 364 |
| 2016-07-11 T06 | 6 | 1388 | 1388 | 15612 |
| 2016-07-18 T01 | 60 | 300 | 10 | 2090 |
| 2016-07-24 T06 | 113 | 240 | 1 | 139 |
| 2016-08-23 T07 | 78 | 670 | 1 | 99 |
| 2016-09-04 T06 | 109 | 330 | 8 | 82 |
| 2016-10-02 T06 | 8 | 1330 | 8 | 2 |
| 2016-10-17 T11 | 49 | 824 | 824 | 1346 |
| 2016-10-27 T06 | 141 | 30 | 6 | 4 |
| 2017-04-26 T11 | 27 | 856 | 856 | 54 |
| 2017-06-17 T07 | 35 | 1095 | 1095 | 55 |
| 2017-08-11 T01 | 142 | 26 | 4 | 96 |
| 2017-08-19 T06 | 52 | 847 | 847 | 273 |
| 2017-08-20 T07 | 94 | 502 | 8 | 12382 |
| 2017-08-21 T07 | 0 | 1440 | 1967 | 10423 |
| 2017-09-12 T11 | 1 | 1300 | 1300 | 40 |
| 2017-10-17 T06 | 144 | 10 | 8 | 2 |
| 2017-10-19 T07 | 91 | 171 | 171 | 199 |

La séquence générateur T07 est particulièrement problématique : aucune observation
dans les 24 h avant le second signalement et une absence de plus de huit jours
après le premier. Ces durées sont constatées sur des fichiers filtrés ; elles ne
certifient pas des interruptions physiques de capteurs ou des réparations.
Un seul candidat physique (T06, 17/10/2017) présente ici 144 observations et un
intervalle maximal de 10 min sur les 24 h avant le signalement ; cette couverture
ne lève aucun des blocages de traitement ou d'annotation.

## Journaux opérationnels et météorologie

2016 : feuille `wind-farm-1-logs-2016`, 122090 lignes, cinq colonnes ;
`TimeDetected`, `TimeReset`, `UnitTitle`, `Remark`, `UnitTitleDestination`.
Quatre dates de détection manquantes ; 804 resets renseignés ; destination
entièrement vide. Pas de doublon exact. Couverture détectée du 01/01 00:02:18
au 31/12 23:57:33 UTC.

2017 : feuille `wind-turbine-logs`, 134311 lignes, cinq colonnes analogues renommées ;
sept dates de détection manquantes, 3783 remarques vides, 699 resets renseignés,
134298 destinations vides. Pas de doublon exact. Couverture du 01/01 00:09:28
au 31/12 23:58:58 UTC. Les resets ne constituent pas une réparation physique.
Ces journaux ne donnent pas une table fiable début-fin-retour pour les incidents.

Mât : feuille `Sheet1`, 87528 lignes, 41 colonnes, timestamps UTC du 01/01/2016
00:00 au 31/12/2017 23:50. Aucun doublon exact ou de timestamp ; 20 cellules
manquantes, cadence modale 10 min, sept intervalles supérieurs à 10 min,
dont un de **2953 heures**. Ne pas propager de météo future ou combler ce trou
par une imputation globale. Le mât n'apporte pas la télémétrie manquante de T09.

## Horizon et partitions : examen sans entraînement

24 h représenterait 144 pas de 10 min, seulement si la couverture et le contexte
opérationnel étaient qualifiés. Aucun délai utile métier n'est attesté. Ce n'est
pas un horizon validé ici, et le raccourcir ne résout pas le filtrage préalable.
Une cible éventuellement future porterait sur un **défaut physique signalé**,
en distinguant sa date d'enregistrement de son début physique inconnu.

Avec les seuls candidats sémantiques, une séparation illustrative 2016 / premier
semestre 2017 / troisième trimestre 2017 / quatrième trimestre 2017 donnerait
au plus **1 / 1 / 3 / 2 séquences candidates**, avec plusieurs composants
différents. Ce n'est ni un découpage approuvé ni un jeu de calibration suffisant.
Une population de milliers de mesures autour d'une panne ne remplace pas des
épisodes indépendants. Une évaluation sur nouvelle éolienne serait encore moins
étayée avec quatre machines et des défauts hétérogènes.

Les négatifs exigeraient à la fois connaissance des événements, remise en service,
suivi complet de `(t,t+H]` et disponibilité causale des mesures. Une ligne absente
peut avoir été filtrée : elle ne prouve ni fonctionnement sain, ni arrêt, ni absence
de panne. Les intervalles sans suivi et les fins inconnues doivent rester censurés
ou exclus. Aucun label négatif n'est généré pendant cette phase A.

## Arrêt et suite

GO avec calibration : non établi. GO exploratoire non calibré : non autorisé sur
ces variantes dans le protocole demandé, faute de causalité démontrée. **NO-GO**
pour la phase B ; arrêt avant entraînement conformément à la consigne humaine.
Il faudrait obtenir les SCADA non filtrés, la version exacte de préparation et ses
périodes d'ajustement, un dictionnaire d'unités, les dossiers de défaut/réparation/
retour et davantage d'épisodes comparables. Un filtrage futur devrait être ajusté
sur le passé seulement. Aucun téléchargement n'est entrepris pour les obtenir.

Les composants PI-ML-04 ont servi de référence méthodologique (causalité, quatre
partitions, purge, abstention/censure, évaluation événementielle). Aucun poids,
seuil ou calibrateur Azure transféré ; aucun fichier Azure ou historique modifié.
Aucun composant logiciel nouveau : **aucun test logiciel exécuté**, aucun build.
Les contrôles descriptifs Excel ne sont pas les 15 tests historiques PI-ML-04,
qui ne sont ni relancés ni revendiqués comme tests EDP.

DEV n'a fait l'objet d'aucune action ou nouvelle qualification de fonctionnement.
ADMIN est contrôlé uniquement en lecture Git et doit rester propre à `d87acb2`.
L'étude initiale conservait le HEAD de référence et ce rapport sans commit ; la
consolidation documentaire autorisée est décrite en tête du rapport.
Les données brutes restent hors Git ; aucun dossier `run-01` EDP ni artefact ML
créé. Aucune modification Angular/FastAPI, base, migration ou déploiement.
Décision humaine de clôture acquise ; nouvelle mission humaine requise pour
commencer PI-ML-06 ou tout autre travail.
