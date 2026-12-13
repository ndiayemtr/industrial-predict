# AL-01 — Alerts MVP

## Dossier final — AL-01 officiellement clôturé

Consolidation autorisée le 13 décembre 2026, depuis `feature/al-01-alerts` et
main initial `0dd5a5247f808b934904f049bde95db25d7e21d3`.
Le statut de clôture est effectif après réussite de l’intégration `--ff-only`,
de la publication GitHub sans force-push et de la vérification de l’identité de
main local/distant en fin de mission. La branche `feature/al-01-alerts` et le
worktree ADMIN sont conservés. Aucun nouveau développement engagé.

### Périmètre livré et contrats

Centre d’alertes intégré au shell : une alerte par observation/mesure, plusieurs
preuves documentaires possibles ; projection des anomalies P101 admissibles déjà
persistées et des instantanés R102, sans nouvelle analyse ni gravité inventée.
Liste avec entreprise, KPI filtrés avant pagination, recherche/filtres/tri,
pagination et états chargement/erreur/vide ; détail métier avec observation,
preuves/provenance/statistiques, acquittement et navigation Equipment/EM-01/
Mesures/Prédictions/R102/Maintenance. Acquittement indépendant des décisions R102
et des interventions, auteur/date serveur initiaux conservés, idempotence et
concurrence traitées.

| Contrat | Périmètre |
|---|---|
| GET `/api/v1/alerts` | Liste, filtres, pagination, facettes et KPI du périmètre. |
| GET `/api/v1/alerts/indicators` | Indicateurs ; critique null si non déterminable. |
| GET `/api/v1/alerts/{alert_id}` | Observation, preuves et premier acquittement ; ID de mesure. |
| POST `/api/v1/alerts/{alert_id}/acknowledgement` | Corps vide `{}`, acteur/date serveur, reçu détail cohérent. |

Lecture : `assets:read` + `measurements:read` + `predictions:read`.
Acquittement : mêmes droits et `maintenance:write`. Session/origine, entreprise,
sources et rattachements contrôlés ; droits et identité recontrôlés avant commit.
Pas de contournement RBAC ni d’élargissement de permissions de compte.

Migration additive déjà appliquée `al_0001_acknowledgements` : table
`alert_acknowledgements`, registre séparé `alerts_alembic_version`, clé unique
par mesure, FK/restrictions de source et immutabilité, verrou transactionnel et
INSERT ON CONFLICT DO NOTHING. SELECT/INSERT limités au nouvel objet applicatif ;
pas de backfill ni de modification des tables métier historiques. Aucune migration
supplémentaire pendant la consolidation.

Le correctif de routage ajoute `alerts` à la sélection `PREPARATION_ROUTES`,
présente auparavant uniquement dans le menu/l’arbre général. Guard, lazy loading
et wildcard conservés ; résolution effective couverte par sept cas isolés.
[Analyse du correctif](al-01-routing-fix-01.md).

Onze améliorations livrées : sélecteurs UTC exacts (début inclus/fin exclue,
secondes/microsecondes), dates métier à la seconde, KPI critique « — » expliqué,
terminologie des preuves, volets repliés, retrait des KPI/requête indicators du
détail, statistiques sourcées sans fusion des témoins divergents, précision
numérique métier, JSON original repliable, focus/défilement R102 après chargement,
puis disposition finale compacte des filtres en trois lignes et responsive.
Réutilisation Nebular, composants partagés, helpers Mesures/Maintenance et tokens
SCSS ; aucun style global ou bibliothèque graphique ajouté.
[Détail AL-UX-01 à AL-UX-11](al-01-ux-corrections.md).

### Qualification et validations distinctes

| Campagne réellement exécutée | Résultat |
|---|---|
| Backend isolé AL-01/EM-01 | 35 réussis ; 618 dépréciations historiques datetime.utcnow. |
| PostgreSQL isolé, schéma jetable | 2 réussis ; 12 mêmes dépréciations ; concurrence, immutabilité et scope. |
| Angular livraison initiale | 119 réussis, trois fichiers. |
| Angular correction routage | 46 réussis, trois fichiers, dont sept cas de route réelle. |
| Angular AL-UX-01 à 10 | 83 réussis, cinq fichiers. |
| Angular AL-UX-11 | 27 réussis, deux fichiers. |

Ces nombres sont des campagnes indépendantes, jamais additionnées. Aucun nouveau
test/build pendant la consolidation. Les builds de livraison/routage/UX restent
historiques ; seul le candidat final ci-dessous est la référence DEV actuelle.

Validation humaine acquise : première recette de 13 contrôles, puis
14/14 contrôles pour AL-UX-01 à AL-UX-10, puis confirmation du fonctionnement
final des filtres AL-UX-11 dans l’autorisation de consolidation. Recette visuelle
exclusivement réalisée par l’utilisateur avec son mentor ChatGPT ; les tests
automatisés isolés et les contrôles HTTPS constituent des preuves distinctes.

### État métier final et DEV préservés

État validé communiqué par l’utilisateur, sans nouvelle lecture SQL : #40
ACKNOWLEDGED, auteur `admin@entreprise2.com`, date exacte
`2026-12-13T13:18:14.251318Z` ; #29 NEW ; R102 #4 ACTION_REQUIRED ; intervention #8
completed. Total 2, nouvelles 1, acquittées 1 ; gravité indisponible.
Aucune donnée ni trace d’acquittement modifiée par la consolidation.

Candidat DEV final validé : `main-RUX4IK2Y.js`, SHA-256
`95cc37dafaf5cd099b8c2cebce5f27073ccaf0151bbe0692b3d08fe4de0f1c02`. Contrôle léger de consolidation : bundle réellement
servi en HTTPS conforme, health/readiness locale et plateforme HTTP 200,
FastAPI PID **18148** inchangé. Aucun test, build, republication Angular,
redémarrage, migration, SQL ou écriture de données pendant la consolidation.

Anciens assets et index de retour conservés localement, exclus du dépôt comme
les builds, sauvegardes, certificats privés, secrets et artefacts opérationnels.
La consolidation ne modifie pas le candidat validé, TLS/configuration/RBAC,
PostgreSQL ou ADMIN. Les commits séparent backend/migration/tests, frontend et
documentation finale ; aucune correction fonctionnelle supplémentaire.

### Limites maintenues et suite

Réserves conservées : données synthétiques et absence de qualification
industrielle réelle ; pagination multipage ; qualification multi-comptes et
multi-entreprises non exhaustive ; responsive/accessibilité non exhaustifs,
dont retours à la ligne possibles des boutons Consulter aux très faibles largeurs ;
readiness Google désactivée HTTP 503 historique ; incident Windows 10054 ;
réserves antérieures documentées EM-01/R102/AUTH/ADMIN. La clôture AL-01 ne vaut
pas qualification commerciale ou de production complète.
Notifications externes, temps réel, escalade, nouveau moteur prédictif et
résolution d’anomalie restent hors périmètre AL-01. **Analytics est la prochaine
fonctionnalité prévue ; aucune implémentation n’est commencée.**

## Historique de livraison et de recette

Les états « ouvert », « non commité », anciens bundles et recettes à réaliser
dans les sections suivantes décrivent leurs dates respectives, pas l’état final.

## AL-01 — Corrections UI/UX regroupées, validation finale à réaliser

La première recette humaine de 13 contrôles est confirmée réussie par
l’utilisateur sur le candidat de routage `main-NTZDT3CL.js`. #40 est acquittée
par admin@entreprise2.com le 13/12/2026 à 13:18:14.251318 UTC ; #29 reste nouvelle,
R102 #4 ACTION_REQUIRED et Maintenance #8 completed (état communiqué, aucune
écriture métier pendant les corrections).

Dix corrections frontend : sélecteurs UTC exacts, dates métier à la seconde,
KPI critique indisponible « — », terminologie des preuves, volets compacts,
retrait des KPI globaux du détail et de leur requête, statistiques sources
sans agrégation de témoins divergents, précision métier et JSON conservé,
défilement/focus accessible vers la recommandation R102 après chargement.
83 tests ciblés réussis dans cinq fichiers, distincts des campagnes historiques.
Build local-auth réussi et publication vérifiée : `main-NM322LAN.js`, SHA-256
`a1b34e0319bf910c0db93bf3dc12e443eaba7b88e9ab378fcf1778fdaae48bf2`.
88 assets HTTPS conformes ; health/readiness locale et plateforme HTTP 200,
FastAPI PID 18148 inchangé. Backend, données, TLS, ADMIN et références Git
préservés, aucun SQL ni redémarrage. [Rapport détaillé](al-01-ux-corrections.md).
AL-01 non clôturé, validation humaine finale des corrections attendue.
Les sections de livraison ci-dessous sont historiques ; aucune réserve
antérieure n’est levée implicitement. Aucun commit, merge ou push.


## Correctif de recette n°1 — routage professionnel

La recette humaine a révélé la 404 sur `/alerts` : la route, présente dans le menu
et l’arbre général, manquait dans la sélection de PREPARATION_ROUTES utilisée par
l’application authentifiée. Ajout limité à cette sélection, guards/RBAC inchangés.
46 tests Angular ciblés réussis, dont sept cas d’intégration sur cet arbre réel ;
un build du correctif réussi. Nouveau candidat `main-NTZDT3CL.js`, SHA-256
`af592b85c12c58859ddc3d09e4e8110f7d8c5d0f13c99917d35457705c680b75`.
Republication Angular vérifiée : 88 assets HTTPS conformes, health/readiness/pages
HTTP 200, FastAPI PID 18148 conservé. Aucun changement backend, migration,
redémarrage, SQL direct ou acquittement ; ADMIN préservé.
[Rapport du correctif](al-01-routing-fix-01.md).
Les résultats de livraison initiale ci-dessous restent historiques ; ils ne
prouvaient pas la résolution du routeur client authentifié. AL-01 reste ouvert.

Mission du 13 décembre 2026, depuis `main` / `0dd5a5247f808b934904f049bde95db25d7e21d3`.
Branche de livraison : `feature/al-01-alerts`. Aucun commit, merge ou push autorisé avant validation humaine et consolidation explicite. AL-01 n’est pas officiellement clôturé.

## Modélisation et métier

Les alertes sont une projection des anomalies P101 admissibles déjà enregistrées, réutilisant les critères EM-01 : `PredictionRecord` anomaly/statistical_deviation, versions P101 reconnues, ou témoins COMPUTED conservés dans les snapshots R102, avec rattachements entreprise/équipement/capteur/mesure cohérents et `is_alert=true`. Aucun calcul P101 ni nouvel événement d’analyse.

Une mesure existante identifie une observation ; tous ses témoins anormaux alimentent une seule alerte. L’identifiant stable d’alerte est celui de la mesure. La première date de détection enregistrée est le minimum des dates de ses témoins anormaux ; la date de mesure reste distincte. Le témoin le plus récemment enregistré est la source représentative, avec tri déterministe à égalité. Toutes les preuves sont conservées dans leurs modules sources ; le détail affiche au maximum 100 témoins et leur total.

La gravité provient strictement du champ `level` du témoin représentatif : aucune estimation à partir du z-score, de l’écart, de l’intitulé ou du statut R102. « high » reste Haute, jamais Critique. Les données DEV courantes ne fournissent pas cette gravité : Non renseignée ; indicateur critique indisponible. Le KPI critique compte exclusivement le code source `critical` lorsqu’une telle classification est effectivement présente dans les alertes de l’entreprise. Les valeurs techniques non reconnues sont conservées sans traduction arbitraire.

Deux états : NEW (absence d’acquittement, sans notion de récence), ACKNOWLEDGED. Seule la table `alert_acknowledgements` est persistée : mesure unique, entreprise/équipement/capteur, acteur, date serveur et source P101/R102. La répétition ne crée pas d’événement et ne remplace ni le premier acteur ni sa date. Un verrou transactionnel PostgreSQL dédié par mesure sérialise les commandes ; la clé primaire et INSERT ON CONFLICT DO NOTHING renforcent l’unicité. Aucun droit UPDATE n’est nécessaire sur les mesures. L’acquittement ne résout pas l’anomalie et ne modifie ni P101, R102, Maintenance ou leurs cycles.

## Contrat API et autorisation

| Opération | Contrat |
|---|---|
| GET `/api/v1/alerts` | Liste et indicateurs du même périmètre filtré avant pagination ; références sites/équipements/gravités pour les filtres. |
| GET `/api/v1/alerts/indicators` | Total, nouvelles, acquittées, critiques nouvelles ou null si classification indisponible. |
| GET `/api/v1/alerts/{measurement_id}` | Observation, contexte, gravité, témoins/preuves/provenance et premier acquittement. |
| POST `/api/v1/alerts/{measurement_id}/acknowledgement` | Corps JSON vide `{}` ; réponse détail actualisé en HTTP 200, y compris après répétition. Identité, date ou entreprise dans le corps sont refusées. |

Filtres GET : `company_id` contradictoire refusé, `site_id`, `equipment_id`, `severity` (ou UNAVAILABLE), `status` NEW/ACKNOWLEDGED, `search` sur équipement/code/site/capteur, `start_time` inclus et `end_time` exclu sur première détection. Dates ISO avec fuseau obligatoires, précision conservée. `page` et `page_size` (1..100) ; tris `detected_desc` (défaut), `detected_asc`, `equipment`, `new_first`, avec départage stable. Aucun classement de gravité inventé.

Consultation : `assets:read` + `measurements:read` + `predictions:read`. Acquittement : mêmes droits + `maintenance:write`, conformément aux opérations de prise en charge R102 existantes. Aucun nouveau droit ni grant de membre. L’entreprise est admise par la session professionnelle et ses permissions fraîches ; l’en-tête client ne constitue jamais une autorité à lui seul. L’acquittement recontrôle identité/droits avant commit. Origine exacte, session bearer, transport sans cookies/cache, contrôles de périmètre et refus 401/403/404/409/422/503 existants réutilisés. Les conflits transactionnels sont remontés sans retry aveugle.

## Migration

Migration additive opt-in `al_0001_acknowledgements`, registre séparé `public.alerts_alembic_version`, via `infra/development/alerts_migrate.py` et la connexion migrateur DEV/TLS existante. Pas de migration ou révision R102/AUTH/ADMIN changée, ni backfill d’alertes. FK RESTRICT, FK acteur/membre de l’entreprise, validation de source/rattachement et triggers refusant UPDATE/DELETE/TRUNCATE. ACL limitées à SELECT/INSERT sur la seule nouvelle table pour le rôle applicatif existant. Aucune permission de compte, rôle ou ACL historique élargie.

## Angular et harmonisation §5.1

Routes différées `/alerts` et `/alerts/:alertId`, menu « Alertes », garde et adaptateur de session existants. Liste : entreprise active, quatre KPI, recherche/filtres/tri/pagination, états chargement/erreur/réessai/vide. Détail : observation, preuves P101, provenance synthétique explicite, acquittement et liens réels Equipment/EM-01/Measurements/Prédictions/R102. Confirmation explicite avant POST, bouton occupé pendant la commande, reçu serveur validé avant réussite ; puis relecture du détail ; liste et indicateurs relus au retour (AL-UX-06). Une erreur n’est jamais présentée comme une réussite ; une réponse ancienne après changement d’entreprise est refusée. Les comptes de consultation ne voient pas l’action d’acquittement.

Réutilisation : Nebular `NbCardModule`, PageHeader, DashboardKpiCard, LoadingState, ErrorState, Icon, helpers Mesures et mappings métier ; CSS des badges partagé avec Maintenance. Nouveaux états Nouvelle/Acquittée en warning/info avec texte explicite ; aucune couleur verte suggérant une guérison. Actions via le mixin global navigation-action, variables SCSS, typographie/espacements/bordures du projet, couleurs sémantiques du thème Nebular. Tableau défilant localement avec largeur minimale, boutons Consulter sans coupure de mot, grilles adaptatives, labels/captions/en-têtes/focus/annonces d’état. Aucun `!important`, couleur littérale ou nouvelle bibliothèque graphique. Aucun style global modifié ; `styles-HWJ2SXIQ.css` inchangé par rapport au candidat précédent.

## Tests et preuves distinctes

- **Backend isolé final : 35 réussis**, AL-01 service/API et projection EM-01 réutilisée, 618 dépréciations historiques datetime.utcnow. Sources, déduplication, tri/filtres/KPI, répétition/persistance, isolation, identités serveur, droits de consultation/écriture, révocation avant commit et sources inchangées.
- **PostgreSQL isolé final : 2 réussis**, 12 mêmes dépréciations, dans un schéma de qualification jetable supprimé ensuite. Deux transactions concurrentes réellement bloquées sur un verrou PostgreSQL, une seule ligne avec premier auteur/date, immutabilité UPDATE/DELETE/TRUNCATE et refus inter-entreprise. Aucune donnée métier public utilisée pour les écritures de test. Les essais initiaux ont révélé l’absence de droit CREATE SCHEMA du migrateur et une colonne ORM optionnelle P101 absente de DEV : aucun droit migrateur élargi ni migration de cette colonne ; connexion administrative existante limitée au schéma de test et lectures limitées aux colonnes historiques.
- **Angular final : 119 réussis**, trois fichiers (Alerts, routage, auth locale). Contrats, scope/retour périmé, KPI, filtres/pages, états, provenance/liens, confirmation, consultation seule, erreur sans faux succès, corps/en-têtes POST et invalidation après changement d’entreprise. Une première compilation de tests a corrigé les types de KPI/imports et la structure du template ; ce n’était pas un build de publication.

Les trois campagnes sont distinctes, sans addition ni cumul avec EM-01/R102 historiques. Aucun test navigateur, Computer Use ou recette visuelle automatisée. Les contrôles DOM/fixtures ne prouvent pas le rendu humain.

## Build et activation DEV

Un build final `npm run build -- --configuration local-auth --output-path dist/al-01-candidate` réussi en 26,723 s, le 13/12/2026 à 11:47:29 UTC. Bundle `main-HBVMPD6B.js`, SHA-256 :

```text
9084168879b94cc676135188ba658785ded7d85dcdfffc0a10ec20635b58b5ba
```

Sauvegarde vérifiée du frontend précédent : 867 fichiers, index et bundle EM-01 validé conservés. Migration appliquée ; comparaison des empreintes des 17 tables métier/comptes/permissions, révisions historiques et démarrage PostgreSQL inchangés. Les projections par le rôle applicatif trouvent pour l’entreprise 2 deux alertes nouvelles G301 : #40 (six témoins) et #29 (un témoin), sans gravité, zéro acquittement. Ces observations SQL ne sont pas une recette HTTP authentifiée ou visuelle.

**Publication DEV réussie.** 88 assets relus en HTTPS, tous conformes au candidat ; index et ancien bundle préservés. Le seul serveur applicatif a été relancé avec son lanceur existant : ancien listener 6488, nouveau listener **18148** (wrapper 22840). PostgreSQL, TLS et configuration/lanceur inchangés. Health, readiness locale et readiness plateforme : **HTTP 200**. `/alerts` et `/alerts/40` : HTTP 200. Les GET API liste/indicateurs/détail sans session mais avec contexte entreprise retournent **401**, distinctement des tests authentifiés isolés. Le nouveau journal contient **0 exception ASGI et 0 reset Windows 10054** au contrôle final ; cela ne résout pas la réserve historique. Les empreintes des 17 tables métier/comptes/permissions et des trois révisions historiques restent identiques, ainsi que l’état/index ADMIN.

Aucun navigateur utilisé. Les appels HTTPS authentifiés avec un compte humain, y compris l’acquittement réel, restent à qualifier par l’utilisateur : aucune session de recette humaine n’a été récupérée ou fabriquée, aucun mot de passe demandé ou journalisé. Les tests ASGI avec sessions isolées et les projections SQL app ne sont pas présentés comme une recette HTTP humaine. Le bundle indiqué est effectivement servi par HTTPS, sans prétendre identifier le document déjà en mémoire dans Chrome.

Contrôles complémentaires HTTPS : POST sans session **401**, tentative d’imposer l’auteur dans le corps **422**, origine étrangère **403**. Aucun acquittement DEV créé (**0 ligne** au contrôle final), aucun schéma de qualification restant. Preuve : `http-admission.json`. Branche finale `feature/al-01-alerts`, HEAD et main toujours `0dd5a5247f808b934904f049bde95db25d7e21d3`, modifications AL-01 non commitées ; `git diff --check` réussi. ADMIN propre et inchangé, aucun nouveau worktree. AL-01 est disponible en DEV pour recette humaine et reste ouvert.

Les preuves opérationnelles et sauvegardes restent sous `frontend/dist/al-01-activation`, ignoré par Git (`before.json`, `migration.json`, `readonly-projection.json`, `assembly.json`, `candidate.json`, `restart.json`, `verification.json`). Retour arrière prévu : index Angular précédent et assemblage local précédent, sans restauration/modification des données historiques PostgreSQL ; conservation de la migration additive et des acquittements. Aucun retour arrière nécessaire.

## Recette humaine à réaliser dans DEV

1. Charger le document Angular publié, se connecter avec le compte existant et ouvrir **Alertes** dans le menu, ou `https://127.0.0.1:4443/alerts`.
2. Vérifier entreprise et KPI (G301 : deux nouvelles, aucune acquittée, critique non disponible), recherche, sites/équipements, état, période, taille et tri ; vérifier l’état vide puis réinitialiser.
3. Ouvrir la mesure #40 : 65 °C, six témoins, dates observation/détection distinctes, provenance synthétique, preuves développables et liens R102 réels. Comparer #29, sans compter sept témoins comme sept alertes.
4. Avec un compte autorisé, confirmer un acquittement ; constater le premier acteur/date serveur, la disparition de l’action et la mise à jour des KPI/liste. Recharger si souhaité pour vérifier la persistance. Le second appel ne remplace pas la trace initiale.
5. Vérifier l’absence d’action avec un compte de consultation, les liens vers G301/P101/R102 et les états d’erreur disponibles sans créer de données fictives.
6. Valider visuellement le rendu desktop/mobile, contrastes, clavier/focus et tableaux. Cette recette relève exclusivement de l’utilisateur avec son mentor ChatGPT.

## Réserves

Sources de qualification synthétiques : aucune preuve de santé ou efficacité physique. Pas de gravité/critique artificielle ; les KPI critiques ne sont pas qualifiés avec une source critique réelle DEV. Multipage et plusieurs comptes DEV non qualifiés humainement, tests isolés distincts. Responsive/contrastes/focus non qualifiés visuellement par Codex. Readiness Google 503 et callbacks Windows 10054 historiques maintenus ; toutes les réserves pré-AL-01 restent ouvertes. Notifications externes, temps réel, escalade, nouveaux moteurs, seuils et résolution d’anomalie sont hors périmètre.
