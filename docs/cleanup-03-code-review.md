# CLEANUP-03 — Revue du code et manifeste proposé

Date : 22 novembre 2026. Dépôt : `D:\projets\industrial-predict`.

## 1. Conclusion et périmètre

**Aucun fichier source n'est démontré supprimable dans le périmètre examiné.** Les anciens profils sont absents du parcours AUTH-MVP observé, mais possèdent encore des consommateurs explicites : configurations Angular, lanceurs opt-in, tests ou contrats de sécurité. Les retirer maintenant casserait ces dépendances.

Le manifeste proposé contient **uniquement cinq répertoires de builds générés**, soit **266 fichiers et 5 499 763 octets** (environ 5,25 Mio). Aucun processus observé ne les sert. Leur retrait reste soumis à autorisation humaine et à confirmation des usages externes indiqués ci-dessous. Le build local-auth actif est exclu.

Références lues : `docs/cleanup-01-inventory.md` et `docs/cleanup-02-results.md`. CLEANUP-02 a déjà retiré les caches autorisés et les deux ressources OIDC précisément approuvées ; ces opérations ne sont pas reprises. Aucun inventaire Docker/PostgreSQL, accès SQL, lancement applicatif, test ou build n'a été effectué ici. Seul ce document est créé.

État Git initial : branche `feature/auth-b2b-identity-access`, HEAD `e90eb0aa242de52292e4bf1fa6bc78d07972e21a`, 53 fichiers suivis modifiés, 58 fichiers non suivis, aucun changement indexé. Les répertoires non suivis contiennent notamment AUTH-MVP, AUTH-PERM, leurs migrations et tests fonctionnels : ils sont protégés.

## 2. Chaîne active et consommateurs observés

Inspection en lecture seule des processus, commandes et écoutes Windows :

| Élément | Observation | Conséquence |
| --- | --- | --- |
| AUTH-MVP | PID 33552, parent 28324, écoute `127.0.0.1:4443` | Processus à préserver sans redémarrage. |
| Commande AUTH-MVP | Python du venv puis Python 3.12, `-B infra/development/auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update` | Le lanceur actif est identifié ; aucun profil Google/dev-users sélectionné. |
| Répertoire servi | `infra/development/auth_mvp.py:159` transmet explicitement `frontend/dist/industrial-predict-ui-local-auth/browser` à `install_local_professional` | Protection du répertoire local-auth entier, pas seulement de son index. |
| Angular sur 4200 | PID 5108, `ng serve` sous `D:\Akilee\projets\front-ami` | Autre projet, hors périmètre. |
| Profils alternatifs | Aucune écoute observée sur 4201, 4450, 8000, 8001 ou 8443 ; aucune commande de serveur alternatif du projet identifiée | Aucun consommateur actif identifié pour les cinq anciens builds. |
| Services Windows | Aucun service dont le chemin correspond au projet ou aux exécutables nginx/httpd/caddy recherchés | Pas de consommateur supplémentaire identifié par cette recherche. |

Le noyau Jupyter du venv n'est pas assimilé à un serveur frontend ; il n'a pas été arrêté ni interrogé sur son état interne.

Recherche statique des chemins dans les sources, tests, profils et documents du dépôt, hors dépendances et sorties compilées. Les lanceurs externes connus ont également été recherchés par extensions de scripts/configurations web dans `D:\integration\industrial-predict\development` et `D:\IndustrialPredict-OIDC-Isolated`, sans affichage du contenu privé. Des références existent dans les copies historiques `evidence/original-manage.py`, `evidence/original-test_manage.py` et `evidence/pre-ui-4.7.4-commits/original-files/...` ; ces preuves sont conservées. Aucun script de ces extensions n'a été trouvé dans la seconde racine.

**Limite :** ces observations locales ne prouvent pas l'absence de tout utilisateur humain, tâche planifiée, proxy externe, processus à chemin relatif ou consommateur sur une autre machine. Les configurations privées contenant des secrets n'ont pas été ouvertes. L'absence d'usage externe doit être confirmée avant suppression ; aucun ancien profil n'est déclaré abandonné sur cette seule inspection.

## 3. Classement des sources et profils candidats

Les chemins du tableau sont relatifs à la racine du dépôt. « À déprécier plus tard » signifie maintien intégral aujourd'hui et décision distincte sur le profil, ses tests et sa documentation. Aucun de ces chemins n'appartient au manifeste de suppression.

| Candidat exact | Classement | Dépendances réelles et justification |
| --- | --- | --- |
| `frontend/src/main.dev-users.ts` | **À DÉPRÉCIER PLUS TARD** | Entrée explicite de `angular.json`, configuration `dev-users` ; bootstrap de `DemoUsersComponent` et `demoUsersRoutes`. Absente du bootstrap principal, mais profil encore reconstructible. |
| `frontend/src/app/features/dev-users/` | **À CONSERVER** | Huit fichiers : `demo-users.component.ts`, `.html`, `.scss`, `demo-users.service.ts`, `demo-users.routes.ts`, `demo-users.spec.ts`, `demo-dashboard.component.ts`, `.html`. Imports entre ces fichiers ; routes `/demo` et `/demo/equipments`. Le second parcours réutilise le vrai `EquipmentsListComponent` via `EQUIPMENT_CONSULTATION` ; le dashboard réutilise `DashboardKpiCardComponent`. Tests de transport, isolation, refus, annulation et déconnexion. |
| `frontend/dev-users-public/dev-users-profile.json` et configuration `dev-users` de `frontend/angular.json` | **À CONSERVER** | Marqueur de build vérifié côté backend ; nécessaires à la reconstruction du profil. |
| `backend/app/dev_users.py` | **À DÉPRÉCIER PLUS TARD** | Point d'entrée documenté `python -B -m app.dev_users --demo-users`, port 4450, sessions synthétiques en mémoire ; consomme le build dev-users. Importé par `tests/core/test_dev_users.py`. Référencé par `docs/dev-users-02.md` et `docs/ui-equip-01.md`. Pas monté par AUTH-MVP. |
| `frontend/src/app/features/auth/auth-deployment.google-identity-test.ts`, `auth-deployment.oidc-isolated.ts`, `auth-deployment.b2b-dashboard.ts` dans le même répertoire | **À DÉPRÉCIER PLUS TARD** | Trois remplacements de fichiers explicites dans `angular.json`, origine `https://localhost:4443`, distincte de l'origine local-auth `https://127.0.0.1:4443`. Les tests de qualification emploient ces coordonnées ; conserver les profils de reconstruction. |
| `frontend/src/app/features/auth/auth-deployment.ts` et `auth-deployment.local.ts` | **À CONSERVER** | Module de déploiement injecté par `app.config.ts` et remplacement local-auth actif. Le module par défaut reste fermé (`null`). |
| `frontend/src/app/features/auth/google-identity-test.service.ts` et `.spec.ts` | **À CONSERVER** | Import et injection directs dans `ProfessionalLoginComponent`, encore utilisé par `/connexion`. `enabled()` impose le profil d'intégration et l'origine exacte ; désactivé sous local-auth, mais retirer le fichier casserait l'import. Références également dans les tests de connexion. |
| `backend/app/google_identity_test.py` et `.md` | **À DÉPRÉCIER PLUS TARD** | Lanceur d'intégration indépendant, sans installation dans le runtime professionnel ; consomme le build google-identity-test. Importé/qualifié par `tests/core/test_google_identity_test.py`, `test_google_identity_startup.py`, `test_google_identity_https.py`. Réutilise `b2b_login`, le client et les transactions OIDC. |
| `infra/oidc-isolated/` | **À DÉPRÉCIER PLUS TARD** | `launch.py`, `provision.py`, `isolated_catalog.py`, exemples de configuration/proxy et documents forment un profil explicitement isolé. `nginx.conf.example:19` référence le build oidc-isolated ; `launch.py` installe `install_google_b2b`, avec sa qualification et son runtime SQL. `test_launch.py`, `test_private_paths.py`, `test_provision.py`, `proxy-config.test.cjs` sont des contrats de sécurité, pas des déchets. Aucun lancement effectué. |
| `infra/development/manage.py` | **À CONSERVER** | Importé par le lanceur AUTH-MVP actif : `load_local_auth_settings`, `_runtime_app`, constantes et helpers partagés. `inspect_runtime_rights` garde trois appels historiques réels : `inspect_db`, qualification de `prepare_auth_only_app`, qualification de `prepare_local_auth_app`. Ne pas retirer le lanceur sous prétexte d'ancienneté. |
| Profils de `manage.py` : préparation/runtime, auth-only, professional-dashboard, professional-local ; `infra/development/b2b_activation.py` | **À CONSERVER** | Tests `test_manage.py`, `test_auth_launcher.py`, `test_local_auth_launcher.py`, `test_b2b_activation.py` ; gardes d'activation et diagnostics partagés. Une éventuelle réduction des actions CLI exige une revue dédiée, hors manifeste. |
| `backend/app/b2b_runtime.py`, `backend/app/core/database_runtime.py`, `backend/app/application_session_store.py`, routes `b2b_auth.py`, `b2b_dashboard.py`, `b2b_login.py` sous `backend/app/api/routes/` | **À CONSERVER** | Le runtime local importe `create_route_runtime`, les routeurs B2B et les en-têtes de login. L'assemblage Google et l'assemblage local partagent le moteur de session/autorisation ; ce ne sont pas deux implémentations interchangeables à supprimer. |
| `backend/app/core/oidc_client.py`, `oidc_config.py`, `oidc_transactions.py`, `backend/app/oidc_transaction_store.py`, `backend/app/models/oidc_transaction.py` | **À CONSERVER** | Dépendances des assemblages Google conservés, des tests et du schéma historique. Le module `b2b_runtime.py` actif importe notamment le client OIDC, même avec Google désactivé à l'exécution locale. |
| `backend/app/main.py` et son assemblage CRUD historique | **À DÉPRÉCIER PLUS TARD** | Évité volontairement par `_runtime_app`, mais partage les services/dépôts métier et le schéma historique. L'absence de ce serveur dans les processus ne prouve pas l'inutilité de ses composants. Aucune suppression en bloc de routes/services proposée. |

### Composants ou routes apparemment en double

- `frontend/src/app/features/dashboard/pages/professional-dashboard.component.ts` et `.html` : **À CONSERVER**. Pas la cible des routes applicatives courantes, mais import direct et route synthétique dans `features/auth/professional-dashboard.spec.ts:14,42`. Le template est en outre déjà modifié dans Git. Un retrait supprimerait une qualification existante ; il faudrait d'abord faire valider un transfert de couverture.
- `frontend/src/app/features/dashboard/pages/dashboard/dashboard.component.ts` et son template : **À CONSERVER**, cible réelle des routes courantes et de `local-auth.spec.ts`.
- `frontend/src/app/app.routes.ts` : **À CONSERVER** intégralement. `PREPARATION_ROUTES` réemploie le shell et les routes métier de `routes[0]` ; les tableaux ne sont pas deux applications indépendantes. `app.config.ts` fournit `PREPARATION_ROUTES`. Retirer `routes` casserait leur construction.
- Le service de démonstration n'est pas un doublon équivalent de `ProfessionalAuthService` : transport et jetons séparés, utilisés dans un profil opt-in et des tests distincts. Aucun service d'authentification n'est proposé au retrait.

### Migrations, contrats et preuves

Conserver toutes les migrations. En particulier, `backend/general_migrations/versions/4b7e2a91c6d0_create_professional_accounts.py` descend de `12e2fc65f372_create_oidc_transactions.py`, et `b2b_0001_sessions.py` descend de `4b7e2a91c6d0`. Retirer l'ancêtre OIDC casserait la reconstruction des comptes/sessions, même si le login courant est local.

Protéger `backend/auth_mvp_migrations/`, ses deux révisions AUTH-MVP/AUTH-PERM, ses plans SQL de revue et empreintes, `backend/local_auth/`, les politiques `backend/app/auth_mvp.py`, `company_permission_plan.py`, `local_auth.py`, `local_auth_runtime.py`, les routes locales/professionnelles et leurs tests. Aucun changement de graphe de migration ou de politique n'est nécessaire pour supprimer des artefacts frontend.

Les documents de qualification, rapports AUTH-* et CLEANUP-*, reçus et copies de preuve externes sont conservés. Aucune dépendance identifiée dans cette revue n'exige de conserver les octets des cinq anciens bundles comme preuve signée ; les références documentaires de budgets de production ne constituent toutefois pas une preuve que les sources actuelles reproduiront exactement les anciens octets.

## 4. Manifeste exact des artefacts proposés

Classification : **SUPPRIMABLE — artefacts générés uniquement, sous réserve de confirmation des consommateurs externes et d'autorisation de suppression**. Les références optionnelles ne sont pas retirées : leur prochain lancement nécessitera une reconstruction préalable.

| Répertoire exact proposé | Fichiers | Octets | Consommateur optionnel / condition | Reconstruction depuis `D:\projets\industrial-predict\frontend` (non exécutée) |
| --- | ---: | ---: | --- | --- |
| `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui` | 64 | 1 263 163 | Build standard cité dans les documents UI ; aucun serveur correspondant observé. Confirmer les usages statiques externes. | `npm.cmd run build -- --configuration production` |
| `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-b2b-dashboard` | 67 | 1 279 032 | Chemin de déploiement documenté dans `docs/auth-b2b-01.md:128` ; confirmer qu'aucune qualification ne consomme cette sortie. | `npm.cmd run build -- --configuration b2b-dashboard` |
| `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-dev-users` | 7 | 423 371 | `backend/app/dev_users.py:22` exige ce build et son marqueur pour démarrer. Confirmer l'absence d'utilisateurs de la démo. | `npm.cmd run build -- --configuration dev-users` |
| `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-google-identity-test` | 64 | 1 269 282 | `backend/app/google_identity_test.py:42` exige ce build pour son intégration TLS. Confirmer l'absence de recette Google en cours. | `npm.cmd run build -- --configuration google-identity-test` |
| `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-oidc-isolated` | 64 | 1 264 915 | Racine du proxy nginx d'exemple et chemin attendu par la recette isolée ; confirmer les consommateurs externes du proxy. | `npm.cmd run build -- --configuration oidc-isolated` |

Ce manifeste désigne les cinq répertoires complets et leur contenu, sans joker englobant `frontend/dist`. Aucun source, profil, test, licence source ou dépendance installée n'est inclus. Les licences générées à l'intérieur des builds peuvent être régénérées avec ceux-ci.

### Reconstruction vérifiée statiquement

Pour chacun des cinq profils : configuration présente dans `frontend/angular.json`, entrée `main.ts` ou `main.dev-users.ts` présente, `tsconfig.app.json`, styles et répertoires d'assets présents, tous les chemins de `fileReplacements` présents. `frontend/package.json`, `package-lock.json` et le script postinstall `frontend/scripts/apply-nebular-sass-fix.mjs` sont conservés. Les sorties sont ignorées par `frontend/.gitignore` et ne contiennent aucun fichier suivi selon `git ls-files`.

Les commandes ci-dessus reconstruisent le profil à partir des sources conservées ; **aucun build n'a été relancé pour certifier son succès actuel ou une reproduction bit à bit**. Les bundles existants peuvent précéder le travail fonctionnel non consolidé. Si un consommateur exige précisément les anciens octets, exclure son build du lot et faire valider sa conservation/son archivage avant toute suppression.

Empreintes de contenu du manifeste à recontrôler avant une future exécution : SHA-256 calculé, par répertoire, sur la concaténation triée des couples `chemin relatif UTF-8 + NUL + contenu brut + NUL`.

| Build | SHA-256 du contenu ordonné |
| --- | --- |
| industrial-predict-ui | `1f8fca7b58af1a9b1c4542fe93e0ce8aa9134a79150fdb1ff252474283638c31` |
| industrial-predict-ui-b2b-dashboard | `d5c49fc9c06594abf8620cef458dc42baf7510da39b5006e43bec1cdb0bc21b9` |
| industrial-predict-ui-dev-users | `dc9ec673e58e60c150843a34227d249a4b9448288fe83d054d052f3a96ec3e7e` |
| industrial-predict-ui-google-identity-test | `012fd53dfc4f585146447a0331c6330a57a7522b09cef151aecce603884e3851` |
| industrial-predict-ui-oidc-isolated | `45795ad906201633489d44da68278ba3ae86db4ad4af449811175b708252f99d` |

### Exclusion absolue

`D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-local-auth` : **À CONSERVER**, 65 fichiers, 1 291 350 octets, notamment `browser` actif. Empreinte de contenu ordonné : `5d9f13aac0f1911bad3630426438c3e089e4075e6382f5d49d22cb9bbac693bc`.

## 5. Risques et réserves

| Risque | Conséquence | Garde avant retrait |
| --- | --- | --- |
| Usage externe ou navigateur encore ouvert sur un ancien profil | Chargements de chunks en échec, recette optionnelle indisponible | Confirmation du responsable de chaque profil ; recontrôle des processus/proxys au moment de l'exécution. |
| Suppression trop large de `dist` | Panne immédiate d'AUTH-MVP | Cinq chemins absolus seulement ; vérifier leur résolution sous le workspace, sans lien/réanalyse vers le build protégé. |
| Confusion entre Google désactivé et code inutile | Imports cassés ou perte des refus/qualifications de sécurité | Maintenir services, routes partagées, migrations, tests et profils. |
| Ancien dashboard non routé actuellement | Suppression d'un test de sécurité encore consommateur | Maintien des deux fichiers et du test ; transfert éventuel de couverture sous décision distincte. |
| Build futur différent des anciennes preuves | Budgets, noms de chunks et contenu différents | Conserver les rapports ; préserver le bundle si une preuve exige ses octets. |
| Travail Git non consolidé | Perte de fonctionnalités AUTH-MVP/AUTH-PERM | Aucun source retiré ; contrôle des empreintes des fichiers préexistants et de l'index. |

**Incohérence statique préexistante à conserver dans la revue :** `infra/oidc-isolated/proxy-config.test.cjs:84` exige l'absence de `fileReplacements` pour tous les profils autres que `oidc-isolated`, alors que les profils actuels `local-auth`, `b2b-dashboard` et `google-identity-test` en ont explicitement. Le commentaire de `auth-deployment.ts` indique également un remplacement limité à OIDC, contrairement à la configuration actuelle. Cela ne justifie aucun retrait de profil : c'est une dette de qualification/documentation à traiter séparément si ce profil est repris. Aucun test exécuté ni correction de code dans cette mission ; aucune certification globale « tous profils verts » n'est formulée.

## 6. Plan de suppression par lots indépendants — non exécuté

1. **Lot A — sorties standard/dashboard** : les deux premiers chemins du manifeste, après confirmation des consommateurs et approbation humaine nominative. Préserver sources, configurations et preuves.
2. **Lot B — sortie dev-users** : uniquement le troisième chemin, après confirmation que la démo n'est pas utilisée et acceptation de sa reconstruction avant prochain lancement.
3. **Lot C — sorties Google/OIDC** : les deux derniers chemins, après confirmation des responsables de qualification/proxy externe. Ne pas modifier les configurations privées ni les sources et contrats correspondants. Un profil incertain peut être exclu sans bloquer les autres lots.
4. **Sources expérimentales** : aucun lot de suppression prêt. Une dépréciation future nécessite une décision explicite sur chaque profil, la conservation des preuves et le transfert ou maintien des tests utiles. Ce rapport n'engage pas ce chantier.

Aucun lot Docker/PostgreSQL, aucune opération Git de consolidation et aucune action sur l'infrastructure ne font partie de ce plan.

## 7. Vérifications minimales après un futur nettoyage autorisé

- Avant chaque lot : réobserver les consommateurs ; comparer chemins résolus, absence de liens sortants et empreintes du manifeste ; vérifier que le build protégé et les fichiers Git préexistants sont identiques au relevé d'exécution. Arrêter si le contenu ou l'usage a changé.
- Après chaque lot : seuls les répertoires approuvés doivent être absents ; les 65 fichiers local-auth et les sources/profils/lockfile doivent rester inchangés. Aucun redémarrage n'est nécessaire pour retirer des sorties non servies.
- Contrôle applicatif minimal : même processus 4443, GET TLS vérifiés des endpoints de santé/readiness existants et de `/connexion`, sans connexion automatique ni modification de compte/session. Ne pas interpréter une page de connexion disponible comme une recette des permissions d'écriture.
- Contrôle Git : branche, HEAD et index inchangés ; pas de suppression de fichier suivi ni perte de travail non suivi. Comparer explicitement les cinq fichiers ACT-5 listés ci-dessous.
- Pour une suppression d'artefacts seulement : aucune suite complète, aucun build ni test métier requis par principe. Si un profil doit être réutilisé, reconstruire uniquement ce profil avec sa commande documentée, dans une mission autorisée.
- Si une dépréciation source est autorisée ultérieurement : cibler les tests consommateurs concernés (dev-users : `tests/core/test_dev_users.py` et `demo-users.spec.ts` ; Google : trois tests backend Google et `google-identity-test.service.spec.ts` ; runtime partagé : `test_auth_mvp_launcher.py`, tests local-auth/professional-business/company-updates et tests Angular local-auth/formulaire entreprise). Ne pas supprimer les tests pour masquer une rupture. La qualification OIDC nécessite d'abord la revue de l'incohérence signalée.

Les cinq ACT-5 protégés sont `infra/development/B2B_QUALIFICATION.md`, `b2b_deployment.py`, `b2b_qualification.py`, `test_b2b_qualification.py`, `test_qualification_cycles.py` dans le même répertoire. Les modifications préexistantes de ces fichiers sont conservées telles quelles.

## 8. Contrôles de cette mission et point d'arrêt

Analyses exécutées : recherches `rg` ciblées des imports/routes/chemins, lecture des configurations et tests consommateurs, présence des entrées/assets de reconstruction, inventaire de contenu des six seuls builds, observation des processus/écoutes et références des lanceurs externes connus. Aucun test, build, nettoyage, redémarrage, accès Docker ou PostgreSQL effectué.

Le contrôle final SHA-256 confirme que les 1 051 fichiers préexistants suivis/non suivis et les 331 fichiers des builds ignorés sont inchangés. Cela couvre notamment les cinq ACT-5. Le seul ajout est ce rapport ; branche, HEAD, index vide et statuts Git préexistants sont conservés.

**Point d'arrêt : manifeste produit, aucune suppression.** Autorisation humaine nécessaire pour les lots retenus et confirmation de leurs consommateurs externes. Les sources expérimentales restent conservées ; aucune autre mission n'est engagée.
