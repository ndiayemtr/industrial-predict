# ADMIN-UI-01 — Harmonisation de l'administration de plateforme

5 décembre 2026 — branche `feature/r102-maintenance-recommendations`, base
`66f23c491fed6538156fec91c7361a78a2323659`. ADMIN-01 et R102.2 sont déclarés
validés fonctionnellement dans Angular DEV par l'utilisateur avant cette mission.

## Réutilisation du design existant

- Cartes `NbCardModule` déjà utilisées sur la connexion professionnelle ; son
  fichier SCSS est référencé directement par la connexion administrative, sans
  modifier la connexion professionnelle. Même grille, identité du produit,
  typographie, formulaires, espacements et adaptation mobile.
- Tokens `styles/_tokens.scss` et mixin `navigation-action` de
  `styles/_actions.scss`, déjà employés dans les écrans Entreprises et Collaborateurs.
- Composants partagés `LoadingStateComponent`, `EmptyStateComponent`,
  `ErrorStateComponent` et icônes SVG locales `IconComponent`.
- Conventions des tableaux Collaborateurs : légendes, en-têtes sémantiques,
  conteneurs défilants au clavier, badges d'état, pagination et sélection visible.
- Conventions Détail des accès et éditeur RBAC-04.2 : cartes contextualisées,
  permissions effectives, cases verrouillées, compteurs de motif, ajouts/retraits
  séparés et confirmation explicite avec avertissement de révocation.

## Périmètre des fichiers

```text
frontend/src/app/features/platform/platform-admin.component.ts
frontend/src/app/features/platform/platform-admin.component.html
frontend/src/app/features/platform/platform-login.component.ts
frontend/src/app/features/platform/platform-login.component.html (nouveau)
frontend/src/app/features/platform/platform.component.scss
frontend/src/app/features/platform/platform.spec.ts
docs/admin-ui-01.md (nouveau)
```

Les méthodes métier des deux composants, services, guards, intercepteurs,
validateurs, contrats API, Shell et styles globaux sont inchangés. Les modifications
TypeScript applicatives concernent les imports de composants et les références de
templates/styles, avec formatage du chaînage login sans changement de logique.
Aucun backend, droit, bootstrap, certificat ou donnée PostgreSQL n'est modifié.
Les deux documents TLS/R102.2 déjà présents dans l'arbre de travail sont conservés.

## Tests ciblés

38 tests réussis dans deux fichiers :

```powershell
cd frontend
npm test -- --watch=false --include=src/app/features/platform/platform.spec.ts --include=src/app/features/platform/platform-session.integration.spec.ts
```

Les tests préexistants vérifient notamment l'admission, les délégations, versions,
reçus d'audit et erreurs, l'expiration vers la connexion administrative, l'absence
de readiness entreprise et de bearer plateforme sur les requêtes industrielles.
Trois tests supplémentaires exercent les contrôles réellement rendus : choix
délégable/verrouillé et confirmation sans mutation immédiate, états chargement /
vide / erreur sans faux succès, et disponibilité / validation de la connexion.
Les réponses HTTP de ces tests sont des doubles ; aucune permission DEV n'est
attribuée pour la recette graphique.

## Build et publication DEV

Un seul build effectué, réussi sans avertissement :

```powershell
cd frontend
npm run build -- --configuration=local-auth --output-path=dist/admin-ui-01-candidate
```

Le candidat est publié dans `frontend/dist/industrial-predict-ui-local-auth/browser`.
Les 74 fichiers ont été téléchargés en HTTPS avec validation par la CA DEV
existante et comparés par SHA-256 au candidat. Nouveau point d'entrée
`main-YGVXP37K.js` ; le CSS global `styles-SV2OJJ45.css` est strictement identique
à celui du candidat intégré précédent. Aucun réglage TLS n'est changé.

Le contrôle des empreintes sources confirme que seuls les six fichiers frontend
ADMIN listés ci-dessus diffèrent du manifeste intégré antérieur ; les fichiers de
configuration Angular/package sont inchangés. Le build précédent complet est
sauvegardé sous `frontend/dist/admin-ui-01/previous-browser-*`. Les anciens chunks
sont conservés ; les nouveaux assets sont copiés avant le remplacement atomique de
l'index. Le retour arrière frontend consiste à republier cet index sauvegardé,
les anciens assets restant disponibles. Aucun redémarrage backend : listener
27580 inchangé, adresse unique `https://127.0.0.1:4443`.

Sondes effectivement exécutées après publication :

| URL | HTTP sans session |
| --- | --- |
| /administration/connexion, /administration | 200 (document Angular) |
| /connexion, /predictions | 200 (document Angular) |
| /api/v1/platform/readiness | 200 |
| /api/v1/auth/local/readiness | 200 |
| /api/v1/platform/profile | 401 |
| /api/v1/platform/companies?page=1 | 401 |

Trois cycles HTTP index/main/CSS réussissent. Les réponses 200 des pages Angular
ne constituent pas une connexion authentifiée ni une validation visuelle.
La recommandation R102 #1 a été lue avant/après, dans des transactions READ ONLY :
SHA-256 de la ligne complète identique, instantané compris. Les trois révisions
`rbac_042_permissions`, `admin_0001`, `r102_0001` sont conservées. Aucune mutation
PostgreSQL, session ou permission n'est exécutée.

Preuves et sauvegarde de build ignorées par Git sous `frontend/dist/admin-ui-01/` :
`publication.json`, `record-before.json`, `preservation.json`. Aucun secret ni
artefact de build n'est ajouté aux fichiers suivis. `git diff --check` passe ;
les changements ont été conservés non committés jusqu'à la validation humaine.

## Responsive et recette visuelle manuelle

Les cartes du répertoire passent automatiquement sur une colonne lorsque la
largeur manque ; les tableaux restent dans leur propre conteneur défilant.
La confirmation passe sur une colonne à 40rem, les actions s'empilent à 30rem,
les libellés longs reviennent à la ligne et les cibles de boutons restent à
2,75rem minimum. La connexion reprend les points de rupture professionnels
existants (47,99rem et 30rem). Compilation et tests DOM vérifiés ; aucun rendu
responsive par l'agent dans un navigateur réel n'est revendiqué. Aucun Computer Use.

Procédure de référence de la recette manuelle dans le vrai DEV :

1. Ouvrir `https://127.0.0.1:4443/administration/connexion` sur desktop, puis aux
   largeurs 768, 390 et 320 pixels. Vérifier carte, champs, focus clavier et absence
   de défilement horizontal de la page.
2. Se connecter avec le compte plateforme habituel. Consulter l'entreprise 2,
   ses administrateurs et le détail de l'utilisateur 1. Vérifier sélection,
   pagination, badges et permissions effectives, sans accès industriel implicite.
3. Vérifier les cases verrouillées et le motif. Si un changement de qualification
   est autorisé par l'opérateur, consulter sa confirmation puis annuler : aucune
   mutation n'est nécessaire pour valider le graphisme.
4. Vérifier le retour à la connexion entreprise et la consultation de la
   recommandation R102 enregistrée #1, puis trois rechargements sans erreur CSS/JS.
5. Contrôler le défilement interne des tableaux et la lisibilité des confirmations
   sur mobile. Ces vérifications visuelles relèvent de la recette humaine.

## Recette humaine et consolidation finale

L'utilisateur confirme la validation graphique dans Angular DEV et les huit
critères de sa recette ADMIN-UI-01. Cette confirmation complète les 38 tests
Angular ciblés et les vérifications du build publié ; elle ne résulte pas d'une
nouvelle inspection du navigateur par l'agent. Aucun test ou build n'est relancé
pendant la consolidation.

Les six fichiers frontend ADMIN et ce rapport sont consolidés séparément sous
`style(admin): harmonize platform administration with existing design system`.
L'utilisateur autorise ensuite la fusion locale dans main et sa publication
GitHub sans force-push. Les branches et worktrees sont conservés. Cette opération
Git n'effectue aucune publication de build, modification de données ni relance
du serveur DEV ; la recommandation R102 synthétique #1 reste conservée.
