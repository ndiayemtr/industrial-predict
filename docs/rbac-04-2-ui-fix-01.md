# RBAC-04.2 / UI-FIX-01

> **Rapport historique de preparation.** Les etats, autorisations, PID, HEAD,
> blocages et resultats ci-dessous decrivent uniquement l'etape rapportee.
> L'interface et les routes RBAC-04.2 sont depuis activees en DEV ; voir
> [l'etat actuel et la cloture du 2 decembre 2026](rbac-04-2-dev-integration.md#etat-actuel-dev--cloture-du-2-decembre-2026).
> Les commandes historiques ne constituent pas une nouvelle autorisation
> d'execution. Les limites des scenarios non executes restent explicites.

## Cause identifiee

Dans le template livre, le bandeau explicite etait situe juste apres le resume du
collaborateur, **avant** les listes et les 16 groupes. Il n'existait donc aucun
message equivalent en bas du panneau, a l'endroit examine pendant la recette.
Dans le groupe Permissions, l'action manage restait une fiche native repliee avec
le libelle generique « Non disponible » ; elle ne remplacait pas ce bandeau.

La logique du bandeau ignorait aussi la disponibilite de la capacite
`module=permissions`, `action=manage` retournee par le GET RBAC-04.1. Elle attendait
uniquement le resultat du GET d'administration et rangeait tous les echecs dans
un etat commun, avec un texte confondant desactivation, refus et panne.

Le backend prepare renvoie, lorsque RBAC-04.2 est desactive, cette capacite avec
`availability=FUTURE`, `status=UNAVAILABLE`, `reason=FEATURE_FUTURE` et
`permissionStatus=NOT_DEFINED`. L'activation explicite la remplace par une capacite
ACTIVE. Ce contrat est verifie dans `professional_capabilities.py`, sans changement
backend. Les tests couvrent egalement la valeur INACTIVE du contrat Angular.

Le message etait deja present plus haut dans le code publie : cette analyse
explique son absence **en bas**, pas une disparition totale reproduite dans une
session authentifiee. Aucune nouvelle recette navigateur DEV n'est revendiquee.

## Correction minimale

La meme zone d'administration et l'editeur existant sont places **apres les
groupes, avant le pied de panneau**, hors de toute section repliee.

- Capacite de gestion FUTURE/INACTIVE : message « Modification des permissions
  non disponible », suivi de « La modification des permissions n’est pas activee
  dans cet environnement ». Aucun GET d'administration ni PATCH n'est necessaire.
- Capacite ACTIVE : maintien du GET d'administration pour verifier l'autorite
  reelle de l'operateur. Son 403 produit « Modification des permissions non
  autorisee », sans pretendre que la fonctionnalite est desactivee.
- Erreur 404/503 ou reponse de gestion invalide : disponibilite non confirmee,
  sans attribuer de cause fausse. La consultation reste affichee.
- Reponse valide `canManagePermissions=true` : affichage de l'editeur existant et
  de son bouton « Modifier les permissions ». Aucun droit n'est deduit du role.
- Si un ancien catalogue omet la capacite manage, le GET de gestion conserve sa
  fonction de confirmation ; une capacite manquante n'est pas declaree desactivee.

Attention au sens du catalogue : les permissionStatus/status de RBAC-04.1 decrivent
les droits du **collaborateur consulte**, pas l'autorite de l'operateur. Un
FORBIDDEN du collaborateur sur manage ne doit pas empecher un operateur autorise
de modifier ce collaborateur. Seule la disponibilite de la fonctionnalite est
utilisee depuis cette capacite ; le GET de gestion et ses validateurs existants
restent la confirmation d'edition. Aucun validateur, ETag, controle de contexte
ou verrou de soumission n'est modifie.

## Fichiers modifies

- `frontend/src/app/features/auth/components/company-user-access/company-user-access.component.ts`
- `frontend/src/app/features/auth/components/company-user-access/company-user-access.component.html`
- `frontend/src/app/features/auth/company-user-permissions.spec.ts`
- `frontend/src/app/features/auth/company-user-access.spec.ts`
- Le present rapport.

Les autres 44 fichiers deja modifies/non suivis au demarrage sont identiques.
Aucun nouveau composant, route, style global ou changement de consultation.

## Tests cibles

Depuis `frontend` :

```powershell
npx ng test --watch=false --include=src/app/features/auth/company-user-access.spec.ts --include=src/app/features/auth/company-user-permissions.spec.ts --include=src/app/features/auth/company-invitations.spec.ts --include=src/app/features/predictions/predictions.routes.spec.ts --include=src/app/features/predictions/components/p101-analysis/p101-analysis.component.spec.ts
```

**100 tests reussis, 5 fichiers, zero echec.** Compilation Angular du harnais de
tests reussie. Aucun build de publication ni transport reel execute.

### Backend d'administration desactive

Fixtures FUTURE/INACTIVE du backend, bandeau explicite, aucun GET de gestion,
aucun editeur et aucun PATCH. Les permissions consultees et groupes restent presents.

### Utilisateur non autorise

Fonctionnalite ACTIVE et GET de gestion refuse a 403 : message non autorise,
aucun bouton/formulaire d'edition et aucun PATCH. Aucun diagnostic serveur prive
n'est expose. Les 404/503 restent distincts d'un refus.

### Edition autorisee

Le bouton est absent avant la confirmation du GET. Une reponse valide l'affiche,
meme lorsque le collaborateur consulte a un status FORBIDDEN pour manage.
Une autorite false/manquante ne monte jamais l'editeur. Les tests existants ETag,
conflits, doubles soumissions et reponses obsoletes sont conserves.

### Absence de PATCH en indisponibilite

Assertions HTTP et service explicites pour les etats desactive/refuse/indisponible.
Les PATCH des scenarios autorises sont uniquement des requetes interceptees par
HttpTestingController, aucune ecriture vers DEV.

### Non-regression de consultation, invitations et P101

Le test existant verifie toujours 50 actions et 16 groupes. Il verifie maintenant
que la zone d'administration suit le dernier groupe et precede le pied du panneau.
Les suites consultation, invitations, routes predictions et panneau P101 sont
executees ; aucun test global supplementaire.

## Validation dans Angular DEV

**Le correctif n'est pas publie.** Les 112 fichiers statiques actuellement servis
sont strictement identiques a ceux d'avant cette intervention. Aucune reconstruction
de candidat DEV ni publication. Le controle suivant s'applique apres une future
preparation/publication explicitement autorisee :

1. Recharger l'application et ouvrir Utilisateurs → Collaborateur → Detail des acces
   avec un compte existant. Ne creer aucun compte ni grant pour cette recette.
2. Verifier que le GET RBAC-04.1 conserve identite, role, statuts, permissions,
   perimetre et 50 actions/16 groupes. Dans sa reponse, verifier la capacite
   permissions/manage et sa disponibilite retournee par le backend.
3. Avec RBAC-04.2 desactive, descendre apres le dernier groupe : verifier le titre
   exact « Modification des permissions non disponible » et la raison de
   desactivation, sans ouvrir le groupe Permissions.
4. Verifier l'absence de formulaire/bouton d'edition, de GET d'administration
   supplementaire lorsque le catalogue annonce la desactivation, et de PATCH.
5. Verifier fermeture/reouverture, actualisation et consultation des invitations
   et de P101 sans operation metier. Les cas de refus/autorisation d'edition sont
   couverts par tests simules ; **ne pas activer RBAC-04.2 en DEV pour cette recette**.

## Etat et restrictions

Branche `feature/rbac-04-2-permissions`, HEAD
`0da85b43c50c7922ed71ad37d39f9878b0b891c9` inchange. Modifications anterieures
preservees, index Git inchange. Aucun commit/push, backend, PostgreSQL, migration,
ACL, octroi/retrait, redemarrage AUTH-MVP ou publication DEV. Arret apres correction
et tests. Preuves de preservation dans `frontend/dist/rbac-04-2-ui-fix-01/` (ignore).
