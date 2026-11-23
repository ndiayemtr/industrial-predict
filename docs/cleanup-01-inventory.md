# CLEANUP-01 — Inventaire et plan de nettoyage contrôlé

Date : **22 novembre 2026, UTC**. Instantané obtenu par plusieurs lectures ; les états et comptages peuvent évoluer ensuite.

**Point d'arrêt : aucune suppression.** Le seul fichier créé est ce rapport. Aucun code existant modifié, commit/push, migration, SQL modificatif, changement de permissions, arrêt/démarrage Docker ou redémarrage applicatif. Aucun test ni build lancé. Aucune valeur de secret, identité utilisateur ou contenu de session n'est reproduit dans ce rapport.

## 1. État Git et chaîne active

- Branche : `feature/auth-b2b-identity-access`.
- HEAD : `e90eb0aa242de52292e4bf1fa6bc78d07972e21a`.
- Dernier commit : `feat(equipments): ajouter la consultation par entreprise en DEV`.
- Avant le rapport : **53 fichiers suivis modifiés et 57 fichiers non suivis**, aucun changement indexé observé. L'annexe fournit la liste intégrale.
- Plusieurs éléments AUTH-LOCAL/AUTH-PERM fonctionnels, migrations et tests restent non suivis/non commités : ils ne doivent pas être assimilés à des déchets.
- Après le rapport : 58 fichiers non suivis attendus, en l'absence d'intervention extérieure.

Chaîne active observée :

`127.0.0.1:4443` → Python **PID 33552**, parent **28324**, démarrés le **2026-11-22 à 13:02:03 UTC** → `infra/development/auth_mvp.py serve --config <profil professionnel DEV existant> --companies-update` → runtime/routes professionnels → `frontend/dist/industrial-predict-ui-local-auth/browser` → PostgreSQL DEV `127.0.0.1:5434`.

Les anciens PID 18724/23532 des rapports précédents ne sont plus le lancement courant. Aucun rechargement n'a été effectué par cet inventaire.

Un serveur Angular Node **PID 5108** écoute sur `::1:4200` ; sa commande pointe vers un autre projet et non Industrial Predict. Il est hors périmètre et doit rester intact. Aucune écoute observée sur 4201, 8000, 8001 ou 8443 lors du contrôle final. Aucun Nginx identifié. L'absence de ces écoutes ne prouve pas l'absence de consommateurs externes des anciens builds.

## 2. Méthode et limites

Lectures groupées : Git, références `rg`, tailles/métadonnées, AST des migrations ; Docker (états, image, montages, réseaux et volumes, sans export d'environnement) ; processus/ports Windows ; catalogues SQL et comptages agrégés.

Deux bases applicatives ont été inspectées, uniquement en transactions **REPEATABLE READ READ ONLY**, terminées par rollback :
- DEV : mécanisme professionnel existant, TLS et garde d'identité réutilisés.
- Source historique 5433 : client psql du conteneur déjà actif, sans lecture de mot de passe ni invite d'authentification ; cluster vérifié avant lecture des objets.

**Non inspectés en SQL** : contenu des bases de restauration, cluster de qualification sans port publié, volume P101 arrêté, instance Windows 18 et environnement OIDC privé. Aucun conteneur arrêté n'a été démarré ; aucun relais de qualification créé/lancé. Ces limites empêchent de conclure à leur inutilité.

Catégories : **CONSERVER** = nécessaire/protégé ; **SUPPRESSION PROPOSÉE** = future action soumise à approbation et revalidation ; **À INVESTIGUER** = dépendance/données incertaines, aucune suppression proposée ; **ARCHIVER** = conserver l'historique hors chemin opérationnel après revue, sans déplacement automatique ni rupture de références.

## 3. Dépôt, code et artefacts

Tailles logiques, 1 Mio = 1 048 576 octets ; hors allocation physique et données Docker.

| Ressource | Type | Utilisation actuelle | Action proposée | Risque | Justification |
| --------- | ---- | -------------------- | --------------- | ------ | ------------- |
| Tous les changements Git préexistants, y compris les fichiers AUTH-LOCAL/AUTH-PERM non suivis | Code/livrables | Fonctionnalités et sécurité validées mais non commitées | **CONSERVER** | Très élevé | Non suivi ne signifie pas jetable ; liste complète en annexe. |
| `frontend/src/app` et modules auth, companies, sites, equipments, sensors, measurements, maintenance, dashboard | Angular principal | `PREPARATION_ROUTES`, guards, shell et transport professionnels | **CONSERVER** | Très élevé | Imports/routes actifs dans `app.config.ts` et `app.routes.ts`. |
| `frontend/dist/industrial-predict-ui-local-auth` — 1,23 Mio, 65 fichiers | Build servi | Chemin explicite du lancement 4443 | **CONSERVER — PROTÉGÉ** | Critique | Retirer des chunks casserait les pages ouvertes et les navigations suivantes. |
| `package.json`, lockfile, `angular.json`, profils et scripts | Configuration frontend | Reconstruction et tests | **CONSERVER** | Élevé | Lockfile suivi et remplacements de configuration explicites. |
| `frontend/node_modules` — 245,52 Mio | Dépendances | Outils de test/build | **CONSERVER** dans ce plan | Moyen | Régénérable mais utilisé ; aucune nécessité de purge démontrée. |
| `backend/.venv` — 1 151,19 Mio | Environnement Python | Interpréteur du serveur et des noyaux Jupyter | **CONSERVER** | Critique | Dépendance de processus actifs, pas un simple cache. |
| `auth_mvp.py`, `local_auth.py`, `local_auth_runtime.py`, `application_session_store.py`, `b2b_runtime.py`, modèles, autorisation et routes professionnelles | Backend/sécurité | Sessions, isolation multi-entreprises, écritures autorisées | **CONSERVER** | Critique | Imports et callbacks du parcours actif ; aucune redondance inutile démontrée. |
| `infra/development/auth_mvp.py`, `manage.py`, contrats et tests | Lanceurs/administration | Démarrage actuel et qualification historique | **CONSERVER** | Très élevé | AUTH-MVP réutilise manage ; `inspect_runtime_rights` conserve trois appels historiques. |
| Cinq fichiers ACT-5 | Contrats/preuves protégés | Qualification et historique | **CONSERVER**, aucun déplacement | Critique | Empreintes vérifiées avant/après ; voir section 8. |
| Toutes les migrations historiques, générales, AUTH-MVP, P101 et local-demo | Reconstruction | Chaînes distinctes et ancêtres communs | **CONSERVER** | Critique | Déjà appliquée ne signifie pas supprimable ; graphes en section 5, tests de sources épinglées. |
| Plans SQL de revue/application et manifestes sous `backend/auth_mvp_migrations` et `backend/local_auth` | Preuves et contrats | Rendu/empreintes vérifiés par des tests | **CONSERVER** | Élevé | Chemins exacts utilisés par les tests ; ne pas relancer un plan appliqué ni le déplacer comme temporaire. |
| `backend/app/main.py`, CRUD historiques, `core/database.py`, Alembic historique et compose racine | Ancien assemblage | Aucun serveur correspondant observé ; services/tests/base historique encore présents | **À INVESTIGUER**, conserver en attendant | Élevé | Le runtime professionnel évite cet assemblage, mais partage ses services et dépôts ; retrait sûr non démontré. |
| `main.dev-users.ts`, `features/dev-users`, `backend/app/dev_users.py`, fixtures et tests | Démonstration dédiée | Profil distinct et tests utilisant des composants métier | **CONSERVER** | Moyen | Références explicites dans le build, tests et docs ; le mot demo ne suffit pas. |
| `infra/oidc-isolated`, profils Google/OIDC/dashboard et code Google/session commun | Parcours optionnels | Aucun serveur alternatif actif identifié ; sources référencées | **À INVESTIGUER** pour dépréciation, conserver les sources | Élevé | Risque sur identité/sessions/régression et contrats de sécurité partagés. |
| Sous-systèmes P101 et leurs tests | Modèles/prototypes/qualification | Bootstrap, API, persistance et migrations dédiées | **CONSERVER** | Élevé | Imports réels et jeux de référence ; aucune preuve de code mort. |
| `backend/artifacts/rul/rul_model.joblib` — 42 259 octets | Modèle entraîné | Chemin par défaut dans `core/config.py`, chargement `rul_model_store.py`, tests RUL | **CONSERVER** | Élevé | Référence directe démontrée ; provenance/reproductibilité du binaire non attestées. Il n'a pas été désérialisé. |
| `data`, `ml`, `notebooks` | Structure de projet | Aucun fichier observé dans ces trois arbres | **CONSERVER** comme structure | Faible | Arborescences vides, coût négligeable ; pas de gain justifiant leur suppression. |
| Fichier racine `-Recurse` | Fichier non suivi | Vide, aucune référence littérale trouvée dans code/tests/docs | **SUPPRESSION PROPOSÉE** | Faible | 0 octet ; preuve par contenu et références, pas par son seul nom. |
| `.pytest_cache` — 0,21 Mio, 5 fichiers | Cache de tests | Collecte et cache régénérables | **SUPPRESSION PROPOSÉE** | Faible | Non suivi ; distinct des rapports et reçus de preuve. |
| `frontend/.angular` — 11,22 Mio, 55 fichiers | Cache Angular/test | Généré ; distinct du build servi | **SUPPRESSION PROPOSÉE** | Faible | Régénérable ; intervenir hors compilation/test actif. |
| 42 dossiers `__pycache__` du projet, hors `.venv`/dépendances | Bytecode | Généré depuis les sources présentes ; serveur lancé avec `-B` | **SUPPRESSION PROPOSÉE** | Faible | Cibler seulement les chemins recensés, jamais une suppression récursive générale. |
| `frontend/dist/industrial-predict-ui` — 1,20 Mio | Build standard | Non servi par le processus 4443 observé | **SUPPRESSION PROPOSÉE**, artefacts seulement | Faible à moyen | Configuration production et sources conservées ; revalider l'absence d'autre consommateur. |
| `frontend/dist/industrial-predict-ui-b2b-dashboard` — 1,22 Mio | Build optionnel | Non servi actuellement | **SUPPRESSION PROPOSÉE**, artefacts seulement | Faible à moyen | Profil source existant et régénérable ; conserver fonctionnalité et tests. |
| `frontend/dist/industrial-predict-ui-dev-users` — 0,40 Mio | Build de démo | Non servi actuellement | **SUPPRESSION PROPOSÉE**, artefacts seulement | Faible à moyen | Entrée source et profil présents ; confirmer les utilisateurs de la démo avant retrait. |
| `frontend/dist/industrial-predict-ui-google-identity-test` — 1,21 Mio | Build de qualification | Aucun service correspondant observé | **SUPPRESSION PROPOSÉE**, artefacts seulement | Faible à moyen | Profil, code et tests conservés. |
| `frontend/dist/industrial-predict-ui-oidc-isolated` — 1,21 Mio | Build isolé | Référencé par un lanceur optionnel non actif | **SUPPRESSION PROPOSÉE**, artefacts seulement | Moyen | Condition : confirmer qu'aucun utilisateur du lanceur ne dépend du build existant. |
| Rapports historiques auth/UI/ML/qualification | Documentation | Preuves d'étapes ; certains textes préparatoires précèdent l'état installé | **ARCHIVER** via index historique, sans déplacement immédiat | Moyen | Préserver liens, décisions et empreintes ; ne pas les traiter comme modes opératoires courants. |
| Répertoires privés de preuves DEV/sauvegardes | Historique hors dépôt | Sauvegardes, essais et reçus | **ARCHIVER**, conservation sécurisée préalable | Très élevé | Métadonnées de répertoires seulement ; contenu et récupérabilité non requalifiés. |
| Configurations privées et TLS existants | Identité/secrets | Démarrage et qualification | **CONSERVER** | Critique | Aucune valeur copiée dans le rapport ; pas de consolidation en archive publique. |

Les cinq builds non servis représentent environ **5,25 Mio** ; les caches pytest/Angular environ **11,43 Mio**, hors bytecode. Les plus gros répertoires sont conservés : la taille seule ne justifie pas un retrait.

## 4. Inventaire Docker

### Conteneurs

| Ressource | Type | Utilisation actuelle | Action proposée | Risque | Justification |
| --------- | ---- | -------------------- | --------------- | ------ | ------------- |
| `industrial-predict-postgres-ui47` — `c7e41e0ec949` | PostgreSQL DEV, actif healthy | `127.0.0.1:5434`, backend 4443 | **CONSERVER — PROTÉGÉ** | Critique | Données, comptes, droits et historique validés. |
| `industrial-predict-postgres` — `a9dbaf5f7b09` | PostgreSQL historique, actif healthy | Port hôte 5433, publié sur toutes interfaces par Docker | **CONSERVER** | Très élevé | Base source et restauration présentes ; usage extérieur non exclu. Publication réseau à documenter, sans modification ici. |
| `industrial-predict-b2b-deploy-qual-4h3-20261114` — `3b9b223b8b94` | PostgreSQL qualification, actif | Réseau `none`, aucun port publié | **À INVESTIGUER** | Très élevé | Référencé nommément par `b2b_qualification.py` et ACT-5 ; volume et preuves potentiellement utiles. |
| `industrial-predict-p101-local-demo-postgres` — `eec9a675f7fc` | PostgreSQL P101, arrêté exit 255 | Affectation de port 55432 ; volume persistant et binds privés | **À INVESTIGUER** | Élevé | Code/fixtures/migrations présents, données non inspectées ; aucun démarrage permis pour conclure ici. |
| `oidc-tx-a62b2d3d2b104a008c01202610290001-postgres` — `00dc9dd7a2b2` | Conteneur de test, Created | StartedAt zéro ; jamais démarré ; datadir tmpfs, aucun volume persistant ; couche RW 4 096 octets | **SUPPRESSION PROPOSÉE**, avec son seul réseau dédié | Faible à moyen | Aucun PostgreSQL initialisé observé, aucune écoute effective, aucune référence à cet identifiant exact trouvée. Préfixe reproductible couvert par les tests OIDC ; conserver sources et attestation de cet inventaire. |

### Image, réseaux et volumes

Une seule image locale observée, tags `postgres:17` et `postgres:17.10`, affichée **645 MB** :

`sha256:7958605b474b3d264a969cb3a123d6aa00ad1e1fe9da8a69984dabb704d93317`

**Les cinq conteneurs utilisent cette même image. CONSERVER image et tags.** Aucune image inutilisée indépendante démontrée ; le digest est épinglé dans les sources/qualifications.

| Ressource | Type | Utilisation actuelle | Action proposée | Risque | Justification |
| --------- | ---- | -------------------- | --------------- | ------ | ------------- |
| `industrial-predict-postgres-ui47-data` | Volume nommé DEV | Monté RW comme datadir du conteneur protégé | **CONSERVER — PROTÉGÉ** | Critique | Toutes les données et bases de cette instance. |
| `industrial-predict-ui47_default` | Réseau DEV | Conteneur protégé connecté | **CONSERVER — PROTÉGÉ** | Critique | Dépendance active. |
| Montage secret et configuration/TLS privés UI47 | Binds/fichiers externes | Authentification et identité de l'instance | **CONSERVER — PROTÉGÉ** | Critique | Chemins identifiés, contenus non reproduits. |
| `industrial-predict_postgres_data` | Volume historique | PostgreSQL actif sur 5433 | **CONSERVER** | Très élevé | Données historiques et base de restauration ; reproductibilité globale non attestée. |
| `industrial-predict_default` | Réseau historique | Conteneur historique connecté | **CONSERVER** | Élevé | Réseau réellement utilisé. |
| `industrial-predict-b2b-deploy-qual-4h3-20261114-data` | Volume de qualification | Monté par le conteneur actif | **À INVESTIGUER** | Très élevé | Dépendance et valeur de preuve possibles ; pas jetable par son nom. |
| `industrial-predict-p101-local-demo-data` | Volume P101 | Attaché au conteneur arrêté | **À INVESTIGUER** | Élevé | Un conteneur arrêté ne rend pas son volume orphelin ; contenu inconnu. |
| `industrial-predict-p101-local-demo-net` | Réseau P101 | Aucun endpoint actif, mais référencé par le conteneur arrêté | **À INVESTIGUER** | Moyen | Dépendance de relance existante. |
| Binds P101 de configuration et secret privés | Fichiers externes | Référencés par le conteneur arrêté | **CONSERVER** | Élevé | Ne pas lire/déplacer/supprimer avec le volume sans revue spécifique. |
| `oidc-tx-a62b2d3d2b104a008c01202610290001-net` — `bad382590408` | Réseau dédié | Aucun endpoint actif ; seul conteneur dépendant jamais démarré | **SUPPRESSION PROPOSÉE**, après retrait approuvé du conteneur exact | Faible | Aucune autre dépendance de conteneur inspectée. |
| `bridge`, `host`, `none` | Réseaux système Docker | `none` utilisé par la qualification | **CONSERVER** | Élevé | Une liste d'endpoints vide n'autorise pas à retirer l'infrastructure Docker. |

**Quatre volumes nommés : tous attachés à un conteneur identifié. Aucun volume orphelin démontré.** Aucune image ni volume proposé à la suppression. Ne pas manipuler leurs répertoires internes Docker.

## 5. PostgreSQL : instances, bases et objets

### Instances distinctes

| Ressource | Type | Utilisation actuelle | Action proposée | Risque | Justification |
| --------- | ---- | -------------------- | --------------- | ------ | ------------- |
| DEV : cluster `7697614558579179559`, UI47, port 5434 | Instance contrôlée | AUTH-MVP actif | **CONSERVER — PROTÉGÉ** | Critique | Identité vérifiée par la connexion professionnelle existante. |
| Historique : cluster `7673083456081215526`, port 5433 | Instance distincte | Base métier historique | **CONSERVER** | Très élevé | Identité vérifiée en READ ONLY ; PostgreSQL 17.10. |
| Qualification : cluster_name documenté `industrial-predict-b2b-qual-4h3`, port interne 55443 | Instance isolée active | Campagne ACT-5, aucun réseau externe | **À INVESTIGUER** | Très élevé | Nom/port issus du contrat ; identité système et contenu SQL non requalifiés ici. Aucun relais ou repli d'identifiants DEV. |
| P101, affectation de port 55432 | Instance arrêtée | Démonstration/bootstrap documentés | **À INVESTIGUER** | Élevé | Aucun catalogue SQL inspecté, aucun démarrage effectué. |
| OIDC Created, affectation prévue 56439 | Instance prévue, jamais démarrée | Aucun PostgreSQL vivant observé | **SUPPRESSION PROPOSÉE** pour conteneur/réseau seulement | Faible à moyen | Aucun stockage PostgreSQL persistant démontré. |
| Service Windows `postgresql-x64-18`, service PID 6336, PostgreSQL PID 8384, port 5432 | Instance hors Docker | Usage projet non établi | **À INVESTIGUER**, aucune action | Très élevé | Service actif ; aucun profil contrôlé identifié sans rechercher de secrets. Bases/objets non inventoriés. |

### Bases présentes dans les catalogues lus

| Ressource | Type | Utilisation actuelle | Action proposée | Risque | Justification |
| --------- | ---- | -------------------- | --------------- | ------ | ------------- |
| DEV / `industrial_predict_dev` | Base active | Révision `perm_0001_companies_update`, application 4443 | **CONSERVER — PROTÉGÉ** | Critique | Données et sécurité validées. |
| DEV / `industrial_predict_b2b_restore` | Base de restauration | Présente au catalogue, parcours backup/restore existants | **À INVESTIGUER** | Très élevé | Contenu et valeur de récupération non requalifiés ; pas présumée vide. |
| DEV / `industrial_predict_b2b_locks_restore` | Base de restauration | Référencée par les procédures de récupération locales | **CONSERVER**, rétention à qualifier | Très élevé | Cible de récupération existante ; son nom ne justifie pas sa destruction. |
| Historique / `industrial_predict` | Base source | Révision `09ac8101e9fe`, tables métier historiques | **CONSERVER** | Très élevé | Source explicitement protégée par manage ; données non attestées intégralement synthétiques/reproductibles. |
| Historique / `industrial_predict_restore_ui471_20261017t121921z` | Base de restauration datée | Présente au catalogue historique | **À INVESTIGUER** | Très élevé | Contenu et valeur de preuve inconnus ; pas de décision fondée sur la seule date. |
| `postgres`, `template0`, `template1` des deux instances lues | Bases système | Administration et modèles PostgreSQL | **CONSERVER** | Critique | Hors nettoyage métier. |

DEV ne présente qu'un schéma utilisateur **public**, avec **17 tables et 11 séquences**, propriétaire `ui47_migrator`. Aucun schéma utilisateur `b2b_lock` ou `local_demo` n'y est observé : cela ne rend pas leurs définitions pour d'autres profils supprimables.

Comptages DEV observés, sans consultation de lignes individuelles :

| Ensemble | Tables et lignes |
| --- | --- |
| Métier | companies 2 ; sites 4 ; equipments 6 ; sensors 7 ; measurements 18 ; maintenance_records 3 |
| Prédictions/recommandations | prediction_records 0 ; maintenance_recommendations 0 |
| Identité/multi-entreprises | local_users 1 ; external_identities 1 ; company_memberships 1 ; membership_permissions 5 ; local_credentials 1 |
| Sessions/anti-abus | application_sessions 12 ; local_login_buckets 3 |
| OIDC/révision | oidc_transactions 0 ; alembic_version 1 |

Ces comptages ne décrivent ni les identités ni les contenus/états individuels des sessions et n'autorisent aucune purge. Les données DEV sont des références fonctionnelles validées, sans preuve de reproductibilité intégrale. Les fixtures P101 sont synthétiques selon le code ; l'équivalence du volume arrêté avec ces fixtures n'est pas attestée.

| Ressource | Type | Utilisation actuelle | Action proposée | Risque | Justification |
| --------- | ---- | -------------------- | --------------- | ------ | ------------- |
| Huit tables métier DEV, index et séquences | Objets applicatifs | Routes/services Angular et FastAPI | **CONSERVER** | Critique | Même les deux tables vides sont utilisées par schéma, services et tests. |
| local_users, external_identities, company_memberships, membership_permissions, local_credentials | Identité et isolation | Authentification et autorisation | **CONSERVER** | Critique | Plafonds explicites et FK RESTRICT protégeant les liens. |
| application_sessions, local_login_buckets | Sessions/limitation d'essais | Sécurité professionnelle | **CONSERVER** | Critique | Aucune rétention/purge ou remise à zéro dans ce plan. |
| oidc_transactions | Schéma OIDC historique, vide | Migrations générales et code Google partagé/optionnel | **CONSERVER** | Élevé | Vide ne signifie pas inutilisé. |
| `auth_mvp_identifier_immutable()` et quatre triggers `auth_mvp_immutable_*` ALWAYS | Protection SQL | Identifiants de comptes, identités, appartenances et permissions | **CONSERVER** | Critique | Objets effectivement présents et vérifiés par AUTH-MVP. |
| plpgsql et alembic_version | Infrastructure | Fonctions et historique du schéma | **CONSERVER** | Critique | Nécessaires aux objets et à la reconstruction. |
| Objets des bases/instances non inspectées | Inconnu | Données/dépendances non attestées | **À INVESTIGUER** | Très élevé | Aucune suppression PostgreSQL proposée. |

### Migrations et risques de dépendance

Graphes lus par AST, sans import ni exécution de migration :

- Historique : `0468ed5be8f1 → 50e5051527dc → 656260b06cdf → 572080d9e581 → 570ce155aaf8 → 783e16aa6ce3 → 675ebfea0bb5 → d6ec01cf13b6 → 09ac8101e9fe`.
- Général/B2B : `09ac8101e9fe → 12e2fc65f372 → 4b7e2a91c6d0 → b2b_0001_sessions → b2b_0002_analyze`.
- Branche installée : `b2b_0002_analyze → mvp_0001_local_auth → perm_0001_companies_update`.
- Autre branche générale préparée : `b2b_0002_analyze → p101_0001_operations`, non constatée comme installée en DEV.
- P101 sandbox : `p101_0001`, racine indépendante.
- Local demo : `09ac8101e9fe → p101_local_0001`.
- `p101_core_migrations` possède un environnement déléguant à l'administration CORE : absence de révision propre ne signifie pas absence d'usage.

Dépendances SQL réelles, parent → enfants :
- companies → sites → equipments → sensors → measurements ; équipements/mesures/capteurs → prediction_records ; équipements → maintenance_records et maintenance_recommendations.
- companies et local_users → company_memberships → membership_permissions.
- local_users → external_identities → local_credentials et application_sessions ; sessions possède aussi une référence de remplacement vers elle-même.

Plusieurs FK métier sont ON DELETE CASCADE : retirer un parent pourrait supprimer de nombreuses données. Les liens d'identité sont notamment RESTRICT. Aucun changement de contrainte ou de rétention n'est inclus.

Dans le catalogue historique, `reltuples = -1` signifie estimation indisponible, **pas table vide**. Aucune base ou table historique n'est proposée à la suppression.

## 6. Manifestement nettoyable / incertain

Preuves suffisantes pour une proposition future seulement :
1. `-Recurse` : non suivi, 0 octet, SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`, sans référence littérale trouvée.
2. Caches pytest/Angular et bytecode : générés et régénérables, distincts des preuves et hors environnement Python.
3. Cinq builds non servis : profils/sources/lockfile conservés ; retirer seulement les artefacts après vérification des consommateurs.
4. Conteneur OIDC exact jamais démarré, stockage tmpfs sans volume, réseau sans autre dépendance inspectée.

Incertitudes empêchant toute proposition plus large :
- Utilisateurs hors processus observés des profils OIDC/dev-users/P101 et anciens lanceurs.
- Contenu et valeur de preuve des volumes de qualification/P101 et des bases de restauration.
- Instance Windows 18 et bases non rattachées à une connexion contrôlée.
- Provenance/reproductibilité du modèle RUL et des données métier historiques.
- Références de chemins, empreintes et reçus : déplacer un dossier ancien peut casser des gardes de sécurité.
- Répertoires privés de preuve DEV présents, notamment préinstallation, sauvegardes, diagnostics et tentatives : leurs noms ne prouvent pas l'inutilité ; contenus non ouverts.

## 7. Ordre recommandé par lots indépendants

**Lot 1 — Code et artefacts temporaires, après approbation d'un manifeste exact**
1. Relever de nouveau Git/HEAD, les fichiers protégés et le build réellement servi.
2. Sous-lot 1A : fichier vide identifié et caches approuvés, hors tests/builds actifs ; aucun fichier source ou non suivi fonctionnel.
3. Sous-lot 1B facultatif : cinq sorties de build non actives après confirmation des consommateurs et conservation des sources/profils/lockfile.
4. Conserver local-auth, `.venv`, `node_modules`, RUL, migrations/tests/preuves. Aucun nettoyage Git global ni effacement récursif calculé sans vérification des chemins.

**Lot 2 — Docker, autorisation distincte**
1. Réinspecter les IDs, états, montages et dépendances.
2. Seule proposition actuelle : conteneur OIDC Created `00dc9dd7a2b2`, puis son réseau `bad382590408`, si les preuves restent identiques.
3. Aucune image ni volume à retirer. Aucun arrêt/démarrage couvert par ce rapport.
4. Qualification et P101 restent exclus tant que données, preuves et rétention ne sont pas qualifiées.

**Lot 3 — PostgreSQL**
- **Aucun DROP ni nettoyage de données proposé.**
- Une éventuelle suite approuvée serait une inspection complémentaire READ ONLY des cibles encore inconnues, pas leur destruction.
- Toute suppression ultérieure exigerait preuves d'absence de dépendance, données/preuves conservées et autorisation humaine précisant cluster, base et objets. Ce rapport ne vaut pas cette autorisation.

**Archivage séparé** : préparer ultérieurement un index historique et une politique de rétention sécurisée. Aucun déplacement ACT-5, plan épinglé, source ou document référencé sans revue des liens.

## 8. Protection explicite et décisions humaines

À protéger : conteneur UI47, `industrial-predict-ui47_default`, `industrial-predict-postgres-ui47-data`, image partagée entière et tags, montages/configurations, **toutes les données/bases de l'instance DEV** ; application 4443 et build local-auth ; source historique 5433 ; changements Git ; migrations, tests, modèle RUL et preuves.

Cinq fichiers ACT-5 inchangés, SHA-256 :
- `infra/development/B2B_QUALIFICATION.md` : `80ae9cd012bc34982391148041ad11b5793df94359458797cc0cb70898b6cc8a`
- `infra/development/b2b_deployment.py` : `a39b43b2846e5fbce5bb15f3f76323da021d3ef648a90aec2d0d927106a57ef6`
- `infra/development/b2b_qualification.py` : `8422bda7d7e1d84090a2fb3724769fb5151d7c410c260556b6f8006e9960936d`
- `infra/development/test_b2b_qualification.py` : `f4f0a8a0a1ba1adc7fa0f2c048dd2ceea84b7b7e1058eeebfc74d548ca2df9d3`
- `infra/development/test_qualification_cycles.py` : `9c8801223c4f4e36be33c3ac220178eb78125bfff3b31dc38633332ccfeeb69a`

Autorisations humaines distinctes requises : manifeste du lot 1 ; conteneur/réseau OIDC exacts ; dépréciation éventuelle d'un profil/lanceur ; archivage/rétention des preuves ; accès ou démarrage additionnel pour une investigation non couverte ici.

**Fin de CLEANUP-01 : aucune suppression ; CLEANUP-02 n'est pas lancé.**

Contrôle final des fichiers préexistants : statut Git initial conservé après exclusion de ce seul rapport, et empreintes identiques pour tous les fichiers modifiés/non suivis recensés avant son écriture. Les fichiers ACT-5 sont inchangés.

## Annexe — État Git préexistant complet

Liste avant ajout de ce rapport ; les marqueurs Git ne sont pas des décisions de nettoyage.


```text
 M backend/app/application_session_store.py
 M backend/app/b2b_runtime.py
 M backend/app/core/authorization.py
 M backend/app/models/professional_account.py
 M backend/app/schemas/company.py
 M backend/requirements.txt
 M frontend/angular.json
 M frontend/src/app/app.config.ts
 M frontend/src/app/app.routes.ts
 M frontend/src/app/features/auth/fastapi-auth-readiness.service.ts
 M frontend/src/app/features/auth/fastapi-professional-auth.service.ts
 M frontend/src/app/features/auth/isolated-auth-configuration.ts
 M frontend/src/app/features/auth/pages/professional-login/professional-login.component.html
 M frontend/src/app/features/auth/pages/professional-login/professional-login.component.scss
 M frontend/src/app/features/auth/pages/professional-login/professional-login.component.ts
 M frontend/src/app/features/auth/professional-auth.model.ts
 M frontend/src/app/features/auth/professional-auth.service.ts
 M frontend/src/app/features/auth/professional-dashboard.guard.ts
 M frontend/src/app/features/companies/pages/companies-list/companies-list.component.html
 M frontend/src/app/features/companies/pages/company-detail/company-detail.component.html
 M frontend/src/app/features/companies/pages/company-detail/company-detail.component.scss
 M frontend/src/app/features/companies/pages/company-detail/company-detail.component.spec.ts
 M frontend/src/app/features/companies/pages/company-detail/company-detail.component.ts
 M frontend/src/app/features/companies/pages/company-form/company-edit-page.component.spec.ts
 M frontend/src/app/features/companies/pages/company-form/company-form-page.component.html
 M frontend/src/app/features/companies/pages/company-form/company-form-page.component.ts
 M frontend/src/app/features/dashboard/pages/dashboard/dashboard.component.html
 M frontend/src/app/features/dashboard/pages/dashboard/dashboard.component.ts
 M frontend/src/app/features/dashboard/pages/professional-dashboard.component.html
 M frontend/src/app/features/equipments/pages/equipment-detail/equipment-detail.component.html
 M frontend/src/app/features/equipments/pages/equipments-list/equipments-list.component.html
 M frontend/src/app/features/sensors/pages/sensor-detail/sensor-detail.component.html
 M frontend/src/app/features/sensors/pages/sensors-list/sensors-list.component.html
 M frontend/src/app/features/sites/pages/site-detail/site-detail.component.html
 M frontend/src/app/features/sites/pages/sites-list/sites-list.component.html
 M frontend/src/app/layout/header/header.component.html
 M frontend/src/app/layout/header/header.component.scss
 M frontend/src/app/layout/header/header.component.ts
 M frontend/src/app/layout/shell/shell.component.ts
 M frontend/src/app/layout/sidebar/sidebar.component.html
 M frontend/src/app/layout/sidebar/sidebar.component.ts
 M frontend/src/app/shared/components/page-header/page-header.component.html
 M frontend/src/app/shared/components/page-header/page-header.component.spec.ts
 M frontend/src/app/shared/components/page-header/page-header.component.ts
 M frontend/src/app/shared/pages/not-found/not-found.component.html
 M frontend/src/app/shared/pages/not-found/not-found.component.ts
 M infra/development/B2B_QUALIFICATION.md
 M infra/development/b2b_deployment.py
 M infra/development/b2b_qualification.py
 M infra/development/manage.py
 M infra/development/test_b2b_qualification.py
 M tests/b2b_runtime/test_browser_auth.py
 M tests/core/test_analysis_permission_migration.py
?? -Recurse
?? backend/app/api/routes/local_auth.py
?? backend/app/api/routes/local_auth_paths.py
?? backend/app/api/routes/professional_business.py
?? backend/app/auth_mvp.py
?? backend/app/company_permission_plan.py
?? backend/app/local_auth.py
?? backend/app/local_auth_runtime.py
?? backend/app/models/local_credential.py
?? backend/auth_mvp_migrations/companies_acl_fix.review.sql
?? backend/auth_mvp_migrations/companies_acl_fix.review.sql.sha256
?? backend/auth_mvp_migrations/companies_update.review.sql
?? backend/auth_mvp_migrations/companies_update.review.sql.sha256
?? backend/auth_mvp_migrations/company_admin_grant.review.sql
?? backend/auth_mvp_migrations/company_admin_grant.review.sql.sha256
?? backend/auth_mvp_migrations/env.py
?? backend/auth_mvp_migrations/review.sql
?? backend/auth_mvp_migrations/versions/mvp_0001_local_auth.py
?? backend/auth_mvp_migrations/versions/perm_0001_companies_update.py
?? backend/local_auth/install.apply.sql
?? backend/local_auth/install.review.sql
?? backend/local_auth/schema.sql
?? docs/auth-local-01.md
?? docs/auth-local-01b.md
?? docs/auth-local-01e.md
?? docs/auth-perm-01.md
?? docs/auth-perm-02-acl-activate.md
?? docs/auth-perm-02-acl-fix.md
?? docs/auth-perm-02.md
?? docs/auth-perm-04.md
?? frontend/local-auth-public/local-auth-profile.json
?? frontend/src/app/features/auth/auth-deployment.local.ts
?? frontend/src/app/features/auth/local-auth.spec.ts
?? frontend/src/app/features/auth/professional-business.interceptor.ts
?? frontend/src/app/features/auth/professional-workspace.guard.ts
?? infra/development/auth_mvp.py
?? infra/development/b2b_install_diagnostic.py
?? infra/development/b2b_install_recovery.py
?? infra/development/company_acl_fix.py
?? infra/development/local-auth.json.example
?? infra/development/local_auth_backup.py
?? infra/development/local_auth_contract.py
?? infra/development/local_auth_restore.py
?? infra/development/test_auth_mvp_launcher.py
?? infra/development/test_b2b_install_diagnostic.py
?? infra/development/test_b2b_install_recovery.py
?? infra/development/test_backup_client_compat.py
?? infra/development/test_company_acl_fix.py
?? infra/development/test_local_auth_backup.py
?? infra/development/test_local_auth_launcher.py
?? infra/development/test_local_auth_restore.py
?? infra/development/test_qualification_cycles.py
?? tests/core/test_auth_mvp.py
?? tests/core/test_company_permission_migration.py
?? tests/core/test_company_updates.py
?? tests/core/test_local_auth.py
?? tests/core/test_professional_business.py
```
