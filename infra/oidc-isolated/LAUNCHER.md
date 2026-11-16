# GOOGLE-03 — lanceur auth-only indépendant de DEV

Préparation logicielle uniquement. Aucune connexion PostgreSQL, commande Docker,
création d'instance, migration, restauration, attribution de droits ou connexion
Google n'est effectuée par les tests de ce lot. Aucun service n'est démarré.

## Point d'entrée futur

Le chemin est `infra/oidc-isolated/launch.py`, distinct de `development/manage.py`.
Seule sélection CLI : `run --profile oidc-isolated --config <chemin exact>`.
Les autres actions, profils et options d'endpoint sont refusés avant lecture de
configuration. Importer le module ne crée ni moteur ni transport ni application.

**Commande future seulement, après autorisation opérationnelle distincte :**

```powershell
Set-Location D:\projets\industrial-predict
& '.\backend\.venv\Scripts\python.exe' -B '.\infra\oidc-isolated\launch.py' run --profile oidc-isolated --config 'D:\IndustrialPredict-OIDC-Isolated\config.json'
```

Cette commande ouvre de vraies connexions PostgreSQL pour qualifier l'instance,
puis lance Uvicorn uniquement si tous les gardes passent. Elle ne provisionne
rien. Ne pas l'utiliser pour vérifier le logiciel avant autorisation.

## Configuration privée explicite

Le répertoire exact est `D:\IndustrialPredict-OIDC-Isolated`.
Il ne peut être le dépôt ou le répertoire privé DEV. Aucun fallback .env, profil
DEV, URL SQL libre, chemin de secret configurable ou variable d'activation.
Les liens/jonctions redirigeant les fichiers hors de leur chemin sont refusés.
L'ancien emplacement `D:\integration\industrial-predict\oidc-isolated` est
explicitement refusé, même si ses fichiers existent. Aucune jonction depuis cet
ancien chemin ne doit être utilisée. Seuls les cinq noms de fichiers privés
énumérés par `launch.PRIVATE_FILES` peuvent être ouverts par ce composant.

Le plan GOOGLE-05A doit utiliser cette même racine pour les sources des montages
Docker en lecture seule et les fichiers TLS/bootstrap, sans monter la clé privée
de CA. Aucun chemin privé n'est ajouté à la configuration JSON. La racine doit
être créée avec DACL protégée dès l'origine, propriétaire opérateur et accès
limité à l'opérateur, SYSTEM et Administrateurs. Les ancêtres doivent rester sans
DELETE_CHILD/WRITE_DAC/WRITE_OWNER pour les utilisateurs non autorisés ; la racine
du volume D: n'est pas un répertoire renommable. Ces vérifications Windows
restent opérateur : le lanceur ne certifie ni propriétaire ni DACL NTFS.

Validation ciblée de l'alignement GOOGLE-05A-PATH (fichiers entièrement simulés,
aucun répertoire, certificat ou secret généré) :

```powershell
& '.\backend\.venv\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider infra/oidc-isolated/test_private_paths.py
```

Résultat : **40 tests ciblés réussis**. Les suites utilisant les fixtures de
certificats/répertoires temporaires ne sont pas relancées pour cet alignement.

Fichiers requis, à préparer séparément après approbation :

| Fichier privé | Contrat |
|---|---|
| `config.json` | Objet fermé conforme à `config.json.example`, doublons interdits |
| `postgres-ca.pem` | CA PEM dédiée, valide, BasicConstraints CA=true ; SHA-256 exact |
| `postgres-app-password.txt` | Nouveau mot de passe isolé, 64 caractères hexadécimaux minuscules |
| `google-client-secret.txt` | Secret Web serveur, ASCII visible sans espace, 1–4096 caractères |

Les deux secrets acceptent au plus une fin de ligne finale. Les ACL Windows
privées sont un prérequis opérateur ; le lanceur ne les certifie pas. Aucun de
ces fichiers privés n'est inclus dans ce lot. L'exemple comporte volontairement
des valeurs invalides : il ne peut pas démarrer tel quel. Les OID, UUID, empreintes
et identifiants système doivent être observés réellement, jamais inventés.

Le mot de passe et le secret Google sont lus seulement après validation de la
destination et de la CA. Les modifications de config/CA ou l'introduction de
variables `PG*` arrêtent les vérifications suivantes. Les modifications de
coordonnées exigent un arrêt et une nouvelle activation autorisée.

## Destination fermée et identité indépendante

| Paramètre | Valeur obligatoire |
|---|---|
| PostgreSQL | `127.0.0.1:55444`, base `industrial_predict_oidc_isolated` |
| Version | PostgreSQL `170010` (17.10) |
| Cluster | `industrial-predict-oidc-isolated`, system_identifier nouveau observé |
| Marqueur | `app.oidc_isolated_instance_id`, UUID nouveau observé |
| Rôle applicatif | `oidc_isolated_app`, LOGIN, NOINHERIT, sans privilèges élevés ni héritages |
| Propriétaire du schéma/tables | `oidc_isolated_migrator` |
| Propriétaire des fonctions | `oidc_isolated_lock_owner`, NOLOGIN, NOINHERIT, sans privilèges élevés |
| TLS PostgreSQL | `verify-full`, CA dédiée vérifiée, chiffrement observé côté serveur |
| FastAPI | `127.0.0.1:8002`, forwarded headers fiables depuis `127.0.0.1` seulement |
| Origine navigateur | `https://localhost:4443` |
| Callback | `https://localhost:4443/auth/oidc/google/callback` |

Les ports DEV/P101/qualification existants, le nom de base et de cluster DEV,
les rôles `ui47_*`, le marqueur DEV connu, l'OID 16384 et les identifiants de
cluster DEV/source connus sont exclus. Le catalogue refuse aussi la présence
de tout rôle `ui47_*` et de tout marqueur `app.development_instance_id` non vide.
Le rôle/session_user réels doivent tous deux être `oidc_isolated_app`.

Les valeurs de configuration sont refusées avant création du moteur. L'identité
réelle est vérifiée en transaction READ ONLY avant montage et à chaque requête
auth. Si le port approuvé était mal redirigé, la connexion TLS et les observations
SQL initiales seraient nécessaires pour constater le décalage ; aucun démarrage
HTTP ni opération OIDC/session n'est autorisé sur cette identité divergente.
Le certificat serveur PostgreSQL doit être valide pour l'adresse `127.0.0.1`
(SAN IP), avec une chaîne reconnue par la CA privée approuvée.
La séparation physique de l'instance et du stockage devra être attestée par
l'opérateur ; ces tests ne la démontrent pas.

## Schéma, fonctions et ACL requis

La révision attendue reste `b2b_0002_analyze`. Le catalogue conserve la structure
complète existante : les huit tables industrielles, les six tables B2B et
`alembic_version`, ainsi que les onze séquences, avec propriétaires exacts.
Aucune migration n'est exécutée ou offerte par le lanceur. Une base vide échoue.

Le profil isolé renforce la séparation : aucun droit sur les tables industrielles,
aucun droit sur les séquences, aucun CREATE/TEMP ; lecture seule d'alembic_version.
Les six tables B2B gardent exactement la matrice candidate de `b2b_activation.matrix` :
lectures par colonnes, INSERT sessions/transactions, UPDATE des seules colonnes
de cycle de vie des sessions, DELETE des transactions OIDC ; pas de provisioning
de comptes, identités, appartenances ou permissions par l'application.

Les cinq fonctions `b2b_lock.lock_*_v1` restent obligatoires. `isolated_catalog.py`
réutilise **tous** les contrôles existants de `b2b_locks.checks` : signatures,
propriétaire, SECURITY DEFINER, volatilité, search_path, corps/empreintes,
EXECUTE, ACL/PUBLIC/délégations et droits du propriétaire. Seuls les trois noms
de rôles fixes et l'empreinte du corps contenant le prédicat `session_user` sont
transposés. Aucune identité observée n'est maquillée et aucun SET ROLE n'est fait.

`isolated_catalog.lock_functions()` fournit hors connexion les cinq spécifications
exactes (arguments, résultat, corps et empreinte) du contrat isolé. Ce n'est pas
un installateur : le provisionnement séparé devra utiliser ces rôles isolés,
sans exécuter les scripts d'installation DEV. Les tests vérifient la conservation
intégrale des contrôles et le refus individuel de chaque garde de fonction.

L'application doit aussi pouvoir lire les catalogues d'identité et appeler
`pg_control_system()` pour vérifier le system_identifier. Ces droits techniques
ne doivent pas être remplacés par un rôle superutilisateur.

## Assemblage et surface HTTP

Un unique SqlRuntime alimente les stores et les routes via `install_google_b2b`
et le vrai `BrowserAuthProfile`. Aucun import de `manage`, du profil privé DEV,
de `app.main` ou de `app.core.database` ; aucun ancien CRUD n'est monté.
Seuls les cinq chemins auth de GOOGLE-02 existent : pas de health/identity/docs.

Le garde travaille en READ ONLY, avec statement_timeout 15 s, lock_timeout 5 s,
ROLLBACK systématique. Le moteur utilise NullPool, TLS explicite, echo=False,
hide_parameters=True ; aucune relance applicative du fournisseur ou de la base.
Uvicorn n'a pas d'access logs ; les erreurs CLI sont génériques, sans traceback.
Le transport Google et le runtime SQL sont fermés au shutdown par leur lifespan.

Le HTTPS reste celui du modèle Nginx GOOGLE-02, non déployé. L'authentification
Google conserve state/nonce/PKCE, validation cryptographique et admission B2B.
Le readiness ne prouve ni l'acceptation du client Google ni l'admission d'un compte.

## Validation logicielle sans accès externe

Depuis la racine, seule la suite ciblée du nouveau lanceur :

```powershell
& '.\backend\.venv\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider infra/oidc-isolated/test_launch.py
git diff --check
```

Les fichiers/certificats sont synthétiques en répertoire temporaire. Les vrais
gardes exécutent leurs requêtes contre un catalogue simulé ; SQLAlchemy/psycopg,
réseau, processus externes et Uvicorn réel sont interdits par les tests. ASGI
est exercé en mémoire. Les 169 tests Angular et le build GOOGLE-02 ne sont pas
relancés. Aucun résultat synthétique ne constitue une qualification PostgreSQL.

Résultat GOOGLE-03 : **99 tests ciblés réussis**, comprenant les refus de
configuration/identité DEV, TLS, schéma/ACL, chacun des gardes de verrouillage,
la surface ASGI fermée, le readiness frais, le lifespan et l'échec de bind simulé.
Sous Windows, les trois tests utilisant asyncio préparent uniquement sa paire
de sockets interne avant d'interdire les connexions applicatives. La sandbox
bloquant cette paire, la passe complète a été exécutée avec autorisation locale,
sans service externe. `git diff --check` est sans erreur. Les cinq fichiers
ACT-5 ont conservé leurs empreintes SHA-256 initiales ; aucun commit/push.

## Prérequis avant une future opération réelle

Autorisation humaine distincte pour l'instance/stockage/réseau isolés, CA/TLS,
schéma/contraintes/révision, rôles/fonctions/ACL, identité `(issuer, sub)` déjà
provisionnée avec entreprise/appartenance/permission, fichiers privés, client
Google et HTTPS. Les secrets doivent être nouveaux et propres à cet environnement.

Une qualification réelle, explicitement autorisée, devra attester les identités,
le catalogue, les commits/verrous et la séparation de DEV avant le premier clic.
Puis seulement autoriser le lancement de la commande ci-dessus et le proxy.
**S'arrêter avant `/auth/oidc/google/start` tant que le clic Google réel n'est pas
autorisé** : cette route écrit une transaction et redirige vers Google.

GO sous conditions pour préparer/revoir ce plan d'environnement ; NO-GO pour
une exécution ou un clic réel sans ces validations et autorisations.
