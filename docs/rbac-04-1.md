# RBAC-04.1 — consultation des accès des collaborateurs

## Périmètre

Sources uniquement, branche `feature/p101-integration-ui`, HEAD de référence
`4331aace79a5ba2382dcddbaa56ccdb94dbb5113`. Aucun octroi/retrait de permission,
nouveau rôle, ACL, migration, écriture PostgreSQL, redémarrage ou publication DEV.
Le moteur P101 et les parcours d'invitation RBAC-03 sont conservés.

## Protection du travail P101

Avant modification : index vide et **25 fichiers en attente**, comprenant les
24 fichiers P101-UI-01 et le rapport P101-UI-02. Copies intégrales, empreintes et
diff initial préservés dans `frontend/dist/rbac-04-1-evidence/` (ignoré par Git).
Aucun changement de branche, reset, stash ou commit.

Quatre chevauchements triviaux ont été identifiés avant édition :

- `backend/app/local_auth_runtime.py` : import/montage du seul nouveau GET ;
- `frontend/src/app/features/auth/professional-auth.model.ts` : méthode optionnelle ;
- `frontend/src/app/features/auth/professional-auth.service.ts` : consultation dédiée ;
- `frontend/src/app/features/auth/fastapi-professional-auth.service.ts` : transport GET dédié.

Les blocs d'analyse/transport P101 restent présents. Les **21 autres fichiers
du relevé initial sont inchangés octet pour octet**. Le template d'invitations
précédant la liste des collaborateurs est également inchangé. Les méthodes et
contrats d'invitation ne sont pas modifiés.

Un manifeste des **17 chemins RBAC-04.1** (10 créations, 7 modifications dont
4 partagées) et un patch isolé par rapport à cet état initial sont conservés dans
`rbac-manifest.json` et `rbac-only.patch` du répertoire d'evidence. Ils permettent
de revoir le delta RBAC sans le confondre avec les modifications P101 non commitées.

## Contrat de consultation backend

Nouvelle route :

```text
GET /api/v1/professional/users/{user_id}/access
Authorization: Bearer <session professionnelle existante>
X-Company-ID: <entreprise active>
```

Aucun paramètre de requête accepté. Seul le GET exact est ouvert dans le
middleware AUTH-MVP ; aucune méthode de modification ni route métier ajoutée.

Le runtime, profil d'origine et `SqlRuntime` sont ceux du parcours professionnel
existant. Une session valide, un compte/appartenance actifs et le grant explicite
`memberships:manage` de l'acteur sont exigés côté backend avant lecture de la cible.
Le rôle seul ne donne pas accès à cette consultation.

Le collaborateur est recherché par **user_id ET entreprise autorisée**, avec une
jointure sur compte, appartenance et permissions. Un unique SELECT donne une
projection cohérente, y compris avec zéro grant. Une cible absente ou étrangère
renvoie le même 404. Aucun credential, email, issuer/subject, bearer ou contenu de
session du collaborateur n'est sélectionné.

La cible peut être suspendue ou son appartenance inactive : l'administrateur de
la même entreprise peut constater cet état, mais ses permissions effectives sont
alors vides. Les grants attribués restent visibles. Les rôles/plafonds sont ceux
de `core.authorization`; aucun objet d'identité authentifiée n'est fabriqué pour
le collaborateur. Les permissions inconnues ou incompatibles invalident la
projection effective complète, selon le principe de fermeture du snapshot RBAC.

Réponse 200, sans cache :

- `catalogVersion`: `auth-mvp-capabilities-v1` ;
- `userId`, `companyId`, `membershipId`, `role`, `accountState`, `membershipState` ;
- `assignedPermissions`, `effectivePermissions`, `incompatibilities` ;
- `scope`: `{companyId, level: "COMPANY", siteIds: null, equipmentIds: null}` ;
- `resourceAuthorization`: `NOT_EVALUATED` ;
- `capabilities`: module/action/libellé, permissions requises, compatibilité du
  rôle, décision de permission, disponibilité, état synthétique et motif.

401 : session absente/invalide/expirée ; 403 : autorité/périmètre/origine refusés ;
404 : collaborateur indisponible dans l'entreprise ; 422 : identifiant invalide ;
503 : runtime, qualification ou lecture indisponible. Les erreurs internes sont
assainies. Dans le montage AUTH-MVP, les méthodes autres que GET restent 404.

## Catalogue et sémantique

Catalogue central : **50 actions dans 16 groupes**, couvrant Dashboard,
entreprises, sites, équipements, capteurs, cycle de vie du parc, mesures,
prédictions, recommandations, interventions, utilisateurs, invitations,
permissions, notifications, rapports/exports et paramètres.

Les capacités décrivent l'assemblage AUTH-MVP. Elles n'ouvrent aucune route.
Leur disponibilité décrit le montage du parcours, pas une attestation de santé
de tous ses fournisseurs ou une décision sur une ressource précise.

| État | Signification |
| --- | --- |
| `AUTHORIZED` | Permission générale effective et parcours activé ; la ressource concrète reste à contrôler |
| `FORBIDDEN` | Permission requise absente, rôle incompatible, compte/appartenance inactifs ou snapshot incohérent |
| `UNAVAILABLE` | Parcours non activé ou futur, sans autorisation générale affirmée |
| `PRECONDITION_REQUIRED` | Permission générale présente et parcours activé, avec condition métier spécifique non évaluée |

Les axes restent distincts : `permissionStatus` = ALLOW/DENY/NOT_DEFINED,
`availability` = ACTIVE/INACTIVE/FUTURE et `roleCompatible` = booléen/null.
Pour une permission connue refusée, FORBIDDEN a priorité, tout en affichant
l'indisponibilité éventuelle dans une autre colonne. Une action future sans
contrat de permission défini est UNAVAILABLE/NOT_DEFINED ; aucun nouveau droit
n'est inventé pour la rendre consultable.

P101 conserve la permission existante `predictions:analyze`. Avec ce grant,
le catalogue affiche PRECONDITION_REQUIRED : mesures recevables et provenance
vérifiée restent indispensables. Aucune analyse n'est exécutée. Les trois
résultats métier P101 ne sont pas fabriqués par ce catalogue.

Les créations/modifications de parc et mesures historiques ne sont pas présentées
comme actives dans AUTH-MVP. Recommandations, RUL et health-score restent non
activés. Planification/affectation/clôture/approbation en tant que workflows
distincts, administration des permissions, notifications, rapports et paramètres
restent futurs. Les capacités d'invitation dépendent du binding serveur déjà
installé ; aucun chargement ou appel d'envoi supplémentaire n'est effectué.

## Angular

Parcours : **Utilisateurs → Collaborateur → Détail des accès**.

Une colonne « Accès » permet d'ouvrir/fermer un panneau dédié. Le tableau et le
DTO de liste existants sont conservés. Le panneau est instancié uniquement après
sélection ; les formulaires et abonnements d'invitation restent indépendants.

Le panneau affiche rôle, états, périmètre entreprise entière, grants attribués,
grants effectifs, incompatibilités, modules et actions avec les quatre états.
Aucun formulaire, case d'attribution, bouton d'enregistrement ou mutation n'est
proposé. Les tables disposent d'un conteneur défilable accessible au clavier.
Les libellés distinguent absence de permission, parcours non activé et condition
métier. Les périmètres individuels par site/équipement ne sont pas annoncés.

Le bearer reste dans le transport professionnel Fetch dédié à l'origine
qualifiée : GET construit à partir d'un identifiant validé, credentials omis,
redirections refusées, cache désactivé. Aucun élargissement de l'intercepteur
générique n'a été nécessaire. Le contrat client refuse les champs sensibles
supplémentaires et les réponses d'un autre utilisateur/entreprise ou présentant
de faux périmètres fins. Les générations de session et d'entreprise rejettent
les réponses tardives, y compris après un aller-retour d'entreprise.

Changer de collaborateur annule la lecture précédente ; fermeture, pagination,
actualisation de la liste et changement de contexte effacent le détail précédent.

## Fichiers RBAC-04.1

Créations :

- `backend/app/api/routes/company_user_access.py` ;
- `backend/app/services/professional_capabilities.py` ;
- `frontend/src/app/features/auth/company-user-access.model.ts` ;
- `frontend/src/app/features/auth/components/company-user-access/`
  (TypeScript, HTML, SCSS) ;
- `frontend/src/app/features/auth/company-user-access.spec.ts` ;
- `tests/core/test_company_user_access.py` ;
- `tests/b2b_runtime/test_company_user_access_mount.py` ;
- le présent document.

Modifications : les quatre fichiers partagés cités plus haut,
`pages/company-users/company-users.component.ts` et `.html`, et
`features/auth/company-users.spec.ts` pour la cinquième colonne de consultation.
Les fichiers de test et les sources de traitement des invitations sont inchangés.

## Tests ciblés

Les tests backend utilisent uniquement des sessions synthétiques, ASGI en
processus et SQLite en mémoire. Les connexions PostgreSQL et réseau applicatives
sont bloquées dans les fixtures. L'exécution hors sandbox est limitée au besoin
de la paire de sockets interne d'asyncio Windows.

La campagne backend a validé **35 tests** : nouveau catalogue/GET, montage exact
AUTH-MVP et non-régression de la liste Utilisateurs. Couverture : quatre états,
compte/appartenance inactifs, absence de grant administratif/session, cible
étrangère, origine, expiration, absence d'écriture, projection minimale,
périmètre entreprise et fermeture des méthodes/chemins supplémentaires.

La campagne Angular couvre le transport, le parcours réel dans le composant
Utilisateurs avec réponses simulées, les quatre états, les erreurs, les réponses
tardives, les identités/périmètres incohérents et les invitations existantes.
Les quatre fichiers ciblés ont validé **74 tests Angular** avant le dernier
renforcement du contrôle d'expiration à réception ; sa vérification finale est
consignée ci-dessous. Il ne s'agit ni d'un build de déploiement ni d'une recette
DEV réelle.

Vérification finale : **22 tests du nouveau module Angular réussis**, incluant
le refus d'une réponse reçue après expiration même si le timer navigateur n'a
pas encore été exécuté. Ces 22 tests recoupent la campagne de 74 et ne doivent
pas lui être additionnés. Les **18 tests de régression du montage P101** ont
également réussi, soit 53 tests backend ciblés réussis au total. Les avertissements
backend concernent l'usage historique de datetime.utcnow dans les modèles de
fixtures ; aucun nouveau défaut de test ne reste ouvert.

La compilation des templates par le runner est réussie. `git diff --check` est
conforme. Aucun build de déploiement ni test global n'a été lancé. Une comparaison
des 69 fichiers publiés avec le manifeste P101-UI-02 confirme que le build DEV
est resté inchangé.

Commandes ciblées :

```powershell
& backend/.venv/Scripts/python.exe -B -m pytest tests/core/test_company_user_access.py tests/core/test_company_users.py tests/b2b_runtime/test_company_user_access_mount.py -q -p no:cacheprovider

# Depuis frontend ; compilation du runner de tests uniquement.
npm test -- --watch=false --include='src/app/features/auth/company-user-access.spec.ts' --include='src/app/features/auth/company-users.spec.ts' --include='src/app/features/auth/company-invitations.spec.ts' --include='src/app/features/auth/professional-access.spec.ts'
```

## Validation visuelle DEV préparée — non exécutée

Après validation humaine et autorisation distincte de publication/rechargement :

1. Sur l'origine AUTH-MVP existante, se connecter avec un compte doté de
   `memberships:manage` pour l'entreprise active.
2. Ouvrir Utilisateurs, vérifier les invitations existantes sans en créer ni
   révoquer, puis « Détail des accès » sur un collaborateur de la liste.
3. Contrôler les états, les grants et l'indication « entreprise entière ».
   Pour l'administrateur DEV sans droits P101, attendre FORBIDDEN pour historique
   et analyse, sans confondre ce refus avec une fonctionnalité non publiée.
4. Vérifier recommandations non activées, rapports/notifications futurs et
   distinction des préconditions P101 sur une fixture autorisée hors DEV.
   Ne pas accorder un grant réel pour forcer ce dernier cas.
5. Changer de collaborateur, de page ou d'entreprise pendant le chargement et
   vérifier l'absence de données résiduelles ; se déconnecter puis vérifier le refus.
6. Vérifier largeur mobile, défilement clavier, bouton de détail et lisibilité
   des motifs. Un compte sans autorité administrative ne doit pas accéder au GET.

Le serveur 4443 et son build publié sont inchangés : le nouveau GET et le panneau
ne sont pas annoncés déployés. Aucun blocage d'implémentation n'impose un grant,
une migration ou une modification de RBAC-03. La recette réelle reste à autoriser.
