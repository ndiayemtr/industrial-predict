# RBAC-02 — Consultation des utilisateurs de l'entreprise

Date : 23 novembre 2026. Livraison en lecture seule dans le shell Angular et le runtime AUTH-MVP existants.

## Modèle réel et données exposées

La source est le couple `company_memberships` / `local_users`. L'appartenance fournit `user_id`, `company_id`, le rôle persisté et son état `active`/`inactive`. Le compte fournit son identifiant et son état `active`/`suspended`.

Ces états sont distingués : **Compte : Actif/Suspendu**, **Appartenance : Active/Inactive**. Une appartenance inactive est un rattachement enregistré, pas un droit actif. Elle est visible dans la liste autorisée, avec son statut explicite. Le rôle affiché ne donne aucune permission au lecteur ou au collaborateur.

Le modèle partagé de compte ne fournit pas de nom d'affichage : l'identification est « Utilisateur nº … ». Les adresses de connexion des credentials locaux et les identités externes ne sont pas nécessaires à ce parcours et ne sont jamais lues par cette requête. Aucun hash, secret, jeton, e-mail, identité externe ou octroi des autres entreprises n'est exposé.

## Contrat API

`GET /api/v1/professional/users?page=1&page_size=20`

- Même bearer de session AUTH-MVP et même qualification professionnelle que les API existantes.
- Un seul `X-Company-ID`, entier positif, sélectionne le contexte ; ce contexte n'est pas accepté comme preuve d'autorisation.
- Le backend exige **l'octroi effectif `memberships:manage`** sur une appartenance active à cette entreprise, avant le comptage et la lecture des collaborateurs. Un rôle `company_admin` sans cet octroi reçoit 403.
- Les verrous existants de session/appartenance/permissions restent actifs pendant la lecture. Le contexte `authorized_company_read` interdit le commit ; aucune écriture métier n'est effectuée.
- Requête SQL filtrée par `company_memberships.company_id` pour le comptage et les lignes, tri stable par identifiant utilisateur. Les quatre colonnes utiles sont sélectionnées explicitement.
- Pagination : page positive, taille par défaut 20, maximum 100. Angular demande toujours 20. Les paramètres inconnus, répétés, de sélection d'utilisateur ou d'entreprise sont refusés ; aucun filtre arbitraire d'identité.
- `401` : session absente/invalide/expirée/révoquée ; `403` : appartenance, permission, contexte ou origine refusés ; `422` : taille supérieure à 100 ; `503` : service ou qualification indisponible.
- Réponse `Cache-Control: no-store`. Aucune méthode d'écriture déclarée.

Exemple **synthétique**, sans représenter un compte DEV :

```json
{
  "companyId": 101,
  "items": [
    { "userId": 17, "role": "company_admin", "accountState": "active", "membershipState": "active" }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20,
  "pages": 1
}
```

Le routeur est monté dans `local_auth_runtime.py` avant les routes métier génériques. L'URL est explicitement admise dans la surface locale ; `/utilisateurs` sert le shell existant pour une navigation directe. Cela ne crée ni moteur SQL ni autre mécanisme de session. Aucun modèle ORM, rôle, plafond de permissions, migration ou ACL n'est modifié.

## Page Angular

La route `/utilisateurs` est enfant du shell existant et protégée par `professionalWorkspaceGuard`. Son entrée de sidebar n'est visible que si le profil professionnel du contexte d'entreprise contient `memberships:manage`. Le même contrôle client précède le transport ; le contrôle backend reste obligatoire, y compris en appel direct.

Le contexte réutilise `accessCompany` de RBAC-01. La sélection d'une entreprise via les parcours existants ou `?company_id=<entreprise autorisée>` est validée contre le profil. Le changement de contexte annule la lecture précédente, remet la pagination à 1 et refuse toute réponse tardive d'une autre entreprise ou génération de session. Un retrait de permission côté serveur reste refusé même si le profil d'affichage est momentanément ancien.

La page présente l'entreprise, le nombre total de résultats, l'identifiant de chaque collaborateur, son rôle avec libellé français connu et code brut, ainsi que les deux états distincts. Un rôle inconnu conserve son identifiant et « Rôle non référencé ». Chargement, absence de résultats, erreur 401/403, erreur technique, Actualiser et pagination sont présents. Aucun bouton Inviter, Supprimer ou Modifier le rôle.

Les composants `PageHeader`, `LoadingState`, `EmptyState`, `ErrorState`, le mixin `styles/actions` et les tokens de thème sont réutilisés. Le tableau a une légende, des en-têtes de colonnes/lignes et un conteneur défilable au clavier. Sous 40 rem, les espacements sont réduits ; toutes les colonnes restent disponibles par défilement horizontal. Le rendu mobile réel reste à vérifier pendant la recette.

## Fichiers de la livraison

- `backend/app/api/routes/company_users.py` : API et lecture SQL ciblée.
- `backend/app/local_auth_runtime.py` : montage, allowlist et fallback Angular.
- `frontend/src/app/features/auth/company-users.model.ts` : contrat minimal, validation du contexte et des états.
- Interface du backend professionnel, adaptateur FastAPI et `ProfessionalAuthService` : lecture via le transport privé existant, sans stockage de bearer ni modification du profil d'autorisation.
- `frontend/src/app/features/auth/pages/company-users/` : composant TS/HTML/SCSS.
- `frontend/src/app/app.routes.ts`, `professional-workspace.guard.ts`, template de sidebar : route et navigation conditionnelles.
- `tests/core/test_company_users.py`, `frontend/src/app/features/auth/company-users.spec.ts`, contrôle ciblé dans `infra/development/test_local_auth_launcher.py`.
- Ce document. Les onze fichiers exclus restent inchangés et hors index.

## Tests ciblés

Backend, depuis la racine :

```powershell
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_company_users.py tests/core/test_professional_access.py infra/development/test_local_auth_launcher.py::LocalLauncherTests::test_local_without_google_uses_existing_runtime_and_real_angular_shell -q -p no:cacheprovider
```

**31 tests réussis** : 14 tests RBAC-02, 16 tests d'isolation RBAC-01 et une qualification du montage AUTH-MVP. Les 56 avertissements `datetime.utcnow` proviennent des modèles existants.

Les tests utilisent le harness de session existant et une connexion SQLite **uniquement en mémoire** pour interpréter la vraie requête de liste. Cette connexion est ouverte avant l'installation des gardes qui interdisent les nouvelles connexions moteur/réseau ; aucune garde d'accès DEV n'a été désactivée. Le premier essai avait révélé cette dépendance d'ordre de préparation de fixture ; elle a été corrigée avant le résultat final.

Couverture : sessions absentes/invalides/expirées/révoquées, appartenance inactive, administrateur sans permission implicite, isolation des listes et des comptages entre deux entreprises, rôle et états persistés, pagination bornée, résultat vide, paramètres arbitraires refusés et absence de méthode d'écriture. Les DTO sont limités aux quatre champs annoncés ; les champs sensibles sont absents de la sélection SQL.

Angular, depuis `frontend` :

```powershell
npm.cmd test -- --watch=false --include=src/app/features/auth/company-users.spec.ts --include=src/app/features/auth/professional-access.spec.ts
```

**12 tests Utilisateurs réussis**, dont une vérification DOM à largeur mobile de 375 px, et **17 tests Mes accès réussis**. L'essai combiné avait validé les 11 premiers tests Utilisateurs et les 17 existants ; après ajout du contrôle mobile, seul `company-users.spec.ts` a été relancé, avec 12 succès. Ces résultats ne constituent pas une mesure réelle de mise en page sur navigateur mobile.

Couverture : transport et contexte exacts, collaborateurs reçus, rôles connus/inconnus, états, compte des résultats, liste vide, erreurs 401/403/503, menu/route selon permission, absence de droit implicite, pagination/actualisation, annulation lors d'un changement d'entreprise, rejet de DTO d'une autre entreprise ou comportant des champs sensibles supplémentaires. Aucun test global ni connexion à un compte DEV réel.

## Activation DEV du 23 novembre 2026

Le candidat RBAC-02 déjà préparé est activé sur **https://127.0.0.1:4443**. Aucun nouveau build, installation ou test redondant.

### Candidat et sauvegarde vérifiés

- Candidat : `D:\projets\industrial-predict\frontend\tmp\rbac-02-prepare-20261123T143456Z\candidate`, **68 fichiers / 1316061 octets**, entrée `main-4HLJATGM.js`, marqueur local-auth et origine IP attendus.
- Index SHA-256 : `0fd0639b34352a44cf6cbe716afccd14ae1dc555f3cd7a2a8cbad3a6f4f3535c`.
- Manifeste complet SHA-256 : `e49945f248c3945c2f94f47306afbaa2f10bce70793f0ee4673e1254386c77c2` (chemins relatifs triés + NUL + octets + NUL).
- Sauvegarde RBAC-01 complète : `D:\projets\industrial-predict\frontend\tmp\rbac-02-prepare-20261123T143456Z\previous`, **102 fichiers**, tous identiques au build servi avant intervention.
- Ancien index SHA-256 : `809c50765f18eba8eb4bfc81ce0e6735d8859f8e7fa99a55dd292e4c59599d91`.
- Les 11 assets d'index et les 60 références de modules du candidat existent. Aucun lien symbolique, jonction ou point de réanalyse sur les chemins contrôlés.

La compilation précédente utilisait, depuis `frontend`, `npm.cmd run build -- --configuration local-auth --output-path tmp/rbac-02-prepare-20261123T143456Z/candidate`. Elle n'a pas été relancée pendant l'activation.

### Processus et basculement réalisés

Avant intervention : **PID 12260**, parent **21540**, identifié par le listener unique 127.0.0.1:4443 et les commandes complètes. Répertoire servi : `frontend/dist/industrial-predict-ui-local-auth/browser`. La nouvelle API et `/utilisateurs` répondaient 404 ; le backend chargé précédait RBAC-02. Un redémarrage était indispensable.

Les **36 nouveaux assets sans collision** ont été copiés en préservant l'ancien index et tous les assets RBAC-01. Seul le PID AUTH-MVP 12260 a été arrêté ; le même lanceur a été relancé en fenêtre masquée le **23 novembre 2026 à 14:49:49 UTC**, depuis la racine :

```powershell
.\backend\.venv\Scripts\python.exe -B D:\projets\industrial-predict\infra\development\auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update
```

Après intervention : **PID 32220**, parent lanceur **10480**, listener unique **127.0.0.1:4443** ; même Python 3.12, configuration et option `--companies-update`. Journaux du lancement sous `frontend/tmp/rbac-02-activate-20261123T144709Z/auth-mvp.stdout.log` et `auth-mvp.stderr.log`.

Après santé, readiness et refus 401 de la nouvelle API vérifiés, remplacement atomique du seul index avec `System.IO.File.Replace`, sur le même volume. L'ancien index est conservé et vérifié dans `D:\projets\industrial-predict\frontend\tmp\rbac-02-activate-20261123T144709Z\index-before-swap.html`. Le répertoire actif contient **138 fichiers** : candidat complet et anciens assets préservés. Aucune sauvegarde supprimée.

### Contrôles techniques après activation

| Contrôle | Résultat |
| --- | --- |
| TLS | CA DEV existante, vérification du nom 127.0.0.1 ; aucune tolérance de certificat |
| `/health`, `/api/v1/auth/local/readiness` | HTTP 200 |
| `/`, `/connexion`, `/mes-acces`, `/utilisateurs` | HTTP 200, octets exacts du nouvel index |
| `/entreprises/2/dashboard`, `/companies`, `/sites`, `/equipments`, `/sensors`, `/measurements`, `/maintenance` | HTTP 200, fallback Angular attendu |
| 11 assets référencés par l'index | HTTP 200, octets identiques au candidat |
| Anciennes entrées RBAC-01 | `main-SPO7MU2T.js`, `chunk-SX45WSMI.js` toujours accessibles et intacts |
| `/api/v1/auth/me`, `/api/v1/auth/access`, `/api/v1/professional/users` sans session | HTTP 401, uniquement `{"detail":"AUTHENTICATION_REQUIRED"}`, `Cache-Control: no-store` |
| Sources et fichiers préexistants | 1070 empreintes inchangées avant mise à jour du présent document ; seule cette documentation éditée |
| Sauvegarde, candidat, configuration et certificats | Empreintes inchangées ; métadonnées de clé privée inchangées, sans lecture de son contenu |
| Git | Branche `feature/auth-b2b-identity-access`, HEAD `4a1308641d290111a6aa16d39f3e7ca681062d1e`, index vide ; travaux existants préservés |
| Onze fichiers exclus | Cinq ACT-5 et six outils historiques inchangés et hors index |

Le HTTP 200 d'une route Angular prouve le service du document et de ses assets ; il ne prouve pas le rendu authentifié, l'exécution des guards ou la présence des collaborateurs. Aucune session fabriquée ni connexion privée effectuée. Le premier script HTTPS a dû être corrigé pour lire les noms d'en-têtes sans tenir compte de la casse ; aucune anomalie applicative correspondante.

Aucune intervention administrative PostgreSQL, Docker, migration, attribution de permission, modification de compte ou de session. Aucun staging, commit ou push. Aucun mécanisme de révocation de session appelé.

### Retour arrière préparé, non exécuté

Si le rendu ou la connexion s'avère inutilisable, arrêter le déploiement et réidentifier le listener. Les anciens assets sont conservés : restaurer l'ancien index par remplacement atomique suffit pour retrouver le frontend RBAC-01.

1. Vérifier l'absence de liens/jonctions et les chemins absolus de la sauvegarde, du répertoire actif et du répertoire de travail ; comparer les 101 fichiers hors index de la sauvegarde avec leurs homologues actifs.
2. Vérifier l'empreinte de `previous/browser/index.html` : `809c50765f18eba8eb4bfc81ce0e6735d8859f8e7fa99a55dd292e4c59599d91`, et l'empreinte active RBAC-02 : `0fd0639b34352a44cf6cbe716afccd14ae1dc555f3cd7a2a8cbad3a6f4f3535c`. Toute divergence impose l'arrêt.
3. Copier l'ancien index dans un nouveau fichier `index-for-rollback.html` sous `frontend/tmp/rbac-02-activate-20261123T144709Z`, sans écraser un fichier existant, et vérifier son empreinte.
4. Utiliser `[IO.File]::Replace(cheminAbsoluCopie, cheminAbsoluIndexActif, cheminAbsoluSauvegardeIndexRBAC02)` ; la troisième cible doit être nouvelle. Vérifier immédiatement l'empreinte RBAC-01 de l'index actif. Conserver les nouveaux assets inactifs et toutes les sauvegardes.
5. Contrôler TLS, santé, readiness, connexion et assets RBAC-01. Ne redémarrer AUTH-MVP que si sa disponibilité l'exige, après réidentification du processus, avec la commande de lancement ci-dessus. Aucun rollback Git, de source ou PostgreSQL.

### Recette authentifiée : à valider manuellement

1. Se connecter avec un compte professionnel existant autorisé, sélectionner l'entreprise attendue et vérifier Dashboard et Mes accès.
2. Ouvrir **Utilisateurs** ; vérifier nombre, collaborateurs réellement rattachés, rôles et états distincts Compte/Appartenance. L'identification reste « Utilisateur nº … » : aucun nom ou e-mail ne fait partie du contrat.
3. Tester Actualiser, pagination si disponible, affichage ordinateur/mobile, puis navigation Mes accès et pages métier.
4. Avec les comptes existants habilités pour la recette, vérifier le refus d'une entreprise étrangère et l'absence d'accès au menu/API sans `memberships:manage`. Si ces contextes ne sont pas disponibles, conserver ces points comme couverts par les tests synthétiques, sans modifier les octrois DEV.

## Limites et fonctionnalités différées

La liste n'est pas un annuaire d'identités locales/externes et n'expose pas les permissions détaillées de chaque collaborateur. Pas de recherche par e-mail, invitation, création/suppression de compte, changement de rôle, affectation de site, suspension ou activation. Les statuts sont uniquement consultés.

Activation technique terminée ; recette authentifiée et visuelle à réaliser humainement. Arrêt après cette activation et sa documentation, sans nettoyage ni développement RBAC-03.
