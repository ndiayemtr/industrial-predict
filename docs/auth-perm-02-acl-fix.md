# AUTH-PERM-02-ACL-FIX — Réduction préparée de l'UPDATE companies

## Conclusion

Préparation prête pour approbation humaine. Aucun SQL DEV n'a été exécuté dans ce
lot, aucune migration n'a été tentée, aucun octroi `companies:update`, changement
de compte, redémarrage, conteneur, sauvegarde ou environnement créé. Aucun commit
ou push. Les changements Git préexistants sont conservés et les cinq fichiers
ACT-5 ont les mêmes SHA-256 avant/après.

## Appels et besoin réel

`inspect_runtime_rights` reste appelé dans `infra/development/manage.py` par :

- `inspect_db` : diagnostic/qualification du runtime historique.
- Le callback de `prepare_auth_only_app` : profils Google auth-only et
  professional-dashboard.
- Le callback de `prepare_local_auth_app` : ancien profil professional-local.

Ces appels existent dans les parcours du lanceur ; cela ne constitue pas un
inventaire des processus actuellement en exécution. Le lanceur AUTH-MVP
`infra/development/auth_mvp.py::prepare_app` utilise sa qualification dédiée et
n'appelle pas ce contrôle historique.

La recherche des écritures dans le dépôt n'identifie aucun parcours applicatif
nécessitant UPDATE de table pour `companies` : `CompanyService.update` applique
le schéma `CompanyUpdate` (`name`, `code`, `description`) et l'ORM ajoute
`updated_at`. Le bootstrap P101 qui renseigne explicitement `created_at` effectue
des INSERT sur une cible distinctement qualifiée, pas une mise à jour de la date
d'une entreprise existante. Les méthodes CRUD historiques de création et de
suppression restent prises en charge : INSERT et DELETE ne sont pas retirés.

La réduction est donc compatible avec les écritures identifiées et testées du
dépôt. Les clients externes ou scripts hors dépôt ne sont pas couverts par cette
recherche. Avant une future application, le contrôle adapté doit être chargé par
tout processus historique concerné ; aucun processus n'a été redémarré ici.

## Adaptation ciblée

Dans `manage.py`, le contrôle accepte désormais deux états de transition :

1. L'UPDATE de table historique, qui reste accepté avant correction des ACL.
2. Sans UPDATE de table, un droit UPDATE effectif sur **exactement** `name`,
   `code`, `description`, `updated_at`, sans délégation. UPDATE sur `id`,
   `created_at`, une colonne inconnue ou l'absence d'une colonne attendue est refusé.

`has_column_privilege` détecte également des droits effectifs issus de PUBLIC ou
d'autres origines ; une simple liste de GRANT directs ne suffit pas à ce contrôle.
Le champ de preuve `companies_update_scope` indique `table` ou `columns`.
`crud_all_tables` continue d'indiquer la couverture des opérations CRUD requises,
avec cette exception explicite et limitée à UPDATE sur companies.

Les SELECT/INSERT/DELETE de table exigés pour companies, les droits UPDATE des
autres tables, les refus de TRUNCATE/TRIGGER/REFERENCES, les contrôles de séquences,
création de schéma/base/temporaire, écriture Alembic, propriété des tables et
appartenance à des rôles restent inchangés. Aucun contrôle d'identité, de TLS,
révision, schéma ou session n'est contourné. Le précontrôle AUTH-PERM-02 continue
de refuser un UPDATE global ; sa migration n'est pas modifiée.

## SQL distinct de revue — non exécuté

Fichier : `backend/auth_mvp_migrations/companies_acl_fix.review.sql`.
Ce fichier n'est pas une révision Alembic et n'attribue aucune permission B2B.

Les deux seules instructions modificatives préparées sont :

```sql
REVOKE UPDATE ON TABLE public.companies FROM ui47_app;
GRANT UPDATE (name, code, description, updated_at) ON TABLE public.companies TO ui47_app;
```

Elles sont encadrées dans le fichier complet par BEGIN, contrôles pré/post et
**ROLLBACK**. Il ne faut pas exécuter isolément cet extrait.

Les préconditions vérifient la destination de la politique DEV existante : nom
et OID de base, marqueur d'instance, identifiant et nom du cluster, version 17.10,
TLS, rôle `ui47_migrator` non privilégié et propriétaire attendu. La révision doit
être exactement `mvp_0001_local_auth`. Aucun profil privé ni identifiant de
connexion n'est lu pour générer le fichier.

L'état initial doit correspondre au diagnostic : six colonnes attendues, aucun
attacl, aucune ACL PUBLIC, aucun rôle parent de `ui47_app`, quatre octrois directs
SELECT/INSERT/UPDATE/DELETE de table par le migrateur, sans délégation ni droit
effectif supplémentaire. Toute dérive fait refuser le plan avant les changements.

Un verrou de table ACCESS EXCLUSIVE stabilise cette opération courte, avec
`lock_timeout=5s` et `statement_timeout=30s`. Une future exécution peut donc faire
attendre brièvement les lectures et écritures concurrentes ; aucune ligne métier
n'est modifiée. Ce verrou n'a pas été acquis dans ce lot.

Le plan capture toutes les ACL de table et de colonnes, puis les compare après
opération en excluant uniquement les entrées UPDATE de `ui47_app`. Cela conserve
notamment les droits des autres rôles, dont `ui47_p101_reader`, et tous les
SELECT/INSERT/DELETE, avec leurs grantors et options de délégation.

Il vérifie ensuite l'absence d'UPDATE de table, les quatre UPDATE effectifs
autorisés, le refus sur `id`/`created_at`, la lecture des six colonnes, l'absence
de délégation et le maintien effectif de SELECT/INSERT/DELETE de table.
Toute anomalie fait échouer la transaction.

SHA-256 du fichier de revue UTF-8/LF :

```text
79888da6d2025a2bb4ede54fa6c36b7afa287799f2f9a3d885a25fae8d1278ba
```

Un manifeste `.sql.sha256` accompagne le fichier. Le module
`infra/development/company_acl_fix.py` est un générateur offline sans connexion,
commande d'application ni nouveau lanceur. Régénération depuis la racine :

```powershell
.\backend\.venv\Scripts\python.exe -c "import sys; sys.path.insert(0, r'D:\projets\industrial-predict\infra\development'); import manage, company_acl_fix; company_acl_fix.write_review(manage.b2b.policy()['destination'])"
```

## Future exécution persistante : nouvelle autorisation obligatoire

L'approbation devra porter sur le périmètre exact ci-dessus, la destination DEV,
la préservation des autres ACL et une version persistante explicitement revue.
Le fichier de revue livré reste en ROLLBACK. Le candidat persistant différerait
uniquement par le remplacement de son dernier `ROLLBACK;` par `COMMIT;` ; son
SHA-256 calculé en mémoire est :

```text
6393bd29b0db36b5fdeb4c210010321b342c207c69d680dc10ab9565ffa55c59
```

Ce candidat n'a été ni écrit ni exécuté. Après autorisation seulement, l'opérateur
utilisera la configuration et la connexion DEV existantes, avec la garde de
destination et la confirmation administrative AUTH-MVP existantes, pour exécuter
la transaction revue. Aucun nouveau lanceur n'est fourni. Charger l'adaptation
dans les processus historiques concernés précède la réduction des ACL.

L'autorisation de cette correction ACL ne vaudra ni autorisation de relancer la
migration, ni autorisation d'octroyer `companies:update` à un compte. Aucun effet
sur `admin@entreprise2.com` n'est inclus.

## Tests et limites de preuve

Commande ciblée exécutée :

```powershell
.\backend\.venv\Scripts\python.exe -u -m pytest infra/development/test_company_acl_fix.py infra/development/test_manage.py infra/development/test_auth_mvp_launcher.py tests/core/test_auth_mvp.py tests/core/test_company_updates.py -q
```

Résultat : **118 tests et 74 sous-tests réussis**, 103 avertissements liés au
`datetime.utcnow` des modèles existants.

- Acceptation des ACL historiques et du profil réduit ; chacune des quatre
  colonnes est requise ; UPDATE sur id/created_at et délégation refusés.
- Préservation des exigences CRUD des autres tables et de toutes les autres
  exigences historiques énumérées plus haut.
- Rendu SQL déterministe, exactitude des deux seules mutations ACL, garde de
  destination, snapshots de préservation et empreinte du fichier livré.
- Vrai `CompanyService` et dépôt sur SQLite mémoire avec une frontière UPDATE
  simulée : création, lecture, modification des quatre colonnes, conflit de code,
  suppression et pagination fonctionnent ; les UPDATE id/created_at sont refusés.
- Non-régression des parcours AUTH-MVP et des refus/rollbacks AUTH-PERM-01.

Les fixtures interdisent PostgreSQL et le réseau métier. L'exécution hors bac à
sable est réservée aux sockets internes d'asyncio Windows. Le SQL PostgreSQL
préparé n'a pas été interprété par un serveur ; aucun résultat d'application
DEV ou de concurrence PostgreSQL n'est revendiqué. `git diff --check` est conforme.

Fichiers de ce lot : `infra/development/manage.py` (adaptation ciblée sur fichier
déjà modifié), `infra/development/company_acl_fix.py`,
`infra/development/test_company_acl_fix.py`, le SQL de revue et son manifeste,
ainsi que ce rapport. Aucun fichier AUTH-PERM-02 existant n'a été réécrit.
