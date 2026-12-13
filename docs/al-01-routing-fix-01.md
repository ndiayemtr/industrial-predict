# AL-01 — correctif de recette n°1 : routage authentifié

## Validation finale et consolidation AL-01

Le correctif de routage est validé humainement avec la livraison AL-01 et ses
onze améliorations UI/UX. AL-01 est clôturé selon les contrôles finaux de
consolidation décrits dans le [dossier final](al-01-alerts.md).
Candidat DEV final validé : `main-RUX4IK2Y.js`, SHA-256
`95cc37dafaf5cd099b8c2cebce5f27073ccaf0151bbe0692b3d08fe4de0f1c02`. Contrôle léger de consolidation : bundle réellement
servi en HTTPS conforme, health/readiness locale et plateforme HTTP 200,
FastAPI PID **18148** inchangé. Aucun test, build, republication Angular,
redémarrage, migration, SQL ou écriture de données pendant la consolidation.
Les 46 tests de ce correctif sont une campagne historique distincte, sans
réexécution ni addition avec les campagnes ultérieures. La cause et le compte
rendu originaux ci-dessous sont conservés ; leurs mentions d’attente de recette,
ancien candidat et interdiction de commit sont historiques. Réserves maintenues.

13 décembre 2026, branche `feature/al-01-alerts`. AL-01 reste ouvert avant validation humaine.

## Cause racine

Le menu déclarait bien `/alerts`, et `routes` chargeait bien `ALERT_ROUTES` puis les composants AL-01 de façon différée. Mais `app.config.ts`, utilisé par `main.ts`, installe **PREPARATION_ROUTES** pour la véritable application professionnelle. Sa liste explicite de routes reprises depuis `routes` omettait `alerts`. La route n’existait donc pas dans l’arbre authentifié et la wildcard finale chargeait `NotFoundComponent`, même pour une session autorisée.

Ce défaut a été confirmé dans le bundle effectivement servi en HTTPS : `main-HBVMPD6B.js`, SHA-256 `9084168879b94cc676135188ba658785ded7d85dcdfffc0a10ec20635b58b5ba`. Il ne s’agissait pas d’un rejet RBAC ni d’un échec de téléchargement lazy. Le GET HTTP de la page Angular en 200 ne prouvait pas la résolution du routeur client.

Les tests précédents utilisaient soit l’arbre général `routes`, soit un montage local de `ALERT_ROUTES` : ils ne couvraient pas ce raccordement professionnel. Le nouveau test d’intégration Angular isolé (JSDOM, sans navigateur) reproduit le défaut avant correction : utilisateur autorisé chargé dans NotFound au lieu d’AlertsList/AlertDetail ; les trois refus de permissions attendus tombaient eux aussi sur la wildcard.

## Correctif et périmètre

Ajout de la seule entrée `alerts` à la liste professionnelle de `PREPARATION_ROUTES`, avant la wildcard. Aucun changement de guard, permission, ordre de wildcard, loader AL-01, menu, backend, migration, service ou données.

Fichiers du correctif : `frontend/src/app/app.routes.ts`, nouveau `frontend/src/app/features/alerts/alerts-routing.spec.ts`, ce rapport et les références de statut dans la documentation AL-01/projet/roadmap. Les modifications non commitées de la livraison AL-01 précédente sont conservées.

Le test utilise la configuration réelle PREPARATION_ROUTES, le shell, les composants différés et le guard professionnel. Il vérifie `/alerts` avec ajout du contexte entreprise, `/alerts?company_id=2`, le détail `/alerts/40?company_id=2`, les composants effectivement activés, la requête GET entreprise 2, le titre, le menu actif, les refus si l’un des trois droits manque et la wildcard sur une véritable URL inconnue. Aucun POST d’acquittement.

## Validation ciblée et publication

Commande ciblée finale :

```text
npm test -- --watch=false --include=src/app/features/alerts/alerts-routing.spec.ts --include=src/app/features/alerts/alerts.spec.ts --include=src/app/app.routes.spec.ts
```

**46 tests réussis sur 46, trois fichiers**, campagne finale du 13/12/2026 à 12:24 UTC. Les sept cas du nouveau fichier de régression sont inclus dans ce nombre ; aucun cumul avec les campagnes précédentes. La passe avant correctif reproduisait six échecs de résolution/permissions et un succès de wildcard sur sept cas. Une fixture du détail a ensuite été ajustée pour répondre aux indicateurs avant la réponse 404 de test, afin de respecter l’annulation normale de forkJoin. Aucun autre changement applicatif nécessaire.

Un build `local-auth` du correctif réussi en **21,936 s**, terminé le 13/12/2026 à 12:27:46 UTC :

```text
npm run build -- --configuration local-auth --output-path dist/al-01-routing-fix-candidate
```

Nouveau candidat **main-NTZDT3CL.js**, SHA-256 :

```text
af592b85c12c58859ddc3d09e4e8110f7d8c5d0f13c99917d35457705c680b75
```

Le main compilé contient explicitement `alerts` dans la sélection professionnelle ; les chunks métier et styles restent ceux du candidat précédent. **Publication Angular vérifiée : 88 assets sur 88 relus en HTTPS avec empreintes identiques au candidat.** L’index servi référence `main-NTZDT3CL.js`. Health, readiness locale/plateforme, `/alerts` et `/alerts/40` répondent HTTP 200. Aucun test backend, test navigateur ou Computer Use ; aucune recette humaine revendiquée.

Publication limitée aux assets Angular, avec index atomique et conservation des anciens assets/index pour retour arrière. FastAPI reste **PID 18148**, sans redémarrage ; aucun accès SQL direct, migration ou acquittement. Empreintes du périmètre backend, de TLS/configuration/lanceur et état/index ADMIN inchangés. Branche `feature/al-01-alerts`, HEAD/main inchangés à `0dd5a5247f808b934904f049bde95db25d7e21d3`. Aucun commit, merge ou push. Preuves techniques/sauvegarde d’index : `frontend/dist/al-01-routing-fix/` (ignoré par Git), notamment `before.json`, `candidate.json` et `publication.json`.

## Reprise de la recette humaine

Après publication confirmée, charger une fois le nouveau document Angular, se reconnecter si nécessaire, puis ouvrir **https://127.0.0.1:4443/alerts?company_id=2**. Le chemin **/alerts** sans paramètre est également couvert : le guard ajoute le contexte autorisé.

La recette visuelle/fonctionnelle et l’acquittement réel restent exclusivement humains. Les réserves historiques du [rapport AL-01](al-01-alerts.md) sont conservées. Aucun commit, merge ou push ; aucune clôture d’AL-01.
