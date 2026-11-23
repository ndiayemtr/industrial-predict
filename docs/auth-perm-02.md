# AUTH-PERM-02 — Préparation de l'activation DEV de companies:update

## Livraison et limites

Migration et plans SQL de revue préparés, **non exécutés**. Aucun accès PostgreSQL,
aucune modification de compte, permission ou session, aucune sauvegarde/restauration,
aucune base ni modification Docker, aucun commit/push. Les changements Git présents
avant le lot sont conservés. Les cinq fichiers ACT-5 sont inchangés (SHA-256 vérifiés).

La contrainte est examinée à partir de la révision historique
`backend/general_migrations/versions/b2b_0002_analyze.py` et du modèle ORM ; aucun
catalogue DEV n'a été interrogé. La révision source `mvp_0001_local_auth` est celle
attendue par le lanceur local actuel ; elle devra être confirmée sur la destination
approuvée avant toute application.

## Migration Alembic

Fichier : `backend/auth_mvp_migrations/versions/perm_0001_companies_update.py`.

- Source : `mvp_0001_local_auth`.
- Cible : `perm_0001_companies_update`.
- DDL : remplacement de la seule contrainte `public.membership_permissions.ck_membership_permissions_role_cap`.
- Seul changement de plafond : ajout de `companies:update` à la branche
  `role = 'company_admin'`. Aucun octroi de permission à un utilisateur.
- Plafonds de lecture, `maintenance:write`, `memberships:manage` et
  `predictions:analyze` conservés. `companies:create` reste interdit à tous les rôles B2B.
- GRANT sur les seules colonnes nécessaires de `public.companies`, conditionnels
  aux droits effectifs existants. Aucun GRANT sur les appartenances ou sessions.
- DDL, GRANT et révision Alembic dans la même transaction. Contrôle de la révision
  cible, du CHECK et des ACL avant la fin de transaction dans l'environnement Alembic.
- Downgrade automatique refusé : il pourrait retirer des droits antérieurs au lot
  ou nécessiter de supprimer des octrois existants. Une revue séparée est requise.

La définition ORM est alignée sur cette cible. Les migrations historiques et les
fichiers ACT-5 ne sont pas modifiés. Le test de la migration historique compare
désormais son CHECK historique à `OLD_CHECK`, puis vérifie l'extension ORM à la cible.

## Plans SQL et empreintes

Plans UTF-8 sans BOM, fins de ligne LF, génération Alembic **offline** :

| Objet | Fichier | SHA-256 des octets livrés |
|---|---|---|
| Migration et ACL | `backend/auth_mvp_migrations/companies_update.review.sql` | `3f7d3405fc477108e6cd74f6b648f96835b422db763c784c5337b0b78665049a` |
| Octroi administratif distinct | `backend/auth_mvp_migrations/company_admin_grant.review.sql` | `a0367f4e86bd793c6dc3957e7b1f21a494b8c0a6f906be2c6c40bb37059f422f` |

Chaque fichier a un compagnon `.sql.sha256`. Les deux plans terminent par
`ROLLBACK`, jamais par `COMMIT`. Ils servent à la revue ; **ne pas les exécuter
dans cette mission**. Même avec ROLLBACK, une exécution produirait temporairement
des verrous, DDL ou DML. Aucun fichier d'application automatique n'est livré.

Régénération sans base ni identifiants, depuis la racine :

```powershell
$env:PYTHONPATH = 'backend'
.\backend\.venv\Scripts\python.exe -m app.company_permission_plan
Get-FileHash -Algorithm SHA256 backend/auth_mvp_migrations/companies_update.review.sql
Get-FileHash -Algorithm SHA256 backend/auth_mvp_migrations/company_admin_grant.review.sql
```

Cette commande ne fait que rendre les opérations Alembic en texte et écrire les
deux plans et leurs empreintes. Elle ne crée pas de moteur SQL et ne lit aucun
secret ou profil DEV. Les tests comparent les octets livrés au rendu reproductible.

## Droits SQL exacts

| Privilège | Colonnes de `public.companies` | Bénéficiaire |
|---|---|---|
| SELECT | `id`, `name`, `code`, `description`, `created_at`, `updated_at` | `ui47_app` |
| UPDATE | `name`, `code`, `description`, `updated_at` | `ui47_app` |

Le plan contient dix possibilités de GRANT, une par colonne. Chacune est précédée
d'un `IF NOT has_column_privilege(...)`. Si un droit effectif est déjà présent,
aucun GRANT correspondant n'est exécuté. Leur nombre réellement nécessaire reste
inconnu jusqu'à une inspection DEV autorisée.

Le verrouillage `SELECT ... FOR UPDATE` ne requiert pas un droit « LOCK » distinct :
SELECT et UPDATE sur au moins une colonne de la table suffisent. Les quatre droits
UPDATE prévus satisfont ce besoin sans octroyer UPDATE sur `id` ou `created_at`.
Référence : [PostgreSQL 17 — SELECT](https://www.postgresql.org/docs/17/sql-select.html).
Les fonctions `has_column_privilege` tiennent compte des droits de table et des
droits effectifs : [PostgreSQL 17 — fonctions de contrôle des privilèges](https://www.postgresql.org/docs/17/functions-info.html#FUNCTIONS-INFO-ACCESS-TABLE).

Le plan exige le rôle applicatif non privilégié et sans appartenance à un autre
rôle, le propriétaire attendu des tables, l'usage existant du schéma et l'absence
de délégation des droits de lecture/modification de companies. Il ne crée aucun
droit de schéma, rôle, séquence, INSERT ou DELETE.

**Cas des droits historiques trop larges :** le code historique de qualification
déclare notamment un profil CRUD global sur les tables métier. Cela ne prouve pas
les droits actuellement installés. Si `ui47_app` possède encore UPDATE de table,
ou UPDATE sur une colonne autre que les quatre autorisées, le précontrôle refuse
avec `AUTH_PERM_EXISTING_ACL_TOO_WIDE_SEPARATE_APPROVAL_REQUIRED`, avant le DDL.
Le plan ne retire ni ne masque ces droits. Leur réduction éventuelle demanderait
une revue et une approbation séparées : elle ne peut pas être obtenue en ajoutant
uniquement des GRANT. Aucun REVOKE n'est préparé ici.

## Contrôles avant et après migration

Avant toute mutation, le plan exige `ui47_migrator`, la base nommée
`industrial_predict_dev`, une unique révision source attendue, le propriétaire
des tables, un CHECK validé et le plafond historique attendu. Il vérifie également
les limites des ACL déjà installées.

Après l'UPDATE Alembic de la révision, le plan et l'environnement Alembic vérifient :

1. Une unique révision `perm_0001_companies_update`.
2. Un CHECK de type attendu, validé, non `NO INHERIT` ; son expression serveur est
   évaluée sur la matrice des rôles et permissions déclarés, avec cas interdits,
   valeurs inconnues et NULL. Le test hors ligne vérifie en plus que le DDL et
   l'ORM contiennent exactement la nouvelle expression auditable.
3. Les six lectures et quatre modifications requises, sans UPDATE sur d'autres
   colonnes ni délégation de ces droits, et les invariants de rôle/propriétaire.

Toute erreur fait échouer la transaction. Le plan SQL de revue ajoute ce contrôle
après la mise à jour de révision et avant son ROLLBACK. L'environnement Alembic
l'effectue dans la même transaction lors d'une future application explicitement
autorisée. Les contrôles ne constituent pas une inspection de la base réalisée
dans ce lot, ni une preuve PostgreSQL de concurrence.

Le nom de base dans le SQL n'est pas, à lui seul, une preuve de destination :
une future application doit réutiliser l'inventaire privé et la garde DEV
existante (cluster, TLS verify-full, rôle, révision). L'environnement Alembic
réutilise `runtime_connect_args` et `identity`, exige une connexion PostgreSQL
explicitement fournie et le drapeau interne `auth_perm_02_explicit=True`, et
refuse une cible différente. Aucun moteur, mécanisme d'approbation ou lanceur
d'application de migration supplémentaire n'est créé.

## Octroi administratif séparé : admin@entreprise2.com

Le fichier `company_admin_grant.review.sql` est distinct de la migration.
Il nécessite une **approbation humaine distincte**, portant sur l'octroi et
l'invalidation des sessions de ce compte, selon le contrat administratif existant.

Après migration approuvée et contrôlée, l'opérateur devra :

1. Confirmer sous la garde de destination DEV existante que l'entreprise cible
   correspond bien à **`companies.id = 2`**, et vérifier le compte et son
   appartenance. Un numéro commercial « entreprise 2 » ne doit pas être substitué
   à une clé différente sans nouvelle revue du plan et de son empreinte.
2. Faire approuver le plan d'octroi et son SHA-256 séparément de la migration.
   La présence de ce fichier ou l'approbation de la migration n'autorise pas l'octroi.
3. Préparer alors une version d'application revue, dans la transaction administrative
   approuvée. Ne pas modifier le fichier de revue silencieusement et ne pas utiliser
   les outils de bootstrap pour adopter ou recréer le compte.
4. Le plan verrouille le compte actif, revalide le credential et son lien local
   UUID/issuer, puis sélectionne strictement l'unique appartenance active
   `company_admin` pour ce compte dans `company_id=2`. Aucun rôle ou état n'est changé.
5. Après verrouillage des permissions, insérer uniquement `companies:update` pour
   cette appartenance. Un octroi déjà présent fait échouer le plan pour imposer
   une nouvelle revue ; aucun upsert ni octroi implicite lié au rôle.
6. Invalider atomiquement les sessions non révoquées de **ce seul utilisateur**,
   conformément au contrat administratif déjà documenté dans `app/auth_mvp.py`,
   puis vérifier l'octroi et l'absence de session non révoquée. Un horodatage de
   session incohérent entraîne le refus et le rollback complet.
7. Se reconnecter normalement par e-mail/mot de passe pour recevoir le profil mis
   à jour. Aucun mot de passe, cookie ou bearer n'est fourni dans les plans SQL.

**Aucune de ces opérations administratives n'a été exécutée.**

## Qualification et validation Angular après approbations

Le lanceur local existant conserve son comportement sans option et sa révision
`mvp_0001_local_auth`. Après application autorisée de la migration, sélectionner
explicitement la nouvelle révision et ses contrôles avec :

```powershell
.\backend\.venv\Scripts\python.exe infra/development/auth_mvp.py serve --config <profil-DEV-existant> --companies-update
```

Commande **non exécutée**. L'option ne fonctionne que pour `serve` ; elle ne migre
rien et n'accorde aucune permission. Elle réutilise le build, le runtime, les
gardes de destination et le port existants, et refuse le démarrage si la révision,
le CHECK ou les ACL cibles ne sont pas conformes. Lancer le profil ancien après
migration refusera la nouvelle révision ; c'est le comportement attendu.

Commandes Angular disponibles, depuis `frontend` :

```powershell
npm test -- --watch=false --include=src/app/features/companies/pages/company-detail/company-detail.component.spec.ts --include=src/app/features/companies/pages/company-form/company-edit-page.component.spec.ts --include=src/app/features/auth/local-auth.spec.ts
npm run build -- --configuration local-auth
```

Aucun fichier Angular n'a changé dans AUTH-PERM-02 ; ces commandes ont été
validées dans AUTH-PERM-01 (78 tests et build réussis), sans réexécution ici.

Recette après activation approuvée à https://127.0.0.1:4443 :

1. Avant l'octroi, « Modifier » reste visible/désactivé et l'URL de modification
   refuse l'accès ; « Nouvelle entreprise » reste bloqué.
2. Après octroi approuvé et reconnexion, sélectionner l'entreprise 2, ouvrir
   Entreprises → fiche → Modifier, changer une description par le formulaire
   existant et enregistrer. Vérifier le succès et les données rechargées sur la fiche.
3. Vérifier le refus d'une autre entreprise par URL et par PATCH avec URL/en-tête
   cohérents mais sans appartenance autorisée ; contrôler l'absence de mutation.
4. Vérifier également un refus 401 avec une session révoquée/expirée et un refus
   422 pour un payload invalide. Ne pas changer un compte réel pour cette recette
   sans approbation administrative correspondante.

## Tests exécutés

```powershell
.\backend\.venv\Scripts\python.exe -u -m pytest tests/core/test_company_permission_migration.py tests/core/test_analysis_permission_migration.py tests/core/test_company_updates.py infra/development/test_auth_mvp_launcher.py -q
```

**44 tests réussis**, 84 avertissements ORM préexistants (`datetime.utcnow`).
Exécution hors bac à sable pour la paire de sockets interne à asyncio Windows ;
les fixtures bloquent PostgreSQL et les connexions réseau métier. Les seuls SQL
effectivement interprétés pour les nouveaux tests sont dans SQLite **en mémoire**.
Le SQL PostgreSQL est uniquement rendu en texte par Alembic, jamais exécuté.

Couverture : plafond exact ORM/migration, matrice de permissions (y compris refus
`companies:create`), graph Alembic source/cible, autorité explicite, rollback du
plan, empreintes et reproduction des octets, GRANT conditionnels limités,
contrôles pré/post et plan administratif séparé. Les tests AUTH-PERM-01 vérifient
à nouveau les écritures et rollbacks du formulaire/API ; les tests du lanceur
vérifient les deux modes de révision et le refus avant montage si les ACL échouent.

Une assertion initiale confondait le mot GRANT dans `WITH GRANT OPTION` avec une
instruction GRANT ; corrigée. `git diff --check` conforme. Aucun test général,
build supplémentaire ou opération d'infrastructure lancé.

## Fichiers du lot

- `backend/app/models/professional_account.py` : plafond ORM cible.
- `backend/app/core/authorization.py` : commentaire de statut de la permission.
- `backend/app/company_permission_plan.py` : préparation offline, contrôles et plans séparés (ajout).
- `backend/auth_mvp_migrations/versions/perm_0001_companies_update.py` : migration (ajout).
- `backend/auth_mvp_migrations/env.py` : garde de révision et postcontrôle du lot.
- `backend/auth_mvp_migrations/companies_update.review.sql` et `.sql.sha256` (ajouts).
- `backend/auth_mvp_migrations/company_admin_grant.review.sql` et `.sql.sha256` (ajouts).
- `infra/development/auth_mvp.py` : sélection explicite de qualification cible.
- `infra/development/test_auth_mvp_launcher.py` : tests de qualification.
- `tests/core/test_company_permission_migration.py` : tests offline (ajout).
- `tests/core/test_analysis_permission_migration.py` : séparation du plafond historique et cible.
- `docs/auth-perm-02.md` : ce rapport (ajout).
