# AL-01 — Corrections UI/UX regroupées

## Validation humaine finale — AL-UX-01 à AL-UX-11 acquise

Validation humaine acquise : première recette de 13 contrôles, puis
14/14 contrôles pour AL-UX-01 à AL-UX-10, puis confirmation du fonctionnement
final des filtres AL-UX-11 dans l’autorisation de consolidation. Recette visuelle
exclusivement réalisée par l’utilisateur avec son mentor ChatGPT ; les tests
automatisés isolés et les contrôles HTTPS constituent des preuves distinctes.

Le fonctionnement final des filtres AL-UX-11 est confirmé dans la demande de
consolidation. La livraison AL-01 est clôturée selon les contrôles finaux du
[dossier AL-01](al-01-alerts.md), sans nouvelle correction ni recette Codex.
Candidat DEV final validé : `main-RUX4IK2Y.js`, SHA-256
`95cc37dafaf5cd099b8c2cebce5f27073ccaf0151bbe0692b3d08fe4de0f1c02`. Contrôle léger de consolidation : bundle réellement
servi en HTTPS conforme, health/readiness locale et plateforme HTTP 200,
FastAPI PID **18148** inchangé. Aucun test, build, republication Angular,
redémarrage, migration, SQL ou écriture de données pendant la consolidation.

Campagnes UX distinctes : 83 tests AL-UX-01 à 10, puis 27 tests AL-UX-11 ; aucun
cumul et aucune relance de consolidation. Le présent document conserve le détail
des onze améliorations. Les attentes de validation et anciens états Git plus bas
sont historiques. Réserves conservées : données synthétiques et absence de qualification
industrielle réelle ; pagination multipage ; qualification multi-comptes et
multi-entreprises non exhaustive ; responsive/accessibilité non exhaustifs,
dont retours à la ligne possibles des boutons Consulter aux très faibles largeurs ;
readiness Google désactivée HTTP 503 historique ; incident Windows 10054 ;
réserves antérieures documentées EM-01/R102/AUTH/ADMIN. La clôture AL-01 ne vaut
pas qualification commerciale ou de production complète.

## AL-UX-11 — Disposition finale des filtres

L’utilisateur confirme la validation humaine fonctionnelle et visuelle des
corrections AL-UX-01 à AL-UX-10 : **14/14 contrôles réussis**. Les attentes de validation
des livraisons documentées plus bas deviennent historiques.
AL-UX-11 reste soumise à une dernière validation humaine ; AL-01 n’est pas clôturé.

Sur ordinateur : Recherche / Site industriel / Équipement / Acquittement sur
la première ligne, Gravité / Trier par sur la deuxième, puis deux blocs temporels
de largeur égale. Dans chaque bloc, Date et Heure UTC sont côte à côte ; précision
avancée conservée dessous. Les explications et Appliquer/Réinitialiser sont
conservés, avec espacement vertical réduit via les tokens existants.

Adaptation aux largeurs réduites : filtres en deux puis une colonne ; blocs
temporels empilés à 900 px et moins ; date/heure empilées à 420 px et moins.
Aucun style global ni logique métier modifié. Les fichiers TypeScript, contrats,
bornes début inclus/fin exclue, UTC et microsecondes sont inchangés.

Fichiers de cette seule amélioration :
`frontend/src/app/features/alerts/alerts-list.component.html`,
`frontend/src/app/features/alerts/alerts.scss` et le présent rapport.

Campagne ciblée : **27 tests réussis dans deux fichiers**, `alerts.spec.ts` et
`alerts-routing.spec.ts`, exécutés avec `npm test -- --watch=false` et leurs deux
options `--include`. Dates précises, filtres, réinitialisation, KPI, preuves,
acquittement sur fixtures, permissions et résolution des routes professionnelles
couverts. Aucun nouveau test de rendu visuel ni cumul avec les campagnes 83/46/119.

Un seul build local-auth réussi en 25,831 s :
`npm run build -- --configuration local-auth --output-path dist/al-ux-11-candidate`.
Candidat `main-RUX4IK2Y.js`, SHA-256
`95cc37dafaf5cd099b8c2cebce5f27073ccaf0151bbe0692b3d08fe4de0f1c02`.
Publication réussie : bundle réellement servi et SHA-256 confirmés en HTTPS.
Les 88 fichiers candidats sont conformes sur disque ; six assets pertinents
(index, main, assets nouveaux/modifiés et styles globaux) sont conformes en HTTPS.
Le document `/alerts?company_id=2` correspond exactement à l’index candidat.
Health, readiness locale/plateforme et documents Alertes/Prédictions : HTTP 200.
FastAPI PID **18148**, inchangé ; styles globaux inchangés et anciens assets
conservés pour retour applicatif, sans retour arrière nécessaire.
Les sources backend, ADMIN, TLS/configuration, HEAD/main/index et anciens assets
sont protégés par comparaison avec les empreintes prises au début de la mission.
Aucun SQL, écriture DEV, acquittement, migration, redémarrage, Computer Use,
commit, merge ou push. Les réserves historiques plus bas restent conservées.

Validation humaine AL-UX-11 : charger le nouveau candidat par une actualisation
de `https://127.0.0.1:4443/alerts?company_id=2` puis vérifier la disposition aux
largeurs utiles, l’ouverture des précisions avancées et les boutons, sans modifier
les données ni acquitter #29.

Mission du 13 décembre 2026, sur `feature/al-01-alerts`, HEAD et main conservés à
`0dd5a5247f808b934904f049bde95db25d7e21d3`. Aucun commit, merge ou push.

## État de validation

L’utilisateur confirme les 13 contrôles de la première recette humaine : routage,
liste/détail/KPI, filtres/recherche, preuves/provenance, liens R102, acquittement
persistant et conservation des états R102/Maintenance. Cette validation porte sur
le candidat précédent `main-NTZDT3CL.js`, SHA-256
`af592b85c12c58859ddc3d09e4e8110f7d8c5d0f13c99917d35457705c680b75`.
Elle ne vaut pas validation visuelle des corrections ci-dessous ni clôture AL-01.

État métier communiqué par l’utilisateur, sans nouvelle lecture SQL ni écriture
de recette pendant ces corrections : #40 ACKNOWLEDGED par
`admin@entreprise2.com`, le `2026-12-13T13:18:14.251318Z` ; #29 NEW ; R102 #4
ACTION_REQUIRED ; Maintenance #8 completed ; total 2, nouvelles 1, acquittées 1,
gravité indisponible. Aucun acquittement réel déclenché par Codex.

## Résultat des dix corrections

| Référence | Réalisation |
|---|---|
| AL-UX-01 | Sélecteurs natifs date et heure UTC, secondes et section de fractions facultatives jusqu’à six chiffres. Réutilisation de `restoreMeasurementBound` et `validateMeasurementPeriodDraft` de Mesures/Maintenance : conservation verbatim des bornes URL inchangées, offsets compris ; conversion UTC seulement après modification. Validation de dates réelles, saisies incomplètes, entrées natives invalides et début strictement antérieur à la fin. Début inclus, fin exclue ; aucune heure créée pour une date seule. Réinitialisation, filtres et contexte conservés. |
| AL-UX-02 | Formateur UTC partagé `formatUtcDateTime` : affichage à la seconde dans la liste, l’observation, l’acquittement et les preuves ; aucune modification des DTO, filtres, comparaisons ou dates sources. Les preuves techniques gardent leur horodatage exact. |
| AL-UX-03 | Valeur principale « — » pour le KPI critique null ; explication secondaire de la classification critique indisponible. Ni zéro ni classification inventée. Cartes Dashboard réutilisées, hauteur étirée dans la grille locale. |
| AL-UX-04 | « preuve enregistrée » / « preuves enregistrées », avec accords au singulier/pluriel. Distinction explicite entre documents multiples et anomalies physiques distinctes. Identifiants et cardinalités inchangés. |
| AL-UX-05 | Une section native `details/summary` par preuve, repliée par défaut, comme dans Maintenance/EM-01. Source, ID, date, nature synthétique, explication, statistiques et lien R102 conservés. JSON et provenance complets dans un second volet technique replié. Aucun retrait ni nouvelle limite de preuves. |
| AL-UX-06 | Quatre KPI supprimés du détail et appel GET indicators supprimé. Relecture du détail après acquittement ; la liste charge ses KPI serveur à chaque retour. L’API indicators reste disponible, contrat backend inchangé. |
| AL-UX-07 | Valeur observée et statistiques réellement enregistrées : moyenne, écart absolu et seuil, attribués à la source représentative exacte. Pas de recalcul prédictif. Les six preuves #40 de la capture technique antérieure contiennent 40, 25 et 4,47213595499958 °C pour une mesure de 65 °C. Le résumé est masqué en cas de statistiques/unités divergentes parmi les preuves affichées ; chacune reste consultable individuellement. Aucune combinaison de champs provenant de sources distinctes. |
| AL-UX-08 | Format français, au plus deux décimales dans la restitution métier, notamment 4,47 °C et 1,49 °C ; zéro conservé. Précision complète dans le JSON original ; aucun arrondi dans la détection ou les filtres. |
| AL-UX-09 | Libellés métier des quatre statistiques, données manquantes explicites. Unités uniquement depuis une cible source cohérente avec la mesure et son contexte ; sinon unité non disponible. Structure de restitution inspirée de R102 ; attributs inconnus et provenance préservés dans le JSON. Aucun z-score ni seuil industriel ajouté. |
| AL-UX-10 | Le chargement par `r102_id` existait déjà ; le défilement était absent. Ajout limité à un effet après rendu du détail demandé et autorisé : focus sans défilement implicite, déplacement vers la fiche, bordure discrète, animation supprimée avec `prefers-reduced-motion`. Pas de nouvel appel P101, de changement de contexte ou de RBAC. |

Les sélecteurs Prédictions existants utilisent des contrôles natifs mais ne
couvrent pas les microsecondes de ces filtres. Les helpers partagés
Mesures/Maintenance ont donc été réutilisés pour préserver exactement la
sémantique AL-01. Aucun composant temporel existant n’a été modifié.

## Fichiers et réutilisation

Sous `frontend/src/app/features/alerts/` : `alerts-list.component.ts/html`,
`alert-detail.component.ts/html`, `alerts.scss`, `alerts.spec.ts`,
`alerts-routing.spec.ts`, nouveaux `alerts-presentation.ts` et
`alerts-presentation.spec.ts`.

Sous `frontend/src/app/features/predictions/components/p101-analysis/` :
`r102-history.component.ts/html/scss/spec.ts`, limités à la navigation ciblée.

Documentation : ce rapport, `al-01-alerts.md`, `project-status.md`, `roadmap.md`.
Les modifications AL-01 déjà présentes avant cette mission sont conservées.

Réutilisation : NbCard, DashboardKpiCard, PageHeader/états partagés, badges
Maintenance, formateurs et validateurs existants, accordéons natifs existants,
tokens SCSS et styles Alertes communs aux deux vues. Aucun style global, nouvelle
bibliothèque, couleur littérale ou surcharge `!important` ajouté.

## Contrôles automatisés ciblés

Campagne finale : **83 tests réussis, cinq fichiers** :

```text
npm test -- --watch=false
  --include=src/app/features/alerts/alerts.spec.ts
  --include=src/app/features/alerts/alerts-routing.spec.ts
  --include=src/app/features/alerts/alerts-presentation.spec.ts
  --include=src/app/features/measurements/utils/measurement-period-draft.spec.ts
  --include=src/app/features/predictions/components/p101-analysis/r102-history.component.spec.ts
```

Contrôles de conversion/validation temporelle à la microseconde, maintien des
bornes URL, dates lisibles, nombres et valeurs manquantes, gravité inconnue,
statistiques divergentes, conservation JSON, volets repliés et ouverture DOM,
navigation R102 après réponse différée avec/sans réduction des animations,
permissions, routes réelles AL-01 et acquittement sur fixtures HTTP isolées.
La suppression du GET indicators dans le détail et la relecture des KPI au
retour sont vérifiées. Aucun appel DEV depuis les tests, aucun navigateur.

Les essais intermédiaires ont révélé deux erreurs de typage de compilation,
une référence de fonction initialisée trop tôt dans le chargement différé et
la nécessité de terminer le rendu Angular avant d’asserter le défilement.
Ces points sont corrigés dans la campagne finale. Aucun cumul avec les
campagnes antérieures 119/46 Angular ou 35 backend / 2 PostgreSQL ; ces dernières
n’ont pas été relancées. Une compilation de tests n’est pas un build de publication.

## Build et publication

Un seul build de publication local-auth réussi en 24,239 s :
`npm run build -- --configuration local-auth --output-path dist/al-01-ux-candidate`.
Candidat `main-NM322LAN.js`, SHA-256
`a1b34e0319bf910c0db93bf3dc12e443eaba7b88e9ab378fcf1778fdaae48bf2`.
Styles globaux `styles-HWJ2SXIQ.css` inchangés. Publication réussie et vérifiée : **88 assets** récupérés en HTTPS avec la CA
DEV existante, chacun comparé à son SHA-256 candidat, y compris l’index, le main
et les chunks lazy. Le bundle réellement servi est bien `main-NM322LAN.js` et
son empreinte est celle ci-dessus. HTTP 200 sur `/health`,
`/api/v1/auth/local/readiness`, `/api/v1/platform/readiness`, `/alerts`,
`/alerts/40` et `/predictions`. Ces réponses de documents HTML ne constituent
pas une recette Angular authentifiée : celle-ci appartient à l’utilisateur.

PID écoutant sur 4443 : **18148**, inchangé. Sources backend, fichiers historiques
hors périmètre, HEAD/main/index Git, worktree ADMIN, configuration/TLS/lanceur
et anciens assets préservés par comparaison d’empreintes avec la référence
prise au début de cette mission. Aucun redémarrage, SQL, migration ou
acquittement DEV. Aucun Computer Use ni navigation navigateur automatisée.
Artefacts techniques et index de retour conservés sous `frontend/dist/al-01-ux/`
(ignoré par Git). Aucun retour arrière nécessaire.
L’index précédent est conservé dans les artefacts locaux ignorés avec les anciens
assets, pour retour applicatif si échec. Aucune migration, accès SQL, modification
backend/TLS/configuration/RBAC, redémarrage ou modification ADMIN nécessaire.

## Recette humaine finale

Après publication, actualiser une seule fois le document DEV pour charger le
nouveau candidat, puis se reconnecter si nécessaire. Dans l’entreprise 2 :

1. Ouvrir `https://127.0.0.1:4443/alerts?company_id=2` ; vérifier total 2,
   nouvelles 1, acquittées 1 selon l’état communiqué, KPI critique « — » et aide.
2. Vérifier les deux sélecteurs UTC, secondes/fractions avancées, erreurs de date
   seule ou période inversée, filtres et réinitialisation. Les bornes concernent
   la première détection, pas la date de mesure.
3. Consulter #40 : acquittement existant et date lisible, observation 65 °C,
   moyenne 40 °C, écart 25 °C, seuil 4,47 °C ; aucun KPI global dans la fiche.
4. Ouvrir les six preuves une par une, vérifier unités, statistiques, dates,
   provenance et JSON technique exact ; revenir à la liste avec les filtres.
5. Depuis la preuve R102 #4, vérifier le déplacement et le focus vers la
   recommandation chargée, la mise en évidence et le contexte entreprise/site/
   équipement ; suivre Maintenance #8 en lecture seule.
6. Vérifier #29 sans l’acquitter, ainsi que les largeurs utiles et le clavier.

Réserves historiques conservées : jeux synthétiques et absence de preuve
industrielle/efficacité physique ; classification critique non disponible sur
les données DEV ; multipage et comparaison entre plusieurs comptes non qualifiées
humainement en DEV ; responsive/accessibilité non exhaustifs, dont boutons
Consulter susceptibles de passer sur plusieurs lignes à largeur très réduite ;
readiness Google désactivée HTTP 503 ; réinitialisations Windows 10054 historiques ;
réserves antérieures d’EM-01/R102/AUTH/ADMIN non résolues par cette mission.
Les preuves au-delà de la limite backend de 100 restent conservées à la source,
mais seules les preuves affichées participent à la comparaison du résumé.

AL-01 reste ouvert, corrections soumises à validation humaine finale.
