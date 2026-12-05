# R102.2 — Enregistrement explicite et historique

Branche : `feature/r102-maintenance-recommendations`.
Référence initiale : `3fd0528f21076151168fb008141d42a9509867d6`.

## Architecture retenue

La table historique `maintenance_recommendations` impose une priorité non nullable
et ne porte ni auteur, ni périmètre entreprise explicite, ni clé de déduplication.
Elle est conservée sans modification. La nouvelle table `r102_recommendations`
contient les identifiants entreprise/équipement/capteur/cible, la règle et sa
version, l'indicateur synthétique, l'auteur issu de la session, la date UTC,
la clé unique de déduplication et un instantané JSON de la réponse P101/R102.
Le titre, motif, explication, actions justifiées, priorité nullable, limites,
preuves et provenance restent dans cet instantané. Les observations originales,
la politique et les limites temporelles P101 complètes sont également conservées
dans `snapshot.recommendation.evidence.p101_details`, avec les empreintes P101.

Un trigger PostgreSQL interdit UPDATE et DELETE ; le rôle applicatif reçoit
uniquement SELECT et INSERT sur cette table. Les liens vers les entités sources
utilisent RESTRICT. Aucun endpoint de modification/suppression ou de workflow
n'est créé. Aucune intervention n'est générée.

Le backend recalcule P101 avec son vérificateur de provenance existant dans une
transaction READ ONLY. Cette transaction est terminée avant d'ouvrir celle
d'écriture : le stockage de sessions prend des verrous exclusifs qui empêchent
de les imbriquer sur deux connexions. Sous les contrôles existants de session et
de périmètre, la transaction d'écriture verrouille les sources puis relit la
chaîne industrielle et l'ensemble exact des candidats P101. Toute différence de
valeur, qualité, horodatage, identifiant, rattachement ou présence de ligne
empêche l'insertion. Les autorisations sont revérifiées au commit.

La fonction SQL dédiée `r102_lock_sources(integer,integer,integer,integer)`
est SECURITY DEFINER, à search_path fixe, sans SQL dynamique, inaccessible à
PUBLIC et exécutable seulement par `ui47_app`. Elle vérifie le rattachement
entreprise/équipement/capteur/cible et prend un verrou SHARE de table sur
`public.measurements`. Ce verrou empêche aussi les insertions fantômes ; il peut
temporairement bloquer les écritures de mesures d'autres capteurs. Les timeouts
existants de la transaction sont conservés. Aucun droit UPDATE n'est ajouté sur
les mesures. L'impact et la contention réels restent à qualifier après migration.

## Contrat HTTP professionnel

Routes sous `/api/v1/equipments/{equipment_id}/r102-recommendations` :

- `POST` : corps `{analysis: AnalysisRequest, expected_business_sha256: string}`.
  Le corps n'accepte aucun objet recommendation, auteur, date ou provenance client.
  Réponse `{created: boolean, record: RecordRead}` : 201 pour une création confirmée,
  200 pour un doublon existant. L'auteur, la date et l'instantané du premier
  enregistrement restent inchangés.
- `GET ?page=1&page_size=20` : `{items, total, page, page_size, pages}`, ordre ID
  décroissant, taille maximale 100 côté API ; Angular demande 20.
- `GET /{record_id}` : détail, filtré par entreprise ET équipement autorisés.

`RecordRead` expose `id`, `company_id`, `equipment_id`, `sensor_id`,
`target_measurement_id`, `rule_id`, `rule_version`, `synthetic`, `author_user_id`,
`recorded_at` et `snapshot`. Les gardes Origin, bearer, X-Company-ID, paramètres
uniques et rattachement du runtime professionnel sont réutilisées.
401/403 conservent leur sens ; 409 indique un résultat non éligible/obsolète,
404 un détail absent, 422 une requête invalide et 503 une persistance indisponible.
Un commit incertain ne produit pas de succès : le client peut consulter
l'historique ou réessayer avec la même clé métier.

## Déduplication et obsolescence

Les résultats P101 calculés portent désormais
`recommendation.evidence.business_sha256`. Cette empreinte canonique intègre
l'asset, la cible, toutes les références et leurs valeurs/qualités/horodatages,
la politique, la provenance et les versions P101/R102. Elle exclut l'horloge
d'observation, afin qu'une nouvelle lecture identique ne crée pas de doublon.
Les empreintes `input_sha256` et `details_sha256` propres au calcul restent
conservées dans l'instantané.

La clé unique combine entreprise, équipement, capteur, cible, règle/version et
empreinte métier. `INSERT ... ON CONFLICT ON CONSTRAINT uq_r102_business DO NOTHING`
assure l'arbitrage atomique entre connexions, puis l'enregistrement existant est
relu dans le même périmètre. La vérification de la preuve attendue et la relecture
sous verrou empêchent d'enregistrer un résultat devenu incohérent.

## Permissions et Angular

Lecture : `predictions:read`, `assets:read`, `measurements:read` dans l'entreprise.
Écriture : les mêmes droits, plus `predictions:analyze` et `maintenance:write`.
La permission d'écriture est cohérente avec la garde existante
`recommendation_write_db`. Aucun rôle, plafond, grant ou politique RBAC n'est
modifié. Angular conserve sa sélection d'entreprise et ses préconditions P101.

Le composant d'historique est intégré dans l'écran P101/R102 existant. Le bouton
est conditionné aux droits, au résultat RECOMMENDED et à une empreinte valide
liée à la sélection courante. Les confirmations reposent sur les réponses HTTP
201/200 cohérentes et leurs instantanés validés, puis l'historique est actualisé.
Chargement, vide, doublon, obsolescence et erreurs sont distincts. Les réponses
tardives après changement de contexte sont écartées. L'indisponibilité de la
persistance n'efface pas l'analyse P101/R102.

## Migration préparée — NON APPLIQUÉE

Révision : `r102_0001`, environnement Alembic indépendant
`backend/r102_migrations`, table de version `public.r102_alembic_version`.
`public.alembic_version` reste à `rbac_042_permissions` : les gardes AUTH/RBAC
existantes et les anciennes migrations restent inchangées.

Le SQL à examiner est `backend/r102_migrations/r102_0001.review.sql`.
Il crée deux tables (stockage + version), un index, deux fonctions, un trigger
et les seuls privilèges SQL nécessaires sur ces nouveaux objets. Il ne crée
aucune base, aucun conteneur, aucun volume ni donnée métier.

Prérequis : autorisation humaine explicite, configuration DEV privée existante,
rôle migrateur existant, identité cluster/base/TLS contrôlée par les fonctions
existantes, révision AUTH/RBAC `rbac_042_permissions`. Le lanceur garde la
vérification d'identité et une confirmation interactive liée au hash du SQL.
Ne pas appliquer directement le fichier de revue qui ne porte pas ces gardes.

Commandes depuis la racine du dépôt (la première ne se connecte pas) :

```powershell
& backend/.venv/Scripts/python.exe infra/development/r102_migrate.py --sql
# UNIQUEMENT APRÈS AUTORISATION HUMAINE :
& backend/.venv/Scripts/python.exe infra/development/r102_migrate.py --apply --config D:/integration/industrial-predict/development/config.json
```

Le downgrade automatique est refusé pour préserver l'historique. Une éventuelle
suppression nécessite une décision séparée de rétention. Aucun de ces objets ni
privilèges n'a été installé en DEV dans cette mission.

## Tests ciblés

Backend, sans connexion SQL réelle :

```powershell
$env:PYTHONPATH='backend;tests;infra/development'
& backend/.venv/Scripts/python.exe -m pytest tests/p101_integration/test_r102_history.py tests/p101_integration/test_r102.py tests/p101_integration/test_analysis.py tests/p101_integration/test_recipe_analysis.py tests/b2b_runtime/test_professional_predictions.py tests/b2b_runtime/test_r102_routes.py -q
```

Validation effectuée en lots ciblés : 49 tests P101/assemblage existants réussis ;
30 tests d'historique/routes R102 réussis sur leur version finale. Les tests
utilisent l'évaluateur réel et des doubles de statements PostgreSQL, de sessions
et de transport ASGI. Ils vérifient les instantanés, NO_ANOMALY/UNAVAILABLE,
les doublons, les changements de sources, la provenance synthétique, les
permissions, les périmètres, la pagination, le détail, les erreurs et le DDL
généré hors ligne. Les tests Windows utilisant une boucle asyncio ont été
exécutés hors sandbox pour éviter le blocage socketpair déjà documenté.

La concurrence entre connexions PostgreSQL, les verrous, privilèges effectifs,
FK et triggers réels ne sont PAS validés : leur test requiert l'installation
autorisée de la migration. Les doubles ne constituent pas une preuve de recette
PostgreSQL. Les 13 anciens tests SQLite restent hors périmètre.

Angular : **147 tests réussis dans 5 fichiers**, sur les modèles P101/historique,
les composants P101/historique et `local-auth.spec.ts`, couvrant aussi les gardes
et le transport HTTP simulé.

```powershell
cd frontend
npm test -- --watch=false --include=src/app/features/predictions/models/p101-analysis.model.spec.ts --include=src/app/features/predictions/models/r102-history.model.spec.ts --include=src/app/features/predictions/components/p101-analysis/p101-analysis.component.spec.ts --include=src/app/features/predictions/components/p101-analysis/r102-history.component.spec.ts --include=src/app/features/auth/local-auth.spec.ts
```

## Livraison DEV

Build final `local-auth` réussi, sans alerte, après les tests ciblés :

```powershell
cd frontend
npm run build -- --configuration=local-auth --output-path=dist/r102-2-candidate
```

Sortie : `frontend/dist/r102-2-candidate` (ignorée par Git).
Le build n'est pas publié. Aucun redémarrage du FastAPI DEV, aucune migration ou
modification de configuration/base/permissions/données synthétiques n'est effectué.
L'ensemble DEV R102.1 reste en service ; l'activation R102.2 et la recette visuelle
manuelle attendent l'autorisation de migration, puis une activation coordonnée
backend/frontend compatible. Computer Use n'a pas été utilisé.

## Fichiers

- Backend : `app/services/p101_analysis.py`, `app/services/r102_recommendation.py`,
  `app/services/r102_history.py`, `app/models/r102_record.py`, `app/schemas/r102_record.py`,
  `app/api/routes/r102_history.py`, `app/api/routes/professional_predictions.py`,
  `app/local_auth_runtime.py`.
- Migration : `backend/r102_migrations/env.py`, `versions/r102_0001_history.py`,
  `r102_0001.review.sql` et `infra/development/r102_migrate.py`.
- Angular : adaptateurs/modèles/services auth, `local-auth.spec.ts`, composant P101
  parent et nouveau composant d'historique (TS/HTML/spec), modèles/fixture/spec
  d'historique et validateur `r102-recommendation.model.ts`.
- Tests backend : `tests/p101_integration/test_r102_history.py`,
  `tests/b2b_runtime/test_r102_routes.py` ; présent rapport.

Aucun commit, push ou merge effectué. Sources conservées pour revue humaine.

## R102.2-ACTIVATION — arrêt avant migration le 2 décembre 2026

La mission d'activation autorise la migration `r102_0001`, une sauvegarde,
les contrôles PostgreSQL ciblés et le déploiement, mais exclut tout changement
de permission existante. Un prérequis essentiel non satisfait impose l'arrêt.

### Vérifications préalables et sauvegarde

- Conteneur existant `industrial-predict-postgres-ui47` : running/healthy ; ports
  5434 et 4443 présents. Identité base/cluster/instance/rôle/TLS vérifiée par les
  gardes DEV existantes, sans modification de configuration.
- Révision principale : `rbac_042_permissions`. Table/version R102 absentes.
  L'environnement Alembic R102 contient exactement une révision et un seul head,
  `r102_0001`. Le SQL rendu correspond au fichier de revue ; SHA-256 :
  `27c6f35bb176b141cc629889547d611f76a850bb56bc270df7f6629bd59da2f6`.
- Le candidat Angular comporte 70 fichiers, son marqueur local-auth est conforme,
  et aucune source Angular n'est plus récente que le build. Aucun rebuild effectué.
- Sauvegarde complète créée depuis un snapshot PostgreSQL READ ONLY exporté :
  `D:/integration/industrial-predict/development/r102-2-activation-20261202-backup/before-r102-2.dump`.
  SHA-256 : `1c13d09a291f0fd4bfa447045cadb1046daa6c677ec2f9c0987f5ded683afe7e`.
  Les clients existants pg_dump/pg_restore 17.12 ont listé l'archive et relu
  l'intégralité de son contenu vers un fichier SQL privé. Aucun essai de
  restauration dans une autre base n'a été effectué, ni aucune base créée.
  Le PATH a été ajusté uniquement dans le processus de sauvegarde pour trouver
  ces exécutables installés, après un premier essai sans client dans le PATH.
  Ce premier essai n'a produit ni archive ni modification SQL ; son répertoire
  vide privé est conservé. Aucun secret de sauvegarde n'est inclus dans Git.

### Blocage de permission constaté

L'entreprise 2 est celle de l'équipement 4/capteur 5/cible 29 de la recette
synthétique approuvée. Aucune adhésion active de cette entreprise ne possède
l'ensemble des cinq permissions exigées par l'enregistrement R102.2.
Le `company_admin` actif possède les droits de lecture et d'analyse nécessaires,
mais il lui manque **`maintenance:write`**. Les deux adhésions reader actives
ne permettent pas non plus l'enregistrement. Ces constats proviennent uniquement
de lectures des grants existants et d'une évaluation de la politique ; aucune
identité/session de test, aucun compte et aucun grant n'ont été créés.

La qualification d'un enregistrement autorisé par le véritable service ne peut
donc pas être menée dans le périmètre actuel. Aucun compte de substitution,
contournement des contrôles ou écriture sous rôle migrateur présenté comme un
succès applicatif n'est utilisé. Un administrateur humain doit régler ce
prérequis via le parcours de permissions existant, ou une mission distincte
doit autoriser explicitement l'attribution du grant approprié.

### État obtenu et retour arrière

La migration n'a PAS été appliquée. Révision principale avant/après :
`rbac_042_permissions` ; révision R102 avant/après : absente. Les tables,
fonctions, contraintes et triggers R102 ne sont pas installés. Aucun test
d'insertion/concurrence/ON CONFLICT/immutabilité/verrouillage PostgreSQL R102
n'a été exécuté : aucune conclusion de qualification réelle n'en est déduite.

Le backend n'a été ni arrêté ni relancé. Le build R102.2 n'a pas été publié.
L'application DEV demeure en R102.1. Aucun retour arrière n'est nécessaire,
puisqu'aucune migration ou activation n'a eu lieu.
Les probes HTTPS finaux, avec la CA DEV et validation TLS active, donnent 200
pour `/health` et `/predictions`, 401 pour le POST P101 sans session, et 404 pour
le nouvel historique R102.2 non activé. L'index servi correspond octet pour
octet au build R102.1 publié (SHA-256
`ba1bbd67abfabb1910da6a8e511d6c8ae1a89cca842d87532d77ee1cc65cf6ab`).

Pour la reprise : la migration reste transactionnelle ; un échec avant commit
annule son DDL. Après commit, en cas d'échec de qualification, ne pas activer le
nouveau backend/frontend et conserver les nouveaux objets sans downgrade
automatique. Les sources/builds antérieurs R102.1 peuvent rester en service
avec ce schéma additionnel. Une restauration globale de la sauvegarde ne serait
envisagée qu'après décision distincte, afin de ne pas écraser une activité DEV
ultérieure. Le downgrade refusé protège l'historique éventuel.

Preuves assainies, ignorées par Git :
`frontend/dist/r102-2-activation-evidence/preflight.json`,
`candidate-manifest.json`, `permissions-precondition.json` et
`availability-unchanged.json`. Aucun des 226 tests déjà réussis ni des 13 anciens
tests SQLite n'a été relancé. Aucune modification des mesures, permissions,
configuration serveur ou données métier existantes ; aucun commit/push/merge.


## R102.2-ACTIVATION-RESUME — prérequis non provisionnable par les mécanismes existants

### Cause exacte et état relu en DEV

La cible est l'utilisateur 1, appartenance 1 de l'entreprise 2, compte et
appartenance actifs, rôle `company_admin`. Les huit permissions attribuées et
effectives sont `assets:read`, `companies:read`, `companies:update`,
`measurements:read`, `memberships:manage`, `permissions:manage`,
`predictions:analyze` et `predictions:read`. `maintenance:write` est compatible
avec le plafond du rôle, mais absent des grants : le rôle ne l'accorde pas.

`administration_decision()` dans
`backend/app/core/professional_permission_delegation.py` renvoie
`SELF_MODIFICATION` quand acteur et cible ont le même user_id. Ce refus précède
l'édition du delta. Le service `CompanyPermissionService._admit()` applique cette
décision dès la lecture de gestion ; le writer SQL installé
`rbac042_change_permissions_v1` refuse également `actor=p_target`.
Une délégation vers une autre personne exige de plus que l'acteur détienne le
droit ajouté/retiré. Aucune autre appartenance `company_admin` active n'existe
dans l'entreprise 2. Il ne s'agit donc ni d'un défaut UI ni d'un droit implicite
manquant au rôle.

### Mécanismes examinés, sans exécution de provisionnement

- API/service/writer RBAC-04.2 : interdiction d'auto-modification dans Python et
  PostgreSQL ; la fonction SQL exige une véritable session d'un autre acteur
  éligible et conserve ces contrôles même si elle est appelée par un opérateur.
- `infra/development/auth_mvp.py bootstrap` et `app.auth_mvp.provision()` : création
  uniquement, sans upsert/adoption du compte existant ; liste de grants initiaux
  limitée qui n'inclut pas `maintenance:write`, et garde de révision historique.
- `p101_recipe_plan.permissions_sql()` : opération administrative de recette
  bornée aux grants `predictions:read` et `predictions:analyze`, avec baseline
  fixé à huit droits après exécution. Ce n'est pas un mécanisme générique de
  mise à jour. Le modifier ou injecter le nouveau grant dans son SQL serait une
  nouvelle opération à faire valider, pas l'utilisation inchangée d'un outil existant.
- Les fonctions publiques installées pertinentes sont seulement
  `rbac042_bump_permission_version` et `rbac042_change_permissions_v1`. Aucun
  writer administratif hors session pour compléter un compte existant n'est installé.
- Les runners/bootstrap de qualification isolée ne sont pas des mécanismes de
  provisionnement DEV et ne sont pas réorientés vers cette base.

Conformément à la clause de la mission « Si aucun mécanisme administratif
légitime n'existe, arrêter et présenter une solution minimale pour validation
humaine », aucun SQL INSERT de grant, contournement, nouveau compte ou changement
de rôle n'est exécuté. L'autorisation donnée pour un mécanisme existant ne vaut
pas validation d'un nouvel outil administratif.

### Vérifications avant/après et absence de mutation

L'état a été relu dans une transaction REPEATABLE READ READ ONLY, avec les
vérifications d'identité DEV/TLS existantes. Grants/effectifs avant et après :
**8 → 8**, version de permissions **3 → 3**. L'objectif de neuf droits n'est pas
atteint. Aucun nouvel audit RBAC n'est ajouté, aucune session n'est révoquée ou
renouvelée par cette reprise. Le relevé comporte 65 sessions de l'utilisateur 1,
dont 17 sans revoked_at ; ce nombre ne signifie pas qu'elles sont toutes encore
valides. Les empreintes avant/après des permissions, appartenances, sessions,
audits et mesures sont identiques à l'intérieur du snapshot de vérification.
Les droits et rôles des utilisateurs 2 et 3 ne sont pas modifiés.

Révision principale : `rbac_042_permissions`, stockage/version R102 toujours
absents. La migration et sa qualification PostgreSQL ne sont pas reprises ;
aucune publication ou relance backend, aucun rebuild/test redondant, aucun
Computer Use, commit, push ou merge. La sauvegarde précédente reste conservée,
mais une sauvegarde fraîche après tout provisionnement ultérieur sera nécessaire
avant la migration ; elle ne doit pas être présentée comme un snapshot post-grant.

Preuve assainie :
`frontend/dist/r102-2-activation-evidence/rbac-resume-readonly.json` (ignorée).

### Solution minimale proposée — à valider, NON IMPLÉMENTÉE

Préparer puis qualifier une commande opérateur hors application, explicitement
réservée à cette destination DEV et à l'ajout unique de `maintenance:write` pour
user 1 / company 2 / membership 1. Elle doit :

1. Vérifier l'identité base/cluster/TLS/rôle administratif et la révision courante,
   exiger une approbation liée au plan exact, et disposer d'une sauvegarde fraîche.
2. Verrouiller l'utilisateur puis l'appartenance et les grants dans l'ordre
   existant ; exiger le compte actif, le rôle inchangé et exactement le baseline
   de huit droits ci-dessus. Refuser toute dérive plutôt que la corriger.
3. Ajouter seulement le grant approuvé dans une transaction administrative bornée,
   conserver les triggers de version et révoquer atomiquement toutes les sessions
   non révoquées de l'utilisateur 1. Ne pas changer de mot de passe, identité, rôle,
   compte, permission par défaut ou plafond RBAC.
4. Conserver un reçu administratif privé durable : opérateur/autorisation, motif,
   horodatage, plan/empreintes, droits et versions avant/après, sessions révoquées,
   preuve que les autres utilisateurs sont inchangés. Ne pas falsifier un acteur
   applicatif dans `permission_change_audit`, dont le contrat impose un acteur
   distinct de la cible ; le précédent de provisionnement P101 utilise une trace
   opérateur distincte. Le format et la durabilité du reçu doivent être validés
   avec le nouvel outil.
5. Confirmer exactement neuf droits effectifs, dont le seul ajout demandé, puis
   demander une reconnexion normale du titulaire. Rafraîchir la sauvegarde et
   reprendre ensuite la migration/qualification/activation R102.2 autorisée.

Cette proposition ne relâche aucune règle RBAC-04.2 et ne prévoit ni second
administrateur ni compte synthétique. Sa préparation et son exécution demandent
une validation humaine distincte avant toute écriture.

### Liste exhaustive des fichiers de ce lot

```text
backend/app/api/routes/professional_predictions.py
backend/app/api/routes/r102_history.py
backend/app/local_auth_runtime.py
backend/app/models/r102_record.py
backend/app/schemas/r102_record.py
backend/app/services/p101_analysis.py
backend/app/services/r102_history.py
backend/app/services/r102_recommendation.py
backend/r102_migrations/env.py
backend/r102_migrations/r102_0001.review.sql
backend/r102_migrations/versions/r102_0001_history.py
docs/r102-2-persistence-history.md
frontend/src/app/features/auth/fastapi-professional-auth.service.ts
frontend/src/app/features/auth/local-auth.spec.ts
frontend/src/app/features/auth/professional-auth.model.ts
frontend/src/app/features/auth/professional-auth.service.ts
frontend/src/app/features/predictions/components/p101-analysis/p101-analysis.component.html
frontend/src/app/features/predictions/components/p101-analysis/p101-analysis.component.ts
frontend/src/app/features/predictions/components/p101-analysis/r102-history.component.html
frontend/src/app/features/predictions/components/p101-analysis/r102-history.component.spec.ts
frontend/src/app/features/predictions/components/p101-analysis/r102-history.component.ts
frontend/src/app/features/predictions/models/r102-history.fixture.ts
frontend/src/app/features/predictions/models/r102-history.model.spec.ts
frontend/src/app/features/predictions/models/r102-history.model.ts
frontend/src/app/features/predictions/models/r102-recommendation.model.ts
infra/development/r102_migrate.py
tests/b2b_runtime/test_r102_routes.py
tests/p101_integration/test_r102_history.py
```


## Consolidation locale avant intégration ADMIN-01 — 5 décembre 2026

Les 28 fichiers R102.2 non committés ont été vérifiés, chemins et SHA-256 identiques
au manifeste antérieur avant toute actualisation documentaire. Les 27 fichiers de
code/tests/SQL restent identiques ; seul ce document est complété pour la livraison.
Ce développement est sécurisé dans un commit local distinct, explicitement
NON ENCORE VALIDÉ EN RECETTE DEV. Les 79 tests backend et 147 tests Angular rapportés
précédemment ne constituent pas une validation PostgreSQL ni une recette fonctionnelle.

Le prérequis RBAC est désormais satisfait par l'action humaine dans Angular :
maintenance:write attribué à l'administrateur 1 de l'entreprise 2 par l'administrateur
plateforme 4. Audit 2ea2e57f-add5-47e7-afb8-ba6787fab13b, version 3 vers 4,
19 sessions révoquées, reconnexion et neuf permissions effectives confirmées.
Ces données ont été vérifiées en lecture seule ; aucune permission n'est changée
par la consolidation. Le seul fichier commun aux développements est
backend/app/local_auth_runtime.py.

Le DEV actif possède admin_0001 et la révision principale rbac_042_permissions ;
r102_0001 n'est pas appliquée. La branche d'intégration doit préserver l'admission,
les routes spécifiques ADMIN avant le routeur générique, les routes R102 et la
séparation des sessions. Le build intégré sera préparé sans publication. Une
nouvelle autorisation explicite de migration et la qualification PostgreSQL R102.2
restent nécessaires avant activation. Les treize anciens tests SQLite demeurent
hors périmètre ; aucun nouvel environnement n'est créé.


Contrôle du snapshot initial : git diff --cached --check signale des espaces de fin
de ligne et une ligne vide finale déjà présents dans le SQL de revue généré
backend/r102_migrations/r102_0001.review.sql. Ils sont conservés dans le commit de
préservation afin de garder le fichier initial intact ; aucune sémantique SQL n'est
modifiée. Les contrôles d'intégration porteront sur les changements fonctionnels,
et git diff --check sera vérifié sur l'état final du répertoire de travail.

## R102.2-ACTIVATION-FINAL — 5 décembre 2026

Activation explicitement autorisée depuis le commit intégré
`66f23c491fed6538156fec91c7361a78a2323659`. Les états antérieurs « non appliqué »
et « non publié » ci-dessus décrivent les missions précédentes.

### Préconditions et sauvegarde

Les neuf grants de l'appartenance 1 / utilisateur 1 / entreprise 2 sont présents,
version 4, dont les cinq droits nécessaires à l'enregistrement. Aucun grant,
compte, bootstrap ou rôle n'est modifié pendant cette activation.

Le candidat `frontend/dist/admin-r102-integrated-candidate/browser` correspond
aux empreintes du manifeste : 411 fichiers sources Angular, trois fichiers de
configuration et 74 fichiers compilés. Aucun rebuild ni relance des suites
backend/Angular déjà validées n'est effectué.

Sauvegarde complète depuis un snapshot REPEATABLE READ READ ONLY exporté, avec
identité DEV/TLS vérifiée et répertoire privé protégé par ACL :
`D:/integration/industrial-predict/development/r102-final-20261205T115737Z-backup/before-r102-final.dump`.
SHA-256 : `179bf09227e1364a64a42a9fdd49e71a07f84d4e07f4b0f9e0d0e650cf004806`.
Archive custom de 160020 octets ; les 26 tables et leurs données sont présentes
dans le catalogue, et l'archive entière est relue par pg_restore vers NUL.
Clients existants PostgreSQL 17.12. Aucune restauration d'essai ni nouvelle base
n'est créée : la restauration effective n'est donc pas revendiquée.

### Migration et qualification PostgreSQL réelle

Seule `r102_0001` est appliquée via la configuration Alembic R102 existante,
sur le conteneur `industrial-predict-postgres-ui47`, port 5434, base DEV existante.
Le SQL rendu conserve l'empreinte de revue
`27c6f35bb176b141cc629889547d611f76a850bb56bc270df7f6629bd59da2f6`.

| Version | Avant | Après |
| --- | --- | --- |
| public.alembic_version | rbac_042_permissions | rbac_042_permissions |
| public.platform_alembic_version | admin_0001 | admin_0001 |
| public.r102_alembic_version | absente | r102_0001 |

Contraintes CHECK/FK/UNIQUE, trois index, trigger actif et fonction de verrouillage
contrôlés. Quatorze contrôles PostgreSQL ciblés réussissent :

- Politique réelle évaluée sur les grants lus : utilisateur 1 autorisé à écrire,
  utilisateurs 2/3/4 refusés ; entreprise étrangère refusée ; compte plateforme
  sans appartenance ni accès industriel implicite.
- Droits DML des mesures identiques à ceux de la sauvegarde. Le rôle ui47_app
  possède déjà SELECT/INSERT/UPDATE/DELETE sur cette table avant migration ; R102
  n'en ajoute aucun. Une première assertion de qualification supposant UPDATE
  absent a été corrigée dans le seul script temporaire, sans toucher aux droits.
- ACL R102 SELECT/INSERT seulement pour ui47_app ; absence UPDATE/DELETE/TRUNCATE ;
  fonction SECURITY DEFINER à search_path fixe, exécution limitée aux rôles prévus.
- Provenance vérifiée sur le manifeste épinglé et les véritables mesures
  synthétiques 19 à 29 ; recalcul P101 de la cible 29 : score 1, alerte thermique.
- Insertion/lecture sous rôle applicatif et validation du contrat RecordRead,
  avec instantané complet ; ON CONFLICT conserve le premier enregistrement.
- Relecture exacte des sources sous verrou ; preuve devenue incohérente refusée.
- Fonction de verrouillage refusant entreprise, équipement, capteur ou cible
  incohérents ; UPDATE/DELETE applicatifs refusés.
- Clé, éligibilité, taille JSON et clé étrangère invalide effectivement rejetées.
- Trigger d'immutabilité refusant UPDATE et DELETE même sous rôle propriétaire.
- Deux connexions concurrentes sur une même clé : attente sur l'unicité observée,
  libération après rollback du premier, insertion du second puis DO NOTHING lors
  de sa répétition ; toutes ces insertions sont annulées. Le scénario concurrent
  avec premier gagnant réellement commité n'est pas exécuté, afin de ne pas
  laisser de ligne de qualification dans l'historique immuable.
- Un véritable INSERT de mesures ne sélectionnant aucune ligne attend derrière
  le verrou SHARE ; il reprend après rollback, puis dans un second cas après
  commit du détenteur. Aucune mesure n'est écrite. Ce verrou peut bloquer les
  écritures de tous les capteurs pendant la transaction R102.
- Contrôle final : historique vide, aucun verrou SHARE résiduel et empreintes
  inchangées des mesures, appartenances, grants, versions et autorités/audits ADMIN.

Ces contrôles portent sur PostgreSQL, les fonctions métier de préparation et de
revalidation et la politique sur les grants existants. Ils ne constituent pas une
connexion authentifiée au nom d'un utilisateur : aucune session n'est usurpée ou
créée pour la qualification. Les ajustements nécessaires du script de contrôle
(encodage Celsius et projection ORM de RecordRead) ne changent aucun fichier
applicatif. Les 13 anciens tests SQLite restent hors périmètre.

### Retour arrière

La migration est transactionnelle ; aucun downgrade automatique n'est permis
après commit, pour préserver l'historique. Si la bascule applicative échoue, le
lanceur ADMIN précédent reste disponible à
`D:/integration/industrial-predict/development/admin-01-activation-20261204/serve-admin01.py`,
dans son worktree inchangé et compatible avec les objets additionnels R102.
Les builds précédent servi et précédent du répertoire principal sont sauvegardés
dans `D:/integration/industrial-predict/development/r102-final-activation-20261205T120346Z/`.
Une restauration globale ou une suppression des objets historiques exigerait une
décision distincte ; aucune n'est exécutée.

### Activation intégrée et contrôles HTTPS

Le backend du commit intégré est actif depuis le répertoire principal, via le
lanceur privé `serve-integrated.py` du répertoire de sauvegarde applicative
ci-dessus. Seul le processus précédemment identifié sur 4443 a été remplacé.
Le nouveau listener est le PID 27580 (parent 22964) ; aucun second serveur DEV
permanent n'est créé, et le journal stderr est vide au contrôle final.

Le candidat intégré existant est publié dans
`frontend/dist/industrial-predict-ui-local-auth/browser`, sans reconstruction.
Les 74 fichiers du manifeste sont relus via HTTPS et leurs SHA-256 correspondent
exactement au candidat, notamment `main-UZCEQL36.js`. Les anciens chunks sont
conservés pour les clients déjà ouverts. Trois cycles HTTP index/main/CSS
réussissent ; ils ne remplacent pas trois rechargements réels dans Chrome.

Sondes réseau avec validation de signature, dates et IP via la CA DEV existante :

| Endpoint | Résultat sans session |
| --- | --- |
| /health, /connexion, /predictions, /administration/connexion | 200 |
| /api/v1/platform/readiness, /api/v1/auth/local/readiness | 200 |
| /api/v1/platform/profile, /api/v1/platform/companies?page=1 | 401 |
| /api/v1/auth/me | 401 |
| /api/v1/professional/users/1/permissions (entreprise 2) | 401 |
| /api/v1/equipments/4 | 401 |
| POST /api/v1/equipments/4/p101-analysis | 401 |
| GET/POST /api/v1/equipments/4/r102-recommendations | 401 |
| GET /api/v1/equipments/4/r102-recommendations/1 | 401 |

Les 401 confirment la résolution des routes protégées et le refus sans session,
pas une recette authentifiée. Une sonde ASGI préalablement corrigée envoyait à
tort X-Company-ID aux routes plateforme : leur 403 attendu n'est pas un défaut
serveur. Une assertion générique sur WWW-Authenticate a aussi été retirée du
script de sonde, car les contrats existants des routes AUTH diffèrent ; aucun
intercepteur, handler ou garde applicatif n'est changé.

Une sonde native curl `-q -I --ssl-revoke-best-effort` du CSS
`styles-B5MRKVUZ.css` retourne 200, text/css, 39872 octets. La vérification
Schannel stricte de révocation reste non satisfaite, comme documenté dans
[DEV-TLS-FIX-01](dev-tls-fix-01.md). Aucun certificat, magasin ou paramètre TLS
n'est modifié. Aucun fichier backend ou frontend source n'est modifié.

La recette manuelle reste à réaliser à `https://127.0.0.1:4443/connexion` et
`https://127.0.0.1:4443/administration/connexion` : stabilité sur trois
rechargements Chrome, connexion entreprise/plateforme, analyse cible 29,
enregistrement explicite, répétition dédupliquée et consultation de l'historique.
Aucun enregistrement métier durable n'est créé par cette activation.

Preuves ignorées par Git : `frontend/dist/r102-final-activation/` contient la
référence de sauvegarde, les résultats de migration, les 14 contrôles PostgreSQL
et le manifeste de publication avec les sondes HTTP. Les sauvegardes et journaux
privés restent hors dépôt. Seuls les deux documents TLS et R102.2 sont actualisés ;
aucun commit, push ou merge supplémentaire n'est réalisé.

## CONSOLIDATION-FINAL — recettes humaines validées

Le 5 décembre 2026, l'utilisateur confirme dans Angular DEV : premier
enregistrement R102.2 réussi, recommandation synthétique #1 conservée, historique
et détail fonctionnels, prévention des doublons et persistance après rechargement.
Ces résultats sont des confirmations humaines du parcours authentifié réel.
Les mentions de recette en attente dans les sections précédentes décrivent les
étapes historiques ; elles sont remplacées par cette validation finale.

ADMIN-01 est également confirmé : connexion plateforme, attribution réelle de
maintenance:write à l'utilisateur 1 de l'entreprise 2, version 3 vers 4,
audit et révocation de 19 anciennes sessions, reconnexion et neuf permissions
effectives. ADMIN-UI-01 est validé graphiquement par l'utilisateur. Aucun grant,
session, enregistrement ou instantané n'est modifié pour cette consolidation.

Limitations conservées après la recette :

- Les 13 anciens tests d'intégration SQLite restent hors périmètre.
- La concurrence R102.2 avec première transaction réellement commitée reste non
  qualifiée ; la répétition dédupliquée validée dans Angular ne remplace pas ce test.
- Les archives ont été relues, mais leur restauration effective reste non testée.
- La vérification stricte de révocation Schannel reste non satisfaite ; la confiance
  Chrome et les succès avec tolérance de révocation ne lèvent pas cette limitation.
- La simplification du démarrage DEV reste un éventuel travail ultérieur ; les
  mécanismes de lancement actuels sont conservés sans nouveau serveur permanent.

L'utilisateur autorise deux commits distincts pour ADMIN-UI-01 et les rapports,
puis l'intégration locale de la branche validée dans main et sa publication
GitHub sans force-push. Aucun nouveau développement, test, build, redémarrage,
migration ou changement PostgreSQL/RBAC/TLS n'est effectué par la consolidation.
