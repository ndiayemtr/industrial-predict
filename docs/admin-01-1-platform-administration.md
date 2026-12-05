# ADMIN-01.1 — Administration de plateforme intégrée

État au 4 décembre 2026 : implémentation isolée sur `codex/admin-01`, issue de
`3fd0528f21076151168fb008141d42a9509867d6`. Aucun commit, push, merge,
provisionnement, changement SQL DEV, redémarrage ou publication effectués.
Le worktree est un répertoire de développement, sans nouvel environnement DEV.

## Architecture et autorisations

L'autorité `platform_administrators` est indépendante des rôles et appartenances
clientes. État actif/révoqué ; quatre capacités explicites : `directory:read`,
`admins:read`, `permissions:read`, `permissions:write`. Le plan initial exige
explicitement `directory:read`. Aucun rôle `super_admin`, aucune permission métier
ni appartenance cliente n'est attribué à cette identité par le bootstrap.

`platform_entitlements` borne chaque délégation par entreprise, permission et sens
(ajout/retrait). L'entrée `platform:company:read`, explicitement requise par
entreprise, ouvre seulement son annuaire administratif. Les sept codes métier
réutilisent la liste délégable RBAC-04.2 ; `memberships:manage`,
`permissions:manage` et `companies:create` restent exclus.

Une cible doit être un `company_admin` actif de l'entreprise autorisée, avec un
compte actif. SELF_MODIFICATION reste interdit, y compris avec une autorité de
plateforme. Les rôles, plafonds et writer RBAC-04.2 historiques ne sont pas modifiés.
L'autorité administrative ne satisfait jamais les contrôles d'accès aux équipements,
mesures, analyses ou autres ressources industrielles.

Le login dédié reprend Argon2, les identités locales, les limites de tentatives et
le store de sessions existants. L'admission sans appartenance est sélectionnée côté
serveur exclusivement pour ce login. Un marqueur `platform_sessions`, créé dans la
même transaction que la session, interdit d'utiliser une session professionnelle
ordinaire sur les routes de plateforme. L'autorité est rechargée à chaque requête ;
l'authentification doit dater d'au plus dix minutes et la session rester valide.
Les tokens administratifs Angular restent en mémoire, séparés des tokens métier ;
expiration/déconnexion effacent les métadonnées et confirmations en cours. Le guard
rafraîchit le profil. Le rechargement complet du navigateur exige une reconnexion.

## Contrats API effectivement implémentés

Préfixe `/api/v1/platform` ; activation serveur explicite, HTTPS de même origine,
Bearer administratif, réponses privées `no-store`, sans cookies ni `X-Company-ID`.
Les corps ne peuvent fournir aucune identité d'acteur ni autorité.

| Méthode et suffixe | Contrat |
| --- | --- |
| GET `/readiness` | `{profile:"platform-admin",status:"ready"}`, qualification du module |
| POST `/auth/login` | `{email,password}` strict ; réponse Bearer et expiration absolue, jamais de mot de passe |
| POST `/auth/logout` | Révocation de la session appelante ; HTTP 204 |
| GET `/profile` | `userId`, capacités, `companyIds` autorisées, `policyVersion`, `reauthenticateAt` UTC |
| GET `/companies?page=1` | `items:[{id,name,code}]`, `page`, `hasMore` ; 20 éléments maximum |
| GET `/companies/{company}/administrators?page=1` | `companyId`, `items:[{user_id,account_state,membership_state}]`, pagination |
| GET `/companies/{company}/administrators/{target}/permissions` | Détail ci-dessous |
| PATCH même URL | `{add,remove,reason}` strict et en-tête fort `If-Match` obligatoire |

Le détail contient `companyId`, `userId`, `membershipId`, `role`, `accountState`,
`membershipState`, `assignedPermissions`, `effectivePermissions`,
`addablePermissions`, `removablePermissions`, `version`, `etag` et
`policyVersion:"platform-administration-v1"`. Une seule requête SQL associe état,
permissions et version dans le même instantané. ETag : `"permissions-v1-ID-VERSION"`.

Le PATCH renvoie seulement après commit : `changed`, `previousVersion`, `access`,
`auditEventId`, `revokedSessions`. Une modification réelle impose un audit et une
version supérieure ; un changement déjà satisfait produit un no-op sans audit de
modification ni révocation. Motif : 8–500 caractères, sans contrôles ni espaces de
bordure. Doublons, chevauchements et champs supplémentaires sont rejetés.

Erreurs : 401 session absente/invalide, 403 interdiction, 404 cible indisponible,
412 version obsolète, 422 contrat invalide, 428 précondition ou authentification
récente requise, 429 limitation du login, 503 indisponibilité/commit non confirmé.
Le client ne transforme jamais une réponse erronée ou tardive en succès.

## Writer, verrous et audit

`admin01_change_permissions` est un writer SECURITY DEFINER distinct, propriétaire
`ui47_migrator`, search_path fixé, paramètres liés et EXECUTE retiré à PUBLIC.
Il vérifie session réelle, lien d'identité locale, fraîcheur, autorité active,
entreprise, délégations, cible, version et motif dans la transaction appelante.
Il verrouille les deux utilisateurs dans l'ordre de leurs identifiants, puis la
session et les habilitations, l'appartenance/version et les sessions de la cible.
Les triggers RBAC existants assurent le versionnement des grants.

Modification, version, événement `permission_change` et révocation de toutes les
sessions actives de la cible sont dans une seule transaction. Un échec de l'audit,
de la relecture, de la validation ou du commit ne produit aucun succès HTTP. Un
commit dont l'issue n'est pas prouvée est signalé 503, sans réessai automatique.

`admin01_lock_authority` conserve les verrous FOR SHARE sur l'autorité et ses
délégations lors des admissions/lectures. Cette fonction bornée ne modifie aucune
ligne et ne délivre aucune autorisation ; les vérifications restent côté service.
Elle évite d'accorder UPDATE au compte SQL applicatif. Révocation et writer
respectent le verrou utilisateur déjà retenu par le store de sessions.

`platform_admin_audit` conserve les événements bootstrap, permission_change et
authority_revoked, acteur distinct, bénéficiaire, entreprise, date, motif et détails.
Le trigger immuable est ENABLE ALWAYS. Le compte applicatif n'a aucun DML direct
sur l'autorité, les délégations ou l'audit. Seul INSERT sur les marqueurs de session
est accordé. Le propriétaire SQL reste une frontière opérateur de confiance.

## Migration préparée et qualification restante

Révision `admin_0001` dans `backend/admin_migrations`, versionnée séparément dans
`public.platform_alembic_version`. La révision principale demeure
`rbac_042_permissions`. Quatre tables, un index d'audit, un trigger et deux fonctions
sont ajoutés ; aucune table métier ni donnée existante n'est modifiée.

Le SQL hors ligne est fourni dans `backend/admin_migrations/admin_0001.review.sql`
et se termine par ROLLBACK. Il ne doit pas servir de raccourci d'activation.
Le lanceur Alembic exige une connexion opérateur existante explicitement approuvée,
vérifie l'identité de destination et la base AUTH/RBAC puis qualifie le résultat dans
la même transaction avant commit. Le runtime vérifie révision, propriétaire,
colonnes/types/nullabilité/PK, nombre de FK, ACL, sources des fonctions et trigger.
Ces vérifications sont exécutées seulement lors d'une activation future autorisée.

Aucune garantie PostgreSQL n'a été qualifiée sur un serveur réel dans cette mission.
Restent notamment à contrôler sous autorisation distincte : installation et ACL
réelles, contraintes et triggers, appels des deux fonctions, grant/retrait réels,
rollback après panne d'audit, concurrence et versions obsolètes, attentes/expiration
sous verrou, ordre et libération des verrous, révocation et absence d'effets croisés.
Les tests avec doubles et SQLite en mémoire ne démontrent pas ces propriétés de
PostgreSQL. Les treize anciens tests SQLite documentés restent hors périmètre.

Avant une migration future : vérifier destination/cluster/port/base et révision,
faire une sauvegarde restaurable de l'état courant, faire approuver le SQL exact et
qualifier le chemin Alembic. En cas d'échec avant commit, annuler la transaction.
Après commit, revenir au backend et bundle précédents en désactivant l'option
plateforme, conserver tables et audit ; le downgrade destructif est refusé. Toute
restauration de sauvegarde demande une décision séparée prenant en compte les
écritures survenues depuis la sauvegarde.

## Bootstrap générique initial, à ne pas exécuter sans autorisation DEV

Un opérateur doit disposer du rôle SQL propriétaire existant ET prouver son identité
locale active par son mot de passe. L'identité bénéficiaire doit être nouvelle et
distincte. Aucune route HTTP ne permet inscription ou promotion administrative.

Préparer et faire approuver un fichier JSON sans secret, par exemple (adresses et
identifiants illustratifs, à remplacer et valider par l'opérateur) :

```json
{
  "email": "platform-admin@example.invalid",
  "capabilities": ["directory:read", "admins:read", "permissions:read", "permissions:write"],
  "entitlements": [
    {"company_id": 2, "permission": "platform:company:read", "can_add": false, "can_remove": false},
    {"company_id": 2, "permission": "maintenance:write", "can_add": true, "can_remove": true}
  ],
  "reason": "Provisionnement initial explicitement approuvé par l’opérateur"
}
```

Commandes futures, dans le worktree intégré, avec l'interpréteur existant et la
configuration privée DEV existante ; ne pas mettre les secrets dans les arguments :

```powershell
python infra/development/admin01.py sql
python infra/development/admin01.py migrate --config <configuration-privee-existante>
python infra/development/admin01.py bootstrap --config <configuration-privee-existante> --plan <plan-approuve.json> --operator-email <operateur-local>
python infra/development/admin01.py revoke --config <configuration-privee-existante> --operator-email <operateur-local> --target-user-id <identifiant-plateforme> --reason "Révocation administrative approuvée"
```

Le plan complet et son empreinte SQL sont présentés ; confirmation exacte en TTY,
puis saisie confidentielle du mot de passe opérateur et deux saisies du mot de passe
du nouveau bénéficiaire. Aucune approbation par EOF ni variable de grant par défaut.
Le bootstrap verrouille la table des autorités et refuse toute autorité préexistante,
tout compte local déjà présent, entreprise absente, plan implicite ou auto-création.
Identité locale, credential Argon2, autorité, délégations et audit sont insérés dans
une seule transaction, sans appartenance cliente. Le résultat n'est annoncé qu'après
commit. Une révocation retire l'autorité et révoque ses sessions avec audit atomique ;
aucun rôle ni grant métier d'un collaborateur n'est changé par cette révocation.
Le remplacement ultérieur d'une première autorité révoquée n'est pas automatisé.

## Angular réel et build

Routes `/administration/connexion` puis `/administration`, shell/sidebar/header
existants et guard dédié. Entreprises autorisées, administrateurs, détail, cases
éditables selon droits serveur, confirmation avec entreprise/cible/delta/motif,
chargement, erreur et reçu d'audit réel. Les réponses sont validées strictement et
une déconnexion efface immédiatement le contexte ; une ancienne réponse ne ferme
pas une nouvelle session. La déconnexion reste présente dans le groupe mobile.
Les tokens, autorisations et données de cette interface ne sont jamais transférés
aux appels métier.

Build local-auth réussi : `frontend/dist/admin-01-candidate/browser`, dans le
worktree ADMIN-01 uniquement. Marqueur local-auth vérifié. Empreintes de sources et
de bundles : `frontend/dist/admin-01-build-evidence.json` (ignoré par Git).
Aucune publication HTTPS ni recette visuelle DEV effectuée ; le schéma actuel DEV
n'est pas supposé compatible. Aucun Computer Use utilisé.

## Vérifications ciblées

- 36 tests backend ADMIN-01 : politique, vrai code login/store avec doubles SQL,
  admission sans appartenance, refus des sessions ordinaires, origine/périmètre,
  fraîcheur, refus de commit, contrats, erreurs de version, bootstrap avec SQLite
  en mémoire, rollback, refus d'écrasement et requêtes de détail réelles isolées.
- 91 tests AUTH/RBAC/lanceurs concernés réussis (dont 64 sous-tests), sans relance
  des suites R102.2 ; 18 tests du parcours professionnel P101 réussis.
- Tests Angular : 50 local-auth et 43 navigation/RBAC existants réussis ; tests
  ADMIN-01 : 23 tests réussis, incluant la sidebar et le header réels.
- Build local-auth préparé ; aucune action DEV. Les avertissements Python existants
  sur `datetime.utcnow()` ne sont pas traités dans cette mission.

## Intégration ultérieure avec R102.2

1. Faire relire ADMIN-01 et consolider séparément R102.2 puis ADMIN-01 après accord
   humain. Ne pas stasher/reset/nettoyer le répertoire R102.2. Intégrer les commits
   revus dans une branche d'intégration, sans modifier les branches de travail.
2. Résoudre explicitement les points communs `backend/app/local_auth_runtime.py` et
   `infra/development/auth_mvp.py` : conserver à la fois le montage R102.2 et l'option
   plateforme. Vérifier les nouveaux guards/sessions et le parcours P101/R102 ;
   reconstruire un seul candidat combiné après cette intégration.
3. `r102_0001` utilise sa propre `r102_alembic_version` ; `admin_0001` utilise
   `platform_alembic_version`. Aucun lien down_revision entre les deux, et aucun
   déplacement de `alembic_version` : les deux extensions partent du même contrat
   RBAC-04.2. Cette composition reste à qualifier réellement ; elle n'est pas activée.
4. Sous autorisation DEV distincte : sauvegarde adaptée à l'état courant, migration
   ADMIN seule et qualification PostgreSQL contrôlée, bootstrap distinct approuvé,
   activation `--platform-admin` en conservant les options AUTH/RBAC existantes.
   Ce flag exige `serve --permissions-management` et la chaîne d'options de stockage
   déjà requise. Le contrôle de schéma refuse le montage si ADMIN manque ou diverge.
5. Publier seulement le candidat combiné compatible et vérifier les bundles servis.
   Recette humaine : connexion plateforme sans entreprise, consultation entreprise 2,
   grant maintenance:write à l'utilisateur 1, audit/révocation ; reconnexion du
   bénéficiaire puis neuf permissions effectives. Aucune attribution n'a été faite ici.
6. Revalider sauvegarde/prérequis après ce grant, puis autoriser séparément la migration
   R102.2 et sa qualification réelle avant sa recette. Préserver les mesures existantes.

## Préservation Git et inventaire

Comparaison exacte des 28 chemins R102.2 et de leurs SHA-256 avec le manifeste relevé
avant travaux : intégralement identiques. Répertoire d'origine toujours sur
`feature/r102-maintenance-recommendations`, HEAD `3fd0528f21076151168fb008141d42a9509867d6`.
Aucun stash/reset/nettoyage ni changement de branche dans ce répertoire.
Le lien de dépendances frontend du worktree réutilise le node_modules existant.
Les caches et artefacts locaux de vérification restent ignorés par Git.

Fichiers concernés par ADMIN-01.1 :

- `backend/admin_migrations/admin_0001.review.sql`
- `backend/admin_migrations/env.py`
- `backend/admin_migrations/versions/admin_0001.py`
- `backend/admin_migrations/writer.sql`
- `backend/app/api/routes/platform_admin.py`
- `backend/app/core/platform_policy.py`
- `backend/app/local_auth.py`
- `backend/app/local_auth_runtime.py`
- `backend/app/models/platform_admin.py`
- `backend/app/platform_activation.py`
- `backend/app/schemas/platform_admin.py`
- `backend/app/services/platform_admin.py`
- `backend/app/services/platform_bootstrap.py`
- `backend/app/services/platform_login.py`
- `docs/admin-01-1-platform-administration.md`
- `frontend/src/app/app.routes.ts`
- `frontend/src/app/features/auth/pages/professional-login/professional-login.component.html`
- `frontend/src/app/features/platform/platform-admin.component.html`
- `frontend/src/app/features/platform/platform-admin.component.ts`
- `frontend/src/app/features/platform/platform-auth.service.ts`
- `frontend/src/app/features/platform/platform-login.component.ts`
- `frontend/src/app/features/platform/platform.component.scss`
- `frontend/src/app/features/platform/platform.guard.ts`
- `frontend/src/app/features/platform/platform.model.ts`
- `frontend/src/app/features/platform/platform.spec.ts`
- `frontend/src/app/layout/header/header.component.html`
- `frontend/src/app/layout/header/header.component.ts`
- `frontend/src/app/layout/sidebar/sidebar.component.ts`
- `infra/development/admin01.py`
- `infra/development/auth_mvp.py`
- `tests/core/test_platform_admin.py`


## ADMIN-01.2 — Activation interrompue au contrôle du montage réel (4 décembre 2026)

### État final conservé

- Révision AUTH/RBAC avant/après : `rbac_042_permissions` (inchangée).
- Révision ADMIN avant : absente ; après : `admin_0001`, commit PostgreSQL confirmé.
- `r102_alembic_version` absente ; `r102_0001` non appliquée.
- Backend et bundle DEV antérieurs maintenus ; aucune bascule ni publication ADMIN.
- Nouveau compte de plateforme créé par le bootstrap officiel après validation
  explicite de l'identité et du périmètre, puis saisie locale des secrets par
  l'utilisateur. Aucun secret n'a été enregistré dans le rapport ou dans Git.
- Aucun grant métier existant, appartenance existante ou mesure modifié. L'utilisateur
  1 de l'entreprise 2 conserve huit permissions effectives, sans maintenance:write.

### Vérifications préalables et sauvegardes

Conteneur `industrial-predict-postgres-ui47`, port 5434, base/cluster/instance/rôle
et TLS validés par les gardes existantes. Un seul head et une seule révision dans
l'environnement Alembic ADMIN, sans migration étrangère. Le SQL rendu correspond
au fichier de revue ; SHA-256 du rendu :
`908d7084172969a6f31fac623265eb2fd30c24265012ffc67c183707256a502b`.
Les empreintes du candidat Angular correspondent aux sources et bundles courants.
Aucun rebuild ni suite de tests unitaires répétée lors d'ADMIN-01.2.

Sauvegarde complète préalable, snapshot PostgreSQL exporté READ ONLY, DACL privée :
`D:/integration/industrial-predict/development/admin-01-activation-20261204T165411Z-backup/before-admin-01.dump`.
SHA-256 : `e72f9586933c6156d44e0da398951594612f7abc3b39f0ea7c2ca39c1db0c6fe`.
Archive custom de 135226 octets ; 21 tables et leurs données vérifiées dans le TOC ;
relecture intégrale par pg_restore vers NUL ; clients pg_dump/pg_restore 17.12.
Aucune restauration réelle ni nouvelle base créée. La lisibilité complète de l'archive
est vérifiée ; une restauration réelle n'a pas été répétée dans cette mission.
Un premier contrôle d'inventaire a échoué sur l'échappement du caractère pourcentage
par psycopg, avant toute archive ou mutation ; la requête opérationnelle a été corrigée.

Build Angular précédent copié et vérifié dans :
`D:/integration/industrial-predict/development/admin-01-activation-20261204/previous-angular-browser`.
Le candidat est seulement préparé sous le chemin de build attendu dans le worktree
ADMIN. Il n'est pas servi. Les empreintes du build précédent et du candidat sont
conservées dans les preuves privées/ignorées.

### Migration et qualification PostgreSQL réelle

Migration exécutée par les mécanismes Alembic ADMIN existants, connexion propriétaire
épinglée et transaction unique ; qualification ADMIN et RBAC-04.2 avant commit puis
requalification après commit. Les quatre tables, table de version, clés et contraintes,
ACL, fonctions SECURITY DEFINER et trigger d'audit ENABLE ALWAYS sont présents.
Les empreintes des grants, appartenances, versions et mesures existants sont inchangées.

Quatorze contrôles PostgreSQL réussis :

1. Ajout autorisé, versionnement, audit et révocation de la session synthétique cible.
2. No-op idempotent sans nouvelle mutation.
3. Version obsolète refusée.
4. Entreprise étrangère refusée.
5. Permission non déléguée refusée.
6. Permission protégée refusée.
7. Auto-modification refusée.
8. UPDATE et DELETE de l'audit refusés par le trigger immuable.
9. Retrait autorisé.
10. Collision d'identifiant d'audit provoquée après mutation : le savepoint annule
    simultanément grant, version et révocation ; aucune réussite partielle.
11. Session réelle du store avec autorité, sans appartenance : refus des permissions
    industrielles et admission administrative contrôlée.
12. Rollback total des identités, entreprise, appartenances, sessions et audits
    synthétiques ; absence des verrous de mutation après annulation.
13. Tentatives réelles sous ui47_app : aucun DML général sur autorité, délégations,
    audit ou grants métier ; fonction de verrouillage bornée exécutable.
14. Contrats, ACL, sources et triggers historiques RBAC-04.2 toujours conformes.

Les appels du writer utilisent des fixtures SQL synthétiques dans la transaction
propriétaire annulée ; les refus de DML sont testés séparément sous le véritable
rôle applicatif. Les identifiants de fixture sont explicites pour ne pas consommer
les séquences existantes. Aucune mutation durable ne cible l'utilisateur 1.
Ces contrôles ne constituent pas une recette Angular ni un PATCH HTTP authentifié
abouti dans le montage complet. Aucun test de charge/concurrence supplémentaire.

### Bootstrap effectif et périmètre validé

Identité expressément validée : `platform.admin@industrial-predict.test`, utilisateur
4 actif, autorité active. Capacités explicites : directory:read, admins:read,
permissions:read, permissions:write. Entreprise 2 uniquement ; droit administratif
de consultation et délégation ajout/retrait de maintenance:write uniquement.
Zéro appartenance cliente et zéro permission industrielle pour ce compte.

Plan approuvé :
`D:/integration/industrial-predict/development/admin-01-activation-20261204/bootstrap-plan.json`.
L'utilisateur a exécuté admin01.py bootstrap dans son terminal : confirmation exacte,
authentification opérateur locale masquée, choix masqué du nouveau mot de passe.
Audit durable `db9a000d-6221-49bc-8ecd-e083b4b93ab4`, événement bootstrap, acteur 1,
bénéficiaire 4. Vérification indépendante effectuée en lecture seule.
Aucune attribution de maintenance:write à l'utilisateur 1.

### Blocage exact empêchant la publication

Le runtime complet a été construit avec les vrais guards DEV, le stockage ADMIN
qualifié et les bindings AUTH/RBAC/SMTP/P101 existants, sans ouvrir de port.
Ses requêtes ASGI réelles montrent :

- GET /api/v1/platform/readiness : 422.
- GET /api/v1/platform/profile : 422.
- GET /api/v1/auth/local/readiness : 200.

La trace de routage confirme que les deux chemins ADMIN sont capturés par
`/api/v1/{resource}/{resource_id}`, endpoint
`app.api.routes.professional_business.create_professional_business_router.<locals>.detail`.
Le routeur métier générique est inclus avant le routeur plateforme dans
`backend/app/local_auth_runtime.py`. FastAPI tente de convertir readiness ou profile
en resource_id entier et renvoie 422 avant tout contrôle du handler ADMIN.
Les tests précédents du routeur isolé ne couvraient pas ce conflit du montage complet.

Conformément à la consigne d'arrêt sur échec bloquant, aucune correction de code,
aucun redémarrage et aucune publication n'ont suivi ce constat. Correction nécessaire
avant reprise : monter les routes plateforme spécifiques avant le routeur métier
générique, puis couvrir le montage complet par un test ciblé ; conserver tous les
guards, reconstruire uniquement si les sources Angular changent et revalider le
montage avant bascule. Aucune migration ou recréation du compte n'est nécessaire.

### DEV maintenu et procédure de connexion différée

Adresse existante https://127.0.0.1:4443 toujours disponible, TLS vérifié avec la CA
DEV existante. Index et scripts réellement servis correspondent à la sauvegarde du
bundle précédent : polyfills-LVNOU2XZ.js et main-JL6UTSE2.js. AUTH local readiness 200,
AUTH me et annuaire professionnel sans session 401. Point d'entrée P101 avec corps
valide et sans session : 401 ; aucune analyse authentifiée rejouée. Le code/bundle
P101/R102.1 demeure en place, sans nouvelle validation visuelle revendiquée.

https://127.0.0.1:4443/administration/connexion renvoie actuellement 404 : ne pas
présenter le nouveau parcours comme activé. Après correction et bascule autorisée,
connexion à cette adresse avec platform.admin@industrial-predict.test et le mot de
passe choisi localement, puis Administration → Entreprises → entreprise 2 →
administrateurs → utilisateur 1. L'attribution de maintenance:write restera manuelle.

Retour arrière non nécessaire pour le serveur, qui n'a pas changé. Conserver la
migration et l'audit du bootstrap ; aucune suppression, downgrade ou restauration
n'a été exécuté. Une éventuelle restauration retirerait aussi le nouveau compte et
son audit et demanderait une décision distincte.

Les 28 chemins et SHA-256 R102.2 ont été revérifiés identiques. Branche principale
feature/r102-maintenance-recommendations et HEAD 3fd0528f21076151168fb008141d42a9509867d6
inchangés. Worktree ADMIN toujours codex/admin-01 ; seul ce document suivi a été
actualisé pendant l'activation. Les scripts opérationnels, reçus et sauvegardes sont
privés ou ignorés. Aucun commit, push ou merge.


## ADMIN-01.2-FIX-01 — Routage corrigé et DEV activé (4 décembre 2026)

### Correction ciblée

Dans backend/app/local_auth_runtime.py, l'inclusion du routeur métier générique a
été déplacée après les routes spécifiques AUTH et ADMIN. Aucun préfixe, handler,
dépendance ni contrôle d'autorisation n'a été supprimé. Le fichier du routeur
métier générique n'a pas été modifié. Les routes ADMIN readiness, profile, companies,
administrators, permissions, login et logout atteignent leurs handlers respectifs.

Les tests du montage complet ont également constaté que le wrapper de réponse
ADMIN transformait le HTTPException 401 émis par le parseur Bearer en 503. Dans
backend/app/api/routes/platform_admin.py, ce HTTPException est désormais conservé,
y compris WWW-Authenticate, au lieu d'être traité comme une panne indéterminée.
L'absence d'authentification reste refusée ; les guards et les contrats ne changent pas.

### Tests ciblés exécutés

Nouveau fichier tests/b2b_runtime/test_platform_routing.py : 18 tests avec le véritable
install_local_professional et toutes ses factories de routeurs, middleware, parsing
et admission de session. Seules les ressources SQL et preuves de qualification sont
des doubles isolés. Les tests contrôlent l'endpoint et le chemin effectivement
sélectionnés, readiness, profil, login/logout, annuaire et PATCH ADMIN non autorisés,
refus d'une session ordinaire, routes génériques, AUTH, RBAC, P101 et fallback Angular.
L'identifiant métier invalide reste fermé par la surface existante avec HTTP 404.

Les 18 tests de routage et 36 tests backend ADMIN ont réussi ensemble (54 passed).
Les 18 tests du parcours professionnel P101 ont également réussi pendant le contrôle
initial ; ils n'ont pas été relancés après leur réussite. Total : 72 tests ciblés
distincts réussis. Les avertissements existants datetime.utcnow() restent hors périmètre.
Aucune suite globale, aucun test Angular, aucun build, aucun bootstrap et aucun des
14 scénarios de qualification PostgreSQL déjà réussis n'ont été répétés.

### Bascule effective et vérification HTTPS

Avant arrêt du serveur précédent, le runtime corrigé a été construit et vérifié par
requêtes ASGI avec les vrais guards DEV, sans second listener. Les empreintes des
sources frontend, du candidat et du répertoire préparé de publication sont identiques
aux preuves du build ADMIN-01.1. La sauvegarde précédente du bundle est intacte.
Un lanceur de retour arrière, non activé, conserve les options AUTH/RBAC/P101 et
permettrait de revenir au bundle précédent sans migration ni suppression de l'audit.

Le seul processus serveur DEV précédent a été remplacé par le lanceur opérationnel
existant serve-admin01.py utilisant auth_mvp.prepare_app : même configuration privée,
même TLS, mêmes bindings AUTH/RBAC/SMTP/P101, option plateforme explicite. Aucun
changement de configuration serveur, conteneur, volume ou base. Une seule écoute
127.0.0.1:4443 est présente (PID d'écoute 28028 au contrôle).
Le journal stderr du backend ne contient pas d'erreur lors des vérifications.

Candidat frontend/dist/admin-01-candidate/browser effectivement servi depuis le
répertoire de build attendu du worktree ADMIN. Les 74 fichiers du candidat ont été
récupérés en HTTPS avec validation de la CA DEV et comparés octet par octet par
SHA-256. Bundle principal : main-QE2EPST7.js. Aucun rebuild nécessaire ou effectué.
Le premier enregistrement des preuves s'est arrêté après ces contrôles sur un
encodage de sortie netstat ; les preuves finales ont été enregistrées après correction
de ce décodage opérationnel. Aucun échec HTTP ni modification métier n'en a résulté.

| Requête HTTPS | Résultat |
| --- | --- |
| GET /administration/connexion | 200, candidat Angular |
| GET /api/v1/platform/readiness | 200, profile platform-admin / ready |
| GET /api/v1/platform/profile | 401 sans session, WWW-Authenticate Bearer |
| GET /api/v1/platform/companies | 401 sans session |
| GET /api/v1/platform/companies/2/administrators | 401 sans session |
| GET /api/v1/platform/companies/2/administrators/1/permissions | 401 sans session |
| POST /api/v1/platform/auth/login avec corps vide | 401, login refusé ; aucun credential soumis |
| GET /api/v1/platform/readiness avec Origin étrangère | 403 |
| GET /api/v1/auth/local/readiness | 200 |
| GET /api/v1/auth/me | 401 sans session |
| GET /api/v1/professional/users/1/permissions | 401 sans session |
| GET /api/v1/equipments/4 | 401 sans session, route générique conservée |
| GET /api/v1/equipments/4/predictions | 401 sans session |
| POST /api/v1/equipments/4/p101-analysis avec contrat valide | 401 sans session |

La recette fonctionnelle authentifiée et visuelle reste à effectuer par l'utilisateur.
Aucun succès d'analyse P101/R102.1 ou d'attribution administrative authentifiée n'est
revendiqué sur la base de ces seules sondes sans session.

### Connexion et préservation

URL désormais disponible : https://127.0.0.1:4443/administration/connexion.
Compte : platform.admin@industrial-predict.test, utilisateur 4 déjà provisionné ;
utiliser le mot de passe choisi localement lors du bootstrap. Puis Administration →
Entreprises → entreprise 2. La session administrative reste soumise à sa fraîcheur.
Aucun secret ni jeton n'a été demandé, imprimé ou inscrit dans ce rapport.

Lecture seule après bascule : révision principale rbac_042_permissions, extension
admin_0001, extension R102 toujours absente, une seule autorité et un seul événement
bootstrap acteur 1/bénéficiaire 4. Aucune appartenance du compte 4. Les empreintes des
grants, appartenances, versions et mesures existants sont inchangées ; aucun grant
maintenance:write n'a été attribué à l'utilisateur 1.

Les 28 chemins R102.2 et SHA-256 sont strictement identiques, branche d'origine et
HEAD inchangés. Worktree ADMIN sur codex/admin-01, HEAD
3fd0528f21076151168fb008141d42a9509867d6. Aucun commit, push ou merge.
Fichiers de cette correction : backend/app/local_auth_runtime.py,
backend/app/api/routes/platform_admin.py, tests/b2b_runtime/test_platform_routing.py
et ce document. Aucun fichier frontend modifié pendant FIX-01.


## ADMIN-01.2-FIX-02 — Isolation du contexte plateforme (4 décembre 2026)

### Diagnostic confirmé

Le Shell partagé injectait toujours ProfessionalAuthService et redirigeait vers
/connexion dès que localEnabled était vrai et authenticated faux. Cette condition
s'appliquait aussi à /administration, alors que la session plateforme, indépendante,
était valide. La présence d'un profil plateforme n'authentifie pas une session
entreprise : ce contrôle de Shell était donc appliqué au mauvais contexte.

Cette injection (également présente dans le header et la sidebar) instancie
FastApiProfessionalAuthBackend. Son constructeur déclenche verify() pour la
readiness locale puis verifyGoogle() pour /api/v1/auth/readiness. Dans le runtime
local existant, le client_secret_loader de ce dernier endpoint est google_disabled,
qui lève CallerProviderUnavailable ; le handler b2b_auth.readiness le convertit en
503 avec detail B2B_RUNTIME_UNAVAILABLE. Ce n'est pas la readiness plateforme et
cette réponse n'est pas une preuve d'expiration de la session administrative.

Vérifications HTTPS avant correction : plateforme readiness 200, auth locale
readiness 200, auth/readiness Google 503 avec le détail observé. Ce comportement
backend reste inchangé. Le transport dédié de la plateforme ne passe pas par
l'intercepteur métier, qui exclut déjà /api/v1/platform/ ; cet intercepteur n'est
pas responsable de la redirection et n'a pas été modifié.

Le répertoire utilisait déjà l'URL administrative et son Bearer distinct. La
redirection détruit son composant et annule ses subscriptions de chargement. Le
statut HTTP de l'échec filmé n'étant pas confirmé, aucun autre échec HTTP backend
n'est affirmé. Le parcours complet isolé reproduit la transition et vérifie après
correction que la requête n'est pas annulée, reçoit les entreprises autorisées et
reste dans /administration. La requête SQL exacte du répertoire, exécutée en lecture
seule sous le rôle applicatif et bornée à l'entreprise 2 déléguée, fonctionne.
Ce diagnostic SQL n'est pas présenté comme une requête HTTP authentifiée DEV réussie.

### Correction minimale

Une InjectionToken WORKSPACE_SESSION_CONTEXT, par défaut company, est fournie avec
la valeur platform seulement par la route /administration. Il s'agit d'un contexte
UI possédé par la configuration des routes ; il n'authentifie personne et ne remplace
aucun guard ni contrôle serveur.

Shell, header et sidebar choisissent le service adapté à ce contexte. Ils
n'instancient plus ProfessionalAuthService dans le parcours plateforme. Le Shell
surveille la session administrative et redirige sa disparition vers
/administration/connexion. Le comportement /connexion reste réservé au contexte
entreprise. Dans le contexte plateforme, aucun lien industriel n'est ouvert par
l'autorité administrative et l'affichage de session reflète le contexte consulté.

Un second défaut confirmé concernait PlatformAuthService.refresh(), qui effaçait
la session pour toute erreur, puis le guard qui assimilait tous les échecs à une
connexion expirée. Désormais une erreur technique, de contrat ou de permission
refuse la vérification/navigation et affiche un message, sans requalifier une
session encore valide en expiration. Le guard ne laisse pas passer une vérification
échouée. Les 401 et les 428 explicitement identifiés comme réauthentification
requise, ainsi que l'expiration locale réelle, invalident la session. Un 428 de
précondition métier reste une erreur de précondition. Le délai initial du token et
les contrôles de génération des réponses tardives sont conservés.

Aucun backend, contrat serveur, intercepteur métier, permission ou appartenance
n'a été modifié. Aucun bootstrap, migration ou nouveau service DEV.

### Tests ciblés et limites de validation

113 tests Angular distincts réussis dans les exécutions ciblées :

- 8 tests platform-session.integration.spec.ts avec appConfig, vrais services HTTP,
  vrais guards, login, profil, Shell/header/sidebar et répertoire via le transport
  HttpTestingController ; aucune substitution du Shell ou des guards.
- 27 tests platform.spec.ts : contrats, transport, composants et guard, dont erreurs
  réseau/403/503, précondition 428 et maintien d'une session encore valide.
- 50 tests local-auth.spec.ts pour AUTH-MVP et les parcours entreprise existants.
- 28 tests company-user-permissions.spec.ts pour RBAC-04.2.

Le parcours complet vérifie le chargement de l'entreprise autorisée sans X-Company-ID
ni readiness professionnelle, les erreurs du répertoire sans déconnexion, l'expiration
401/428 vers la connexion administrative et le refus d'un appel industriel sans
session métier. Un scénario de deux sessions simultanées utilise des Bearers distincts,
vérifie qu'une expiration métier ne ferme pas la session plateforme, puis conserve
la redirection professionnelle pour une navigation vers un espace entreprise expiré.
Les réponses de ces tests sont des doubles HTTP isolés, pas des données DEV simulées
présentées comme réelles. La recette visuelle/authentifiée DEV n'a pas été effectuée.
Aucun test backend ou global n'a été relancé puisque le backend est inchangé.

### Build et publication DEV effectivement exécutés

Un seul build local-auth après réussite des contrôles ciblés :
frontend/dist/admin-01-fix02-candidate/browser. Bundle principal main-ZS4KKGXM.js.
Le bundle précédent a été sauvegardé et vérifié dans :
D:/integration/industrial-predict/development/admin-01-fix02-20261204T183153Z/previous-angular-browser.

Publication des assets avant remplacement atomique de l'index dans le répertoire
servi du worktree. Les anciens chunks sont conservés pour les onglets déjà ouverts.
Les 74 fichiers du candidat ont été récupérés en HTTPS avec la CA DEV existante et
comparés par SHA-256. Les sources et artefacts sont consignés dans les preuves ignorées
frontend/dist/admin-01-fix02-build-evidence.json et admin-01-fix02-https.json.

Le backend n'a pas été redémarré : même PID d'écoute 28028, une seule écoute 4443.
Résultats HTTPS après publication :

| URL | Statut |
| --- | --- |
| /administration/connexion | 200, index du nouveau candidat |
| /api/v1/platform/readiness | 200 |
| /api/v1/platform/profile sans session | 401 |
| /api/v1/auth/local/readiness | 200 |
| /api/v1/auth/readiness Google | 503 attendu, backend inchangé |
| /api/v1/professional/users/1/permissions sans session | 401 |

Le parcours plateforme n'initialise plus la sonde Google dans les tests du montage
réel Angular. Le fait que cet endpoint reste volontairement indisponible côté serveur
ne doit pas être confondu avec une panne de la session plateforme.

Pour la recette manuelle : recharger complètement l'onglet (Ctrl+F5), ouvrir
https://127.0.0.1:4443/administration/connexion, puis utiliser le compte existant
platform.admin@industrial-predict.test et son mot de passe choisi localement.
Aucun mot de passe ou jeton n'est requis dans le chat ou le rapport.

### Fichiers de FIX-02 et état Git

- frontend/src/app/app.routes.ts
- frontend/src/app/features/auth/workspace-session-context.ts (nouveau)
- frontend/src/app/layout/shell/shell.component.ts
- frontend/src/app/layout/header/header.component.ts
- frontend/src/app/layout/header/header.component.html
- frontend/src/app/layout/sidebar/sidebar.component.ts
- frontend/src/app/layout/sidebar/sidebar.component.html
- frontend/src/app/features/platform/platform-auth.service.ts
- frontend/src/app/features/platform/platform.guard.ts
- frontend/src/app/features/platform/platform.spec.ts
- frontend/src/app/features/platform/platform-session.integration.spec.ts (nouveau)
- docs/admin-01-1-platform-administration.md

Branche codex/admin-01 ; aucun commit, push ou merge. La branche d'origine
feature/r102-maintenance-recommendations, son HEAD et ses 28 fichiers R102.2 sont
inchangés, chemins et SHA-256 comparés. Révision principale rbac_042_permissions,
extension admin_0001 inchangée et extension R102 absente. Le compte 4 reste sans
appartenance cliente ; aucun grant maintenance:write n'a été ajouté à l'utilisateur 1.
Aucun blocage technique restant ; la recette authentifiée humaine reste à confirmer.


## Consolidation ADMIN-01 — Recette confirmée le 5 décembre 2026

L'utilisateur confirme la recette dans Angular DEV : connexion du compte plateforme
4, consultation de l'entreprise 2 et de son administrateur 1, attribution réelle de
maintenance:write, réponse HTTP 200 et version 3 vers 4, puis reconnexion
professionnelle et neuf permissions effectives dans Mes accès. Cette recette est
rapportée par l'utilisateur ; elle n'est pas présentée comme une observation visuelle
automatisée et aucun Computer Use n'a été utilisé.

Vérifications indépendantes en lecture seule : audit
2ea2e57f-add5-47e7-afb8-ba6787fab13b, acteur 4, bénéficiaire 1, entreprise 2,
le 2026-12-05 à 10:07:12.350752 UTC. Added maintenance:write, removed vide,
previousVersion 3, nextVersion 4, policyVersion platform-administration-v1.
Le reçu annonce 19 sessions révoquées ; 19 lignes de sessions du bénéficiaire ont
exactement ce revoked_at, et aucune session authentifiée avant cet événement ne
reste sans révocation. Une session authentifiée ultérieure est présente.
Le compte actif de l'entreprise 2 possède neuf permissions effectives, dont
maintenance:write. Aucun secret ou identifiant de session n'a été extrait ou publié.
Ces constats établissent la cohérence audit/révocation persistée ; ils ne constituent
pas une analyse d'activité des sessions ni une qualification de charge/concurrence.

ADMIN-01 est consolidé séparément de R102.2, avec le message
feat(admin): add scoped platform administration and permission delegation.
Les fichiers retenus sont exclusivement les sources, tests, migration de schéma
et SQL de revue, ainsi que cette documentation. Builds, dépendances, caches,
preuves opérationnelles, sauvegardes et configuration privée restent hors commit.
Aucun changement de permissions ni autre écriture DEV pendant la consolidation.

Avant intégration, les 28 chemins R102.2 et SHA-256 correspondent au manifeste
initial. Le seul fichier réellement commun à ADMIN-01 et R102.2 est
backend/app/local_auth_runtime.py ; infra/development/auth_mvp.py est modifié
uniquement par ADMIN-01. L'intégration conserve un commit R102.2 distinct, explicitement
non validé en recette DEV, puis intègre le commit ADMIN sans fusion dans main.
La migration r102_0001 et la publication du futur build combiné restent soumises à
une autorisation ultérieure. Le DEV actif conserve admin_0001 et R102.1.

## État final après activation intégrée et recette humaine

Lors de CONSOLIDATION-FINAL, l'utilisateur confirme à nouveau la recette ADMIN,
l'audit, les 19 anciennes sessions révoquées et les neuf permissions effectives.
R102.2 est désormais activé et validé dans DEV, avec la recommandation synthétique
#1 conservée, et ADMIN-UI-01 est validé graphiquement. Les états précédents
décrivent les étapes historiques. Voir [le rapport intégré actualisé](admin-r102-integration.md)
pour les résultats et les cinq limitations restantes. La consolidation et la
publication de main sont autorisées, sans modification du DEV ni nouveau grant.
