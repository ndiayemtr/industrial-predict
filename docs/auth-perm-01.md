# AUTH-PERM-01 — Administration de son entreprise

## État de livraison

Implémentation et build Angular local-auth prêts pour revue. Tests ciblés réussis.
Recette réelle à https://127.0.0.1:4443 non exécutée : l'activation de la nouvelle
permission en PostgreSQL nécessite une approbation humaine distincte.

Aucun accès PostgreSQL DEV, migration, script SQL, changement de permission,
commit ou push effectué dans ce lot. Le compte `admin@entreprise2.com` n'a pas été
modifié. Aucun composant, formulaire, frontend, mécanisme d'authentification,
base ou environnement Docker créé. Les changements Git préexistants sont conservés.

## Comportement et permissions

- `companies:read` : consultation existante inchangée.
- `companies:update` : octroi explicite sur une appartenance active ; plafond du
  rôle `company_admin`, sans attribution automatique liée à ce rôle.
- `companies:create` : permission définie, absente des plafonds de tous les rôles
  B2B ; réservée à l'administration de plateforme, hors livraison. Aucun endpoint
  professionnel de création ouvert. « Nouvelle entreprise » reste bloqué.

Le parcours professionnel existant expose désormais uniquement
`PATCH /api/v1/companies/{company_id}` en plus de ses lectures.
L'identifiant de l'URL doit être identique à `X-Company-ID`. La session
professionnelle, l'état du compte, l'appartenance active et son octroi explicite
sont vérifiés côté serveur. Origine HTTPS attendue obligatoire pour PATCH ;
origine étrangère, paramètres de requête et incohérences de runtime refusés.
Changer simultanément l'URL et l'en-tête ne contourne pas l'autorisation.

La transaction conserve les verrous de session/appartenance/permissions existants,
verrouille l'entreprise cible et réutilise `CompanyService.update` et son dépôt.
Avant commit, elle revérifie la session, l'identité et la permission. Tout refus
annule la transaction, y compris après flush. Les exceptions de sécurité conservent
leurs statuts 401/403 et ne sont pas assimilées à un conflit métier.

Le schéma `CompanyUpdate` existant limite les champs à `name`, `code`,
`description` : champs inconnus interdits, notamment appartenances/permissions/ID.
Nom et code explicitement nuls, blancs, de type invalide ou trop longs sont
refusés (150/50 caractères). Un champ absent est conservé, une description nulle
est autorisée. La vérification de l'unicité du code et le commit restent dans le
service existant ; un conflit renvoie 409 sans changement partiel.

Dans la fiche Angular existante, « Modifier » est un lien actif seulement avec
la permission sur l'entreprise active. Sinon un bouton natif désactivé reste
visible avec une explication. Le style et le formulaire existants sont conservés.
La garde bloque les URL de modification non autorisées et les URL de création.
La soumission revérifie aussi la permission côté client ; FastAPI reste la source
de vérité. Le transport dédié transmet le bearer uniquement à la même origine,
sans cookies, stockage persistant ni redirection. Les refus 401/403 sont expliqués ;
409/422 restent exploitables par le formulaire. Après succès, la navigation
existante revient à la fiche, qui effectue un nouveau GET des données serveur.

## Fichiers de ce lot

Backend :

- `backend/app/core/authorization.py`
- `backend/app/b2b_runtime.py` (fichier déjà modifié avant ce lot)
- `backend/app/schemas/company.py`
- `backend/app/api/routes/professional_business.py` (fichier déjà non suivi)
- `backend/app/local_auth_runtime.py` (fichier déjà non suivi)

Angular, contrôle et transport :

- `frontend/src/app/features/auth/professional-auth.model.ts` (déjà modifié)
- `frontend/src/app/features/auth/professional-auth.service.ts` (déjà modifié)
- `frontend/src/app/features/auth/fastapi-professional-auth.service.ts` (déjà modifié)
- `frontend/src/app/features/auth/professional-business.interceptor.ts` (déjà non suivi)
- `frontend/src/app/features/auth/professional-workspace.guard.ts` (déjà non suivi)

Composants existants :

- `frontend/src/app/features/companies/pages/company-detail/company-detail.component.ts`
- `frontend/src/app/features/companies/pages/company-detail/company-detail.component.html` (déjà modifié)
- `frontend/src/app/features/companies/pages/company-detail/company-detail.component.scss`
- `frontend/src/app/features/companies/pages/company-form/company-form-page.component.ts`
- `frontend/src/app/features/companies/pages/company-form/company-form-page.component.html`

Tests et rapport :

- `tests/core/test_company_updates.py` (ajout)
- `frontend/src/app/features/auth/local-auth.spec.ts` (déjà non suivi)
- `frontend/src/app/features/companies/pages/company-detail/company-detail.component.spec.ts`
- `frontend/src/app/features/companies/pages/company-form/company-edit-page.component.spec.ts`
- `docs/auth-perm-01.md` (ce rapport)

## Vérifications exécutées

Depuis la racine :

```powershell
.\backend\.venv\Scripts\python.exe -u -m pytest tests/core/test_company_updates.py tests/core/test_professional_business.py tests/core/test_authorization.py -q
```

Résultat : **63 passed, 108 subtests passed**, 304 avertissements préexistants
liés aux valeurs par défaut ORM `datetime.utcnow`. Tests hors bac à sable pour
permettre la paire de sockets interne à asyncio Windows ; les fixtures interdisent
les connexions PostgreSQL et réseau métier. Les premières exécutions dans le bac
à sable ont été interrompues car bloquées dans `asyncio.new_event_loop`.

Les tests utilisent le vrai routeur ASGI, la politique et le magasin de sessions
existant avec stockage simulé, ainsi que le vrai service/dépôt ORM sur SQLite en
mémoire pour les écritures et rollbacks. Les verrous PostgreSQL sont simulés :
ce résultat ne constitue pas une preuve de concurrence ni de qualification DEV.

Couverture : succès avec octroi explicite, administrateur sans octroi,
appartenance inactive, entreprise étrangère par URL ou URL/en-tête, session
révoquée/expirée, payload invalide ou tentative d'écrire des appartenances,
conflit de code, retrait du droit/expiration avant commit et rollback effectif.
Les lectures professionnelles existantes et la politique d'autorisation sont
également vérifiées.

Depuis `frontend` :

```powershell
npm test -- --watch=false --include=src/app/features/companies/pages/company-detail/company-detail.component.spec.ts --include=src/app/features/companies/pages/company-form/company-edit-page.component.spec.ts --include=src/app/features/auth/local-auth.spec.ts
npm run build -- --configuration local-auth
```

Résultat : **3 fichiers, 78 tests réussis** ; **build réussi** dans
`frontend/dist/industrial-predict-ui-local-auth/browser`.
Les tests vérifient les deux états du bouton, le blocage de soumission et de
navigation, le PATCH authentifié limité à l'entreprise active, les refus
401/403/409/422 et le parcours existant de sauvegarde/retour à la fiche.
Une première compilation a signalé un problème de surcharge de `HttpClient.patch`
avec `transferCache` ; corrigé avec `HttpClient.request('PATCH', ...)`.

`git diff --check` réussi. Les cinq fichiers ACT-5 sont inchangés octet pour octet
(SHA-256 avant/après) : `B2B_QUALIFICATION.md`, `b2b_deployment.py`,
`b2b_qualification.py`, `test_b2b_qualification.py`, `test_qualification_cycles.py`.

## Prérequis DEV soumis à approbation distincte

La contrainte persistée `ck_membership_permissions_role_cap` ne connaît pas
`companies:update`. Le modèle ORM et les contrats de schéma existants sont
volontairement conservés pour préserver la qualification de l'authentification
et des sessions actuellement validées. La définition Python d'une permission
ne l'installe ni ne l'accorde dans PostgreSQL.

Avant recette positive, préparer puis faire approuver un lot séparé comprenant :

1. Une évolution cohérente de la contrainte SQL **et** du modèle ORM/contrat de
   qualification pour admettre uniquement l'octroi explicite de `companies:update`
   aux appartenances `company_admin`. Aucun ajout automatique de permissions,
   aucune ouverture de `companies:create`. Requalifier le schéma et les empreintes
   selon le mode professionnel installé, sans désactiver les gardes existantes.
2. La vérification des ACL du rôle applicatif existant : lecture et verrouillage
   de l'entreprise, UPDATE des seuls champs nécessaires (`name`, `code`,
   `description`, `updated_at`). Si des droits manquent, leur ajout nécessite
   aussi une approbation SQL ; ne pas élargir les droits sur les appartenances.
3. Un octroi administratif explicite à l'appartenance active du compte de recette
   et de l'entreprise vérifiée, avec gestion des sessions selon la procédure
   existante. Toute intervention sur `admin@entreprise2.com` exige sa propre
   approbation humaine ; aucune approbation n'est déduite de cette demande.
4. Le chargement du code backend et du build local-auth par le lancement
   professionnel existant, puis une nouvelle connexion pour obtenir un profil
   serveur à jour. Aucun service DEV n'a été redémarré dans ce lot.

Les outils d'amorçage existants n'accordent pas cette nouvelle permission ; ne pas
les détourner pour modifier un compte existant. Aucune commande SQL ou migration
n'est exécutée ni ajoutée ici. Tant que ces prérequis ne sont pas approuvés et
appliqués, le compte DEV actuel conserve un bouton désactivé ; le critère de
succès réel en DEV reste à valider.

## Recette dans Angular

1. Ouvrir https://127.0.0.1:4443 et utiliser la connexion e-mail/mot de passe
   existante avec un compte de recette approuvé. Vérifier l'entreprise active.
2. Sans `companies:update`, ouvrir Entreprises puis sa fiche : « Modifier » doit
   être visible et désactivé, avec une explication. L'URL directe
   `/companies/<id>/edit` doit afficher le refus d'accès. « Nouvelle entreprise »
   reste bloqué même pour `company_admin`.
3. Après activation séparément approuvée et reconnexion, ouvrir la même fiche :
   « Modifier » doit être actif. Modifier une description avec une valeur de
   recette identifiable, enregistrer et vérifier le retour à la fiche, le message
   de succès et la nouvelle valeur. Retourner à la liste puis rouvrir la fiche
   pour confirmer le rechargement serveur. Restaurer la valeur initiale par le
   même formulaire si la recette le prévoit.
4. Essayer l'URL de modification d'une autre entreprise : refus. Dans un test API
   autorisé, vérifier aussi que changer l'URL seule ou l'URL avec `X-Company-ID`
   vers une entreprise sans appartenance autorisée renvoie 403 et ne change rien.
5. Nom vide/code trop long : refus dans le formulaire ; un payload API invalide
   doit renvoyer 422 sans mutation. Un code déjà utilisé doit renvoyer 409.
6. Avec une session expirée ou révoquée par la procédure administrative approuvée,
   vérifier le refus 401 et la demande de reconnexion. Ne pas révoquer une session
   ni changer les octrois d'un compte réel sans l'autorisation correspondante.

Consigner les résultats DEV après activation : ils ne sont pas revendiqués par
les tests hors ligne de ce lot.
