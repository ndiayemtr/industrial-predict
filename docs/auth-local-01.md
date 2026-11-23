# AUTH-LOCAL-01 — Admission locale professionnelle

Suivi : [AUTH-LOCAL-01B](auth-local-01b.md) raccorde le lanceur local et traite les blocages de ce bilan initial. Les opérations PostgreSQL, les droits et le provisioning restent soumis à approbation ; aucune recette Chrome réelle n’est revendiquée.

Admission et formulaire implémentés et testés hors ligne. **Recette Chrome réelle non effectuée ; activation bloquée par les prérequis PostgreSQL/runtime ci-dessous.** Aucun provisioning, changement de base, commit ou push effectué.

## Livraison

- Formulaire e-mail/mot de passe sur la véritable page Angular `/connexion`, avec `main.ts`, `appConfig`, les composants et le service professionnels existants. `local-auth` est une configuration du même frontend, sans nouveau point d’entrée ni application de démonstration.
- `LocalPasswordLogin` vérifie un credential préexistant et utilise `PostgresApplicationSessionStore.create(require_company_access=True)`. Le nouveau validateur de preuve est exécuté sous le verrou utilisateur, dans la transaction qui crée la session. Les sessions Google gardent leur chemin par défaut, sans ce validateur.
- Identité locale : `issuer = urn:industrial-predict:local-password:v1`, `subject = UUID interne du credential`, lié à un `LocalUserRecord` par un lien `ExternalIdentityRecord` distinct. Aucun rattachement par e-mail Google, création de compte ou attribution d’appartenance pendant la connexion.
- Argon2id explicite : 19 MiB, 2 itérations, parallélisme 1, sel aléatoire de 16 octets. Le helper administratif exige 15 à 128 caractères ; aucun trimming du mot de passe. Les hashes d’un autre profil sont refusés, sans réhachage automatique. E-mails ASCII normalisés en minuscules, uniques globalement pour ce premier formulaire sans sélecteur d’entreprise. [API argon2-cffi](https://argon2-cffi.readthedocs.io/en/stable/api.html).
- Compteurs PostgreSQL partagés : 5 tentatives par e-mail/15 min, 30 par IP/15 min, 60 globales/minute. Toutes les tentatives comptent ; réservation validée avant la transaction d’authentification, donc conservée après un mauvais mot de passe ou un rollback. Pas de confiance aux en-têtes forwarded pour choisir l’IP. Nettoyage des compteurs de plus d’un jour lors des réservations. Ces seuils conservateurs sont destinés au pilote.
- Erreur 401 identique pour compte absent, mot de passe incorrect, compte suspendu ou absence de droits ; 429 avec Retry-After pour limitation ; 403 pour origine/périmètre runtime interdit ; 503 pour indisponibilité. Vérification factice Argon2 pour compte absent. Les erreurs de validation ne reflètent jamais le corps de connexion.
- HTTPS et même origine, POST JSON borné à 4096 octets, champs supplémentaires/doublons refusés. Aucun cookie de session supplémentaire. Bearer conservé uniquement en mémoire, jamais en URL ou stockage navigateur. Le champ mot de passe est vidé dès la soumission. Les traces SQL doivent masquer les paramètres ; ne pas activer de capture des corps HTTP/APM.
- Après réception du jeton, `/api/v1/auth/me` reste obligatoire avant l’ouverture du Dashboard. Profil, permissions serveur, expiration, annulation et logout utilisent la gestion existante. Rechargement = nouvelle connexion. Une réponse perdue après commit ne provoque pas de nouvelle émission automatique.
- Readiness locale `/api/v1/auth/local/readiness` distincte de la readiness Google existante ; le formulaire local et le bouton Google ont chacun leur disponibilité. Le login local ne lit aucun secret Google.

## Schéma préparé, non appliqué

`backend/local_auth/schema.sql` est un **artefact SQL à approuver**, pas une migration activée. Il ajoute seulement :

1. `public.local_credentials` : utilisateur, UUID interne unique, lien d’identité unique avec FK composite existante, e-mail unique, hash Argon2id.
2. `public.local_login_buckets` : empreinte de clé de limitation, début de fenêtre, compteur et index temporel.

Aucune modification de `application_sessions`, des tables Google, des appartenances ou des tables métier. Le rôle de connexion doit avoir SELECT sur les credentials et SELECT/INSERT/UPDATE/DELETE sur les compteurs ; aucun droit d’écriture de credentials ni de création de compte/appartenance. L’UUID, le rattachement utilisateur et le lien local sont immuables : aucun chemin de modification n’est livré. Les futures opérations administratives sur credentials doivent verrouiller l’utilisateur avant toute modification et révoquer ses sessions dans la même transaction.

## Prérequis exacts pour Chrome

Le code est volontairement inactif tant que `LocalPasswordLogin(enabled=True, ...)` et `install_local_auth(...)` ne sont pas appelés explicitement sur le runtime professionnel qualifié. Les runtimes existants continuent de répondre 404 aux nouvelles routes sans cette installation.

Blocages constatés en lecture du lanceur `infra/development/manage.py` :

- `inspect_runtime_schema()` exige exactement les tables métier/B2B historiques et `alembic_version` ; il refusera les deux nouvelles tables.
- `prepare_auth_only_app()` et son garde commun exigent le secret Google. Sans adaptation ciblée, cette dépendance empêcherait une disponibilité réellement indépendante de la connexion locale.
- Aucun profil/commutateur du lanceur ne branche encore l’installateur local. Les migrations générales restent volontairement inertes et ne publient pas cette évolution.

**Plus petite action restante** : faire approuver les deux tables et leurs ACL sur la destination DEV existante ; étendre uniquement la qualification et l’assemblage professionnel pour reconnaître ce schéma, ajouter une sélection locale explicite et appeler l’installateur avant le service. La garde commune de session/profil doit qualifier la destination, le schéma, les droits et les fonctions B2B sans dépendre du secret Google ; les contrôles Google restent sur son propre parcours. Il ne faut ni remplacer cette garde par un booléen/no-op, ni contourner les catalogues/empreintes existants. Le lanceur et les cinq fichiers ACT-5 n’ont pas été modifiés dans ce lot.

Le point d’intégration fourni est :

```python
login = LocalPasswordLogin(
    runtime=app.state.b2b_auth_runtime,
    qualification_guard=approved_local_schema_and_acl_guard,
    enabled=True,
)
install_local_auth(app, login=login, profile=approved_browser_profile)
```

Les deux gardes ci-dessus doivent être des vérifications réelles approuvées du même runtime ; ce fragment n’est pas un lanceur autonome ni une autorisation d’appliquer le schéma.

Ensuite seulement, provisionner deux pilotes sur ordre et sous l’autorité de l’administrateur de chaque entreprise : comptes actifs, liens locaux avec UUID distincts, credentials, appartenances et permissions explicites. Si les administrateurs n’existent pas encore, leur amorçage doit être approuvé séparément. Aucun provisioner réel n’est livré ou exécuté ici. Saisir les mots de passe via une invite masquée dans l’outil administratif approuvé, sans argv/logs/fichier Git ; transmettre individuellement par canal privé. Pour le Dashboard, les permissions requises sont `companies:read`, `assets:read`, `measurements:read`.

## Commandes et recette

Commandes exécutables dès maintenant, sans base :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict'
& backend/.venv/Scripts/python.exe -m pip install argon2-cffi==25.1.0
& backend/.venv/Scripts/python.exe -B -m pytest tests/core/test_local_auth.py tests/core/test_application_session_store.py tests/b2b_runtime/test_browser_auth.py tests/b2b_runtime/test_auth_readiness.py -q -p no:cacheprovider

Set-Location -LiteralPath 'D:\projets\industrial-predict\frontend'
node ./node_modules/@angular/cli/bin/ng.js test --watch=false --include='src/app/features/auth/local-auth.spec.ts' --include='src/app/features/auth/professional-auth.service.spec.ts' --include='src/app/features/auth/fastapi-professional-auth.service.spec.ts' --include='src/app/features/auth/fastapi-auth-readiness.service.spec.ts' --include='src/app/features/auth/professional-connection.spec.ts' --include='src/app/features/auth/isolated-auth-configuration.spec.ts' --include='src/app/features/auth/professional-dashboard.spec.ts'
node ./node_modules/@angular/cli/bin/ng.js build --configuration local-auth
```

Build préparé dans `frontend/dist/industrial-predict-ui-local-auth/browser`. Il faudra le servir sur l’origine professionnelle exacte `https://localhost:4443` avec l’assemblage autorisé. `ng serve`, le serveur DEV fictif 4450 et le profil professionnel actuel non étendu ne constituent pas une recette de cette admission. **Aucune commande de démarrage local opérationnelle n’est revendiquée avant l’extension ciblée du lanceur décrite ci-dessus.**

Après satisfaction des prérequis :

1. Contrôler `GET https://localhost:4443/api/v1/auth/local/readiness` : 200 avec profil `local-auth`. En cas de 404/503, arrêter la recette ; ne pas forcer l’ouverture côté Angular.
2. Chrome : `https://localhost:4443/connexion`, saisir le pilote A, vérifier le Dashboard réel de son entreprise, puis logout. Refaire pour B. Vérifier mauvais mot de passe et limitation temporaire.
3. Vérifier dans Réseau les réponses `/local/login`, `/me` et `/logout`, sans exporter leurs corps/jetons. Après logout et expiration, l’ancien Bearer doit être refusé. Les accès à une autre entreprise doivent être refusés côté serveur.
4. Vérifier séparément le parcours Google existant dans sa configuration qualifiée. Une indisponibilité Google ne doit pas fermer le parcours local une fois l’assemblage commun adapté.

Le parcours Équipements professionnel demeure hors de ce lot : aucune page métier ni nouvelle route de lecture d’équipements n’a été modifiée. L’interface existe, mais son branchement professionnel n’est pas rendu disponible par l’ajout de l’authentification.

## Validation obtenue

- **122 tests backend réussis, plus 34 sous-tests**, sur quatre fichiers. Argon2 réel, A/B, profil et permissions, refus croisés avant lecture, anonyme, jeton DEV, compte suspendu, droits retirés, expiration, logout, compteur compte/IP/global, service recréé, réponse sans secret après commit incertain, même origine, activation explicite et surface Google/B2B inchangée. SQL/ASGI synthétiques ; aucune preuve PostgreSQL réelle ni concurrence PostgreSQL revendiquée.
- **163 tests Angular réussis sur sept fichiers** : formulaire professionnel réel, effacement du champ, transport sans persistance, chargement du profil, navigation Dashboard, refus 401/403/429/503, expiration/logout et disponibilités locale/Google indépendantes ; tests existants de connexion, transport, configuration et Dashboard préservés.
- Build professionnel `local-auth` réussi ; `git diff --check` conforme. Argon2 installé uniquement dans le venv du projet. Les tests ASGI Windows ont été exécutés hors sandbox pour la paire interne asyncio, avec SQL/réseau externes interdits par les fixtures.
- Cinq fichiers ACT-5 : SHA-256 avant/après identiques. Aucun accès à PostgreSQL, aucun mot de passe réel, aucune donnée pilote, aucun appel Google réel, aucun changement d’infrastructure.

## Fichiers du lot

Modifiés :

- `backend/app/application_session_store.py`
- `backend/app/b2b_runtime.py`
- `backend/requirements.txt` (encodage UTF-16 existant préservé)
- `frontend/angular.json`
- `frontend/src/app/features/auth/professional-auth.model.ts`
- `frontend/src/app/features/auth/professional-auth.service.ts`
- `frontend/src/app/features/auth/fastapi-professional-auth.service.ts`
- `frontend/src/app/features/auth/fastapi-auth-readiness.service.ts`
- `frontend/src/app/features/auth/isolated-auth-configuration.ts`
- `frontend/src/app/features/auth/pages/professional-login/professional-login.component.ts`
- `frontend/src/app/features/auth/pages/professional-login/professional-login.component.html`
- `frontend/src/app/features/auth/pages/professional-login/professional-login.component.scss`
- `tests/b2b_runtime/test_browser_auth.py`

Ajoutés :

- `backend/app/models/local_credential.py`
- `backend/app/local_auth.py`
- `backend/app/api/routes/local_auth.py`
- `backend/app/api/routes/local_auth_paths.py`
- `backend/local_auth/schema.sql`
- `tests/core/test_local_auth.py`
- `frontend/src/app/features/auth/auth-deployment.local.ts`
- `frontend/src/app/features/auth/local-auth.spec.ts`
- `docs/auth-local-01.md`
