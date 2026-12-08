# R102.4-A — Créer une intervention depuis une recommandation

Mise à jour du 8 décembre 2026 : les recettes fonctionnelle et visuelle R102.4-A-UI
sont validées par l'utilisateur. Les interventions #8 (source #4) et #9 (source
#1900004102) ont été créées manuellement. La dernière section décrit les quatre
corrections R102.4-A-UI-FINAL ; leur vérification visuelle finale reste attendue.

La consolidation finale est autorisée sur cette base de validation. La clôture
ci-dessous distingue la recette humaine des contrôles ergonomiques automatisés ;
elle ne revendique pas de vérification visuelle finale supplémentaire.

## État au 7 décembre 2026

Les sections ci-dessous décrivent la livraison avant activation. La qualification
et l'activation DEV autorisées ensuite sont consignées en fin de rapport.

Implémenté sur `codex/r102-4-a`, depuis `11319076c26d54d848c850e26990c009bf73117d`.
Sources non commitées. Aucun merge, push, changement de permissions, migration
appliquée, écriture PostgreSQL DEV ou publication Angular. Le worktree ADMIN
n'est pas modifié. L'exécution et la clôture des interventions restent hors périmètre.

## Comportement et contrat

Le suivi existant affiche une carte « Intervention de maintenance » lorsque la
décision est `ACTION_REQUIRED`. La lecture du lien doit réussir avant d'autoriser
la création. Un lien existant donne accès au détail Maintenance déjà présent.
Les autres décisions, dont `REJECTED`, ne permettent pas la création.

GET et POST utilisent :
`/api/v1/equipments/{equipment_id}/r102-recommendations/{record_id}/maintenance`.
La session professionnelle et `X-Company-ID` sont requis. Le POST exige également
l'origine autorisée. Les permissions de lecture R102 existantes sont conservées ;
la création nécessite en plus `maintenance:write`. Aucune permission n'est ajoutée
au profil ou à un rôle. Une session plateforme ne devient pas une session métier.

Le corps POST contient `expected_tracking_version`, `title`, `maintenance_type`
(`preventive`, `corrective`, `predictive`), `priority` (`low`, `medium`, `high`,
`critical`), et les champs facultatifs `description` et `planned_at`.
Le titre est limité à 255 caractères Unicode et la description à 2000 ; les textes
sont normalisés et les caractères de contrôle invalides refusés. La date exige
un fuseau et est normalisée en UTC. Le formulaire indique explicitement UTC.
Le type et la priorité sont choisis par l'utilisateur, sans priorité automatique.
Aucun identifiant d'acteur, état d'exécution ou coût ne peut être imposé au serveur.

La réponse contient `recommendation_id`, `company_id`, `equipment_id`,
`decision_status`, `tracking_version`, `source_synthetic`, et `intervention`.
Un GET sans lien retourne `intervention: null`. Le POST retourne 201 uniquement
après commit ; le résumé lié contient l'identifiant Maintenance, titre, type,
priorité, statut, date prévue, acteur serveur, libellé autorisé ou null, et date
de création. Le client valide les clés exactes, le périmètre, la version et le reçu.
Un conflit de version ou un doublon retourne 409 ; les refus de session/droits
restent 401/403 et une recommandation absente du périmètre 404.

La création réutilise `MaintenanceRecord`, à l'état initial `planned`. Le lien
immuable conserve entreprise, équipement, recommandation, intervention, version
de décision, acteur, horodatage et contenu initial du formulaire : cette trace
constitue l'audit de création. La décision R102, son responsable, sa version,
ses événements et son instantané ne changent pas. La provenance synthétique reste
visible ; elle n'est pas présentée comme un diagnostic physique réel.

Le formulaire propose une relecture puis une confirmation explicite. Aucun POST
n'est envoyé à l'ouverture. Pendant l'envoi, la double soumission est bloquée.
Un résultat incertain ou 409 provoque une relecture GET, sans répétition automatique
du POST ni annonce de succès fictive. Les changements de session/entreprise
invalident les réponses tardives. Une seule notification de succès est affichée.

## Migration préparée, non appliquée

`r102_0004_intervention` succède à `r102_0003_decisions` dans la chaîne R102.
Elle ajoute uniquement la table `r102_maintenance_links`, ses clés étrangères
RESTRICT, une clé primaire par recommandation, une contrainte unique par
intervention, un index entreprise et les protections de cohérence/immutabilité.
Un trigger interdit de déplacer une intervention liée vers un autre équipement.
Les instantanés et événements R102 existants ne sont pas réécrits.

Le writer `r102_create_intervention_v1` est SECURITY DEFINER avec un search_path
fixé et un EXECUTE limité au serveur existant. Aucun DML général sur Maintenance
n'est accordé. Il vérifie la session, l'appartenance, les quatre permissions,
l'équipement et la décision/version sous verrous, sérialise sur le suivi, puis
insère intervention et trace dans la même transaction. L'acteur vient de la
session serveur. La session est revérifiée après les attentes et avant le retour.
Les schémas AUTH/RBAC et ADMIN existants sont des prérequis, notamment
`platform_sessions` ; aucune réapplication de leurs migrations n'est prévue.

Le rendu SQL complet est disponible dans
`backend/r102_migrations/r102_0004_intervention.review.sql`. Génération hors ligne :

```powershell
$env:PYTHONPATH='backend;infra/development'
& backend/.venv/Scripts/python.exe -B infra/development/r102_intervention_migrate.py --sql
```

Ce helper ne dispose d'aucun mode d'application. Le downgrade destructif est
refusé : un éventuel retrait exige une procédure distincte préservant les données.

## Vérifications exécutées

- Backend métier, contrats et régressions suivi/décisions : 82 cas réussis.
- Routes réellement montées : 41 cas réussis après ajout du chemin précis au
  filtre HTTP existant ; puis 11 cas du nouveau fichier de routes réussis,
  dont les trois refus supplémentaires PATCH/PUT/DELETE. Ces passages se
  recouvrent et ne doivent pas être additionnés tels quels.
- Angular : dernier passage de quatre fichiers, 99 tests réussis (modèle,
  composant intervention, suivi parent, transport/session local-auth).
  Le fichier historique R102 avait également réussi au passage précédent.
- Cas couverts : droits insuffisants, entreprise/équipement/recommandation
  incompatibles, décisions refusées, version obsolète, doublon, rollback atomique
  simulé, acteur serveur, corps stricts, confirmation explicite, absence de succès
  optimiste, relecture après conflit, réponse tardive et provenance synthétique.
- Les tests ont révélé un chemin absent du filtre HTTP : ajout limité aux GET/POST
  du nouvel endpoint ; les autres verbes restent fermés. Le test parent Angular
  fournit désormais le thème Nebular requis par la carte, déjà présent en application.
- Migration rendue hors ligne avec Alembic ; contrôles structurels du SQL réussis.
  Aucun test de contraintes, triggers ou concurrence sur PostgreSQL réel n'est
  revendiqué : ces garanties doivent être qualifiées après autorisation.

## Build et DEV

Un seul build applicatif local-auth a réussi, dans
`frontend/dist/r102-4-a-candidate/browser`, avec `main-MSBKAQUK.js`.
Le manifeste ignoré `frontend/dist/r102-4-a-candidate/source-build-manifest.json`
contient les SHA-256 de 438 fichiers source/configuration et 75 artefacts.
Il permet de revérifier leur correspondance avant activation. Aucun build publié.

Contrôles HTTPS en lecture seule avec la CA existante et validation TLS active :
200 pour `/health`, `/api/v1/auth/local/readiness`, `/api/v1/platform/readiness`
et `/connexion`. Les 13 ressources CSS/JS référencées par l'index répondent 200
et correspondent octet pour octet au répertoire servi. L'index utilise toujours
`main-LHQFLWZG.js` ; le processus écoutant sur 4443 reste PID 22492. Aucun
redémarrage, changement TLS, PostgreSQL ou configuration serveur.

Les recommandations #1 et #4 n'ont fait l'objet d'aucune écriture. Leur état
métier n'a pas été requalifié par une session authentifiée pendant cette mission.
Aucune création n'a été faite au nom de l'utilisateur. Le nouveau parcours n'est
pas encore activé ni validé visuellement dans DEV.

## Activation et recette restant à autoriser

Après revue humaine : sauvegarde fraîche, contrôle des révisions et privilèges,
application de la seule migration `r102_0004_intervention`, qualification réelle
PostgreSQL de l'atomicité, des contraintes, des droits, des verrous et de la
concurrence avec premier gagnant commité, puis activation backend/publication
du candidat correspondant aux sources. Ne pas appliquer la migration implicitement.

Recette future dans l'application existante : connexion professionnelle autorisée,
ouvrir le détail de la recommandation #4 `ACTION_REQUIRED`, attendre la lecture
du lien, choisir « Créer une intervention », renseigner titre/type/priorité et
éventuellement description/date UTC, relire, confirmer, constater le reçu puis
consulter le détail Maintenance. Recharger et vérifier le lien unique et la
conservation du suivi R102. La recommandation #1 rejetée doit rester inchangée.

## Fichiers concernés

- Backend : `app/models/r102_intervention.py`, `app/schemas/r102_intervention.py`,
  `app/services/r102_intervention.py`, `app/api/routes/r102_history.py`,
  `app/local_auth_runtime.py` sous `backend/`.
- Migration : `backend/r102_migrations/versions/r102_0004_intervention.py`,
  `r102_0004_intervention.sql` et `r102_0004_intervention.review.sql` dans le
  répertoire parent ; helper `infra/development/r102_intervention_migrate.py`.
- Angular : nouveau composant `r102-intervention.component.{ts,html,scss,spec.ts}`
  et intégration au `r102-tracking.component.{ts,html,spec.ts}` existant ; modèle,
  fixture et tests `r102-intervention.*` ; services/modèle professionnels et
  `local-auth.spec.ts`.
- Tests backend : nouveaux `tests/p101_integration/test_r102_intervention.py`,
  `tests/b2b_runtime/test_r102_intervention_routes.py` ; mise à jour de la tête
  Alembic attendue dans `tests/p101_integration/test_r102_tracking.py`.
- Ce rapport. Aucun fichier global de style, module P101 ou configuration DEV modifié.

Les 13 anciens tests SQLite et les limitations antérieures (restauration effective
des sauvegardes, révocation stricte Schannel) restent hors périmètre.

## Qualification PostgreSQL et activation DEV — 7 décembre 2026

### Autorisation, sauvegarde et retour arrière

La mission d'activation autorise la sauvegarde, la seule migration
`r102_0004_intervention`, les écritures synthétiques de qualification et
l'activation du backend/build existants. Aucun code fonctionnel n'a été modifié
pendant cette phase. Aucun commit, merge ou push.

Sauvegarde fraîche :
`D:/integration/industrial-predict/development/r102-4-a-20261207T164359Z-backup/before-r102-4-a.dump`.
Archive custom PostgreSQL de 196805 octets, SHA-256
`daeeeb82ac06172ffb66a27736a8baf1a47e3f01fdce7104d65793ff287a0314`.
Les 30 tables et leurs données sont présentes au catalogue ; la lecture intégrale
avec `pg_restore --file=NUL` a réussi. L'archive est privée et hors Git. La
restauration effective n'a pas été testée ; aucune base ou conteneur de restauration
n'a été créé.

Avant migration, le répertoire privé de sauvegarde a également reçu une copie
exacte du build servi (`previous-browser`), le code backend précédent issu de HEAD
et `application-rollback/serve-rollback.py`. La factory de retour a été préparée
avec succès. En cas de régression applicative, arrêter uniquement le backend
écoutant sur 4443, relancer ce lanceur avec le Python existant et restaurer le build
sauvegardé (ressources puis index). Cela conserve la migration additive et les
données ; ne pas lancer de downgrade destructif. Toute restauration PostgreSQL
nécessite une décision distincte, un arrêt des écritures et la prise en compte des
données créées depuis la sauvegarde. Aucune restauration automatique effectuée.

### Migration et privilèges

| Chaîne | Avant | Après |
| --- | --- | --- |
| AUTH/RBAC | rbac_042_permissions | rbac_042_permissions |
| ADMIN | admin_0001 | admin_0001 |
| R102 | r102_0003_decisions | r102_0004_intervention |

Application par Alembic avec connexion migrator existante, transaction DDL,
lock_timeout local de 5 s et statement_timeout local de 30 s. La nouvelle table
possède les huit contraintes attendues, trois index et trois triggers répartis
entre le lien et Maintenance. Les empreintes des données existantes, des
appartenances, des permissions et de l'audit ADMIN ont été conservées.

Une hypothèse du contrôle initial de privilèges était trop restrictive : le rôle
`ui47_app` disposait **déjà** de SELECT/INSERT/DELETE/UPDATE sur
`maintenance_records` et USAGE sur sa séquence. Les GRANT du schéma extrait de la
sauvegarde antérieure le prouvent. Ces ACL n'ont pas été changées. La migration
n'ajoute aucun DML général sur Maintenance : elle accorde SELECT sur le lien et
EXECUTE sur le writer borné ; INSERT direct sur le lien reste refusé. Les routes
métier continuent de passer par les contrôles existants. La présence de ces droits
historiques est une limite à conserver, sans modification des permissions dans
cette mission.

### Qualification réelle : 15 contrôles réussis

- Fixtures synthétiques dédiées sans modification des mesures ni des données
  métier existantes ; refus de PENDING, UNDER_REVIEW et REJECTED.
- Refus de version obsolète, d'entreprise hors périmètre, d'un lecteur sans
  `maintenance:write` et d'une référence de session inexistante.
- Writer réel exécuté avec le rôle app : intervention `planned`, acteur serveur,
  trace et contenu initial cohérents ; deuxième création refusée sans deuxième ligne.
- INSERT direct du lien refusé au rôle app ; rollback transactionnel supprimant
  ensemble intervention et trace ; échec forcé de la trace sans intervention orpheline.
- UPDATE/DELETE du lien et UPDATE de l'instantané refusés ; FK empêchant la
  suppression de l'intervention liée ; changement d'équipement lié refusé.
- Deux connexions app réellement concurrentes ; verrous libérés après arbitrage,
  données antérieures et recommandations #1/#4 préservées.
- Violation directe de la clé primaire recommandation et de l'unicité intervention
  refusée par PostgreSQL (23505), dans des savepoints annulés.

La course concerne la fixture **1900004101** : le premier writer avait inséré les
deux lignes et conservait sa transaction ouverte. `pg_blocking_pids` a confirmé
l'attente du second PID derrière le premier. Après **commit réel** du gagnant, le
second writer a renvoyé `R102_INTERVENTION_EXISTS`. Le contrôle final trouve une
seule intervention, **#7**, et un seul lien ; aucune intervention orpheline ou
seconde création. Les verrous en attente ont disparu.

Cinq recommandations dédiées **1900004101 à 1900004105** restent identifiées par
la provenance `r102-4-a-synthetic-pg-qualification-20261207-{id}`. Elles réutilisent
les mesures thermiques synthétiques existantes de l'équipement 4, sans les modifier.
Elles sont des fixtures de stockage et non des recommandations enregistrées par
l'utilisateur via Angular. L'intervention #7 porte un titre/une description
`SYNTHETIC ... QUALIFICATION` ; elle ne doit pas servir de recette humaine.

Deux sessions SQL temporaires ont été utilisées pour qualifier le writer avec
les droits existants des utilisateurs 1 et 2 : digests aléatoires non exportés,
sans jeton navigateur correspondant fourni au harnais. Elles ont été supprimées
en fin de qualification ; aucune ancienne session ni permission n'a été modifiée.
Il s'agit d'une qualification SQL réelle, **pas** d'une concurrence HTTP
authentifiée ou d'une recette navigateur. Les créations d'essai annulées peuvent
laisser des trous de séquence, sans donnée orpheline.

Les projections ORM réelles de #4 (sans lien) et de la fixture gagnante (avec
intervention planifiée et identité autorisée) ont été sérialisées par le schéma
Pydantic puis acceptées par le véritable validateur TypeScript strict.

### Activation et vérifications HTTPS

Le même lanceur FastAPI, la même configuration, le même manifeste P101 et le même
TLS sont réutilisés. Ancien PID 22492 arrêté ; nouveau lanceur PID 23680 et
processus écoutant sur `127.0.0.1:4443` **PID 21308**. Aucun deuxième serveur
permanent. Les empreintes de configuration et des fichiers TLS restent identiques.

Le candidat `frontend/dist/r102-4-a-candidate/browser` correspond toujours aux
438 empreintes sources/configuration et aux 75 empreintes d'artefacts. Il a été
publié dans le répertoire servi existant, ressources d'abord puis remplacement
de l'index ; les anciennes ressources sont conservées. **Aucun rebuild.**
Les 75 fichiers du candidat ont été récupérés en HTTPS avec validation de la CA,
statut 200 et SHA-256 identique ; types CSS/JavaScript vérifiés. L'index sert
désormais **main-MSBKAQUK.js**.

| Contrôle HTTP sans authentification | Résultat |
| --- | --- |
| /health, /connexion, /administration/connexion, /predictions | 200 |
| /api/v1/auth/local/readiness, /api/v1/platform/readiness | 200 |
| /api/v1/auth/me | 401 |
| /api/v1/platform/profile, /api/v1/platform/companies?page=1 | 401 |
| /api/v1/professional/users/1/permissions | 401 |
| Détail R102 #4, tracking et nouvel endpoint maintenance | 401 |
| POST P101 sans session | 401 |

Le premier contrôle plateforme retournait 403 car la sonde envoyait à tort
`X-Company-ID` sur toutes les routes. Une sonde corrigée, avec contexte entreprise
sur les seules routes métier, confirme readiness 200 et routes protégées 401.
Aucun changement des guards ou du backend n'a été nécessaire.

La vérification finale PostgreSQL confirme #1 REJECTED/version 2/responsable 1/
deux événements et #4 ACTION_REQUIRED/version 1/responsable 1/un événement.
Leurs instantanés et événements correspondent aux empreintes préalables ;
**aucune intervention n'est liée à #1 ou #4**. Les neuf permissions effectives
du compte de recette sont conservées. La recette fonctionnelle/visuelle
authentifiée reste à effectuer par l'utilisateur ; aucun Computer Use employé.

### Parcours exact de recette humaine

1. Ouvrir `https://127.0.0.1:4443/connexion` et se connecter avec le compte
   professionnel **admin@entreprise2.com** (utilisateur 1, entreprise 2).
   Utiliser son mot de passe existant, sans le transmettre dans le chat.
2. Ouvrir
   `https://127.0.0.1:4443/predictions?company_id=2&site_id=3&equipment_id=4`.
   Dans l'historique des recommandations du parcours P101, ouvrir explicitement
   **#4**. Ne pas utiliser les grandes références de qualification 1900004101–105,
   et ne pas modifier #1. Aucune nouvelle analyse ou recommandation à enregistrer.
3. Vérifier ACTION_REQUIRED et la carte « Intervention de maintenance », puis
   attendre la lecture du lien et cliquer « Créer une intervention ».
4. Saisir un titre explicite de recette synthétique, sélectionner un type et une
   priorité évaluée manuellement ; description et date UTC sont facultatives.
5. Cliquer « Vérifier la création », contrôler le récapitulatif et la provenance
   synthétique, puis **confirmer soi-même** avec « Confirmer la création ».
6. Attendre le succès API 201 ; vérifier le numéro retourné, le statut Planifiée,
   l'acteur et l'horodatage. Cliquer « Consulter l'intervention » pour ouvrir le
   détail Maintenance existant.
7. Revenir à #4 puis recharger : le lien doit persister et remplacer le bouton
   de création. La décision, son responsable et son événement doivent être
   conservés. Ne pas commencer l'exécution ni la clôture de l'intervention.

Preuves et scripts opérationnels assainis dans
`frontend/dist/r102-4-a-activation/` (ignoré par Git) ; archive et journaux serveur
dans le répertoire privé de sauvegarde. Aucune suite complète relancée. Seul ce
rapport a été actualisé dans les sources suivies pendant l'activation.

## R102.4-A-UI — Finalisation du 8 décembre 2026

### Recette fonctionnelle acquise

L'utilisateur confirme l'accès à #4, le formulaire, la relecture et la confirmation,
la création réelle de **l'intervention #8** à l'état `planned`, la navigation vers
`/maintenance/8?company_id=2`, la persistance du lien après rechargement et le
remplacement du bouton de création par celui de consultation. Ces validations
précèdent l'amélioration graphique ci-dessous ; elles ne constituent pas encore
la recette visuelle de cette nouvelle publication.

### Améliorations et composants réutilisés

- Carte Nebular plus compacte : icône Maintenance, numéro, titre distinct et badge
  de statut en en-tête ; type, priorité, créateur et date en blocs structurés.
- Petit composant local `MaintenanceBadgeComponent`, partagé par la carte,
  la confirmation et le détail Maintenance. Il reprend les couleurs sémantiques
  du thème Nebular utilisées par R102.3 : statut planned/info, in_progress/warning,
  completed/success, cancelled/neutre ; priorités basse/neutre, moyenne/info,
  haute/warning, critique/danger. Les libellés restent textuels.
- Formulaire avec champs obligatoires identifiés, erreurs contextualisées reliées
  aux champs par aria-describedby/aria-invalid et aide à l'évaluation humaine de
  la priorité. Les limites et le corps API ne changent pas.
- Confirmation organisée en grille : titre, équipement, recommandation source,
  type, priorité, état initial, description et date prévue. Les actions Modifier,
  Annuler et Confirmer restent explicites ; la double soumission et le reçu API
  strict restent protégés. La notification Nebular de succès n'est pas dupliquée.
- Dates françaises UTC avec secondes et fractions conservées grâce au helper
  de précision déjà utilisé par Measurements. Aucune conversion par DatePipe
  qui tronquerait les microsecondes. Les dates naïves historiques restent indiquées
  « fuseau non fourni », sans leur attribuer UTC. Sur le détail Maintenance,
  les chaînes ISO exactes sont accessibles dans des details fermés par défaut.
- Avertissement synthétique structuré avec icône, texte explicite et contraste
  sémantique. Aucun diagnostic physique réel n'est inventé.
- Historique en tableau : référence, titre, date lisible, provenance et action
  Consulter séparés ; pagination conservée. Les fixtures 1900004101 à 1900004105
  sont identifiées « Synthétique · qualification PostgreSQL » à partir de leur
  véritable identifiant de source, pas à partir du seul numéro. L'identifiant
  exact reste consultable. Aucun appel supplémentaire par ligne.
- Les statuts de décision et références d'intervention ne sont pas ajoutés au
  tableau : ils ne figurent pas dans son contrat actuel. Aucun statut n'est deviné
  et aucun appel N+1 n'est ajouté pour les obtenir.
- Cartes et formulaires sur une colonne aux écrans étroits ; actions repliables,
  textes longs sécables et tableau dans un conteneur de défilement local. Focus
  clavier, titres, labels, légende de tableau et messages accessibles conservés.

Les cartes Nebular, icônes locales, UserIdentityPipe, PageHeader, états de chargement
et d'erreur, mixins d'actions et tokens existants sont réutilisés. Aucun changement
du Shell, des styles globaux, de TLS ou des autres modules métier.

### Origine de l'intervention : adaptation minimale en lecture seule

Le contrat Maintenance ne fournissait pas de lien R102. La réponse professionnelle
**GET `/api/v1/maintenance/{id}`** peut désormais contenir `r102_origin` :

```json
{
  "recommendation_id": 4,
  "company_id": 2,
  "site_id": 3,
  "equipment_id": 4,
  "source_synthetic": true
}
```

Cet objet n'est ajouté qu'après le contrôle Maintenance existant `assets:read`,
une nouvelle vérification fraîche des droits de lecture R102 (assets, measurements,
predictions) et une requête bornée joignant le lien immuable, la recommandation,
l'intervention, l'équipement et son site dans la même entreprise. Un lecteur sans
les droits R102 conserve le détail Maintenance, sans ce champ. Une lecture
autorisée sans lien retourne null. La liste Maintenance reste inchangée.

Le client vérifie strictement clés, identifiants, booléen et équipement de l'origine.
Il n'affiche la section « Origine de l’intervention » qu'avec un objet confirmé.
Le bouton retourne vers `/predictions` avec entreprise/site/équipement issus de
l'API et `r102_id` pour ouvrir exactement la recommandation source. Cette référence
est validée avant appel et reste soumise au périmètre serveur. Aucun nouveau droit,
schéma PostgreSQL, migration ou endpoint d'écriture.

### Vérifications de cette phase

- **16 tests backend ciblés réussis** : nouvelle projection SQL d'origine en
  lecture seule, refus hors entreprise, contrôle supplémentaire des permissions,
  absence d'exposition sans droit R102 et régressions des lectures professionnelles.
  Les avertissements datetime.utcnow des modèles existants restent inchangés.
- **342 tests Angular distincts réussis** dans les cinq fichiers concernés.
  Après un premier passage 341/342, l'heure attendue dans le test de date sans
  fuseau a été corrigée pour correspondre à sa fixture ; les 69 tests du détail
  Maintenance ont ensuite tous réussi. Les autres quatre fichiers étaient verts.
- Couverture : formulaire/relecture/double soumission, erreurs et provenance,
  badges et états métier existants, précision des dates, origine absente/null/
  confirmée/invalide, navigation au détail source, référence d'URL invalide,
  historique structuré sans appels par ligne, pagination et refus d'accès.
- Vérification **PostgreSQL DEV en lecture seule** : #8 est planned, son origine
  est #4/entreprise 2/site 3/équipement 4, synthétique ; une demande d'origine dans
  une autre entreprise ne trouve rien. Aucune donnée de qualification supprimée.
- Factories du backend courant et du retour arrière préparées avec succès.
- Aucun test global, aucune nouvelle qualification en écriture ni reprise des
  13 anciens tests d'intégration SQLite.

### Build, publication et conservation

Un seul build applicatif `local-auth` réussi dans
`frontend/dist/r102-4-a-ui-candidate/browser`, **main-4QJPEQ5R.js**.
Les 441 empreintes source/configuration et 76 empreintes d'artefacts sont conservées
dans `frontend/dist/r102-4-a-ui-activation/plan.json`, hors Git.

Une copie du build R102.4-A précédent et des sources backend non commitées a été
préservée **avant édition** dans
`D:/integration/industrial-predict/development/r102-4-a-ui-20261208T070629Z/`.
Le lanceur `serve-rollback.py` de ce répertoire permet de retrouver le backend
R102.4-A fonctionnel ; `previous-browser` contient son Angular. Ne pas utiliser
un retour à HEAD qui omettrait les sources R102.4-A non commitées.

Le backend a été redémarré uniquement pour l'adaptation de lecture, via le même
lanceur, les mêmes paramètres et le même environnement DEV. Nouveau lanceur
**29712**, processus écoutant sur 4443 **1132**. Les journaux privés stdout/stderr
sont vides au contrôle de démarrage. Aucun changement de configuration serveur.

Le candidat est publié dans le répertoire servi existant, ressources puis index,
sans suppression des anciens bundles. Le retour applicatif reste possible sans
migration ni restauration PostgreSQL.

Contrôles après publication : **76 ressources récupérées en HTTPS**, statut 200,
SHA-256 identique au candidat et MIME CSS/JavaScript correct. Health, les deux
readiness, les pages de connexion entreprise/plateforme, le parcours Predictions
et `/maintenance/8?company_id=2` retournent 200. Sans session, les endpoints AUTH,
ADMIN, RBAC, Maintenance #8, historique/suivi/lien R102 #4 retournent 401.
Ces réponses confirment le service et la protection des endpoints ; les pages
SPA 200 ne constituent pas une validation navigateur authentifiée.

Les empreintes PostgreSQL finales correspondent exactement au relevé préalable :
données industrielles, recommandations/instantanés/suivis/événements, interventions
dont #8, appartenances et permissions, audit ADMIN. Le lien #4 → #8 est conservé.
Les trois révisions Alembic sont inchangées, ainsi que les empreintes TLS et de
configuration. Toutes les opérations PostgreSQL de cette phase étaient en lecture
seule. Les sources correspondent toujours aux empreintes du build publié.

État Git final : `codex/r102-4-a`, **42 fichiers** concernés au total avec R102.4-A
et sa finalisation UI, sans consolidation. `git diff --check` conforme ; aucun
espace terminal dans les nouveaux fichiers. Les builds, preuves, sauvegardes et
journaux restent hors des fichiers à versionner.

### Parcours de recette visuelle initiale, désormais validée

Se connecter professionnellement avec **admin@entreprise2.com**, puis ouvrir :

- `https://127.0.0.1:4443/maintenance/8?company_id=2` : badges, sections, dates
  lisibles et valeurs sources dépliables ; origine R102 #4 et provenance synthétique.
- Cliquer « Consulter la recommandation #4 » : ouverture du bon détail et de la
  carte liée à #8, avec créateur, date, statut et bouton de consultation.
- Vérifier le tableau d'historique, ses identifiants de provenance, la pagination
  et l'affichage sur écran étroit. Les grandes références de qualification doivent
  rester explicitement synthétiques ; ne supprimer aucune fixture.
- La recommandation synthétique **1900004102**, encore non liée lors de cette
  livraison initiale, a ensuite servi à la recette humaine complète : l'utilisateur
  a créé l'intervention **#9 le 08/12/2026**. Elle ne doit plus être présentée comme
  un cas disponible pour une nouvelle création. #4 reste liée à #8.

La validation visuelle a ensuite été confirmée par l'utilisateur (voir la section
suivante). Aucun Computer Use, modification automatisée de #1/#4/#8, développement
R102.4-B ou consolidation Git.

### Fichiers spécifiques à la finalisation UI

- `frontend/src/app/features/maintenance/components/maintenance-badge.component.{ts,scss}`.
- `maintenance/models/maintenance.model.ts`, `maintenance/data-access/maintenance-api.service.{ts,spec.ts}`.
- `maintenance/pages/maintenance-detail/maintenance-detail.component.{ts,html,scss,spec.ts}`.
- `predictions/components/p101-analysis/r102-intervention.component.{ts,html,scss,spec.ts}`.
- `predictions/components/p101-analysis/r102-history.component.{ts,html,scss,spec.ts}`.
- Backend : `backend/app/api/routes/professional_business.py` et
  `backend/app/services/r102_intervention.py` (lecture uniquement).
- `tests/core/test_r102_maintenance_origin.py` et ce rapport.

Les chemins abrégés maintenance/predictions ci-dessus sont sous
`frontend/src/app/features/`. Les modifications R102.4-A préexistantes restent
intégralement présentes sur `codex/r102-4-a`, sans commit, merge ou push.

## R102.4-A-UI-FINAL — Quatre corrections ergonomiques, 8 décembre 2026

### Validation humaine acquise et intervention #9

L'utilisateur confirme la recette fonctionnelle **et visuelle** de la publication
UI précédente : historique harmonisé, carte Intervention, fiche Maintenance,
navigation bidirectionnelle, formulaire et confirmation. Le lien **#4 → #8** est
validé. Il confirme également la création manuelle de l'intervention synthétique
**#9 le 08/12/2026**, depuis la recommandation **#1900004102**, après l'amélioration
UI. Cette recommandation n'est donc plus un exemple non lié à réutiliser pour une
création. Ce constat est consigné d'après la validation humaine, sans requête SQL
de requalification dans la présente phase.

### Corrections limitées au parcours Angular

1. **Preuves P101 structurées.** Six informations lisibles : mesure cible et unité,
   moyenne de référence, écart absolu, seuil statistique, nombre de références,
   résultat de détection. La valeur cible provient seulement de
   `recommendation.evidence.p101_details.target`, avec vérification de l'identifiant
   et du périmètre lorsqu'il est fourni. Elle n'est jamais déduite de moyenne ±
   écart. L'unité est celle explicitement fournie dans ce détail ; sinon elle est
   signalée non disponible. Les statistiques viennent de l'instantané COMPUTED,
   le nombre de références de sa liste d'identifiants, et l'alerte du booléen
   `is_alert`. Aucun calcul statistique, seuil supplémentaire ou interprétation
   comme prédiction de panne. Les nombres sont affichés sans arrondi ajouté.
   Une donnée absente/invalide est indiquée « Non disponible », sans remplacement.
2. **JSON et provenance.** L'instantané P101 complet, y compris les champs
   techniques et preuves R102, reste intégralement disponible dans « Détails
   techniques P101 », fermé par défaut. La provenance affiche sa nature déclarée :
   synthétique de recette, éventuellement qualification PostgreSQL selon la source,
   ou déclarée non synthétique, sans présumer une acquisition physique ni une
   authenticité attestée. L'objet de provenance complet (identifiants, déclaration,
   preuves, empreintes, révision nullable) est conservé dans son propre volet
   technique fermé. Les objets source ne sont ni modifiés ni filtrés ; seul leur
   affichage JSON est indenté. Les blocs reprennent les cartes, grilles et tokens
   déjà utilisés, sans nouveau design system.
3. **Historique responsive.** Les cellules d'identifiant et les actions Consulter
   restent non sécables (`white-space: nowrap`, césure normale). La largeur du
   bouton suit son contenu. Le débordement éventuel reste dans la région de
   tableau défilante, accessible au clavier et dotée d'un libellé/focus visible.
   Les textes longs de provenance continuent de pouvoir se replier ; la pagination
   et la navigation restent inchangées. Les cartes de preuves passent sur une
   colonne à écran étroit.
4. **Message exact.** La note d'historique de traitement indique désormais :
   « Dates affichées dans votre fuseau horaire. Les décisions de suivi ne créent
   pas automatiquement d’intervention. » L'introduction de l'historique des
   recommandations a également été corrigée. Les autres occurrences concernées
   ont été vérifiées ; les messages d'état vide et les limites stockées évoquant
   l'absence de création *automatique* ne sont pas contradictoires et sont conservés.

### Tests ciblés et limites de validation

**39 tests Angular réussis**, uniquement dans
`r102-history.component.spec.ts` et `r102-tracking.component.spec.ts`.
Ils vérifient notamment :

- fidélité des valeurs 65 °C, 40 °C, 25 °C, 4.47213595499958 °C et des dix références
  dans une fixture de contrat, sans arrondi ni reconstruction de cible ;
- cible absente ou incohérente, unité absente, zéro valide, résultat indisponible
  et utilisation de l'alerte reçue plutôt que d'une comparaison recalculée ;
- JSON P101 et provenance restitués intégralement, objets source inchangés après
  dépliage, volets initialement fermés et absence d'appel supplémentaire ;
- distinction synthétique/non synthétique déclarée, qualification par identifiant
  de source et absence de certification inventée ;
- style calculé non sécable des références longues et boutons, région de tableau
  focalisable au clavier, pagination/navigation existantes et formulation corrigée
  avec conservation de la mention du fuseau.

La grille et les règles de repli ont été vérifiées dans le SCSS local. Ces contrôles
DOM/styles ne remplacent pas l'observation réelle des largeurs de viewport : la
dernière vérification visuelle responsive est laissée à l'utilisateur. Aucun
Computer Use ni prévisualisation indépendante. Aucun test backend ou suite globale
relancé, puisque seules les vues Angular ont changé.

### Build et publication Angular seule

Un seul build `local-auth` réussi, candidat :
`frontend/dist/r102-4-a-ui-final-candidate/browser`, **main-AYCJCB5C.js**.
Le build précédemment servi est sauvegardé dans
`D:/integration/industrial-predict/development/r102-4-a-ui-final-20261208T100540Z/previous-browser`.
Les anciens bundles sont conservés et la publication remplace l'index après copie
des ressources. Un retour consiste à republier cette copie, sans toucher au backend.

Vérifications après publication : **76 ressources HTTPS** récupérées avec statut
200 et SHA-256 identique au candidat ; MIME CSS/JavaScript correct. Les 441
empreintes sources/configuration sont conservées avec le plan de publication.
Health, les readiness professionnelle et plateforme, le parcours Predictions et
les pages SPA `/maintenance/8` et `/maintenance/9` répondent 200. Sans session,
les API Maintenance #8/#9 et les recommandations #4/#1900004102 répondent 401.
Ces contrôles ne prétendent pas valider une session navigateur authentifiée.

Le processus FastAPI existant **PID 1132** est conservé : aucun redémarrage,
changement backend, API, modèle ou migration. Les empreintes backend sont
contrôlées ; TLS, configuration et permissions restent inchangés. **Aucune
connexion SQL ni écriture PostgreSQL n'a été effectuée dans cette phase.**
Les recommandations #1, #4, #1900004102, les interventions #8/#9 et les fixtures de
qualification ne font l'objet d'aucune mutation ou suppression.

Preuves et empreintes de publication sous
`frontend/dist/r102-4-a-ui-final-activation/`, ignoré par Git. Aucun commit, merge,
push ou début de R102.4-B.

### Fichiers de cette phase

- `frontend/src/app/features/predictions/components/p101-analysis/r102-history.component.ts`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-history.component.html`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-history.component.scss`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-history.component.spec.ts`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.html`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.spec.ts`
- Ce rapport.

### Dernière vérification humaine

Depuis la connexion professionnelle, ouvrir #4 ou #1900004102 dans l'historique de
l'équipement 4. Vérifier les preuves et la provenance métier, puis ouvrir/fermer
leurs détails techniques. Sur écran étroit, contrôler que #1900004102 et Consulter
restent entiers, avec défilement limité au tableau si nécessaire. Contrôler la
nouvelle note de suivi, la consultation de #8/#9 et la navigation de retour.
Ne créer, modifier ou supprimer aucune nouvelle donnée pour cette dernière recette.

## Consolidation finale R102.4-A — 8 décembre 2026

### Résultats retenus sans addition de suites

| Phase | Validation acquise |
| --- | --- |
| Métier Angular | 99 tests ciblés réussis |
| PostgreSQL réel | 15 contrôles réussis, dont concurrence avec premier gagnant réellement commité et refus du second ; une seule intervention et un seul lien |
| UI/UX Angular | 342 tests distincts ciblés réussis |
| Adaptations backend en lecture seule | 16 tests ciblés réussis |
| Corrections ergonomiques finales | 39 tests Angular ciblés réussis |
| Build servi final | 76 ressources vérifiées en HTTPS, avec comparaison SHA-256 |

Ces passages ne sont **pas additionnés** : les périmètres de tests se recouvrent.
Les autres validations métier/routage et les étapes de résolution sont conservées
dans les sections historiques. Aucun nouveau test ni build n'est lancé pour
consolider les sources validées.

La validation humaine couvre le parcours complet de création et de consultation,
la persistance, la navigation bidirectionnelle et les principales améliorations
graphiques : **#8 liée à #4**, puis **#9 créée manuellement le 08/12/2026 depuis
#1900004102**. Les dernières corrections preuves/provenance/retours à la ligne/
message sont qualifiées automatiquement. Une observation visuelle de toutes ces
corrections ou de tous les viewports n'est pas déclarée effectuée.

### Vérifications de consolidation

Branche `codex/r102-4-a`, base `11319076c26d54d848c850e26990c009bf73117d`.
Périmètre relu : métier R102.4-A, migration, transport et validateurs, composants
Angular et leurs tests, lecture bornée de l'origine et documentation. Le rendu
Alembic hors ligne correspond au fichier SQL de revue, avec parent
`r102_0003_decisions` ; aucune migration ni opération PostgreSQL rejouée.
Les sources frontend et backend correspondent aux empreintes du candidat DEV.

Les fichiers à publier excluent dist, node_modules, environnements locaux,
archives, journaux, sauvegardes, fichiers temporaires et certificats/clefs privés.
Le scan des marqueurs de clés et jetons connus n'a rien détecté dans le périmètre.
Les fixtures versionnées sont synthétiques ; les jetons de test sont générés en
mémoire et les scripts/preuves opérationnels restent ignorés par Git. Les chemins
de sauvegarde et empreintes documentés ne contiennent pas de secret.

Les deux commits fonctionnels sont :

- `ebc49710c815afc75615723e08648a2ba2220c9c` — métier, migration et contrats.
- `e516656ab41c632d9f8d0476ff0ba2cfc0f07262` — présentation Angular et origine
  Maintenance en lecture seule.

Ils sont suivis du commit de documentation/validations. Une ligne vide finale du
SQL de revue a été retirée pour satisfaire `git diff --check`, sans changement
d'instructions SQL et sans nouvelle migration. L'intégration
dans main est limitée à une avance rapide après contrôle de son alignement local
et distant ; publication sans force-push. Les hashes définitifs et la confirmation
de publication figurent dans le compte rendu de livraison. La branche de travail
et le worktree ADMIN sont conservés.

### Limites maintenues, sans chantier supplémentaire

- Sauvegarde PostgreSQL vérifiée par catalogue et lecture intégrale ; **restauration
  effective non testée**.
- Qualification de concurrence R102.4-A réellement exécutée en SQL, avec sessions
  temporaires de qualification ; **concurrence HTTP authentifiée non qualifiée**.
- Privilèges DML généraux Maintenance historiques constatés et inchangés ; le
  nouveau parcours emploie son writer borné, sans élargissement de ces ACL.
- **12 attentes anciennes de routage en échec** : comparaison déjà réalisée sur
  97de87b et la livraison R102.3-B/identités, avec douze échecs identiques. Elles
  ne sont ni déclarées réussies ni relancées ici. Voir
  [qualification comparative](user-identity-01.md#qualification-finale-des-12-attentes-de-routage).
- **13 anciens tests d'intégration SQLite bloqués**, conservés hors périmètre.
- Révocation stricte Schannel non satisfaite ; confiance locale et vérifications
  HTTPS ne valent pas preuve de cette révocation stricte.
- Un seul manifeste P101 actif ; cible historique #29 non réanalysable dans le
  manifeste actuel. Données synthétiques de qualification conservées.
- Dernière inspection visuelle des corrections finales non revendiquée ; tests
  DOM/styles et source ne prouvent pas le rendu de tous les viewports.
- Simplification du démarrage/arrêt DEV reportée ; aucune exécution/clôture
  d'intervention et aucun développement R102.4-B.

La consolidation conserve **PID 1132**, **main-AYCJCB5C.js**, les données et liens
existants, les permissions, TLS et la configuration. Aucun redémarrage, rebuild,
publication Angular ou accès SQL n'est effectué pendant cette clôture. Seule la
disponibilité HTTPS est vérifiée en lecture. Statut courant et architecture :
[project-status](project-status.md), [architecture](architecture.md),
[frontend](frontend-architecture.md), [roadmap](roadmap.md).
