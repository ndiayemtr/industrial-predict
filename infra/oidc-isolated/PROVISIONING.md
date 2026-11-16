# GOOGLE-04B — préparation du provisionnement, aucune exécution

`provision.py` produit uniquement du SQL à relire. Il n'a aucun exécuteur SQL,
aucune commande Docker, aucune création d'instance/base et aucun lanceur de
service. Aucun fichier DEV/ACT-5, migration existante ou contrôle OIDC n'est
modifié. L'exécuteur générique `general_migrations.request_execution` demeure
désactivé. Il n'y a ni nouveau registre de migrations ni moteur d'upgrade.

## Sources réutilisées et objets exacts

Le garde existant `general_migrations.inspect_sources()` vérifie d'abord les
empreintes, le manifeste, la chaîne historique et les AST B2B publiés. Les neuf
révisions historiques puis les quatre révisions B2B jusqu'à `b2b_0002_analyze`
sont capturées, recontrôlées et compilées par Alembic en mode `as_sql=True`, avec
le dialecte PostgreSQL, sans connexion. Seules leurs fonctions `upgrade` sont
évaluées contre les opérations Alembic hors connexion. Aucun env.py, INI,
ScriptDirectory, import de module de révision ou downgrade n'est activé.

Cela produit les définitions existantes, sans recopie des tables métier :

- huit tables industrielles : `companies`, `sites`, `equipments`, `sensors`,
  `measurements`, `maintenance_records`, `prediction_records`,
  `maintenance_recommendations` ;
- six tables B2B : `oidc_transactions`, `local_users`, `external_identities`,
  `company_memberships`, `membership_permissions`, `application_sessions` ;
- `alembic_version` produit selon le modèle natif Alembic, avec l'unique révision
  finale `b2b_0002_analyze` après compilation de toute la chaîne ;
- les onze séquences SERIAL de ces définitions, leurs index, PK/UK/FK/CHECK ;
- le schéma `b2b_lock` et ses cinq fonctions `lock_user_v1`,
  `lock_external_identity_v1`, `lock_memberships_v1`,
  `lock_membership_permissions_v1`, `lock_oidc_transaction_v1`.

La révision suivante `p101_0001_operations` est exclue : aucun journal/trigger
P101 n'est créé. Ce volume de schéma est le minimum compatible avec le catalogue
GOOGLE-03 inchangé, même si seules les tables B2B sont utilisées par le login.

## Rôles, propriétaires et privilèges

Le cluster et la base doivent être créés séparément, après autorisation, avec le
compte bootstrap dédié `oidc_isolated_admin` comme propriétaire de la base. Ce
compte administrateur/superutilisateur est réservé à l'opérateur pour les rôles,
propriétaires et droits techniques ; il n'est jamais utilisé par FastAPI.
Le générateur ne crée pas ce compte ni cette base.

Le plan `schema` crée atomiquement les trois rôles absents :

| Rôle | Attributs et droits |
|---|---|
| `oidc_isolated_migrator` | NOLOGIN, NOINHERIT, aucun attribut élevé ; propriétaire des schémas public/b2b_lock, tables et séquences |
| `oidc_isolated_lock_owner` | NOLOGIN, NOINHERIT, aucun attribut élevé ; propriétaire des cinq fonctions et seuls droits de colonnes/verrouillage requis |
| `oidc_isolated_app` | LOGIN avec PASSWORD NULL, NOINHERIT, aucun attribut élevé ni appartenance ; CONNECT, USAGE des schémas, lecture de version et matrice B2B exacte |

PASSWORD NULL ferme l'accès par mot de passe jusqu'à une opération privée
distincte. Le futur pg_hba.conf doit exiger TLS et SCRAM, sans trust/peer ni
certificat client permettant une connexion applicative anticipée. Les mots de
passe ne figurent dans aucun plan SQL. Une future commande interactive `\password
oidc_isolated_app`, autorisée séparément, permettra de définir le secret dédié
correspondant au fichier privé du lanceur ; ne pas utiliser un mot de passe en
argument SQL/CLI ou dans le dépôt.

Les droits PUBLIC de la base et du schéma public sont retirés dans la nouvelle
base isolée seulement. Le rôle applicatif n'a aucun droit sur les tables
industrielles, séquences, CREATE ou TEMP. La matrice de
`b2b_activation.matrix(CANDIDATE)` est réutilisée pour les six tables B2B :
SELECT par colonnes, INSERT sessions/transactions, UPDATE des seules colonnes de
cycle de vie de session, DELETE des transactions OIDC. Aucun droit d'écriture
sur comptes, identités ou autorisations n'est attribué à l'application.

Les fonctions proviennent de `isolated_catalog.lock_functions()` : corps et
signatures exacts, SECURITY DEFINER, VOLATILE, PARALLEL UNSAFE,
search_path=`pg_catalog, pg_temp`. PUBLIC EXECUTE est retiré, le propriétaire
accorde EXECUTE au migrator avec délégation, puis le migrator l'accorde sans
délégation à l'application. Les SET LOCAL ROLE de l'administrateur servent à
conserver ces grantors réels ; aucun session_user observé n'est réécrit.
Le seul droit technique supplémentaire est EXECUTE sur `pg_control_system()`
pour vérifier le cluster, sans rôle PostgreSQL de lecture globale.

## Fermeture et approbation du plan

La configuration est celle de GOOGLE-03 : chemin privé exact, loopback
`127.0.0.1:55444`, PostgreSQL 17.10, base et rôles isolés, TLS verify-full,
identifiants d'instance/cluster observés et nouveaux. La CA est vérifiée lors de
la préparation CLI via `launch.load_settings`, sans lecture de mot de passe ou
secret Google. Les variables PG* sont refusées par cette préparation.
La racine privée unique est `D:\IndustrialPredict-OIDC-Isolated` ; l'ancien
emplacement sous `D:\integration` et les profils DEV sont refusés. Le fichier
d'identité doit être exactement `D:\IndustrialPredict-OIDC-Isolated\identity.json`,
vérifié avant toute lecture de configuration. Les contrôles opérateur de
propriétaire/DACL protégée restent ceux du plan GOOGLE-05A, avant tout secret.
Cet alignement ne change ni le SQL ni ses frontières transactionnelles. Les
empreintes de plan incluent cependant `launch.py` : tout artefact préparé avant
ce changement doit être régénéré, relu et approuvé de nouveau avant exécution.

Avant toute écriture, le SQL exige une empreinte de plan explicitement fournie,
la base/OID, le cluster/system_identifier, la version, le marqueur isolé et TLS
attendus, le compte/session bootstrap exact et la propriété de base. Il refuse
un marqueur DEV non vide, tout rôle `ui47_*`, les autres connexions clientes et
prend un verrou consultatif transactionnel. Le plan schéma refuse une base
contenant des relations, routines, types publics, schémas utilisateur ou défauts
d'ACL, ainsi que des rôles isolés déjà existants. Aucun IF NOT EXISTS ne rend un
provisionnement préexistant acceptable.

La forme générée par défaut termine par **ROLLBACK**. Une forme **COMMIT** exige
simultanément `--commit`, `--approved-sha256 <empreinte exacte>` et la confirmation
`COMMIT-SCHEMA-OIDC-ISOLATED` ou `COMMIT-IDENTITY-OIDC-ISOLATED`. L'empreinte lie
la configuration, les sources capturées/contrats, le corps SQL et, le cas échéant,
le fichier d'identité. Toute altération invalide cette approbation. À l'exécution
psql, les variables `approved_plan_sha256` et `approved_confirmation` doivent
aussi correspondre avant le DDL ou DML. La confirmation est
`COMMIT-SCHEMA-OIDC-ISOLATED` ou `COMMIT-IDENTITY-OIDC-ISOLATED` pour un plan avec
COMMIT ; une répétition ROLLBACK exige respectivement `REVIEW-SCHEMA-OIDC-ISOLATED`
ou `REVIEW-IDENTITY-OIDC-ISOLATED`. Valeur absente ou incohérente : arrêt avant
toute écriture et transaction annulée à la fermeture.

Ces confirmations expriment une validation opérateur ; elles n'authentifient
pas l'identité d'un approbateur. La relecture et l'autorisation humaine restent
externes au générateur. Le plan approuvé doit être conservé dans un répertoire
privé protégé, non modifié après revue et jamais écrasé automatiquement.

Le SQL utilise une seule transaction, ON_ERROR_STOP, délais de verrou/statement,
et les assertions de catalogue avant COMMIT. Les contrôles d'ACL existants
s'exécutent sous le vrai rôle propriétaire, les autres sous l'administrateur.
Les assertions de fonctions de GOOGLE-03 sont toutes conservées. Une seconde
qualification indépendante avec le vrai login applicatif reste indispensable.

## Identité Google : opération distincte

Le plan `schema` n'insère aucun utilisateur, entreprise, appartenance ou grant.
Le plan `identity` prend un objet privé fermé `identity.json`, illustré par
`identity.json.example` (inexécutable tel quel). Il exige :

- issuer Google canonique et **sub vérifié indépendamment**, jamais un e-mail ;
- empreinte d'un dossier de preuves revu par l'opérateur ;
- identifiants locaux explicites et nouveaux, entreprise de test nommée ;
- rôle et permissions explicites, non vides et compatibles avec
  `decide_authorization`, sans plafond de rôle recopié ni grant par défaut.

Le générateur valide la forme de la référence de preuve, pas l'authenticité du
sub : celle-ci doit être établie dans une étape autorisée séparée. Aucun domaine
e-mail, claim hd ou booléen ne crée de compte ou d'autorisation. Les champs
email/domain sont refusés. L'exemple propose le minimum reader/companies:read ;
ces droits sont explicites, jamais ajoutés automatiquement par le programme.

Cette première admission exige l'absence de sessions/transactions OIDC ainsi
que des tables entreprise/comptes/liens/appartenances/permissions vides. Elle
insère les cinq ensembles dans la même transaction, sans upsert ni rattachement
d'un compte existant. Les quatre séquences concernées sont ajustées par ALTER
SEQUENCE RESTART transactionnel, jamais par setval/nextval. Un identifiant en
conflit ou inférieur au maximum attendu fait échouer l'ensemble. Ce chemin
n'est pas un outil général d'administration des comptes.

## Procédure future — ne rien exécuter dans GOOGLE-04B

1. Faire valider le code, les sources approuvées et les plans. Autoriser ensuite
   séparément l'instance/base vide, son compte bootstrap, le stockage dédié,
   pg_hba/TLS/SCRAM, les fichiers et ACL privés. Observer les véritables OID,
   marqueurs et empreintes, sans réutiliser les ressources DEV/ACT-5.
2. Préparer `config.json` et la CA dans le répertoire privé GOOGLE-03. Produire
   hors connexion les deux formes du plan schéma, avec la même configuration :

```powershell
# Depuis D:\projets\industrial-predict ; sorties à enregistrer en privé,
# sous des noms nouveaux, en UTF-8 sans BOM, uniquement après exit code 0.
& '.\backend\.venv\Scripts\python.exe' -B '.\infra\oidc-isolated\provision.py' schema --config 'D:\IndustrialPredict-OIDC-Isolated\config.json'

# Seulement après revue de la sortie précédente et autorisation humaine :
& '.\backend\.venv\Scripts\python.exe' -B '.\infra\oidc-isolated\provision.py' schema --config 'D:\IndustrialPredict-OIDC-Isolated\config.json' --commit --approved-sha256 '<SHA256_DU_PLAN_REVU>' --confirm COMMIT-SCHEMA-OIDC-ISOLATED
```

3. Après autorisation SQL distincte, utiliser un client psql approuvé, sans
   psqlrc, avec mot de passe demandé interactivement et TLS explicite. Exemple
   de paramètres seulement (l'artefact privé doit déjà être relu et approuvé) :

```powershell
psql -X -W --dbname="host=127.0.0.1 port=55444 dbname=industrial_predict_oidc_isolated user=oidc_isolated_admin sslmode=verify-full sslrootcert='D:/IndustrialPredict-OIDC-Isolated/postgres-ca.pem' gssencmode=disable connect_timeout=3" --set=approved_plan_sha256='<SHA256_DU_PLAN_REVU>' --set=approved_confirmation=COMMIT-SCHEMA-OIDC-ISOLATED --file='D:/IndustrialPredict-OIDC-Isolated/schema.approved.sql'
```

   Le client doit être lancé sans variables libpq PG* héritées et avec un binaire
   explicitement localisé/versionné. GOOGLE-04A a trouvé psql 18.4 hors PATH ; sa
   sélection/compatibilité pour cette recette devra être validée avant emploi.
   Une exécution ROLLBACK de répétition n'est elle-même autorisée qu'après revue.
4. Confirmer le commit, puis qualifier séparément le catalogue avec les vraies
   identités appropriées, sans démarrer le runtime. Définir le mot de passe
   applicatif en privé et vérifier le vrai login applicatif via les contrôles
   GOOGLE-03. Un code retour psql seul ne suffit pas à déclarer l'environnement prêt.
5. Faire vérifier le sub et ses preuves ; préparer le fichier privé identity.json.
   Générer d'abord `identity --config <chemin exact> --identity <répertoire privé>/identity.json`
   (ROLLBACK), puis après revue la forme `--commit --approved-sha256 <SHA propre au
   plan identité> --confirm COMMIT-IDENTITY-OIDC-ISOLATED`. Exécuter avec la même
   procédure psql, ses propres artefacts, `approved_confirmation=COMMIT-IDENTITY-OIDC-ISOLATED`
   et une autorisation distincte. Confirmer
   les données et les permissions par une lecture indépendante autorisée.
6. Autoriser séparément FastAPI/Nginx/Angular puis le premier clic Google.
   Le lancement et le clic restent hors de cette procédure de préparation.

## Arrêt, incertitude et reprise

En cas d'erreur avant COMMIT : arrêt sur erreur, transaction annulée à la fermeture
de la connexion. Ne pas poursuivre dans une session SQL en erreur. La DDL, les
rôles, grants, données et RESTART de séquences appartiennent à cette transaction.

Perte de connexion pendant COMMIT : état **inconnu**, jamais succès, aucune
réexécution automatique. Garder tous les runtimes fermés, conserver plan et
diagnostics sans secrets, puis autoriser une observation indépendante. Si le
commit est confirmé et tous les postcontrôles passent, continuer vers l'étape
suivante ; s'il est confirmé absent et la base/rôles correspondent exactement
au baseline vide, faire approuver une nouvelle tentative. Tout autre état exige
une décision de reprise dédiée. Aucun DROP, nettoyage, restauration ou adoption
automatique d'objets préexistants n'est fourni. Le plan schéma refuse un second
passage après succès ; le plan première identité refuse aussi une répétition.

## Validation de ce lot

Seuls les tests ciblés hors connexion sont exécutés :

```powershell
& '.\backend\.venv\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider infra/oidc-isolated/test_provision.py
git diff --check
```

Les tests bloquent moteurs/connexions PostgreSQL, sockets, processus externes,
Google, Docker et Uvicorn. Ils vérifient la compilation SQL native, les refus de
configuration DEV/incomplète, les gates d'approbation, l'absence de grant implicite
par domaine, la matrice d'ACL, chaque définition/check de fonction et la
compatibilité du vrai garde GOOGLE-03 sur un catalogue simulé. **Ils ne sont pas
une qualification SQL réelle**, ni une attestation de stockage, de TLS effectif,
de pg_hba, de grantor PostgreSQL ou de commit durable.

Résultat de préparation GOOGLE-04B : **47 tests ciblés réussis** ;
`git diff --check` sans erreur. Les cinq fichiers ACT-5 ont conservé leurs
empreintes SHA-256 initiales. Aucun accès SQL/Docker, provisioning réel,
démarrage de service, appel Google, commit ou push n'a été réalisé.

Validation finale : correction du contrôle de confirmation côté SQL, avant
toute écriture (distinction REVIEW/COMMIT et schéma/identité). **11 tests ciblés
réussis, 40 non sélectionnés** ; la suite entière n'a pas été relancée. Cette
vérification reste hors connexion et ne qualifie pas PostgreSQL réellement.
