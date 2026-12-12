# EM-01 — Equipment Monitoring MVP

État final du 12 décembre 2026 : **validation humaine fonctionnelle et UI/UX
d’EM-01 et EM-01 FIX-01 explicitement acquise**. Consolidation, commits,
intégration main par avance rapide et publication GitHub autorisés. La publication
réussie et l’identité local/distant constatées dans le bilan final prononcent leur
clôture officielle. Aucun nouveau correctif demandé. Les attentes de validation,
interdictions de commit et références DEV ci-dessous retracent les étapes historiques.
Référence initiale : `main`, `0ca8c57a18dd9405674d6310172b6fc0a016f23c`.

DEV final validé : `main-MN4HK6OE.js`, SHA-256
`f3a2c47318deab5a137851833dd0d39ec46513817ed076bb170475f1d3b058fd`, PID 6488.
Résultats distincts, sans cumul : 41 tests backend EM-01, 117 tests Angular EM-01,
130 tests Angular FIX-01 ; aucun nouveau test/build/publication/redémarrage/SQL
pendant la consolidation. Les contrôles techniques ont observé le parcours initial
G301 → R102 #4 → Maintenance #8 ; la reprise FIX-01 a vérifié les cinq onglets et
atteint R102 #4 avant interruption, sans revérifier Maintenance #8. La confirmation
finale fonctionnelle/UI/UX appartient à l’utilisateur, et ne constitue pas un
contrôle technique supplémentaire de Codex.

Réserves finales : pagination multipage, comparaison entre comptes et responsive
exhaustif non qualifiés dans DEV ; boutons Consulter sur plusieurs lignes à largeur
fortement réduite ; données de qualification synthétiques ; readiness Google 503 ;
réinitialisations Windows 10054. Les réserves antérieures à EM-01 demeurent,
notamment restauration réelle, efficacité physique, lecture seule DEV, Schannel,
admission des courses, fixtures immuables et anciennes attentes routage/SQLite.
Voir [le rapport final FIX-01](em-01-fix-01-ui.md) et [le statut projet](project-status.md).

## Inspection ciblée

| Fonctionnalité | Élément existant vérifié | Réutilisation / extension |
|---|---|---|
| Équipements / sites | GET `/api/v1/equipments`, `/equipments/{id}`, `/sites`, `/sites/{id}`, `EquipmentRead`, `SiteRead` | Fiches conservées ; jointure de rattachement dans la synthèse |
| Capteurs / mesures | GET `/api/v1/sensors`, `/sensors/{id}`, `/measurements`, `/measurements/{id}`, DTO correspondants | Modèles SQL existants ; liens vers fiches et historique filtré |
| Dashboard | GET `/api/v1/dashboard`, `DashboardService`, `DashboardRepository` | Cartes KPI Angular et principe de classement SQL des dernières mesures réutilisés ; pas d’appel Dashboard par équipement |
| P101 | GET `/api/v1/equipments/{id}/predictions`, `PredictionRecordRead` ; résultats COMPUTED dans snapshots R102 | Lecture des témoins persistés uniquement ; aucun calcul P101 lancé |
| R102 | GET `/api/v1/equipments/{id}/r102-recommendations` et détails/suivi/intervention | Tables existantes pour synthèse ; `r102_id` ouvre le détail métier dans Prédictions |
| Interventions / évaluations | GET `/api/v1/maintenance`, `/maintenance/{id}`, `/maintenance/{id}/effectiveness` | Statut et lien vers Maintenance, qui conserve exécution et évaluations |
| Interface / autorisations | Shell, navigation, Nebular, PageHeader, LoadingState, ErrorState, DashboardKpiCard ; transport professionnel | Routes intégrées et mêmes contrôles de session, origine, permissions et entreprise |

Le manque bloquant était une lecture transverse paginée, sans N+1, reliant
équipements, dernières mesures et preuves P101/R102. Deux GET ont été ajoutés au
routeur de lectures professionnelles ; aucun schéma SQL ni migration ajouté.

## Périmètre implémenté

- Entrée **Equipment Monitoring** et routes Angular `/equipment-monitoring` et
  `/equipment-monitoring/:equipmentId` dans l’application réelle.
- Liste : quatre KPI, recherche nom/code/site, filtre site et signal,
  pagination, dernière mesure avec valeur/unité/capteur/date, couverture d’analyse.
- Détail : identité et site, capteurs, dernières mesures et qualité,
  courbes SVG selon les dates réelles, valeurs tabulaires accessibles, analyses
  explicatives, recommandations et interventions avec statuts et liens métier.
- États de chargement, erreur avec nouvelle tentative, données absentes et liste
  vide ; annulation des lectures lors d’un changement d’entreprise ; styles
  responsive, labels de formulaire, focus visible et alternatives aux courbes.
- Données synthétiques/qualification identifiées dans le détail. Les KPI portent
  sur les résultats enregistrés, y compris les jeux synthétiques : ce périmètre
  est annoncé dans les deux vues. Aucune donnée mockée ajoutée à l’application.

Le détail affiche au maximum 100 mesures par capteur et les 20 dernières analyses,
recommandations et interventions. Les limites et totaux sont visibles. Les liens
conduisent aux historiques métier existants pour poursuivre la consultation ;
aucun second parcours de traitement, système d’alerte ou moteur IA créé.

## Contrat et règles des signaux

`GET /api/v1/equipment-monitoring` accepte `company_id`, `page`, `page_size`
(1 à 100), `search` (1 à 100 caractères), `site_id` et `signal`.
`GET /api/v1/equipment-monitoring/{equipment_id}` accepte seulement `company_id`.
L’entreprise provient de `X-Company-ID` autorisé ; un paramètre entreprise
contradictoire, un site étranger ou une clé inconnue est refusé. Un équipement
étranger/inexistant renvoie 404 après contrôle des permissions.

Les trois permissions **assets:read**, **measurements:read** et
**predictions:read** sont nécessaires avant toute requête métier. La lecture
réutilise `authorized_company_read`, sans autorité de commit. L’interface applique
les mêmes permissions et le transport professionnel existant. Les liens de site,
capteur, mesure et intervention restent soumis à leurs propres contrôles.

Les faits d’analyse admissibles sont les prédictions `anomaly` du modèle
`statistical_deviation`, versions existantes `p101-dev-stat-v1` / `p101-stat-v1`,
avec `is_alert` renseigné et chaîne équipement/capteur/mesure cohérente, ainsi que
les snapshots R102 `COMPUTED` rattachés à la même entreprise et chaîne.
Les résultats non persistés, abstentions et autres modèles ne deviennent pas une
preuve d’absence d’anomalie.

Pour chaque capteur, le témoin le plus récent est choisi **par date de mesure**,
puis par date d’analyse/enregistrement et identifiants déterministes. Enregistrer
tardivement une ancienne mesure ne remplace pas une observation plus récente.

| Signal | Règle |
|---|---|
| Anomalie détectée | Au moins un dernier témoin par capteur porte `is_alert=true`. Le résultat reste daté et peut être historique. |
| Aucune anomalie sur les données analysées | Aucun de ces témoins ne signale d’anomalie, au moins un capteur existe, et la dernière mesure de **chaque** capteur est celle effectivement analysée. Aucune conclusion sur la santé globale. |
| Données insuffisantes / indisponibles | Aucune anomalie admissible et couverture précédente non satisfaite : aucun capteur, aucune analyse, couverture partielle, ou nouvelles mesures non analysées. |
| Action de maintenance requise | Intervention `planned`/`in_progress`, ou décision R102 `ACTION_REQUIRED` sans intervention liée terminée. Une intervention annulée ne réalise pas l’action confirmée. |

Le signal d’action est indépendant du signal d’analyse. Une intervention terminée
ne supprime pas une anomalie. Une recommandation `PENDING` ou `UNDER_REVIEW` ne
constitue pas une décision `ACTION_REQUIRED`. Les KPI couvrent recherche/site
avant le filtre de signal et peuvent se recouper. Pas de seuil arbitraire
d’obsolescence, score de santé ou disponibilité opérationnelle calculé.

Les horodatages d’observation et d’analyse/enregistrement sont distincts. Pour
R102, la date disponible utilisée est `recorded_at`, pas une date de calcul
reconstruite.

## Fichiers principaux

- `backend/app/schemas/equipment_monitoring.py` : DTO de liste et de détail.
- `backend/app/services/equipment_monitoring.py` : projections et agrégations SQL,
  filtres, classement par capteur, lectures bornées en lots.
- `backend/app/api/routes/professional_business.py` et
  `backend/app/local_auth_runtime.py` : admission GET et routes Angular.
- `frontend/src/app/features/equipment-monitoring/` : modèles, service, routes,
  deux composants, templates, styles partagés et tests.
- `frontend/src/app/app.routes.ts`, navigation/sidebar/icône et contrôles du
  transport/guard professionnels : intégration au shell réel.
- Tests : `tests/core/test_equipment_monitoring.py`, extension ciblée de
  `tests/b2b_runtime/test_professional_predictions.py`,
  `frontend/src/app/features/equipment-monitoring/monitoring.spec.ts`,
  `frontend/src/app/features/auth/local-auth.spec.ts`, `app.routes.spec.ts`.

## Vérification backend

Campagne finale ciblée :

```powershell
backend/.venv/Scripts/python.exe -m pytest tests/core/test_equipment_monitoring.py tests/core/test_professional_business.py tests/b2b_runtime/test_professional_predictions.py -q
```

**41 tests passent en 12,28 s**, dernière campagne uniquement. Les 467 warnings
proviennent des valeurs par défaut historiques `datetime.utcnow` de SQLAlchemy.
Fixtures SQLite en
mémoire et doubles ASGI/session ; aucun accès à PostgreSQL DEV. Les cas couvrent
absence de données, isolation d’entreprise, permissions, admission de l’assemblage
réel, GET seuls, filtres/pagination, cibles temporelles, couverture partielle,
modèles exclus, témoins R102, liens et statuts d’interventions, borne de mesures
et nombre de requêtes constant. La liste effectue quatre lectures SQL hors
autorisation, cinq avec validation d’un filtre site. Aucune requête par équipement.
Le nombre de requêtes est testé avec 3 puis 33 équipements ; aucune mesure de
latence ni plan PostgreSQL DEV n’est revendiqué.

Les premiers essais dans le bac à sable ont été interrompus : la création de la
paire de sockets interne d’asyncio était bloquée. Les campagnes ASGI suivantes ont
été exécutées avec l’autorisation outil adaptée, toujours avec interdiction
d’accès réseau/base réelle dans les fixtures.

## Vérification Angular

```powershell
npm test -- --watch=false --include=src/app/features/equipment-monitoring/monitoring.spec.ts --include=src/app/app.routes.spec.ts --include=src/app/features/auth/local-auth.spec.ts
```

**117 tests passent, 3 fichiers**, dernière campagne uniquement (sans additionner
les relances). Les tests initiaux ont permis de corriger le rendu du libellé de
la fiche détaillée et les attentes de navigation devenues obsolètes avec la
nouvelle entrée. Les 16 cas EM-01 vérifient service, filtres, pagination,
chargement/vide/erreurs, changement d’entreprise, courbe et liens P101/R102/
Maintenance ; le test ajouté au transport local vérifie les en-têtes de session.

```powershell
npm run build -- --configuration local-auth --output-path dist/em-01-candidate
```

**Build réussi en 25,728 s**, bundle candidat `main-I4YPTGZZ.js`.
SHA-256 : `475669fe4ddfab048c58ffefe0addda2ebb4df47c0c7d3757be322424ba3e80b`.
Le manifeste recense 81 fichiers candidats.
Build du vrai projet Angular, configuration DEV existante, sortie candidate
uniquement. Aucun serveur ni prévisualisation indépendante lancé. Les empreintes
des assets et des sources modifiées sont conservées dans
`frontend/dist/em-01-candidate/source-build-manifest.json`.

## État DEV avant publication (historique)

Contrôle HTTPS en lecture avec la CA DEV existante et observation du navigateur :
`https://127.0.0.1:4443` répond, la connexion professionnelle est disponible.
L’index et le JS servis renvoient 200. Le bundle toujours publié est
`main-BG6VJKIY.js`, SHA-256
`35c5065f1df04cc76ee733198586d837672604ae2bbb6c72e25e09a0a15602f7`, identique au
répertoire publié. Le GET non authentifié `/api/v1/equipment-monitoring` renvoie
404 sur le serveur actuel : **EM-01 n’est pas encore activé**.

Preuve locale ignorée : `frontend/dist/em-01-evidence/dev-check.json`.
Ce contrôle ne vaut ni recette de la liste/détail EM-01, ni recette humaine.
Les parcours authentifiés, les données réelles, le filtrage entre entreprises,
le responsive/clavier dans le navigateur et l’absence de régression visuelle
restent à qualifier après activation.

L’activation nécessite le chargement des nouvelles routes Python par le **seul
serveur DEV existant** et la publication du candidat statique dans
`frontend/dist/industrial-predict-ui-local-auth/browser`. Conformément aux
contraintes utilisateur, le redémarrage/rechargement susceptible de perturber
DEV attend une validation explicite. Aucun changement PostgreSQL, permission,
migration, configuration serveur ou second environnement n’est nécessaire.

Après accord : préserver l’index/les assets précédents pour retour arrière,
publier le candidat en conservant les anciens assets, recharger seulement le
serveur applicatif avec son lanceur/configuration existants, vérifier index et
empreintes réellement servis puis le bundle du document actif, et effectuer les
parcours autorisés dans l’application réelle. La session du navigateur de contrôle
n’est pas authentifiée ; une connexion utilisateur pourra être nécessaire.

## État Git

28 fichiers créés/modifiés localement sur `main` : nouveaux modules EM-01 backend/frontend,
intégration de navigation/transport, tests ciblés et cette documentation.
Aucun commit, push ou merge. Le candidat et les preuves sous `frontend/dist/`
sont ignorés. La consolidation Git attend la validation humaine demandée.

## Publication DEV autorisée — 12 décembre 2026

Branche d’exécution : `codex/em-01-equipment-monitoring`. HEAD et `main` restent
`0ca8c57a18dd9405674d6310172b6fc0a016f23c`. Aucun nouveau build, campagne de tests,
commit, push ou merge. Aucun changement du code applicatif pendant l’activation.

### Publication et serveur

- Intégrité confirmée des 81 fichiers candidats et des sources du manifeste.
  Aucun rebuild ni modification du candidat.
- Sauvegarde vérifiée par SHA-256 des 720 fichiers publiés FIX-01 dans
  `frontend/dist/em-01-activation/previous-browser`. Anciennes versions des deux
  modules backend d’admission sauvegardées depuis HEAD pour retour arrière.
- Copie des assets EM-01 puis remplacement atomique de l’index. Tous les anciens
  assets conservés ; sauvegarde toujours conforme après publication.
- FastAPI **PID 19804 → 6488**, wrapper **27540**, même `serve-second-case.py`,
  même configuration/TLS, port 4443 détenu par le PID 6488. Brève interruption
  de démarrage ; aucun retour arrière requis.
- **81/81 assets servis en HTTP 200 avec les empreintes attendues**. Index du
  candidat, index publié et réponse HTTPS identiques.
- Bundle servi et présent dans le document actif du navigateur :
  **`main-I4YPTGZZ.js`**, SHA-256
  `475669fe4ddfab048c58ffefe0addda2ebb4df47c0c7d3757be322424ba3e80b`.

### Vérifications techniques

| Contrôle | Résultat observé |
|---|---|
| `/health` | 200 |
| `/api/v1/auth/local/readiness` | 200 |
| `/api/v1/platform/readiness` | 200 |
| `/`, `/equipment-monitoring`, `/equipment-monitoring/4` | 200, nouvel index |
| Deux GET EM-01 avec entreprise mais sans session | 401, routes activées et protégées ; auparavant non montées |
| Deux GET EM-01 sans en-tête entreprise | 403, refus d’admission |
| Documents Angular Entreprises/Sites/Équipements/Capteurs/Mesures/Prédictions/Maintenance | 200 ; parcours authentifiés à revoir |
| Console sur la connexion publiée | 0 erreur observée ; nouveau main actif |
| Journal backend | 0 exception ASGI ; 5 callbacks Windows asyncio `WinError 10054` de connexion interrompue. Aucun échec des contrôles HTTP ni modification serveur/TLS pour masquer ces messages. |

### Qualification des projections sur données DEV

Lectures avec le rôle SQL applicatif et **`SET TRANSACTION READ ONLY`**, sans
session fabriquée ni nouvelle donnée. Cette qualification **ne vaut pas recette
des endpoints avec une session HTTP authentifiée**.

Vérifiés : listes, nombres d’équipements comparés aux relations SQL, tous les
détails disponibles, liens capteur/mesure/recommandation, bornes des historiques,
recherche, filtres site/signal et pagination. Temps ponctuels de lecture de liste :
437 ms, 58 ms et 66 ms, sans prétendre à une campagne de performance.

| Entreprise | Équipements | Avec anomalie | Action requise | Données insuffisantes |
|---|---:|---:|---:|---:|
| 1 | 5 | 0 | 2 | 5 |
| 2 | 1 | 1 | 1 | 0 |
| 1900003001, qualification synthétique | 1 | 1 | 1 | 0 |

Le seul compte actif disposant de permissions métier dans l’inventaire actuel est
l’utilisateur **1**, administrateur de l’entreprise **2**, avec les trois
permissions de lecture requises. Les autres entreprises ci-dessus ne constituent
pas des parcours utilisateur attestés. Aucun compte ni droit ajouté.

### Parcours de validation visuelle et fonctionnelle proposé

Après reconnexion du compte existant, sélectionner l’entreprise 2 :

1. Menu **Equipment Monitoring**, ou
   `https://127.0.0.1:4443/equipment-monitoring?company_id=2`.
   Attendu : KPI **1 / 1 / 1 / 0**, une ligne **Groupe électrogène G301 (#4)**,
   code `UI47-EQ-B-GEN`, site énergétique.
2. Rechercher `G301`, appliquer site et signaux anomalie/action : ligne conservée.
   Un terme absent ou le signal données insuffisantes donne une liste vide.
   Une seule page d’équipements accessible ; la pagination multipage est vérifiée
   en SQL sur l’entreprise 1, pas dans ce compte navigateur.
3. Ouvrir G301, ou
   `https://127.0.0.1:4443/equipment-monitoring/4?company_id=2` : 2 capteurs,
   28 mesures, courbes et valeurs tabulaires. Température groupe #5 : 25 mesures,
   dernière **65 °C**, **01/12/2026 08:00 UTC**. Pression huile #6 : 3 mesures,
   dernière **4,1 bar**, **16/10/2026 08:00:00.123456 UTC** à la source,
   affichage à la seconde.
4. Consulter les **7 témoins P101 présents dans les snapshots R102**, les
   **7 recommandations** avec mentions synthétiques et les **6 interventions**.
   Vérifier les dates de mesure/enregistrement et les explications.
5. Suivre **R102 #4**, puis **Maintenance #8**, et également #9/#7. #8/#9 sont
   terminées ; #7 est planifiée et explique une action encore ouverte. Ne lancer
   aucune analyse, décision, intervention ou évaluation pendant cette recette.
6. Suivre les liens Fiche équipement, capteur, mesure, Prédictions, Maintenance,
   puis revenir à la surveillance. Vérifier focus/clavier et largeur réduite.
7. Les contextes entreprise 1/qualification doivent être refusés à ce compte.
   Les états insuffisants existent en entreprise 1 (#1/#2/#3 et équipements sans
   capteur #5/#6), mais aucun compte actif disponible n’y donne accès.

### Préservation et réserves

Empreintes avant/après identiques pour les **17 tables ciblées** (métier,
comptes et permissions) et les trois révisions de migrations. PostgreSQL reste
démarré depuis **01/12/2026 11:41:27 UTC**, sans relance. TLS, configuration,
manifeste P101, lanceur, `main` et état/index du worktree ADMIN inchangés.
Aucune donnée, permission, compte ou session technique artificielle créé.

La fenêtre Chrome DEV existante indique « session expirée » ; le navigateur
intégré est également non connecté. Les parcours depuis le menu, réponses métier
HTTPS autorisées/refusées avec une session réelle, responsive/clavier et
non-régression fonctionnelle restent à terminer après reconnexion.
**Aucune validation humaine ni clôture EM-01 déclarée.**

Preuves locales ignorées sous `frontend/dist/em-01-activation/` : `preflight.json`,
`publication.json`, `restart.json`, `https.json`, `readonly-projection.json`,
`final-state.json`, journaux backend et sauvegarde de retour arrière.

## Recette authentifiée — reprise du 12 décembre 2026

Exécutée exclusivement sur `codex/em-01-equipment-monitoring`, HEAD inchangé,
dans la fenêtre Chrome DEV reconnectée par l’utilisateur. Aucune commande de
traitement métier, analyse P101, décision R102 ou évaluation déclenchée. Aucun
rebuild, redémarrage, commit, push ou merge pendant cette reprise.

### Document actif et reconnexion

La première fenêtre authentifiée exécutait encore **`main-BG6VJKIY.js`**, confirmé
dans **DevTools → Sources** ; son menu ne contenait pas EM-01. Le document a été
rechargé une fois, sans republication ni modification serveur. Sources a ensuite
confirmé **`main-I4YPTGZZ.js`**. Le rechargement a perdu la session en mémoire ;
l’utilisateur s’est reconnecté dans ce même document, puis la recette a repris
sans nouveau rechargement. Cette distinction explique l’écart initial entre
bundle publié et interface affichée ; pas de défaut de publication démontré.

### Résultats réellement observés dans Angular

| Vérification | Résultat |
|---|---|
| Menu Equipment Monitoring | Entrée présente et navigation réussie depuis le Dashboard authentifié |
| KPI entreprise 2 | **1 accessible / 1 avec anomalie / 1 avec action requise / 0 insuffisant** |
| Liste | G301 #4, site énergétique, dernière mesure **65 °C le 01/12/2026 à 08:00 UTC** ; couverture **1/2 capteurs** avec analyse enregistrée |
| Recherche `G301` | 1 résultat |
| Recherche `EM01-ABSENT` | 0 résultat, message vide explicite ; réinitialisation rétablit G301 |
| Site énergétique + Anomalie détectée | 1 résultat, paramètres `site_id=3&signal=ANOMALY` |
| Filtre Données insuffisantes | 0 résultat cohérent avec cette entreprise ; réinitialisation fonctionnelle |
| Pagination | Page **1/1**, boutons Précédent/Suivant désactivés |
| Détail G301 | Identité/site corrects, signaux distincts, unités, qualité et horodatages présents |
| Capteurs / mesures | Température #5 : **25 mesures, 65 °C**, min.38/max.72 ; pression huile #6 : **3 mesures, 4,1 bar**, min.4,1/max.4,2 |
| Courbes / valeurs | Deux graphiques SVG accessibles présents ; courbe thermique inspectée visuellement, tableau des 25 valeurs ouvert et refermé, liens datés vers les fiches mesures présents |
| Anomalies / recommandations | **7 témoins P101 dans les snapshots R102**, 7 recommandations, provenance synthétique explicite et explications disponibles ; aucun recalcul |
| Interventions | **6 interventions** affichées avec statuts et liens ; #7 planifiée, #8/#9 terminées |
| Lien EM-01 → R102 #4 | Ouvre Prédictions avec `r102_id=4`, puis le détail **Recommandation enregistrée #4** |
| Preuves R102 #4 | Mesure #40, capteur #5, **65 °C**, références **40 °C**, écart **25 °C**, seuil **4,472135… °C**, action requise, intervention liée **#8 Terminée** |
| R102 #4 → Maintenance #8 | Lien Consulter l’intervention fonctionnel ; fiche #8 Terminée ; origine **R102 #4, équipement #4** confirmée |
| Existant R102.5 | Historique des **3 évaluations existantes** affiché, résultat **Données insuffisantes** ; aucune nouvelle évaluation lancée |
| Retour navigateur | Retour de Maintenance à R102 puis à la surveillance G301 réussi ; fiche laissée ouverte pour validation humaine |

Le catalogue Prédictions affiche séparément **0 prediction_record** pour G301.
Les 7 résultats montrés dans EM-01 viennent des témoins P101 conservés dans les
snapshots R102, explicitement marqués `R102 #…` : ce ne sont pas 7 nouvelles
prédictions créées pendant la recette.

### Réseau, console et préservation

DevTools Réseau a confirmé des réponses **200** pour la liste EM-01 et les
recherches/filtres observés, ainsi que pour
`/api/v1/equipment-monitoring/4?company_id=2`. Pendant le parcours Maintenance,
réponses 200 observées pour `/api/v1/maintenance/8`, les références réelles
équipement/site/entreprise, `/maintenance/8/execution` et
`/maintenance/8/effectiveness?page=1`. Le détail R102 #4 a été chargé avec ses
preuves et son lien Maintenance ; pas de prétention à un export HAR exhaustif.

Console : une erreur visible **503 sur `/api/v1/auth/readiness`**, endpoint de la
connexion Google désactivée dans cette configuration. Readiness local et login
local observés en **200**. Aucune autre erreur Angular/EM-01 relevée dans cette
console ; aucun message console effacé et aucune commande JavaScript exécutée.

Le main actif a été confirmé dans Sources après le rechargement ; le fichier
publié/candidat conserve le SHA-256
`475669fe4ddfab048c58ffefe0addda2ebb4df47c0c7d3757be322424ba3e80b`.
Le contrôle après recette retrouve **health 200**, **0 exception ASGI** et
**70 occurrences `WinError 10054`** dans les callbacks de transport Windows
depuis le redémarrage. Il s’agit de réinitialisations de connexion ; l’attribution
précise à chaque fermeture client n’a pas été instrumentée. Aucun échec bloquant
du parcours observé ; pas de changement TLS/serveur pour masquer ces messages.

Les empreintes des **17 tables métier/comptes/permissions** et les révisions
restent identiques au précontrôle. PostgreSQL toujours démarré depuis
01/12/2026 11:41:27 UTC. Candidat, TLS/configuration/lanceur, HEAD/main et
état/index ADMIN inchangés. Les mises à jour normales de session ne sont pas
confondues avec des modifications métier. Preuve :
`frontend/dist/em-01-activation/authenticated-preservation.json`. Le relevé
structuré des observations UI/réseau est dans `authenticated-recipe.json` dans
le même répertoire.

### Réserves avant validation humaine

- **Présentation** : le texte « Entreprise active : » de la liste n’affiche pas
  de nom dans ce compte ; le shell identifie bien Entreprise nº2 et les requêtes
  restent correctement bornées à `company_id=2`.
- **Localisation** : certains statuts/qualités/priorités restent en valeurs
  techniques anglaises (`active`, `good`, `low`, `high`).
- **Couverture** : pagination sur plusieurs pages et affichage d’un équipement
  réellement insuffisant non qualifiés dans ce navigateur, car le compte actif
  n’a accès qu’à G301. Pas de second compte permettant une comparaison positive
  entre entreprises ; isolation SQL et tests isolés précédents restent distincts
  de cette recette utilisateur. Le filtre insuffisant vide est testé.
- **Diagnostic** : 503 de readiness Google et callbacks transport Windows restent
  visibles. Aucun correctif ni changement de configuration entrepris pendant
  cette mission de lecture seule.
- Responsive observé sur largeur réduite et affichage large, mais parcours
  clavier/accessibilité exhaustif non revendiqué.

**Parcours principal techniquement vérifié avec ces réserves. La validation
visuelle/fonctionnelle humaine reste attendue ; EM-01 n’est pas clôturé.**

## EM-01 FIX-01 — harmonisation UI/UX du 12 décembre 2026

Le correctif Angular et sa correspondance UI-01…UI-14 sont documentés dans
[em-01-fix-01-ui.md](em-01-fix-01-ui.md). La campagne finale ciblée réussit
**130/130 tests** dans quatre fichiers. Un seul build final `local-auth` a réussi.
Le candidat corrigé **`main-MN4HK6OE.js`** est publié, ses **83 assets** ont été
vérifiés par HTTPS, et son chargement est confirmé dans Sources de Chrome.
SHA-256 : `f3a2c47318deab5a137851833dd0d39ec46513817ed076bb170475f1d3b058fd`.
Health/readiness local/platform : HTTP 200 ; aucun redémarrage FastAPI.
L’ancien index et ses 792 fichiers sont sauvegardés dans
`frontend/dist/em-01-fix-01/previous-browser` et les anciens assets restent présents.

Le seul rechargement Chrome nécessaire a ramené à la connexion ; l’utilisateur
s’est reconnecté. La reprise technique du correctif a vérifié la liste, les cinq
onglets, les courbes, preuves, tableaux et le lien vers R102 #4, avant interruption
du contrôle suivant. La validation humaine finale est désormais acquise ; les
réserves de couverture et les résultats techniques historiques restent distincts.
