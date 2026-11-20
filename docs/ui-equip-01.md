# UI-EQUIP-01 — Consultation des équipements par entreprise

Prêt pour la recette Chrome. Aucun commit ni push.

## Existant et choix retenu

- Page métier : `frontend/src/app/features/equipments/pages/equipments-list/equipments-list.component.{ts,html,scss}`, route métier `/equipments`.
- Services existants : `EquipmentsListFacade`, `EquipmentsApiService`, `ReferenceDataApiService`. Le parcours historique vérifie entreprise/site et consulte les équipements d’un site ; il est conservé sans changement de contrat.
- Composants réutilisés : la page Équipements entière, son tableau, les libellés de statut/criticité, les états chargement/vide/erreur, `PageHeaderComponent` et les cartes KPI existantes.
- Routes historiques FastAPI : `GET /api/v1/equipments`, `GET /api/v1/equipments/{equipment_id}`, `GET /api/v1/equipments/site/{site_id}` dans `backend/app/api/routes/equipment.py`, via `EquipmentService` et `EquipmentRepository`. Ces routes historiques ne sont pas montées dans le serveur DEV. Leurs dépendances de lecture utilisent `get_db` ; leur isolation professionnelle n’est pas qualifiée par ce lot.
- Mode DEV existant : `backend/app/dev_users.py`, point d’entrée Angular `main.dev-users.ts`, jetons en mémoire de 30 minutes, contrôle loopback et même origine. Aucun changement d’authentification, d’OIDC ou de session professionnelle.
- Source : `infra/development/demo-data.json`. A = INDUSTRIE DEMO A, 2 sites, pompe P101 (`UI47-EQ-A-PUMP`), compresseur C101 (`UI47-EQ-A-COMP`), convoyeur C201 (`UI47-EQ-A-CONV`). B = INDUSTRIE DEMO B, 1 site, groupe électrogène G301 (`UI47-EQ-B-GEN`).

La page métier accepte désormais un contexte optionnel générique de consultation d’entreprise (`EQUIPMENT_CONSULTATION`). Le service DEV fournit ce contexte pour la recette. Les deux utilisateurs montent exactement `EquipmentsListComponent` : aucun tableau ou composant Équipements parallèle. Le Dashboard DEV existant a simplement été extrait dans un composant routable, sans copie de son contenu.

La consultation affiche nom, code métier, site, type, statut et criticité. Elle ne propose aucune création, modification ou navigation vers une fiche non disponible dans ce contexte.

`GET /api/dev-users/companies/{company_id}/equipments` réutilise le contrôle serveur du Dashboard : session valide, appartenance et permissions, puis données de l’entreprise autorisée et filiation par ses sites. Le paramètre d’URL est une demande soumise à autorisation, jamais une preuve de périmètre. Un autre identifiant dans le chemin reçoit 403 ; un paramètre de requête `company_id` ne peut pas changer le périmètre. Les identifiants d’affichage des lignes/sites sont locaux à la consultation DEV. La déconnexion et l’expiration effacent les résultats et annulent les lectures en cours.

## Tests exécutés

```powershell
# À la racine ; tests ASGI en mémoire, aucune base de données.
$env:PYTHONPATH = 'backend'
& backend/.venv/Scripts/python.exe -B -m pytest tests/core/test_dev_users.py -q -p no:cacheprovider

# Depuis frontend
node ./node_modules/@angular/cli/bin/ng.js test --watch=false --include='src/app/features/dev-users/demo-users.spec.ts' --include='src/app/features/equipments/pages/equipments-list/equipments-list.component.spec.ts'
node ./node_modules/@angular/cli/bin/ng.js build --configuration dev-users
```

- Backend : **16 tests réussis**, dont A = 3 équipements exacts et B = 1, anonyme 401, accès croisé 403 dans les deux sens, tentative de changement par query string, écritures refusées, révocation après logout et desserte directe de la nouvelle URL.
- Angular : **45 tests réussis sur 2 fichiers**, dont parcours rendu Dashboard A → page métier Équipements A (3 lignes) → Dashboard A → déconnexion → Dashboard B → même page métier Équipements B (1 ligne). Contrôle des sites affichés, absence des commandes de création, annulation des lectures, refus 401/403, réponse incohérente, erreur et reprise. Les tests historiques de la liste passent également.
- Build `dev-users` réussi, nécessaire pour préparer les fichiers statiques réellement servis à Chrome.
- `git diff --check` conforme. Les cinq fichiers ACT-5 préexistants ont des SHA-256 avant/après identiques.

Les tests Windows ASGI ont été exécutés hors sandbox pour permettre la boucle asyncio ; leurs interdictions SQL, DNS et connexions réseau externes sont maintenues. Les tests Angular utilisent des réponses HTTP synthétiques et le routeur Angular, pas Chrome. La recette visuelle ci-dessous reste à exécuter par l’opérateur.

## Démarrage

Le build est déjà préparé. Pour le régénérer après une modification :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict\frontend'
node ./node_modules/@angular/cli/bin/ng.js build --configuration dev-users
```

Dans un terminal qui reste ouvert :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict\backend'
& '.\.venv\Scripts\python.exe' -B -m app.dev_users --demo-users
```

Entrée : **http://127.0.0.1:4450/demo**. Équipements : **http://127.0.0.1:4450/demo/equipments**. Utiliser cette origine exacte. Le port 4450 doit être libre. Aucun autre service nécessaire ; Ctrl+C arrête le serveur et invalide ses sessions.

## Recette visuelle Chrome

1. Ouvrir `http://127.0.0.1:4450/demo`. Vérifier le bandeau permanent « DÉMONSTRATION LOCALE — identité non vérifiée » et les choix A/B.
2. Choisir **Utilisateur A**. Vérifier Dashboard INDUSTRIE DEMO A, 2 sites et 3 équipements.
3. Cliquer **Équipements**. Vérifier l’URL `/demo/equipments`, l’entreprise A et exactement trois lignes : pompe P101 / compresseur C101 sur Site de production, convoyeur C201 sur Site logistique. Vérifier codes, types, statuts et criticités. Aucun groupe G301 ni site énergétique.
4. Cliquer **Dashboard**. Vérifier le retour au Dashboard A sans changement d’utilisateur.
5. Cliquer **Se déconnecter**. Vérifier l’effacement des résultats et attendre « Session DEV fermée ».
6. Choisir **Utilisateur B**. Vérifier Dashboard INDUSTRIE DEMO B, 1 site et 1 équipement.
7. Cliquer **Équipements**. Vérifier la même URL et la même interface métier, avec uniquement le groupe G301 sur Site énergétique. Aucun équipement A.
8. Vérifier **Actualiser** sur la liste : seules les données B reviennent. Un rechargement complet revient au choix des utilisateurs, puisque le jeton reste uniquement en mémoire. L’accès direct anonyme à `/demo/equipments` revient au Dashboard sans données.

Pour vérifier les refus API dans Chrome, utiliser le panneau Réseau : après ouverture de la liste A, copier la requête de lecture comme `fetch`, l’exécuter dans la console avec le chemin `/companies/2/equipments` (403), puis sans en-tête Authorization (401). Faire l’inverse avec B et `/companies/1/equipments` (403). Conserver les en-têtes de même origine ; ne pas partager ni enregistrer le jeton. Les mêmes refus sont couverts automatiquement par les tests backend.

## Fichiers du lot

Modifiés :

- `backend/app/dev_users.py`
- `tests/core/test_dev_users.py`
- `frontend/src/main.dev-users.ts`
- `frontend/src/app/features/dev-users/demo-users.component.ts`
- `frontend/src/app/features/dev-users/demo-users.component.html`
- `frontend/src/app/features/dev-users/demo-users.service.ts`
- `frontend/src/app/features/dev-users/demo-users.spec.ts`
- `frontend/src/app/features/equipments/pages/equipments-list/equipments-list.component.ts`
- `frontend/src/app/features/equipments/pages/equipments-list/equipments-list.component.html`

Ajoutés :

- `frontend/src/app/features/equipments/models/equipment-consultation.ts`
- `frontend/src/app/features/dev-users/demo-dashboard.component.ts`
- `frontend/src/app/features/dev-users/demo-dashboard.component.html`
- `frontend/src/app/features/dev-users/demo-users.routes.ts`
- `docs/ui-equip-01.md`

## Limites

La validation concerne la page métier réutilisée dans le parcours DEV sur les données fictives. Le contexte générique est disponible pour le produit, mais son branchement aux sessions professionnelles et la qualification des routes historiques ne sont pas réalisés ici. Les identités DEV restent des choix fictifs locaux. Aucune recette Chrome réelle n’est revendiquée. Aucune infrastructure, migration, donnée de fixture ou fonctionnalité d’écriture modifiée. Mission arrêtée au stade prêt à valider dans Chrome.
