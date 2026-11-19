# AUTH-B2B-01 — premier Dashboard professionnel Angular

18 novembre 2026. **Développement hors connexion réelle terminé ; activation et
recette Google/DEV non effectuées.** Aucun compte professionnel externe, lien
OIDC exact ou droit réel n'est approuvé. `company_id=2` est uniquement la référence
technique demandée, jamais une autorisation implicite ou une valeur par défaut.

## Existant réutilisé et constat ciblé

| Élément | Existant réutilisé | Raccordement ajouté |
|---|---|---|
| Identité | GoogleOidcClient professionnel, validation des claims, PKCE/state/nonce, transactions persistées et cookie de liaison navigateur | Aucun nouveau flux OIDC ; Google Identity Test reste distinct et interdit dans GoogleSessionLogin |
| Admission | admit_caller, SqlIdentityLookup, local_users et external_identities liés par issuer/subject exacts | Aucun auto-provisionnement, rapprochement par email ou domaine |
| Entreprise/rôle | company_memberships et membership_permissions, decide_authorization et plafonds des rôles | Contrat Dashboard demandant trois grants explicites dans la même entreprise |
| Session | PostgresApplicationSessionStore, contrôle du compte/lien/appartenances frais, expiration/révocation, bearer en mémoire, /me et /logout | Réemploi du contrôle transactionnel avant chaque lecture Dashboard |
| Backend DEV | manage.py et mode auth-only avec qualification réelle du même moteur officiel | Mode CLI professionnel explicite, ancienne surface auth-only préservée |
| Angular | /connexion, popup contrôlée, validation stricte du profil /me, readiness réel | Navigation vers une entreprise autorisée, guard et vue Dashboard professionnelle dédiée |
| Dashboard | DashboardService, repositories, DTO et composants de synthèse/KPI existants | Adaptateur de lecture sécurisé, sans les catalogues/CRUD historiques |

L'ancienne API `/api/v1/dashboard` utilise `get_db` historique et ne constitue
pas une API B2B. Elle n'est **jamais montée** par ce parcours. Le nouveau mode
ne modifie pas la sécurité de l'application historique `app.main` : ne pas
exposer celle-ci comme backend professionnel.

Contrôle local sans secret ni SQL : les fichiers
`D:\integration\industrial-predict\development\auth-only.json` et
`D:\integration\industrial-predict\development\google-client-secret.txt`
sont absents au moment du contrôle. Le runtime professionnel DEV n'est donc
pas prêt à démarrer via ce lanceur. Aucun état réel PostgreSQL/TLS/ACL ni accès
Google Workspace n'est attesté par ce lot. Le succès Google Identity Test déjà
documenté prouve seulement une identité de test, jamais une admission B2B.

## Parcours préparé

1. Le build professionnel exige l'origine HTTPS exacte et un readiness
   `profile=professional-dashboard`. Un readiness auth-only ou identity-test
   ne permet pas ce parcours. Les builds normaux restent désactivés.
2. Le clic « Continuer avec Google » utilise exclusivement le start OIDC
   professionnel existant. Aucun démarrage automatique de popup.
3. Le callback vérifie l'identité professionnelle puis exige le lien local exact,
   un compte actif et un accès explicite actif à une entreprise avant de créer
   la session. Aucun droit n'est déduit du domaine Workspace.
4. Angular attend `/me` ; la popup seule ne donne aucun accès. Avec une seule
   entreprise possédant les trois droits Dashboard, navigation automatique vers
   `/entreprises/<companyId>/dashboard`. Avec plusieurs entreprises admissibles,
   choix explicite depuis la connexion ; aucune entreprise arbitraire imposée.
5. Chaque lecture utilise uniquement
   `GET /api/v1/professional/dashboard?company_id=...&start_time=...&end_time=...`.
   Le serveur requalifie le runtime, vérifie le bearer et recharge le compte,
   le lien et les droits dans la transaction utilisée par DashboardService.
   Entreprise étrangère : refus avant toute lecture métier. Les verrous du store
   existant restent détenus jusqu'à la fermeture de la transaction.
6. La vue affiche les trente derniers jours et les synthèses existantes. Elle
   n'appelle aucun catalogue global et ne propose aucune écriture. Changer
   l'entreprise dans l'URL ne constitue pas une autorisation.
7. Déconnexion/expiration/perte du profil : données effacées et retour connexion.
   Un 401/403 de l'API retire immédiatement l'accès local. Le backend contrôle
   toujours les droits, indépendamment du guard Angular. Une révocation externe
   est constatée à la prochaine requête, sans garantie de retrait des données
   déjà affichées avant cette requête. Le rechargement du navigateur nécessite
   une nouvelle connexion, le bearer n'étant pas persisté.

Le backend conserve `b2b_runtime` historique absent ; seuls les cinq chemins
auth existants, les diagnostics DEV existants et cette unique lecture Dashboard
sont autorisés. Aucun CRUD n'est ouvert. La transaction Dashboard interdit le
commit et ferme sans commit, même après succès. Les réponses métier portent
`Cache-Control: no-store`. Les requêtes utilisent le transport Fetch auth dédié,
sans cookies API, sans redirection, sans cache ni bearer dans les intercepteurs
HTTP généraux. Les query supplémentaires ou dupliquées sont refusées.

## Rôle pilote à faire approuver, non attribué

Réutiliser **reader**, sans nouveau rôle ni migration. Proposition minimale pour
le Dashboard actuel : `companies:read`, `assets:read`, `measurements:read`, tous
trois stockés explicitement sur **la même appartenance active**. `assets:read`
couvre ici les synthèses du parc et de ses maintenances ; aucune permission
d'écriture maintenance ou analyse n'est nécessaire. Un rôle reader seul ne
donne aucun accès. Aucun grant n'est combiné entre plusieurs entreprises.

Le rôle PostgreSQL technique reste le rôle DEV existant et ses contrôles
historiques ; ce lot ne réduit ni n'étend ses privilèges. La restriction en
lecture seule s'applique à l'API professionnelle et au rôle applicatif B2B,
pas à un nouveau rôle PostgreSQL. Aucun SQL de provisioning n'est exécuté.

Avant toute attribution, faire approuver le compte professionnel, sa preuve
OIDC indépendante `(issuer, subject)`, l'entreprise et ces trois grants. Vérifier
administrativement les quatre associations existantes : compte actif,
external_identity exacte, membership actif reader, permissions explicites.
Ne pas utiliser le Gmail personnel de Google Identity Test, ni un subject
inventé, ni un callback refusé comme mécanisme d'inscription. Les identités
fictives de ce lot existent exclusivement dans les tests automatisés.

## Première recette réelle — après levée des prérequis

Prérequis externes indispensables :

- Compte professionnel pilote et attribution administrative approuvés comme
  ci-dessus. L'entreprise 2 ne doit être utilisée que si cette attribution est
  ensuite explicitement approuvée ; elle n'est pas préconfigurée dans le code.
- Runtime DEV existant qualifié : identité/destination, TLS/CA, révision,
  fonctions/verrous et ACL B2B, droits industriels historiques, même moteur
  officiel. Tout défaut doit être traité séparément, sans migration ou GRANT
  automatique de ce lot.
- Configuration privée auth-only existante à faire préparer conformément à
  `infra/development/AUTH_ONLY.md`, avec domaine Workspace approuvé et secret
  serveur. Elle reste `profile=auth-only` ; seul le sélecteur CLI explicite
  active la surface Dashboard. Le profil DEV de base reste b2b-preparation.
- Client Google professionnel autorisant le compte et le callback exact
  `https://localhost:4443/auth/oidc/google/callback` ; aucun secret côté Angular.
- Desserte HTTPS DEV déjà approuvée pour `https://localhost:4443`, certificat
  accepté sans contournement et routage de la SPA et des cinq chemins auth
  **plus** `/api/v1/professional/dashboard` vers le backend DEV officiel.
  Les forwarded headers doivent être reconstruits par l'entrée approuvée et
  les logs expurgés. Les serveurs/proxys Google Identity Test et oidc-isolated
  ne servent pas ce nouveau build. Si cette desserte n'existe pas, la recette
  reste bloquée ; aucun chantier TLS/Nginx n'est inclus ou lancé ici.

Commandes préparées, **non exécutées pour le démarrage** :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict\frontend'
node ./node_modules/@angular/cli/bin/ng.js build --configuration b2b-dashboard

Set-Location -LiteralPath 'D:\projets\industrial-predict'
& backend/.venv/Scripts/python.exe -B infra/development/manage.py api --config 'D:\integration\industrial-predict\development\config.json' --runtime-profile professional-dashboard --role ui47_app
```

Faire servir `frontend/dist/industrial-predict-ui-b2b-dashboard/browser` par
la desserte HTTPS DEV approuvée, avec repli SPA pour la route entreprise.
Le mode ordinaire `ng serve` n'active pas B2B. Ne pas changer de port, de cible
SQL ou de mode de confiance pour contourner un refus. Aucun lancement n'a été
effectué pendant ce développement.

Recette Angular et réseau à consigner, sans copier bearer/cookies/code OIDC :

| Cas | Manipulation | Résultat attendu |
|---|---|---|
| Avant connexion | Ouvrir /connexion à l'origine approuvée | Un titre Connexion professionnelle, bouton disponible seulement après readiness professionnel 200/no-store, aucune popup spontanée |
| Accès direct anonyme | Ouvrir /entreprises/2/dashboard | Retour /connexion ; aucun chargement métier ; API sans bearer 401 |
| Pilote approuvé | Cliquer Google avec le compte professionnel provisionné | Popup, callback, /me 200 puis seul Dashboard autorisé ; aucune requête CRUD globale |
| Présentation | Observer la page après succès | Entreprise exacte, période UTC et fin exclue, KPI et synthèses réels ; Actualiser et Se déconnecter ; aucune action d'écriture |
| Plusieurs entreprises | Compte explicitement autorisé à plusieurs entreprises | Choix parmi celles disposant des trois grants, aucun cumul de droits |
| Inconnu/non autorisé | Compte professionnel sans lien ou appartenance/grants | Refus ; aucune nouvelle session pour une identité inconnue/sans accès entreprise ; aucun Dashboard accessible |
| Suspendu/inactif | État administratif suspendu ou appartenance inactive | Refus callback ou 401/403 à la prochaine lecture, aucun retour métier |
| Grant incomplet | Retirer un des trois grants après un succès | Prochaine lecture refusée avant accès métier, profil local effacé |
| Interentreprises | Changer l'URL Angular et company_id API vers une autre entreprise | Guard Angular ou API refuse ; aucune donnée étrangère |
| Session expirée/révoquée | Expiration/révocation administrative puis Actualiser | 401/403, Dashboard effacé, retour connexion |
| Déconnexion | Cliquer Se déconnecter | Effacement immédiat, logout 204, ancienne session refusée ; reload sans session |
| Surface fermée | Demander /api/v1/dashboard ou /api/v1/companies | 404 dans l'assemblage professionnel |
| Google Identity Test | Utiliser son build et le Gmail personnel existants | Identité uniquement, aucune session B2B, aucune route professionnelle accessible |

Les variations administratives de recette demandent des identités et droits de
test approuvés ; ne pas suspendre ou révoquer un vrai utilisateur sans mandat.
Les captures de la page en état fermé puis du Dashboard réel restent à faire
pendant cette recette. Aucun faux Dashboard connecté n'est présenté comme réel.

## Validation automatisée effectuée

- **56 tests + 135 sous-tests** de politique et sessions : autorisé, inconnu,
  suspendu, rôle sans grant, identité/email/domaine non probants, séparation
  des entreprises, expiration et révocation.
- **93 tests ASGI** : 15 nouveaux cas Dashboard et régressions existantes du
  profil navigateur/readiness, dont refus avant service métier, changement de
  droits, origines, scope dupliqué/étendu, fermeture historique et inconnus au
  callback. Le double professionnel initialise désormais explicitement son
  marqueur identity_test=False ; les protections de production restent intactes.
- **1 test ORM** : événement SQLAlchemy réel interdisant le commit Dashboard et
  nettoyage du listener, sans moteur connecté.
- **16 tests du lanceur DEV**, dont trois nouveaux : sélection explicite,
  surface Dashboard seule, rejeu des gardes et refus de dérive TLS.
- **173 tests Angular dans neuf fichiers** : régressions auth/Google Identity
  Test/configuration, neuf nouveaux cas parcours/guard/rendu et quatre cas
  transport/readiness professionnel. Le test de rendu contrôle le périmètre
  affiché, la réutilisation des KPI et l'effacement à la déconnexion.
- Build **b2b-dashboard réussi**. Pas de build redondant des autres profils.
- `git diff --check` conforme.

Les tests ASGI et du lanceur utilisent uniquement des doubles SQL/OIDC et des
fichiers temporaires. Sur Windows, la paire interne de sockets asyncio bloquait
dans le sandbox ; ils ont réussi hors sandbox avec leurs interdictions réseau
applicatif/SQL/Google maintenues. Aucun résultat n'est une preuve de connexion
Google professionnelle, de PostgreSQL réel ou de recette visuelle navigateur.

Commandes ciblées reproductibles depuis la racine (tests Angular depuis frontend) :

```powershell
& backend/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider tests/core/test_authorization.py tests/core/test_caller_session.py tests/core/test_b2b_dashboard_scope.py tests/b2b_runtime/test_professional_dashboard.py tests/b2b_runtime/test_browser_auth.py tests/b2b_runtime/test_auth_readiness.py
& backend/.venv/Scripts/python.exe -B -m unittest discover -s infra/development -p test_auth_launcher.py -q
# Depuis frontend :
node ./node_modules/@angular/cli/bin/ng.js test --watch=false --include='src/app/features/auth/*.spec.ts' --include='src/app/app.config.spec.ts'
```

## Fichiers de ce lot

Backend :

- `backend/app/core/b2b_dashboard.py` (ajout)
- `backend/app/api/routes/b2b_dashboard.py` (ajout)
- `backend/app/api/routes/b2b_auth.py`
- `backend/app/b2b_runtime.py`
- `infra/development/manage.py`
- `infra/development/test_auth_launcher.py`
- `tests/b2b_runtime/test_professional_dashboard.py` (ajout)
- `tests/b2b_runtime/test_browser_auth.py`
- `tests/core/test_b2b_dashboard_scope.py` (ajout)

Frontend :

- `frontend/angular.json`
- `frontend/src/app/app.routes.ts`
- `frontend/src/app/features/auth/auth-deployment.b2b-dashboard.ts` (ajout)
- `frontend/src/app/features/auth/isolated-auth-configuration.ts`
- `frontend/src/app/features/auth/fastapi-auth-readiness.service.ts`
- `frontend/src/app/features/auth/fastapi-professional-auth.service.ts`
- `frontend/src/app/features/auth/professional-auth.model.ts`
- `frontend/src/app/features/auth/professional-auth.service.ts`
- `frontend/src/app/features/auth/professional-dashboard.guard.ts` (ajout)
- `frontend/src/app/features/auth/professional-dashboard.spec.ts` (ajout)
- `frontend/src/app/features/auth/professional-dashboard-transport.spec.ts` (ajout)
- `frontend/src/app/features/auth/professional-connection.spec.ts`
- `frontend/src/app/features/auth/pages/professional-login/professional-login.component.ts`
- `frontend/src/app/features/auth/pages/professional-login/professional-login.component.html`
- `frontend/src/app/features/dashboard/pages/professional-dashboard.component.ts` (ajout)
- `frontend/src/app/features/dashboard/pages/professional-dashboard.component.html` (ajout)
- `docs/auth-b2b-01.md` (ce document, ajout)

Les cinq fichiers DEV/ACT-5 déjà modifiés ou non suivis au début du lot
(`B2B_QUALIFICATION.md`, `b2b_deployment.py`, `b2b_qualification.py`,
`test_b2b_qualification.py`, `test_qualification_cycles.py`) sont conservés
octet pour octet, SHA-256 avant/après identiques. Le fichier
`test_restore_constraints.py` est également inchangé. Aucun fichier privé,
migration, Docker, PostgreSQL ou TLS n'est modifié. Aucun commit ni push.
