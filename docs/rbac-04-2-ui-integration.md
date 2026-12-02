# RBAC-04.2 / UI-INTEGRATION

> **Rapport historique de preparation.** Les etats, autorisations, PID, HEAD,
> blocages et resultats ci-dessous decrivent uniquement l'etape rapportee.
> L'interface et les routes RBAC-04.2 sont depuis activees en DEV ; voir
> [l'etat actuel et la cloture du 2 decembre 2026](rbac-04-2-dev-integration.md#etat-actuel-dev--cloture-du-2-decembre-2026).
> Les commandes historiques ne constituent pas une nouvelle autorisation
> d'execution. Les limites des scenarios non executes restent explicites.

## Livraison

Branche `feature/rbac-04-2-permissions`, HEAD de reference
`0da85b43c50c7922ed71ad37d39f9878b0b891c9`. Aucun commit ni push.
Les modifications RBAC-04.2 presentes au demarrage sont conservees.

Le parcours reste Utilisateurs → Collaborateur → Detail des acces → Modifier les
permissions. Le panneau RBAC-04.1 conserve son identite technique, son role,
les statuts de compte et d'appartenance, le perimetre entreprise et les compteurs
attribues/effectifs. Aucun second editeur, aucune nouvelle route.

L'editeur reprend les tokens et le mixin `navigation-action` existants : carte
bordee, titres, texte secondaire, groupes par domaine, cases natives, cadenas SVG
avec motif de verrouillage visible. Les droits proteges restent visibles au sein
des groupes. Les changements portent les libelles « A ajouter » / « A retirer »
et sont resumes avant confirmation. Une justification valide est obligatoire.
La confirmation presente deux listes distinctes, le motif et l'impact sur les
sessions, avec Annuler, Retour et Confirmer. Les etats sans modification,
attente, erreur et rechargement sont explicites.

Les groupes ne calculent aucune autorite : ils presentent uniquement les listes
backend `delegablePermissions` et `lockedPermissions`. Le transport, les
validateurs, plafonds de role, controles entreprise/auto-modification, ETag,
conflits, verrou de soumission et rejet des reponses obsoletes restent en place.
Les interactions refusees apres conflit ne peuvent pas modifier la selection.

Accessibilite : fieldsets et legends, labels de cases, icone decorative accompagnee
de texte, annonce du delta, aide associee au motif et aria-invalid, focus sur motif,
confirmation, retour, annulation et erreur. Le panneau conserve son piege de focus,
sa fermeture Echap et sa restauration du focus. Sous 40rem, les boutons et le
recapitulatif passent sur une colonne et les lignes se replient.

## Fichiers de cette intervention

- `frontend/src/app/features/auth/components/company-user-permissions-editor/company-user-permissions-editor.component.ts`
- `frontend/src/app/features/auth/components/company-user-permissions-editor/company-user-permissions-editor.component.html`
- `frontend/src/app/features/auth/components/company-user-permissions-editor/company-user-permissions-editor.component.scss`
- `frontend/src/app/features/auth/components/company-user-access/company-user-access.component.html` : emplacement de projection pour les indications de recette ; aucun changement de transport.
- `frontend/src/app/features/auth/testing/rbac042-preview.ts` : meme panneau, fournisseur synthetique sans HttpClient, aucun resultat de sauvegarde reussi.
- `frontend/src/app/features/auth/testing/rbac042-preview.spec.ts` : parcours panneau, delta, justification, verrous, focus, erreur, rechargement du meme profil et absence de reseau.
- Le present document.

## Tests cibles

Depuis `frontend` :

```powershell
npx ng test --watch=false --include=src/app/features/auth/testing/rbac042-preview.spec.ts --include=src/app/features/auth/company-user-permissions.spec.ts --include=src/app/features/auth/company-user-access.spec.ts --include=src/app/features/auth/company-invitations.spec.ts
npx ng build --configuration=rbac042-preview
```

Resultats finaux : **78 tests reussis / 4 fichiers**, aucune suite complete
relancee. Build `rbac042-preview` reussi : 290,20 kB bruts / 75,65 kB de transfert
estime. Aucun echec restant. Le test ajoute sur le rechargement du meme profil a
permis de corriger la conservation du meme objet dans le fournisseur synthetique.

Les suites couvrent le panneau de consultation, les invitations, le transport RBAC
simule (autorite backend, refus, If-Match, conflits, doubles soumissions,
reponses obsoletes), et la previsualisation sans evenement saved ni appel
XMLHttpRequest/fetch. Les assertions de focus sont des tests DOM sous jsdom.
Elles ne constituent pas une validation visuelle dans un navigateur reel.

## Build et recette visuelle

Build isole : `frontend/dist/rbac042-preview/browser/index.html` (ignore par Git).
Entree et index specifiques, aucun asset/profil AUTH-MVP, aucune session, aucun
HttpClient. La CSP conserve `connect-src 'none'` et `form-action 'none'`.
Le fournisseur refuse toute confirmation par une erreur locale, sans faux succes.
Le panneau affiche un bandeau synthetique et backend non qualifie/non active.

Depuis la racine, servir uniquement le build statique local :

```powershell
python -m http.server 4802 --bind 127.0.0.1 --directory frontend/dist/rbac042-preview/browser
```

Ouvrir http://127.0.0.1:4802 ; ne pas utiliser ng serve ou un proxy AUTH-MVP.

1. Sur desktop (1440px), verifier le panneau, l'identite, role, statuts,
   perimetre, compteurs et bandeau sans enregistrement. Fermer puis rouvrir via
   « Detail des acces du collaborateur synthetique ».
2. Choisir le profil technicien, ouvrir « Modifier les permissions ». Verifier les
   groupes, cases attribuees, cadenas, motifs et impossibilite de modifier les
   droits verrouilles. Comparer avec le profil administrateur synthetique.
3. Retirer `companies:read`, ajouter `predictions:read`. Verifier les badges et le
   resume 1 ajout / 1 retrait. Sans delta ou sans justification valide, la
   verification reste desactivee. Tester motif court et espaces externes.
4. Saisir un motif valide, verifier les deux listes et le motif a la confirmation.
   Retour conserve la selection ; Annuler la remet a zero.
5. Confirmer : erreur locale, aucun succes, aucun PATCH dans Reseau. Le focus
   rejoint l'erreur. Recharger les permissions doit revenir a la consultation.
6. Au clavier : Tab / Maj+Tab dans le panneau, Espace sur les cases, Entree sur
   les boutons, focus motif → confirmation → retour, puis Annuler ; Echap ferme
   le panneau et restitue le focus. Le focus doit rester visible et dans le modal.
7. A 390px puis 320px, verifier l'absence de debordement horizontal, le defilement
   vertical, les droits longs, motifs, confirmation et boutons sur une colonne.
8. Arreter le serveur avec Ctrl+C.

La tentative de recette navigateur automatisee a echoue lors de l'attachement de
l'onglet du navigateur integre (timeout). Les controles visuels desktop/mobile et
le comportement clavier reel restent donc a effectuer avec cette procedure.

## Etat et activation

Aucune modification backend dans cette intervention. Aucun acces PostgreSQL,
aucune migration, aucun octroi/retrait reel, aucun redemarrage AUTH-MVP, aucune
publication Angular DEV, aucune activation d'endpoint. Les fichiers backend et
infra deja modifies ainsi que les preparations RBAC-04.2 restent presents.

L'activation reelle reste bloquee par la qualification backend/PostgreSQL et les
conditions d'activation documentees dans RBAC-04.2-01/02/04. Les scenarios non
qualifies enumeres dans `docs/rbac-04-2-04.md` restent ouverts. Ce build visuel
n'est pas une preuve de qualification backend ni une activation DEV.
