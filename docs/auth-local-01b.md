# AUTH-LOCAL-01B — Runtime professionnel local lançable

**Code prêt pour activation contrôlée. Aucun démarrage réel, SQL réel, provisioning, commit ou push effectué ; aucune connexion Chrome réelle revendiquée.** Ce lot résout les blocages de lanceur décrits dans AUTH-LOCAL-01.

## Blocages corrigés

- `manage.py api --runtime-profile professional-local --role ui47_app` sélectionne explicitement le parcours local. Il lit uniquement `local-auth.json`, jamais `auth-only.json` ou le secret Google. `google_enabled` doit être exactement `false` ; aucune route OIDC n’est installée.
- Le garde conserve destination/OID/cluster/marqueur DEV, PostgreSQL 17.10, TLS SQL verify-full, rôle non privilégié sans appartenance, révision B2B, propriétaires, séquences, droits métier et fonctions de verrouillage. Il exige les deux nouvelles tables et leur contrat exact : colonnes/types/nullabilité, clés uniques, FK composites, CHECK, index, absence de triggers utilisateur, droits effectifs et provenance des ACL. Une table quelconque supplémentaire reste refusée.
- Les profils Google conservent leur configuration et secret obligatoires. Leur qualification accepte soit le schéma historique exact, soit son extension locale complète et qualifiée, sans activer le login local. Une extension partielle ou défectueuse est refusée.
- `LocalPasswordLogin` AUTH-LOCAL-01 est raccordé au même `SqlRuntime`, au store `application_sessions`, aux routes professionnelles `/me`, `/logout` et Dashboard et aux autorisations existantes. Aucun compte ou droit par défaut, aucune session DEV fictive.
- Le même processus FastAPI sert **le build de l’application Angular professionnelle** et ses API sur `https://localhost:4443`, directement avec les fichiers du certificat existant. Aucune modification Nginx, aucun certificat généré, aucun proxy supplémentaire. Le port doit être libre ; aucun arrêt de service ni changement de port automatique. Les forwarded headers ne sont pas approuvés. Le marqueur du build évite de servir un autre frontend. La CSP de la page autorise ses scripts locaux et styles Angular ; les API gardent leur CSP restrictive.

## Schéma et opérations soumises à approbation

Le DDL préparé dans `backend/local_auth/schema.sql` est compatible structurellement avec les modèles et la FK B2B existante `(external_identities.id, user_id)`. La compatibilité PostgreSQL réelle reste à valider après approbation.

Le plan contrôlé **à relire** est `backend/local_auth/install.review.sql` : deux CREATE TABLE, index de nettoyage, puis seulement ces droits additionnels pour `ui47_app`, sans option de délégation :

| Table | Droits ajoutés |
|---|---|
| `local_credentials` | SELECT des cinq colonnes, aucun droit d’écriture |
| `local_login_buckets` | SELECT/INSERT des trois colonnes, UPDATE de `window_started` et `attempts`, DELETE sur la table |

Le plan vérifie destination, TLS, rôle migrator, révision `b2b_0002_analyze`, inventaire/propriétaires des tables et contrats B2B/verrous existants avant le DDL ; il contrôle les ACL ajoutées avant la fin de transaction. Il refuse des tables locales déjà présentes : aucune adoption, réparation ou suppression automatique. Il ne modifie ni les comptes, ni les appartenances, ni les sessions existantes, ni `alembic_version`. La publication Alembic générale reste inerte.

**Approbations encore nécessaires, distinctes de la préparation du code :**

1. Valider la destination, les fichiers SQL exacts et la sauvegarde existante selon la procédure administrative ; autoriser la répétition avec ROLLBACK.
2. Après revue du résultat, autoriser l’application des deux tables et des seuls droits ci-dessus avec COMMIT. Le démarrage requalifiera ensuite indépendamment les droits du rôle applicatif.
3. Autoriser la création administrative des deux pilotes et leurs appartenances dans deux entreprises DEV vérifiées en base. L’administrateur de chaque entreprise doit autoriser ce provisioning. UUID locaux distincts, issuer local AUTH-LOCAL-01, e-mails normalisés, hashes créés avec `hash_password` et saisie masquée, permissions explicites `companies:read`, `assets:read`, `measurements:read`. Aucun outil de provisioning automatique n’est ajouté ou exécuté.

Ne pas exécuter directement le DDL nu pour contourner ces contrôles. En cas de refus, arrêter et examiner la divergence ; aucun élargissement de droits ou changement de cible implicite.

## Commandes PowerShell préparées — SQL non exécuté

Depuis la racine, générer les deux variantes **hors ligne** ; la seconde diffère seulement par le COMMIT final. Cette génération ne demande aucun mot de passe et ne se connecte pas :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict'
$devConfig = 'D:\integration\industrial-predict\development\config.json'
$review = Join-Path $env:TEMP 'industrial-predict-local-auth.review.sql'
$apply = Join-Path $env:TEMP 'industrial-predict-local-auth.apply.sql'
& backend/.venv/Scripts/python.exe -B infra/development/local_auth_contract.py --output $review
& backend/.venv/Scripts/python.exe -B infra/development/local_auth_contract.py --output $apply --commit-plan
Get-FileHash -LiteralPath $review, $apply -Algorithm SHA256
```

**Les commandes suivantes nécessitent l’approbation correspondante.** Utiliser le client `psql` 17.10 déjà approuvé et un terminal privé sans capture/transcription du mot de passe. Il est demandé par l’invite masquée, jamais placé dans la commande. Le profil n’est pas affiché ; seule la CA approuvée et son empreinte sont vérifiées :

```powershell
$profile = Get-Content -LiteralPath $devConfig -Raw | ConvertFrom-Json
$ca = [string]$profile.b2b_transport.sslrootcert
if ((Get-FileHash -LiteralPath $ca -Algorithm SHA256).Hash.ToLowerInvariant() -ne $profile.b2b_transport.ca_sha256) { throw 'CA différente du profil approuvé' }
$caForLibpq = $ca.Replace('\','/').Replace("'", "\'")
$connection = "host=127.0.0.1 port=5434 dbname=industrial_predict_dev user=ui47_migrator sslmode=verify-full sslrootcert='$caForLibpq' gssencmode=disable connect_timeout=3"

# Après autorisation de répétition uniquement : DDL et GRANT annulés par ROLLBACK.
psql -X --set=ON_ERROR_STOP=1 --password --dbname $connection --file $review
if ($LASTEXITCODE -ne 0) { throw 'Répétition refusée ; arrêter' }

# Après approbation distincte du fichier et de son SHA-256 : application persistante.
psql -X --set=ON_ERROR_STOP=1 --password --dbname $connection --file $apply
if ($LASTEXITCODE -ne 0) { throw 'Application refusée ; arrêter' }
```

La répétition réalise des écritures transactionnelles annulées : elle n’est donc pas une vérification autorisée implicitement et n’a pas été lancée. La procédure administrative et l’approbation de destination restent obligatoires même si les assertions SQL passent.

## Démarrage professionnel et Chrome

Prérequis de configuration : copier `infra/development/local-auth.json.example` vers `D:\integration\industrial-predict\development\local-auth.json`, puis remplacer **uniquement les deux chemins HTTPS d’exemple** par les références au certificat localhost et à sa clé déjà approuvés, hors Git. Aucun secret de connexion ni mot de passe dans ce JSON. La confiance du certificat dans Chrome n’est pas établie par les tests ; ne pas contourner une alerte. Aucun fichier privé ni certificat n’a été créé/modifié par ce lot.

Après les opérations approuvées ci-dessus et le provisioning administratif :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict'
# Dépendance AUTH-LOCAL-01, déjà installée dans le venv pendant ce travail :
& backend/.venv/Scripts/python.exe -m pip install argon2-cffi==25.1.0

# Build déjà préparé ; à refaire seulement si les sources Angular changent :
Set-Location -LiteralPath 'D:\projets\industrial-predict\frontend'
node ./node_modules/@angular/cli/bin/ng.js build --configuration local-auth
if ($LASTEXITCODE -ne 0) { throw 'Build refusé' }

Set-Location -LiteralPath 'D:\projets\industrial-predict'
& backend/.venv/Scripts/python.exe -B infra/development/manage.py api --config 'D:\integration\industrial-predict\development\config.json' --runtime-profile professional-local --role ui47_app
```

Le processus reste dans le terminal ; Ctrl+C l’arrête. Ni `ng serve`, ni le profil DEV fictif 4450, ni Nginx ne sont nécessaires à ce parcours. Le lanceur refuse les fichiers manquants, le port occupé, un build incorrect ou un état SQL non conforme.

Recette Chrome, à consigner sans exporter les mots de passe/jetons :

1. Ouvrir **https://localhost:4443/connexion**. Readiness locale 200 ; formulaire professionnel disponible, bouton Google indisponible. Aucun appel à Google. `/api/v1/auth/readiness` retourne 503 et les routes OIDC 404 dans ce profil désactivé.
2. Se connecter avec le pilote A : réponse `/local/login`, puis `/me` et Dashboard réel de son entreprise. Aucun choix arbitraire d’entreprise, aucune donnée B. Une navigation vers le Dashboard B doit être refusée par Angular ; les refus serveur interentreprises sont testés automatiquement.
3. Se déconnecter ; vérifier `/logout` 204 et l’effacement immédiat du profil. Un appel `/me` sans Bearer reçoit 401. Refaire avec B et constater son seul périmètre.
4. Vérifier un mauvais mot de passe et, si autorisé dans la recette, la limitation 429. Les tests automatiques couvrent aussi compte suspendu, jeton DEV, droits retirés, expiration, révocation et accès croisés serveur.
5. Un rechargement complet impose une nouvelle connexion : le Bearer n’est conservé qu’en mémoire. Les profils Google existants se testent séparément avec leurs commandes/configurations habituelles, sur un port disponible.

Les écrans métier sont inchangés. La consultation professionnelle des Équipements n’est pas ajoutée par ce lot ; seules les routes métier déjà autorisées du Dashboard sont ouvertes.

## Tests et fichiers de ce lot

**172 tests backend réussis + 214 sous-tests** : lanceur local, contrat de schéma/ACL, régressions des lanceurs Google et DEV, admission locale, sessions et surface Google/B2B. Après ajout des assertions SQL avant commit, les **11 tests locaux + 64 sous-tests** ont été rejoués avec succès. **10 tests Angular locaux réussis** ; build `local-auth` réussi, nécessaire pour son nouveau marqueur. SQL/catalogues synthétiques et HTTP ASGI en mémoire ; aucun PostgreSQL/Google réel. Exécution ASGI Windows hors sandbox pour la paire asyncio interne, avec interdiction des connexions externes par les fixtures. `git diff --check` conforme.

```powershell
& backend/.venv/Scripts/python.exe -B -m pytest infra/development/test_local_auth_launcher.py infra/development/test_auth_launcher.py infra/development/test_manage.py tests/core/test_local_auth.py tests/core/test_application_session_store.py tests/b2b_runtime/test_browser_auth.py tests/b2b_runtime/test_auth_readiness.py -q -p no:cacheprovider
# Depuis frontend :
node ./node_modules/@angular/cli/bin/ng.js test --watch=false --include='src/app/features/auth/local-auth.spec.ts'
```

Modifiés dans AUTH-LOCAL-01B : `infra/development/manage.py`, `frontend/angular.json`, et le renvoi de suivi dans `docs/auth-local-01.md`. Ajoutés :

- `backend/app/local_auth_runtime.py`
- `infra/development/local_auth_contract.py`
- `infra/development/test_local_auth_launcher.py`
- `infra/development/local-auth.json.example`
- `backend/local_auth/install.review.sql`
- `frontend/local-auth-public/local-auth-profile.json`
- `docs/auth-local-01b.md`

Les changements AUTH-LOCAL-01 déjà présents sont conservés. Les cinq fichiers ACT-5 ont des SHA-256 identiques avant/après ce lot. Aucune page métier, configuration Google existante, donnée réelle ou infrastructure modifiée.
