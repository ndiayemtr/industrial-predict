# RBAC-04.1-UX — Détail des accès professionnels

## Livraison locale, sans publication

Le détail des accès utilise désormais un panneau latéral dédié, plein écran sur petit écran. Le panneau reprend les couleurs, espacements, typographies et boutons existants. Il affiche uniquement l’identifiant interne du collaborateur, son rôle technique, les états du compte et de l’appartenance, le périmètre entreprise et les nombres de permissions attribuées et effectives. Les listes de permissions restent consultables dans une section repliable. L’indication « Consultation uniquement » demeure visible.

Les groupes sont construits à partir de la réponse existante, sans catalogue local supplémentaire. Chaque section native `details/summary` présente le nom du module, le nombre d’actions et les compteurs par état retourné. Seul Prédictions est ouvert initialement lorsqu’il existe. Les fiches d’actions sont rendues à l’ouverture : elles conservent les permissions requises, les incompatibilités de rôle, la disponibilité, les explications et le code technique de l’état. Les quatre libellés sont Autorisé, Interdit, Non disponible et Condition requise.

Le panneau se ferme par bouton ou Échap. Angular CDK, déjà installé, assure la prise du focus, son confinement et sa restitution à la fermeture. Les sections utilisent les interactions clavier natives du navigateur. Le résumé et les fiches passent sur une colonne sous 40rem ; aucun tableau n’est utilisé dans le panneau. Les états sont identifiés par du texte en plus de la couleur.

## Fichiers de cette livraison

- `frontend/src/app/features/auth/components/company-user-access/company-user-access.component.ts`
- `frontend/src/app/features/auth/components/company-user-access/company-user-access.component.html`
- `frontend/src/app/features/auth/components/company-user-access/company-user-access.component.scss`
- `frontend/src/app/features/auth/pages/company-users/company-users.component.html` : raccordement de la fermeture uniquement.
- `frontend/src/app/features/auth/company-user-access.spec.ts`
- `docs/rbac-04-1-ux.md`

## Vérifications ciblées

Commande exécutée depuis `frontend` :

```text
npm test -- --watch=false --include=src/app/features/auth/company-user-access.spec.ts --include=src/app/features/auth/company-users.spec.ts --include=src/app/features/auth/company-invitations.spec.ts
```

Résultat final : **62 tests réussis, 3 fichiers de tests**. Compilation du harnais de tests réussie. Aucun build de publication ni suite backend lancé.

Les réponses HTTP sont simulées avec le transport d’authentification réel des tests. Une fixture de présentation couvre 50 actions dans 16 modules ; elle ne modifie pas le catalogue backend. Les contrôles couvrent le résumé et les compteurs, Prédictions ouverte initialement, les autres groupes repliés, ouverture/fermeture et rendu des 50 actions, les quatre états et leurs compteurs, les permissions et l’explication de provenance, ainsi que l’absence de tableau large. Les tests de fermeture contrôlent le focus avec une géométrie DOM simulée, JSDOM ne calculant pas la mise en page.

Les tests vérifient également : fermeture par bouton et Échap avec annulation d’une lecture en cours ; changement de collaborateur et réinitialisation des groupes ; fermeture au changement d’entreprise et à la déconnexion ; rejet des réponses obsolètes ; droits administratifs ; transport isolé ; erreurs HTTP et rejet des champs sensibles. Les tests existants de la liste Utilisateurs et des invitations passent.

## Sécurité et préservation

Aucun changement backend, API, permission, périmètre, politique de transport ou contrôle multi-entreprises. Les états affichés et les compteurs proviennent des capacités retournées par le serveur. Le rôle ne sert pas à déduire une autorisation. L’avertissement sur l’absence d’évaluation d’une ressource précise est conservé. Le composant conserve le nettoyage des souscriptions à chaque changement de sélection ou de contexte et à sa destruction. Aucun contrôle de modification des droits n’est ajouté.

Avant modification : branche `feature/p101-integration-ui`, HEAD `4331aace79a5ba2382dcddbaa56ccdb94dbb5113`, index vide, 39 chemins sources en attente. Une copie et des empreintes ont été conservées dans `frontend/dist/rbac-04-1-ux-evidence/before` et `baseline.json` (répertoire ignoré). Seuls les cinq fichiers frontend cités ci-dessus diffèrent de cette référence ; les 34 autres chemins existants sont inchangés. Le rapport ajoute un chemin, soit 40 chemins en attente au total. Aucun staging, commit, push, accès PostgreSQL ou redémarrage.

Les 69 fichiers Angular déjà publiés restent identiques au manifeste combiné P101 + RBAC-04.1 (`5535b4badc65dd287cbd5d4ae40efaefa8d863ddc1e89ab2f58e5486b35ef54f`). L’interface UX de cette livraison n’est donc pas encore visible dans DEV.

## Recette visuelle après publication explicitement autorisée

1. Avec un compte DEV possédant déjà `memberships:manage`, ouvrir Utilisateurs puis Détail des accès sur un collaborateur de son entreprise. Vérifier le panneau, l’identifiant, le résumé, les deux compteurs et la mention de consultation uniquement.
2. Vérifier les 16 groupes et le total de 50 actions du catalogue actuel. Prédictions doit être ouvert seul. Ouvrir plusieurs groupes, les refermer, consulter les permissions et les explications ; comparer les états à la réponse réseau sans modifier les droits.
3. Au clavier, vérifier le focus initial sur Fermer, Tab/Maj+Tab dans le panneau, Entrée/Espace sur les sections, Échap, puis le retour du focus au bouton d’origine. Vérifier les annonces du titre, des sections et des états avec une technologie d’assistance.
4. Fermer, sélectionner un autre collaborateur et vérifier son identifiant et la réinitialisation des sections. Changer d’entreprise, puis se déconnecter : aucun ancien détail ne doit rester affiché. Les courses avec une requête en cours sont couvertes par les tests automatisés.
5. Vérifier sur desktop (1440px), mobile (360px et 390px) et avec un zoom à 200 % : titre et fermeture accessibles, défilement vertical dans le panneau, fiches sur une colonne au format mobile, textes longs lisibles et absence de défilement horizontal du panneau.
6. Vérifier la liste, sa pagination, les invitations existantes et l’accès P101, sans créer d’invitation ni modifier les permissions pour cette recette.

Limite : la mise en page réelle, les interactions natives des sections dans un navigateur et les annonces par lecteur d’écran restent à valider visuellement après une publication autorisée. Les tests JSDOM ne remplacent pas cette recette. Aucun blocage de code identifié pour cette étape.
