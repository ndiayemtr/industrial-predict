# R102.3-A — Prise en charge d'une recommandation

5 décembre 2026. Base : `main`, `050a44480132f090e5cff36011681cf1ab03afe9`.
Livraison développée sur `codex/r102-3-a`, activée dans DEV et validée
fonctionnellement et visuellement par l'utilisateur avant consolidation finale.
Voir les comptes rendus d'activation et de validation en fin de document. Les sections de
préparation ci-dessous conservent l'état de la mission d'implémentation antérieure.
Les mentions de recette en attente décrivent les étapes historiques.

## Comportement métier

Une recommandation R102.2 enregistrée sans ligne de suivi est logiquement
`PENDING`, version 0, responsable/date absents et historique vide. Sa consultation
ne crée aucun suivi ni événement et ne fait aucun commit métier. La lecture
s'arrête dès l'absence de suivi constatée, pour ne pas mélanger deux vues autour
d'un commit concurrent en isolation READ COMMITTED.

Seule l'action `TAKE_OWNERSHIP` est disponible : `PENDING → UNDER_REVIEW`,
version 0 → 1. Le responsable est l'utilisateur authentifié, relu par le runtime
dans la transaction. Aucun identifiant de responsable, horodatage ou statut cible
client n'est accepté. La commande ne crée aucune intervention. `ACTION_REQUIRED`,
`REJECTED`, les décisions R102.3-B et la transformation R102.4 sont hors périmètre.

## Modèles, stockage et garanties

- `R102Tracking` / `r102_recommendation_tracking` : recommendation_id (PK/FK
  RESTRICT), company_id, equipment_id, status, version, owner_user_id, taken_at.
- `R102Event` / `r102_recommendation_events` : id, recommendation_id (FK RESTRICT),
  action, from_status, to_status, version, actor_user_id, occurred_at.
- Unicité du suivi par recommandation et de l'événement par recommandation/version.
  Le suivi physique est limité à UNDER_REVIEW/version 1 ; PENDING reste implicite.
- INSERT du suivi avec `ON CONFLICT (recommendation_id) DO NOTHING RETURNING` :
  seul le gagnant peut insérer son événement. Le perdant retourne 409, sans
  remplacer le responsable. Une version attendue différente de 0 donne aussi 409.
- Suivi, événement et revalidation de session/grants utilisent la même transaction.
  La projection de réponse est validée avant commit ; aucun succès n'est retourné
  si le commit échoue. Le contexte existant annule les écritures non confirmées.
- Un constraint trigger différé exige à COMMIT l'événement correspondant au suivi,
  avec même version, acteur et date, et le rattachement exact à la recommandation.
  Un trigger d'insertion impose la réciprocité de l'événement. CHECK/FK/UNIQUE
  complètent les contrôles applicatifs.
- Le trigger d'immutabilité existant est réutilisé sur les deux nouvelles tables.
  Le rôle applicatif reçoit SELECT/INSERT et l'usage de la seule nouvelle séquence,
  aucun UPDATE/DELETE. Les fonctions sont à search_path fixe et non exécutables
  par PUBLIC. L'évolution vers les décisions finales demandera une migration
  distincte ; elle n'est pas anticipée dans cette mission.
- Aucun UPDATE, DELETE, ALTER ou remplissage de `r102_recommendations`. Le service
  n'en lit que les identifiants pour vérifier le périmètre. L'instantané #1 n'est
  pas modifié ; aucune donnée DEV n'est utilisée comme fixture de test.

Les garanties SQL ci-dessus sont préparées et examinées hors ligne. Elles ne
sont PAS déclarées qualifiées sur PostgreSQL réel dans cette mission.

## API et autorisations

Base : `/api/v1/equipments/{equipment_id}/r102-recommendations/{record_id}/tracking`.

- `GET` : état et événements chronologiques, HTTP 200. Permission de lecture R102.2
  conservée : predictions:read + assets:read + measurements:read.
- `POST` : corps exact `{ "action": "TAKE_OWNERSHIP", "expected_version": 0 }` ;
  même représentation en HTTP 200 après commit confirmé. Il exige les droits de
  lecture et maintenance:write. Il ne recalcule pas P101 et n'exige pas le droit
  predictions:analyze pour traiter un instantané déjà enregistré.
- Réponse : recommendation_id, company_id, equipment_id, status, version,
  owner_user_id nullable, taken_at UTC nullable, events. Chaque événement contient
  id, recommendation_id, action, from_status, to_status, version, actor_user_id,
  occurred_at UTC. En A, la liste contient zéro ou un événement.
- 401 sans session valide ; 403 hors droits/périmètre ; 404 recommandation absente
  du périmètre autorisé ; 409 version obsolète ou prise en charge déjà effectuée ;
  422 commande invalide ; 503 stockage indisponible ou résultat incohérent.

Le montage existant réutilise bearer professionnel, X-Company-ID, Origin,
Sec-Fetch-Site, interdiction des paramètres supplémentaires et contrôles de
session au commit. Les routes sont montées dans le routeur R102 existant ; la
surface locale autorise uniquement les deux chemins/méthodes nécessaires. Le
montage spécifique ADMIN et la séparation entreprise/plateforme sont conservés.
Aucune règle RBAC ni permission attribuée n'est modifiée.

## Migration préparée, NON APPLIQUÉE

Révision `r102_0002_tracking`, parent `r102_0001`, même environnement Alembic R102
et même table `public.r102_alembic_version`. Les versions principales AUTH/RBAC et
ADMIN restent indépendantes. La migration crée les deux tables et leurs seuls
objets/privilèges associés ; elle ne modifie aucune ancienne table métier.
Le downgrade automatique est refusé pour préserver l'historique.

SQL de revue : `backend/r102_migrations/r102_0002_tracking.review.sql`. Son rendu
est reproductible hors ligne, sans connexion SQL :

```powershell
& backend/.venv/Scripts/python.exe -B infra/development/r102_tracking_migrate.py --sql
```

Ce nouveau lanceur ne propose PAS d'option apply. Le lanceur R102.2 historique
reste limité à r102_0001 : aucune ancienne commande n'applique implicitement le
nouveau head. L'exécution Alembic en ligne devra être autorisée séparément.

## Angular, styles et états

`R102TrackingComponent` est inséré dans le détail existant de `R102HistoryComponent`,
sans changer les preuves, limites, provenance ou instantané. Il affiche le statut,
le responsable par identifiant utilisateur, la date locale avec datetime UTC,
la version et la chronologie des événements. Les noms/e-mails ne sont pas inventés.

Les services professionnels existants portent le transport, les droits et la
validation du contrat. Le parseur refuse les périmètres étrangers, les états
incohérents, les champs supplémentaires et un événement ne correspondant pas au
responsable/date. Une réponse de prise en charge ne peut confirmer un autre acteur
que celui du profil professionnel courant. Les générations de session et
d'entreprise empêchent les réponses tardives d'alimenter le mauvais détail.

Le bouton n'apparaît qu'en PENDING avec les droits requis. Il est désactivé en
requête. Le résultat serveur validé actualise état, responsable et historique.
Un 409 déclenche uniquement un GET d'actualisation, sans nouveau POST ni faux
succès. Une erreur ambiguë retire l'état périmé et demande un rechargement avant
nouvelle action. Chargement, historique vide, erreurs, succès et lecture seule
sont distingués. Aucun bouton de décision finale ou d'intervention.

Le SCSS est limité au nouveau composant et reprend les tokens existants, le mixin
`navigation-action`, les badges des écrans Collaborateurs/ADMIN et les conventions
du panneau P101/R102. Composants communs LoadingState, EmptyState et Icon, sans
nouvelle bibliothèque ni couleur codée en dur. Bordures, espacements et hiérarchie
sont alignés sur le détail existant. Focus clavier, disabled/loading et boutons
hover/active sont prévus. Grille sur une colonne à 40rem, boutons pleine largeur à
30rem, retours à la ligne et aucun tableau susceptible de déborder. Le CSS global
compilé est identique au build ADMIN-UI-01 validé ; aucune surcharge globale,
modification du Shell ou refonte d'un autre module.

Compilation SCSS et tests DOM réussis. Le rendu responsive réel, la console et la
recette visuelle ne sont pas déclarés validés ; aucun Computer Use n'est utilisé.

## Tests ciblés exécutés

Backend : **84 cas distincts réussis**. Campagne initiale de 82 tests dans les cinq
fichiers ci-dessous, puis recontrôle de 45 tests dans les deux fichiers ajustés
(suivi métier et montage ADMIN, dont deux nouveaux cas) après correction de la
lecture PENDING concurrente et alignement des CHECK des modèles sur la migration.

```powershell
$env:PYTHONPATH='backend;tests;infra/development'
& backend/.venv/Scripts/python.exe -B -m pytest tests/p101_integration/test_r102_tracking.py tests/b2b_runtime/test_r102_tracking_routes.py tests/b2b_runtime/test_r102_routes.py tests/p101_integration/test_r102_history.py tests/b2b_runtime/test_platform_routing.py -q
# Recontrôle après les derniers ajustements :
& backend/.venv/Scripts/python.exe -B -m pytest tests/p101_integration/test_r102_tracking.py tests/b2b_runtime/test_platform_routing.py -q
```

Couverture : PENDING sans insertion, transition/événement, acteur serveur,
lecture seule, chaque droit requis, périmètres et absence, doublon/perdant de
l'unicité simulé, versions obsolètes, refus du client imposant une identité ou une
décision finale, rollback simulé à l'échec d'événement/commit, projection invalide,
DDL et immutabilité préparés, vrais montages FastAPI AUTH/ADMIN/RBAC/P101/R102.
Les transactions de service et la concurrence sont testées avec des doubles,
pas avec des connexions PostgreSQL réelles. Aucun accès SQL DEV direct.

Angular : **95 tests réussis**, quatre fichiers : local-auth.spec.ts,
r102-tracking.model.spec.ts, r102-tracking.component.spec.ts et
r102-history.component.spec.ts. Transport réel avec HttpTestingController,
bearer et périmètre, identité confirmée, version, refus de droits, réponses tardives,
conflit/503 sans expiration arbitraire, statuts et historique, action unique en vol,
rafraîchissement 409, lecture seule et non-régression du détail R102.2.

```powershell
cd frontend
npm test -- --watch=false --include=src/app/features/auth/local-auth.spec.ts --include=src/app/features/predictions/models/r102-tracking.model.spec.ts --include=src/app/features/predictions/components/p101-analysis/r102-tracking.component.spec.ts --include=src/app/features/predictions/components/p101-analysis/r102-history.component.spec.ts
```

Les 13 anciens tests SQLite ne sont pas relancés. Aucune suite globale.

## Candidat non publié et DEV préservé

Un seul build local-auth, réussi sans avertissement :

```powershell
cd frontend
npm run build -- --configuration=local-auth --output-path=dist/r102-3-a-candidate
```

74 fichiers dans `frontend/dist/r102-3-a-candidate/browser`, entrée
`main-6UIISGH4.js`. Empreintes de toutes les sources frontend, configurations et
bundles dans `frontend/dist/r102-3-a-evidence/candidate.json`, ignoré par Git.
Le candidat n'est PAS publié. Les 74 fichiers du build ADMIN-UI-01 servi restent
identiques à leur manifeste ; index HTTPS inchangé, /health 200 et listener 27580
inchangé. Aucun redémarrage, création d'environnement, bootstrap ou changement TLS.

## Autorisations restantes avant recette réelle

1. Valider les changements non committés et, séparément, leur consolidation Git.
2. Autoriser une sauvegarde PostgreSQL DEV fraîche incluant la recommandation #1,
   la vérification des révisions/rôles et la stratégie de retour arrière. Aucune
   restauration effective n'est revendiquée par les missions précédentes.
3. Autoriser l'application de la seule révision `r102_0002_tracking` après
   vérification de r102_0001 ; préserver rbac_042_permissions et admin_0001.
4. Autoriser la qualification réelle PostgreSQL : contraintes/triggers, atomicité,
   unicité/concurrence avec commits, privilèges et périmètres. Le succès des doubles
   ne qualifie pas ces garanties réelles. Préserver l'instantané #1 et utiliser
   uniquement les écritures de qualification explicitement autorisées.
5. Autoriser l'activation du backend et la publication du candidat après nouveau
   contrôle de ses empreintes. Aucun deuxième serveur ; conserver les moyens de
   retour arrière applicatif et ne pas supprimer automatiquement les historiques.
6. Recette humaine dans Angular DEV réel : détail #1 et PENDING/version 0 sans
   création automatique ; prise en charge avec maintenance:write ; responsable
   authentifié, date/événement/version 1 ; rechargement persistant ; refus d'une
   seconde prise en charge ; lecture seule et conflits ; lisibilité/focus/mobile.

Arrêt de cette mission avant toute modification PostgreSQL DEV. Ni migration,
activation, commit, fusion ni publication GitHub. Pas de blocage d'implémentation
constaté ; qualification PostgreSQL et validation visuelle restent ouvertes.

## Fichiers créés et modifiés

Créés :

```text
backend/app/models/r102_tracking.py
backend/app/schemas/r102_tracking.py
backend/app/services/r102_tracking.py
backend/r102_migrations/versions/r102_0002_tracking.py
backend/r102_migrations/r102_0002_tracking.review.sql
infra/development/r102_tracking_migrate.py
tests/p101_integration/test_r102_tracking.py
tests/b2b_runtime/test_r102_tracking_routes.py
frontend/src/app/features/predictions/models/r102-tracking.model.ts
frontend/src/app/features/predictions/models/r102-tracking.model.spec.ts
frontend/src/app/features/predictions/models/r102-tracking.fixture.ts
frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.ts
frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.html
frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.scss
frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.spec.ts
docs/r102-3-a-tracking.md
```

Modifiés :

```text
backend/app/api/routes/r102_history.py
backend/app/local_auth_runtime.py
tests/b2b_runtime/test_platform_routing.py
frontend/src/app/features/auth/professional-auth.model.ts
frontend/src/app/features/auth/professional-auth.service.ts
frontend/src/app/features/auth/fastapi-professional-auth.service.ts
frontend/src/app/features/auth/local-auth.spec.ts
frontend/src/app/features/predictions/components/p101-analysis/r102-history.component.ts
frontend/src/app/features/predictions/components/p101-analysis/r102-history.component.html
frontend/src/app/features/predictions/components/p101-analysis/r102-history.component.spec.ts
```

## Activation et qualification DEV — 5 décembre 2026

L'utilisateur autorise la sauvegarde fraîche, la seule migration
`r102_0002_tracking`, la qualification PostgreSQL, le démarrage du backend et la
publication du candidat existant. Aucune autre fonctionnalité n'est développée.
Les 26 fichiers d'implémentation correspondent aux empreintes attendues avant
l'opération ; branche et HEAD restent `codex/r102-3-a` / `050a44480132f090e5cff36011681cf1ab03afe9`.

### Sauvegarde et retour arrière

Archive privée :
`D:/integration/industrial-predict/development/r102-3-a-20261205T174349Z-backup/before-r102-3-a.dump`.
SHA-256 : `9274ce9abc918043ef118540d3e71e46c6d98704f0bb2ba0bd5a18fc6ff70657`.
Taille : 172784 octets. Snapshot REPEATABLE READ READ ONLY exporté, identité
DEV/cluster/base/rôle/TLS vérifiée avec les gardes existantes. Les 28 tables et
leurs données sont présentes dans le catalogue ; l'archive entière est relue par
pg_restore vers NUL. Le répertoire est protégé par l'ACL utilisateur existante.
Clients PostgreSQL 17.12 déjà installés. Aucune restauration effective testée,
aucune nouvelle base, aucun conteneur ni volume.

Le sous-répertoire privé `application-rollback` conserve les sources du commit
050a444 et le build précédemment servi. Sa factory a été préparée avec succès,
sans nouveau listener, avant la migration. Son lanceur `serve-rollback.py`
réutiliserait le même environnement Python, la même configuration et le même
port 4443 après arrêt du seul backend courant. Les sources non committées ne
seraient pas écrasées. Ce retour arrière n'a PAS été exécuté.
Les tables additionnelles et leurs historiques seraient conservés : aucun
downgrade/suppression automatique ni restauration globale n'est autorisé ici.

### Migration effective

Alembic existant exécuté avec une connexion migrateur vérifiée, dans une
transaction DDL, pour la seule cible r102_0002_tracking. Le SQL de revue correspond
au rendu normalisé ; SHA-256 :
`12a158914a11c68f18c00279349776c5c259e415e7a3f6f76a65c2a3fda94fcd`.

| Table de version | Avant | Après |
| --- | --- | --- |
| public.alembic_version | rbac_042_permissions | rbac_042_permissions |
| public.platform_alembic_version | admin_0001 | admin_0001 |
| public.r102_alembic_version | r102_0001 | r102_0002_tracking |

Les deux nouvelles tables, CHECK, FK, index d'unicité et triggers actifs sont
inspectés. Le trigger de complétude est différé jusqu'au commit. Les anciens
instantanés restent inchangés ; aucune ancienne migration n'est réappliquée.

### Qualification PostgreSQL réelle : 13 contrôles réussis

La qualification utilise une entreprise synthétique dédiée **1900003001**, sans
appartenance ni délégation, avec son propre site/équipement/capteur, onze mesures
synthétiques et une recommandation synthétique **1900003001**. Tous les objets
portent le libellé `SYNTHETIC TEST ONLY - R102.3-A PostgreSQL qualification`, des
codes SYNTH-R1023A-PG et la provenance `r102-3-a-pg-qualification-20261205`.
Le calcul de fixture vient du moteur P101 déterministe sur des entrées déclarées
synthétiques ; il n'est ni une acquisition physique ni une analyse HTTP passée
par le vérificateur de la recette DEV épinglée.

Ce jeu est conservé durablement, car supprimer ses instantanés/événements
affaiblirait les protections d'immutabilité. Il est inaccessible aux parcours
clients existants en l'absence de toute appartenance/délégation. Aucun compte,
grant ou session de test n'est créé. L'identifiant utilisateur 1 sert de valeur
d'acteur/auteur du harnais technique ; aucun acte utilisateur authentifié n'est
revendiqué pour ces fixtures.

Contrôles réellement exécutés :

1. Création et commit du jeu isolé, clairement identifié, sans droits accordés.
2. Refus des FK invalides : recommandation, entreprise, équipement et responsable.
3. Refus d'un état/version physique autre que UNDER_REVIEW / 1.
4. Unicité du suivi et de l'événement par version : violations rejetées.
5. Refus d'action finale ou d'acteur/date d'événement incohérents.
6. Refus UPDATE/DELETE au rôle applicatif sur snapshots, suivi et événements.
7. Triggers d'immutabilité refusant aussi UPDATE/DELETE au propriétaire SQL.
8. COMMIT réellement tenté avec suivi sans événement : refus
   R102_TRACKING_INCOMPLETE, puis absence des deux moitiés constatée depuis une
   connexion indépendante.
9. Service métier réel sur PostgreSQL : lecture PENDING et refus des versions
   obsolètes avant toute prise en charge.
10. Refus de discordance entre le périmètre fixé du harnais et l'entreprise demandée.
11. Deux exécutions concurrentes du service sur deux connexions réelles : premier
    retenu avant commit, attente du second observée dans pg_locks, premier COMMIT
    libéré et confirmé, second refusé avec R102_ALREADY_UNDER_REVIEW. Une troisième
    connexion voit UNDER_REVIEW/version 1 et **un seul événement**.
12. Relecture durable identique au résultat gagnant ; répétition/version obsolète
    refusées sans événement supplémentaire.
13. Empreintes des données et permissions préexistantes inchangées, qualification
    ADMIN/RBAC conservée, recommandation #1 intacte et toujours sans suivi.

Les tests de service utilisent un port d'admission/identité **fixé au seul jeu de
qualification**, sans token ni session applicative. Les requêtes SQL, transactions,
contraintes et commits sont réels (`Session.join_transaction_mode=control_fully`).
Cela qualifie le stockage et la concurrence métier ; ce n'est pas une recette
HTTP authentifiée ni une preuve qu'un compte réel peut accéder à l'entreprise
de qualification. Les refus HTTP 409 restent associés au mapping de route testé
précédemment ; les sondes HTTPS d'activation sont volontairement sans session.

Les erreurs attendues de contraintes sont testées sous savepoints et annulées.
Les suivis/événements temporaires hors test concurrent sont annulés. Seul le suivi
gagnant de la fixture dédiée demeure : aucun double événement. Aucune mesure
P101 existante, autorisation ou donnée de recommandation #1 n'est modifiée.

### Backend, frontend et HTTPS actifs

Backend démarré via le lanceur privé `serve-r102-3-a.py` dans le répertoire de
sauvegarde ci-dessus, avec la factory DEV existante et sa configuration inchangée.
Ancien listener 27580 remplacé par le seul listener **28912**, parent 20672,
sur `https://127.0.0.1:4443`. Journal stderr vide au contrôle final.

Le candidat `frontend/dist/r102-3-a-candidate/browser` correspond toujours aux
419 empreintes sources frontend et aux configurations existantes. Aucun rebuild,
aucune relance des suites de 84/95 tests. Ses assets sont préparés avant la
bascule ; son index est publié atomiquement après vérification du nouveau backend.
Les **74 fichiers effectivement servis en HTTPS** correspondent par SHA-256 au
candidat, notamment `main-6UIISGH4.js`. Les anciens chunks sont conservés.

| Sonde technique sans session | HTTP |
| --- | --- |
| /health | 200 |
| /api/v1/platform/readiness | 200 |
| /api/v1/auth/local/readiness | 200 |
| /api/v1/platform/profile | 401 |
| /api/v1/auth/me | 401 |
| /api/v1/professional/users/1/permissions (entreprise 2) | 401 |
| /api/v1/equipments/4/r102-recommendations/1 | 401 |
| GET /api/v1/equipments/4/r102-recommendations/1/tracking | 401 |
| POST /api/v1/equipments/4/r102-recommendations/1/tracking sans bearer | 401 |
| /connexion, /predictions, /administration/connexion | 200 (index Angular validé) |

Le POST de sonde sans bearer est refusé avant toute prise en charge. Aucun POST
authentifié n'est exécuté sur #1. Les contrôles de hash confirment les ressources
servies ; les 200 SPA ne prouvent pas une navigation authentifiée réussie.

Handshake vérifié avec la CA DEV existante : TLS 1.3 et même certificat serveur
SHA-256 DER `2F6D9137B85A330917AF75AD8AFE1BF7625443179E5C79DE291B46BBD4512041`.
Aucun certificat, magasin Windows, paramètre TLS ou configuration serveur n'est
modifié. La limitation de révocation Schannel stricte reste documentée et ouverte.

### État initial de #1 et recette humaine à effectuer

Lecture SQL READ ONLY et projection métier finale : recommandation 1, entreprise
2, équipement 4, `PENDING`, version **0**, owner_user_id **null**, taken_at **null**,
events **[]**. Aucune ligne de suivi ni d'événement pour #1. SHA-256 de sa ligne
complète, instantané inclus, identique avant/après :
`6871ca9ed61a3ebbfa6cd5a3ae5e9cfcefcb5bf27d9362a6529c8635218bc245`.

Parcours manuel :

1. Recharger `https://127.0.0.1:4443/connexion` et ouvrir une session professionnelle
   habituelle de l'utilisateur 1. Choisir l'entreprise 2.
2. Dans **Prédictions**, régler **Entreprise, site et équipement** sur entreprise
   2, site 3, équipement 4, puis descendre au panneau P101/R102 et à son
   **Historique des recommandations**. Aucun nouvel enregistrement
   P101/R102 n'est nécessaire : ouvrir la recommandation enregistrée **#1**.
3. Vérifier l'instantané synthétique existant et la section **Suivi de maintenance** :
   À traiter, version 0, responsable non attribué, date non renseignée, historique
   vide et bouton Prendre en charge.
4. Si ces préconditions correspondent, cliquer soi-même **Prendre en charge**.
   Attendre la confirmation serveur ; vérifier En cours d'analyse, responsable
   utilisateur 1, date, version 1 et un seul événement.
5. Recharger et rouvrir #1 : état conservé et bouton de seconde prise en charge
   absent. Vérifier aussi les états de lecture seule avec un compte disposant des
   droits de lecture existants, si disponible, sans lui attribuer de permission.
6. Vérifier lisibilité, clavier, mobile et console. Signaler le résultat fonctionnel
   et visuel avant toute consolidation Git ; l'agent ne les déclare pas terminés.

Les 13 anciens tests SQLite et la restauration effective des sauvegardes restent
hors qualification. Aucun blocage technique ni retour arrière exécuté. Aucun
Computer Use, nouveau conteneur/environnement, modification RBAC ou développement
R102.3-B/R102.4. Les seuls ajouts au suivi métier existant concernent les nouvelles
tables et la fixture isolée autorisées ; aucune prise en charge de #1 par l'agent.
Le code reste non committé ; aucun commit, merge ou push.

Preuves assainies ignorées par Git : `frontend/dist/r102-3-a-activation/`, notamment
preflight.json, backup-reference.json, migration.json, synthetic-fixture.json,
postgres-qualification.json, application-plan.json et final-state.json. Les
sauvegardes privées et clés ne sont pas ajoutées au dépôt.

## Consolidation finale — recettes humaines validées

L'utilisateur confirme la prise en charge réelle de la recommandation synthétique
#1 dans Angular DEV : statut **UNDER_REVIEW**, responsable **utilisateur 1**,
date affichée **05/12/2026 à 18:14**, version **1**, historique d'**un événement**.
Le fuseau de cet affichage n'est pas réinterprété par cette consolidation.
L'état est conservé après publication du nouveau build Angular ; le nouveau design
est validé humainement. Ces confirmations complètent les lectures techniques
précédentes ; aucune nouvelle recette visuelle automatisée n'est revendiquée.

Validation acquise : 84 cas backend distincts, 95 tests Angular initiaux,
13 contrôles PostgreSQL réels avec premier gagnant effectivement commité et
événement unique, puis 22 tests Angular ciblés après amélioration graphique.
Migration r102_0002_tracking appliquée, backend et frontend opérationnels.
Aucun test, build, redémarrage ou publication de build supplémentaire pendant la
consolidation. Aucune opération SQL directe, réinitialisation de #1, suppression de fixture
synthétique ou modification de permission n'est exécutée.

Les changements fonctionnels et le styling validé sont consolidés ensemble ; les
rapports finaux et le statut du projet font l'objet d'un commit documentaire
distinct. L'utilisateur autorise l'intégration fast-forward dans main lorsqu'elle
est possible et sa publication GitHub sans force-push. La branche codex/r102-3-a
et le worktree ADMIN sont conservés.

Commit fonctionnel et graphique : `06b27bb534dda76210c95d454bb2283e9016951c`,
`feat(r102): add maintenance ownership tracking and styled history`. Les sources
correspondent aux empreintes des versions testées et du build publié. Les seuls
changements de finalisation sont les deux rapports et docs/project-status.md.

### Limitations résiduelles

- Restauration effective de la sauvegarde non testée ; lecture complète d'archive
  réussie ne vaut pas restauration.
- Admission et identité simulées dans le harnais de concurrence PostgreSQL. Les
  transactions, l'attente, le commit gagnant et l'événement unique sont réels ;
  ce harnais ne constitue pas une qualification d'authentification HTTP.
- Limitation de révocation Schannel stricte inchangée malgré la confiance Chrome.
- Les 13 anciens tests SQLite restent hors périmètre.
- Présentation structurée des preuves P101 et de la provenance reportée ; les
  données de preuve et les instantanés restent conservés sans restructuration.
- Simplification du démarrage et de l'arrêt DEV reportée. Aucun nouveau mécanisme
  d'exploitation ou serveur n'est ajouté pendant cette consolidation.

Ces limites n'ouvrent aucun nouveau chantier ici. R102.3-B et R102.4 ne sont pas
commencés ; les données synthétiques de qualification restent conservées.
