# RBAC-03 GIT-CONSOLIDATE-01 — Bilan de consolidation du 27 novembre 2026

Le lot fonctionnel RBAC-03 est consolidé dans un commit local vérifié. Le présent document constitue le second lot, documentaire uniquement, soumis à une confirmation distincte avant son commit. Les bilans ci-dessous sont conservés intégralement comme historique : leurs mentions « non publié », « aucun staging » ou « arrêt avant consolidation » décrivent leurs étapes respectives, désormais précisées par ce bilan.

## Références Git et confirmation du premier commit

- Branche : `feature/auth-b2b-identity-access`.
- HEAD initial : `7e67e5f2d4e746049221c1951764f070503a774c`.
- État initial vérifié : 32 fichiers suivis modifiés, 46 non suivis, 78 chemins ; index vide.
- Premier commit local réellement créé après confirmation interactive explicite : **`34f6a8d6a40c68c65bf201fb0b376087332286bf`**.
- Message : `feat(rbac): complete company invitations and access flow`.
- Parent vérifié : HEAD initial ci-dessus.
- Contenu : **66 fichiers**, 6 518 insertions et 85 suppressions ; aucun chemin exclu ni document.
- Après ce commit : index vide ; onze exclusions historiques et ce document seuls restent modifiés/non suivis.
- Second lot prévu : **ce document uniquement**, avec le message `docs(rbac): finalize RBAC-03 validation report`. Son hash final sera fourni dans le rapport de clôture Git après sa création effective ; aucun hash futur n'est inventé ici.

## Contrôles du manifeste et de sécurité

Le manifeste a été lu dans le présent rapport : union exacte des 65 chemins historiques de `$rbac03Paths` et de `frontend/src/app/features/auth/professional-dashboard.spec.ts`. Les 66 fichiers fonctionnels et ce document forment les **67 chemins autorisés**, distincts des onze exclusions, et couvrent exactement les 78 chemins initiaux.

| Catégorie fonctionnelle | Fichiers |
| --- | ---: |
| Backend AUTH-MVP et sécurité | 11 |
| Migration, modèles et contrats ACL, sources uniquement | 6 |
| Frontend Angular | 16 |
| Tests et qualification | 26 |
| Template e-mail, transport et outils SMTP | 5 |
| Lanceur et sources de sauvegarde préparatoire | 2 |
| **Total du commit fonctionnel** | **66** |

La vérification couvre chaque chemin : fichier source/outil/test nécessaire au lot validé, absence de lien symbolique, absence d'artefact ou configuration privée, cohérence avec les empreintes des sources précédemment validées. Les nouveaux fichiers Python ont fait l'objet d'une lecture AST statique sans import ni exécution. Les sources de sauvegarde sont du code préparatoire déjà recensé, pas des archives de données ; elles ne constituent pas une nouvelle sauvegarde de la révision active.

Recherche de clés privées, identifiants de fournisseurs, JWT littéraux, URL avec identifiants, affectations de secrets, chaînes à forte entropie et adresses non synthétiques. Les occurrences relevées ont été examinées : fixtures de tests identifiées comme telles, cas de refus/injection, noms de contraintes SQL, références historiques et attributs HTML. Aucun secret réel identifié. Aucune valeur sensible n'est reproduite dans ce rapport.

Hors manifeste et hors commits : onze exclusions historiques, archives PostgreSQL, DPAPI/configuration SMTP, `.env`, bases locales, logs, caches Python/Angular, captures privées, builds `dist`, dépendances, fichiers temporaires et artefacts générés. Les scripts de configuration privés ne sont pas exécutés ; seules leurs sources sont consolidées.

Les 66 blobs indexés ont été comparés aux fichiers de travail après filtres Git ; aucune divergence. Le contenu de l'index a été figé par empreinte et revérifié après confirmation, avant commit. Les noms du commit ont ensuite été comparés au manifeste exact. Aucun staging global, hook désactivé ou configuration Git modifiée.

## Exception SQL immuable vérifiée et confirmée

Fichier : `tests/rbac03_pg_qualification.review.sql`.

- SHA-256 exact : **`9066a875a4f0cd5b2c0f425c10b303f39c809b60bb5b53f1abca49e8d6dd478b`**.
- Blob Git indexé puis consolidé : **`8b51a6f5abeaef93a77ca91dc6c423b29d83f7e4`**.
- Les **135 lignes avec espaces finaux** font partie du contrat approuvé ; fichier conservé sans reformatage.
- `git diff --cached --check` global avant le premier commit : code 2, exactement ces 135 diagnostics et aucun autre.
- Contrôle standard des 65 autres fichiers : réussi.
- Contrôle SQL ciblé avec `git -c core.whitespace=-blank-at-eol diff --cached --check -- tests/rbac03_pg_qualification.review.sql` : réussi.
- Confirmation interactive du premier commit couvrant explicitement cette conservation obtenue.

Cette exception est limitée à l'invocation de contrôle de ce fichier. Aucun SQL exécuté, contrat recalculé, paramètre Git global/local modifié ou contrôle global désactivé.

## État DEV : publication déjà réalisée, aucune intervention dans GIT-CONSOLIDATE-01

Les constats suivants proviennent de la mission précédente **CLOSE-LOGIN-DEPLOY**, réalisée après la confirmation interactive « Oui, publier ce candidat sur Angular DEV ». Ils ne sont pas rejoués pendant cette consolidation Git.

- Candidat validé et publié : `frontend/dist/industrial-predict-ui-local-auth-close-login-20261127-staged/browser`, 69 fichiers.
- Répertoire servi après publication : `frontend/dist/industrial-predict-ui-local-auth/browser`, identique au candidat ; manifeste SHA-256 **`f7859750a5698cb1811c33dd62a3ff9d2e394130ac4ddf95258aeae6af2a14c6`**.
- Ancien build intégral conservé : `frontend/dist/industrial-predict-ui-local-auth-before-close-login-20261127`, 71 fichiers, manifeste SHA-256 **`23b9d5129466c50b30ce8b030aa27d1fc478c498ce1c5e684c68ea820141a46a`**.
- HTTP 200 sur Connexion, Mes accès, Dashboard entreprise 2, Utilisateurs et Invitation ; chaque réponse correspondait à l'index du candidat.
- 69 fichiers servis vérifiés en HTTP 200 et en SHA-256 contre le candidat.
- Readiness locale HTTP 200, `status: ready` ; readiness d'invitation HTTP 200, `identityAvailable: true`, `registrationAvailable: true`.
- HTTPS vérifié avec la CA DEV existante. Les premiers refus depuis le sandbox et du magasin de confiance système ont été résolus par ces contrôles hors sandbox avec la CA DEV, sans désactivation de TLS.
- AUTH-MVP conservait le PID 19492, parent 26764, démarrage du 27 novembre à 12:04:32 UTC, avec les mêmes options ; aucun redémarrage lors de la publication.
- La validation visuelle réelle de la transition reste confiée à l'utilisateur ; aucun résultat nouveau n'est inventé.

Pendant GIT-CONSOLIDATE-01 : aucun accès applicatif ou SQL, test, build, migration, restauration, changement d'ACL/permission/compte/invitation, e-mail, publication, nouveau conteneur/base, redémarrage Docker/AUTH-MVP, nettoyage destructif, push ou développement RBAC-04. Les 61 tests Angular et le build validés restent des résultats antérieurs, non relancés.

## Préservation des onze exclusions

Leurs contenus SHA-256 et statuts ont été comparés à l'inventaire initial ainsi qu'au relevé précédemment validé, avant staging et après le commit fonctionnel. Ils sont identiques, hors index et absents du commit :

- `infra/development/B2B_QUALIFICATION.md`
- `infra/development/b2b_deployment.py`
- `infra/development/b2b_install_diagnostic.py`
- `infra/development/b2b_install_recovery.py`
- `infra/development/b2b_qualification.py`
- `infra/development/local_auth_restore.py`
- `infra/development/test_b2b_install_diagnostic.py`
- `infra/development/test_b2b_install_recovery.py`
- `infra/development/test_b2b_qualification.py`
- `infra/development/test_local_auth_restore.py`
- `infra/development/test_qualification_cycles.py`

Les quatre fichiers suivis restent modifiés et les sept autres non suivis. Aucun de ces fichiers n'est restauré, nettoyé ou ajouté pour rendre le dépôt artificiellement propre. Tous les autres fichiers de travail préexistants sont inchangés en contenu après le commit fonctionnel ; seule l'évolution documentaire de ce rapport est préparée pour le second lot.

## Manifeste exact consolidé dans le commit fonctionnel

Les 66 chemins suivants sont exactement ceux de `34f6a8d6a40c68c65bf201fb0b376087332286bf` :

~~~text
backend/app/api/routes/company_invitations.py
backend/app/application_session_store.py
backend/app/auth_mvp.py
backend/app/company_invitation_store.py
backend/app/core/b2b_browser.py
backend/app/core/company_invitations.py
backend/app/invitation_activation.py
backend/app/invitation_delivery.py
backend/app/invitation_email_assurance.py
backend/app/invitation_email_template.py
backend/app/invitation_identity.py
backend/app/invitation_smtp.py
backend/app/local_auth.py
backend/app/local_auth_runtime.py
backend/app/models/company_invitation.py
backend/app/models/invitation_identity.py
backend/app/restricted_invitation_identity.py
backend/app/smtp_private.py
backend/auth_mvp_migrations/env.py
backend/auth_mvp_migrations/versions/inv_0001_company_invitations.py
frontend/src/app/app.routes.ts
frontend/src/app/features/auth/auth-mvp-invitation-flow.ts
frontend/src/app/features/auth/company-invitations.model.ts
frontend/src/app/features/auth/company-invitations.spec.ts
frontend/src/app/features/auth/company-users.spec.ts
frontend/src/app/features/auth/fastapi-professional-auth.service.ts
frontend/src/app/features/auth/invitation-identity.spec.ts
frontend/src/app/features/auth/local-auth.spec.ts
frontend/src/app/features/auth/pages/company-users/company-users.component.html
frontend/src/app/features/auth/pages/company-users/company-users.component.scss
frontend/src/app/features/auth/pages/company-users/company-users.component.ts
frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.html
frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.scss
frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.ts
frontend/src/app/features/auth/pages/professional-login/professional-login.component.html
frontend/src/app/features/auth/pages/professional-login/professional-login.component.scss
frontend/src/app/features/auth/pages/professional-login/professional-login.component.ts
frontend/src/app/features/auth/professional-access.spec.ts
frontend/src/app/features/auth/professional-auth.model.ts
frontend/src/app/features/auth/professional-auth.service.ts
frontend/src/app/features/auth/professional-dashboard.spec.ts
frontend/src/app/features/auth/professional-workspace.guard.ts
frontend/src/app/features/auth/testing/rbac03-ui-preview.ts
infra/development/auth_mvp.py
infra/development/configure_smtp_gmail.ps1
infra/development/local_auth_backup.py
infra/development/smtp_diagnostic.py
infra/development/test_auth_mvp_launcher.py
infra/development/test_local_auth_backup.py
tests/b2b_runtime/test_browser_auth.py
tests/core/test_company_invitation_api.py
tests/core/test_company_invitation_schema.py
tests/core/test_company_invitation_store.py
tests/core/test_company_invitations.py
tests/core/test_invitation_activation.py
tests/core/test_invitation_creation_limits.py
tests/core/test_invitation_email.py
tests/core/test_invitation_identity_admission.py
tests/core/test_invitation_registration.py
tests/core/test_local_auth.py
tests/core/test_professional_access.py
tests/core/test_rbac03_qualification_scope.py
tests/core/test_restricted_invitation_identity.py
tests/core/test_smtp_configuration.py
tests/rbac03_pg_qualification.py
tests/rbac03_pg_qualification.review.sql
~~~

Le second commit concerne exclusivement `docs/rbac-03-invitations.md`. Les anciens exemples de commandes et manifestes conservés plus bas restent historiques et ne constituent pas une instruction de staging ou de publication supplémentaire.

---

# RBAC-03 CLOSE-01 — Correctif final de la transition de connexion, 27 novembre 2026

## Cause et comportement corrigé

L'anomalie de transition est attestée par la vidéo réelle décrite par l'utilisateur. Dans le code, `/auth/me` fait passer le service à `authenticated` avant la fin de la navigation Angular. Le template remplaçait alors le formulaire par le message « Votre session professionnelle est ouverte », le compte et les commandes de session. L'effet appelait `router.navigate()` sans suivre sa promesse : l'authentification était terminée, mais la navigation pouvait encore être en cours, refusée ou rejetée.

Le composant suit désormais la transition séparément de l'état d'authentification. Un état calculé masque le compte et les commandes dès l'arrivée du profil autorisé, avant même l'exécution de l'effet de navigation. Le formulaire reste affiché et occupé, ses champs sont en lecture seule et ses boutons désactivés ; un statut annonce l'ouverture de l'espace autorisé. Une seule navigation est engagée, avec `replaceUrl: true`, et le chargement reste affiché jusqu'à la destruction du composant après succès.

- Une seule entreprise disposant des permissions Dashboard requises : navigation vers son Dashboard.
- Compte local sans entreprise autorisée au Dashboard, dont le `reader` sans permissions métier : navigation vers Mes accès, soumis au garde existant. Le profil serveur reste l'unique source des permissions.
- Plusieurs Dashboards autorisés : choix explicite conservé ; aucune entreprise arbitrairement sélectionnée.
- Arrivée volontaire sur Connexion avec une session déjà ouverte : commandes de gestion conservées, sans redirection automatique. La vérification de cette session ne force pas de navigation.
- Navigation annulée, rejetée ou revenue sur Connexion : chargement libéré, message générique et gestion de session disponibles, sans relance automatique en boucle. Une sélection explicite d'un Dashboard encore autorisé permet de réessayer.
- Retour arrière après une connexion réussie : Connexion a été remplacée dans l'historique, sans déconnexion ni rejeu de la transition.

Les gardes `professionalWorkspaceGuard`, `professionalHomeGuard` et `professionalDashboardGuard` ont été examinés et restent inchangés. Aucun changement du service d'authentification, des contrats API ou des contrôles backend. Mes accès reste réservé au workspace local conformément à son garde ; le mode de test d'identité Google reste distinct.

## Fichiers de ce correctif uniquement

| Fichier | Modification de cette reprise |
| --- | --- |
| `frontend/src/app/features/auth/pages/professional-login/professional-login.component.ts` | État de transition, navigation unique, résultat de navigation, historique et gestion de session existante |
| `frontend/src/app/features/auth/pages/professional-login/professional-login.component.html` | Chargement jusqu'au départ, masquage du compte et des commandes pendant la transition, erreurs de navigation accessibles |
| `frontend/src/app/features/auth/local-auth.spec.ts` | Régressions formulaire/transition, refus, session existante, vrais gardes et historique |
| `frontend/src/app/features/auth/professional-dashboard.spec.ts` | Attente adaptée à la navigation avec remplacement d'historique, parcours OIDC conservé |
| `docs/rbac-03-invitations.md` | Présent bilan et complément de consolidation |

Les styles de contraste et toutes les modifications préexistantes dans ces fichiers sont conservés. Aucune harmonisation des boutons.

## Tests ciblés exécutés

Depuis `frontend` :

~~~powershell
node node_modules/@angular/cli/bin/ng.js test --watch=false --include=src/app/features/auth/local-auth.spec.ts --include=src/app/features/auth/professional-dashboard.spec.ts --include=src/app/features/auth/google-identity-test.service.spec.ts
node node_modules/@angular/cli/bin/ng.js test --watch=false --include=src/app/features/auth/local-auth.spec.ts
~~~

**61 tests distincts validés au total** : 38 tests de `local-auth.spec.ts` réussis au dernier passage ; les 23 tests des deux autres fichiers réussis lors du passage groupé précédent, sans changement ultérieur de leurs sources. Aucune suite complète relancée.

Les trois premiers passages groupés avaient deux échecs dans les nouveaux contrôles Retour (assertion trop précoce, puis attentes expirées). Le harnais naviguait directement sans initialiser l'écoute de l'historique normalement installée au bootstrap. Les tests utilisent maintenant les doubles de localisation Angular, attendent `NavigationEnd` et initialisent cette écoute via `router.initialNavigation()` après la première navigation du harnais. Les 38 tests locaux passent ensuite, y compris les deux retours arrière. Le correctif applicatif n'a pas été modifié pour contourner ces échecs de harnais.

Couverture : formulaire réel et effacement du mot de passe, attente de `/me` puis de la navigation, absence du message/compte/commandes intermédiaires, `reader` sans permissions et refus métier conservés, refus de connexion 401/403/429/503, session existante et rafraîchissement sans redirection, absence de double navigation, promesse annulée/rejetée/retour Connexion, refus par un vrai garde, destinations Dashboard et Mes accès avec les vrais gardes, Retour vers la page précédant Connexion. Le mode identité Google et la délivrance synthétique OIDC restent testés. Aucun compte DEV connecté et aucun appel backend réel pour ces tests.

## Build candidat et vérifications finales

~~~powershell
# Depuis frontend ; exécuté une fois, réussi :
node node_modules/@angular/cli/bin/ng.js build --configuration local-auth --output-path dist/industrial-predict-ui-local-auth-close-login-20261127-staged
~~~

Candidat **non publié** : `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-local-auth-close-login-20261127-staged\browser`, **69 fichiers**. Bundle initial **660,59 kB**, transfert estimé **168,16 kB** ; aucun avertissement émis par cette commande. SHA-256 du manifeste JSON compact trié chemin relatif vers empreinte SHA-256 : **`f7859750a5698cb1811c33dd62a3ff9d2e394130ac4ddf95258aeae6af2a14c6`**.

Les empreintes de deux répertoires existants ont été relevées avant le build puis comparées après :

| Répertoire browser existant (69 fichiers chacun) | SHA-256 du manifeste, inchangé |
| --- | --- |
| `frontend/dist/industrial-predict-ui-local-auth/browser` | `d9265dcb0ca2f336992a0c432e3620e2f670c319e00887b469b52745dd003fab` |
| `frontend/dist/industrial-predict-ui-local-auth-close-staged/browser` | `15000d0be5ba530842360e0bede05f5f5774e64007e397ce3be8e64cfeac8857` |

Le nouveau candidat a été créé dans un chemin absent avant cette reprise. Aucun build actif ou ancien candidat remplacé. Aucun essai connecté ni nouvelle capture vidéo revendiqué ; le comportement est vérifié par les tests Angular simulés et le routage réel du harnais. La validation visuelle DEV après publication reste à effectuer sur autorisation distincte.

`git diff --check` réussi ; contrôle whitespace du document non suivi réussi. Le manifeste courant de 67 chemins et les onze exclusions couvrent exactement les 78 chemins Git, sans chevauchement. L'index est vide et HEAD inchangé. Cette fois, le relevé initial SHA-256 est conservé dans la session d'outils et comparé au relevé final : **les onze exclusions ont toutes des empreintes et statuts identiques**, ainsi que tous les autres chemins préexistants hors les quatre fichiers de cette reprise déjà présents dans l'inventaire initial. Le test Dashboard est le seul nouveau chemin modifié, déjà suivi dans HEAD ; aucun fichier source nouveau ajouté.

Le SQL conserve son empreinte `9066a875a4f0cd5b2c0f425c10b303f39c809b60bb5b53f1abca49e8d6dd478b`. Aucun backend, garde, ACL, migration, compte, permission, invitation, SMTP, conteneur, base ou service modifié ; aucun e-mail réel, démarrage ou redémarrage AUTH-MVP/Docker, staging, commit ou push.

## Consolidation : complément faisant autorité pour ce correctif

Branche `feature/auth-b2b-identity-access`, HEAD `7e67e5f2d4e746049221c1951764f070503a774c`. **78 chemins : 32 suivis modifiés et 46 non suivis**, index vide. Le seul chemin supplémentaire par rapport aux 77 du bilan précédent est `frontend/src/app/features/auth/professional-dashboard.spec.ts`, fichier déjà suivi devenu modifié.

Le manifeste courant est exactement l'union du manifeste historique `$rbac03Paths` de 65 chemins ci-dessous, de `frontend/src/app/features/auth/professional-dashboard.spec.ts` et de ce document : **67 chemins proposés**, dont **66 fonctionnels/tests/outils + un document**. Les onze exclusions historiques restent distinctes. Répartition actuelle : backend/sécurité 11, migration/modèles/contrats ACL 6, Angular 16, tests/qualification **26**, e-mail/SMTP 5, lanceur/sauvegarde 2, documentation 1.

Deux commits cohérents restent proposés :

1. `feat(rbac): finaliser les invitations sécurisées et l'accès des collaborateurs` — les 65 chemins de `$rbac03Paths` **plus** `frontend/src/app/features/auth/professional-dashboard.spec.ts` ; le correctif de transition et ses tests y sont inclus.
2. `docs(rbac): consigner la recette DEV et la clôture des invitations` — `docs/rbac-03-invitations.md` uniquement.

Les commandes historiques à 65 chemins ne sont plus suffisantes telles quelles pour cette consolidation ; ajouter explicitement le test Dashboard au futur manifeste soumis à approbation. Aucun staging, commit ou push exécuté. Les builds, caches, dépendances, preuves et configurations privées restent exclus. La réserve des 135 espaces finaux du SQL immuable reste applicable ; aucun SQL reformatté ou exécuté.

La recette réelle, la récupération DEV et les limites d'accès constatées lors de la clôture documentaire restent consignées dans le bilan conservé ci-dessous. Cette reprise ne relance aucun service et ne revendique aucune nouvelle validation connectée ni qualification de production. **Arrêt avant publication Angular et consolidation Git ; autorisations distinctes encore nécessaires.**

---

# Bilan conservé — clôture documentaire du 27 novembre 2026

**Prêt pour une revue de consolidation Git contrôlée, avec les réserves ci-dessous. Aucun staging, commit, push ou déploiement effectué.** Cette reprise actualise uniquement ce document. Tous les fichiers sources, tests, SQL et modifications préexistantes sont conservés. Les bilans du 26 novembre et antérieurs restent intégralement conservés plus bas ; leurs exécutions et observations ne constituent pas de nouveaux contrôles de disponibilité du 27 novembre.

## 1. Contraste : correctif déjà présent, aucune retouche supplémentaire

Le défaut signalé est confirmé par les preuves avant correction retrouvées : la règle typographique Nebular appliquait directement `#17253b` aux paragraphes sur le panneau `#14243d`, soit **1,01:1**. Les sources contiennent déjà les deux couleurs explicites `tokens.$sidebar-text` sur `.product-identity p` et `.brand-title` dans `frontend/src/app/features/auth/pages/professional-login/professional-login.component.scss`. Le composant d'inscription/acceptation réutilise ce stylesheet ; le helper visuel emploie déjà le thème `nb-theme-industrial-predict`. Le test de régression correspondant est déjà dans `local-auth.spec.ts`.

Contrôle de reprise : relecture des sources, inspection visuelle des six PNG après correction (Connexion, inscription, acceptation à **1280 et 375 px**) et du PNG Connexion avant correction à 1280 px, puis relecture des deux rapports `responsive-results.json` du 26 novembre. Les trois écrans suivent la même charte. Après correction : textes principaux **15,56:1**, secondaires **9,11:1**, monogramme **5,17:1** ; aucun débordement horizontal signalé dans ces six rendus. Les éléments descriptifs masqués sur mobile le restent selon le design existant. Ces preuves sont des fixtures synthétiques hors ligne, pas une nouvelle recette connectée.

Preuves retrouvées sous `C:\Users\Matar\AppData\Local\Temp\industrial-predict-rbac03-close-20261126\before` et `after`. Aucun nouveau rendu navigateur n'a été produit. Aucune harmonisation des boutons, modification de palette ou logique fonctionnelle.

## 2. Recette DEV et récupération du 27 novembre

Les résultats fonctionnels suivants proviennent de la recette utilisateur et du contexte confirmé le 27 novembre, sans nouvelle connexion de compte, lecture SQL ou consultation Gmail par l'agent :

| Élément | Validation conservée / état déclaré |
| --- | --- |
| Invitations | Création et parcours fonctionnel validés dans Angular DEV |
| E-mail | Nouveau template HTML professionnel reçu dans Gmail |
| Inscription et acceptation | Création du compte invité, acceptation et rattachement à l'entreprise réussis |
| Connexion des collaborateurs | Utilisateurs `reader` connectés avec succès, accès à Mes accès |
| Permissions industrielles | Aucune permission implicite accordée par l'invitation, l'inscription ou le rôle `reader` |
| Page Utilisateurs | Trois collaborateurs actifs : **un `company_admin` et deux `reader`** |
| Invitations conservées | **Cinq : deux acceptées et trois révoquées** |
| Récupération DEV | Docker et PostgreSQL récupérés le **27 novembre 2026**, sans recréation ni restauration |
| Base et révision de référence | `industrial_predict_dev`, `inv_0001_company_invitations` ; aucune migration exécutée dans cette reprise |

Aucun mot de passe, code confidentiel, secret SMTP ou contenu de session ajouté à ce bilan.

La disponibilité actuelle n'est pas certifiée : la tentative du navigateur intégré vers `https://127.0.0.1:4443` a retourné `ERR_CONNECTION_REFUSED`, confirmée depuis le terminal par `curl.exe --noproxy '*' --connect-timeout 3 --max-time 5 -I https://127.0.0.1:4443` (code 7, connexion refusée). Le relevé local d'écoute sur 4443 n'a retourné aucune ligne. `docker ps --format '{{.Names}}|{{.Status}}|{{.Ports}}'`, en lecture seule, a échoué avec un refus d'accès au canal Docker Desktop. Aucun droit supplémentaire demandé, aucun démarrage ou redémarrage tenté. Ces limites d'observation ne remettent pas en cause la récupération déclarée par l'utilisateur ; elles empêchent une nouvelle validation visuelle connectée et un état Docker/PostgreSQL indépendant dans cette session.

## 3. Vérifications réellement exécutées dans cette reprise

- Branche et HEAD vérifiés : `feature/auth-b2b-identity-access`, `7e67e5f2d4e746049221c1951764f070503a774c`. Index vide.
- `git diff --check` réussi sur les fichiers suivis ; avertissements préexistants CRLF vers LF uniquement, sans conversion effectuée.
- Contrôle des nouveaux fichiers proposés par `git diff --no-index --check -- NUL <chemin>`, sans staging : aucune anomalie hors le SQL immuable détaillé ci-dessous. Le code retour 1 sans diagnostic correspond à la différence avec le fichier vide ; le SQL retourne 3 avec 135 diagnostics d'espaces finaux.
- Comparaison exacte de l'état Git avec le manifeste de 65 sources/outils/tests, ce document et les onze exclusions : aucun chemin manquant, supplémentaire ou commun aux deux ensembles.
- Statuts et chemins finaux conformes à l'inventaire initial ; les onze exclusions restent hors index, avec leurs quatre modifications suivies et sept fichiers non suivis. Aucun fichier préexistant hors ce document n'a été écrit pendant cette reprise. Le relevé initial d'empreintes placé dans le TEMP isolé n'étant plus accessible au contrôle final, aucune comparaison SHA-256 avant/après des onze exclusions n'est revendiquée.
- Empreinte du SQL reconfirmée : `9066a875a4f0cd5b2c0f425c10b303f39c809b60bb5b53f1abca49e8d6dd478b` ; **135 lignes avec espaces finaux** conservées. Aucun SQL exécuté ou reformatté.
- Candidat existant vérifié : `frontend/dist/industrial-predict-ui-local-auth-close-staged/browser`, **69 fichiers**, manifeste JSON compact trié chemin relatif vers SHA-256 : `15000d0be5ba530842360e0bede05f5f5774e64007e397ce3be8e64cfeac8857`. Empreinte identique au bilan précédent. Aucune entrée contrôlée (`src` hors tests/helper, configurations Angular/TypeScript, manifestes npm et ressources public/local-auth-public) plus récente que le candidat ; les dates sont un contrôle de cohérence, pas une reconstruction reproductible.

**Aucun test ni build relancé le 27 novembre**, car aucune source n'a changé pendant cette reprise et le candidat ainsi que les preuves précédentes sont retrouvés. Les **52 tests Angular réussis** et le **build `local-auth` réussi** décrits dans le bilan du 26 novembre sont des résultats historiques, conservés sans être présentés comme exécutés aujourd'hui. Aucun build actif remplacé.

## 4. Inventaire Git et proposition de commits

État réel : **31 fichiers suivis modifiés + 46 non suivis = 77 chemins**. Aucun fichier supprimé ni indexé. Les onze exclusions comprennent quatre fichiers suivis modifiés et sept non suivis. Restent **66 chemins proposés** ; leurs listes exactes figurent dans la section « Classification exacte des 66 chemins proposés » et le manifeste PowerShell du bilan conservé ci-dessous, vérifiés sans changement.

| Catégorie | Chemins proposés |
| --- | ---: |
| Backend AUTH-MVP et sécurité | 11 |
| Migration additive, modèles et contrats ACL (sources uniquement) | 6 |
| Frontend Angular | 16 |
| Tests et qualification isolée | 25 |
| Template e-mail, transport et outils SMTP | 5 |
| Lanceur et sources de sauvegarde | 2 |
| Documentation | 1 |
| **Total** | **66** |

Proposition maintenue :

1. `feat(rbac): finaliser les invitations sécurisées et l'accès des collaborateurs` — les **65 chemins** de `$rbac03Paths` ci-dessous. Backend/sécurité, migration/ACL en tant que sources, Angular, tests et e-mail restent ensemble en raison de leurs dépendances communes ; aucun SQL ne sera appliqué par cette proposition.
2. `docs(rbac): consigner la recette DEV et la clôture des invitations` — **`docs/rbac-03-invitations.md` uniquement**.

Les onze chemins de la section « Exclusions obligatoires » restent hors de ces deux lots. Également exclus : builds et archives `frontend/dist`, caches Angular, dépendances npm/venv, `.env`, logs, captures/preuves, fichiers temporaires, sauvegardes et configuration privée SMTP/Gmail/DPAPI. Aucun de ces artefacts ne figure dans le manifeste proposé. Les commandes de staging/commit conservées plus bas sont une proposition non exécutée, soumise à l'autorisation utilisateur.

## 5. Réserves et point d'arrêt

- Autorisation de consolidation encore requise pour le manifeste et le traitement ciblé des espaces finaux du SQL immuable. Le contrôle standard de nouveaux fichiers n'est donc pas intégralement vert ; aucune suppression de ces espaces ni désactivation de contrôle globale proposée.
- Le correctif CSS reste dans le candidat non publié. Une validation visuelle connectée après une publication explicitement autorisée reste nécessaire ; la page DEV est inaccessible depuis cette session.
- La récupération Docker/PostgreSQL est attestée par l'utilisateur ; l'état d'exécution courant et les compteurs ne sont pas vérifiés indépendamment aujourd'hui.
- Outlook n'est pas déclaré testé. Les refus d'acceptation restent volontairement génériques selon le contrat de sécurité existant. Les réserves de production détaillées dans les bilans antérieurs restent applicables ; cette clôture DEV n'est pas une qualification de production.

Aucune migration, ACL, base, conteneur, donnée de compte, permission, invitation ou configuration privée modifiée ; aucun e-mail réel envoyé. Aucun redémarrage Docker/AUTH-MVP, nettoyage, staging, commit, push, remplacement de build actif ou développement RBAC-04. **Arrêt avant consolidation et déploiement, dans l'attente de l'autorisation utilisateur.**

---

# Bilan conservé du 26 novembre — RBAC-03 CLOSE-01

26 novembre 2026. **RBAC-03 est déclaré validé fonctionnellement par l'utilisateur dans Angular DEV. Le correctif de contraste est testé et préparé hors production. Aucun staging ni commit. Le plan de consolidation attend l'approbation humaine et l'exception Git ciblée du SQL immuable explicitée ci-dessous.**

## A. Contraste de Connexion

Défaut reproduit dans Chrome headless sur des copies des fixtures, avec le véritable thème **nb-theme-industrial-predict**, les styles du produit et les mêmes composants. Le thème Nebular émet une règle directe sur p/.paragraph avec color #17253b : elle prime sur le blanc simplement hérité du panneau #14243d. Le nom du produit et le titre du panneau atteignaient seulement **1,01:1**.

Le harnais visuel UI-FINISH-01 forçait à tort nb-theme-default. Ses précédentes mesures ne validaient donc pas cet effet de cascade réel. Cette limite est corrigée ici ; les anciennes preuves restent conservées comme historique, sans être effacées.

Correctif CSS strictement local : color sidebar-text explicite pour .product-identity p et .brand-title dans le stylesheet de Connexion, également réutilisé par l'inscription/acceptation. Palette, dimensions, typographie, composants, gardes et logique métier inchangés.

Fichiers modifiés dans CLOSE-01 uniquement :

- frontend/src/app/features/auth/pages/professional-login/professional-login.component.scss — deux couleurs explicites.
- frontend/src/app/features/auth/testing/rbac03-ui-preview.ts — vrai thème dans les fixtures exportées.
- frontend/src/app/features/auth/local-auth.spec.ts — régression de contraste sous la règle typographique Nebular.
- docs/rbac-03-invitations.md — présent bilan et proposition Git.

### Vérifications exécutées

~~~powershell
# Depuis frontend ; export facultatif vers TEMP pour le contrôle visuel :
node node_modules/@angular/cli/bin/ng.js test --watch=false --include=src/app/features/auth/local-auth.spec.ts --include=src/app/features/auth/company-invitations.spec.ts
# 52 tests réussis, aucun échec final.
node node_modules/@angular/cli/bin/ng.js build --configuration local-auth --output-path dist/industrial-predict-ui-local-auth-close-staged
# Un build de livraison exécuté, réussi.
~~~

Six captures avant et six après : Connexion, inscription et acceptation à **1280 et 375 px**, exclusivement sur fixtures synthétiques hors ligne, sans session ni donnée DEV. Aucun débordement horizontal de page, aucune requête HTTP/HTTPS de page. Inspection visuelle avant/après réalisée sur Connexion desktop et mobile.

Mesures après correction : nom du produit et titre **15,56:1** sur marine, textes secondaires **9,11:1**, monogramme IP **5,17:1** sur bleu. Le titre descriptif reste masqué sur mobile selon la convention déjà validée ; le nom du produit reste visible et lisible. Aucun autre texte visible sous 4,5:1.

Preuves : %TEMP%\industrial-predict-rbac03-close-20261126\before et after ; PNG et responsive-results.json. Elles vérifient les couleurs et la mise en page des composants, pas une nouvelle recette connectée de l'application publiée.

Candidat non publié : D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-local-auth-close-staged\browser, 69 fichiers. SHA-256 du manifeste trié chemin relatif → empreinte des fichiers, JSON compact : **15000d0be5ba530842360e0bede05f5f5774e64007e397ce3be8e64cfeac8857**.

## B. Recette fonctionnelle réelle du 26 novembre 2026

### Observations manuelles confirmées par l'utilisateur

Ces résultats sont l'attestation de recette transmise par l'utilisateur. Ils n'ont pas été rejoués par Codex dans CLOSE-01, et les compteurs ne proviennent pas d'une nouvelle requête SQL.

| Parcours ou constat | Résultat déclaré dans Angular DEV / Gmail |
| --- | --- |
| Invitation par l'administrateur | Créée depuis l'application |
| E-mail professionnel | Nouveau template HTML reçu dans Gmail |
| Inscription du collaborateur invité | Réussie |
| Acceptation de l'invitation | Réussie |
| Appartenance | Rattachement actif à l'entreprise nº 2 |
| Première connexion professionnelle | Réussie |
| Navigation du collaborateur | Redirection vers Mes accès |
| Autorisations | Rôle reader du collaborateur, sans permissions industrielles automatiques |
| Collaborateurs | Trois collaborateurs actifs |
| Invitations | Deux acceptées, trois révoquées |
| Administration | Affichage conforme |

Aucun mot de passe, code confidentiel, contenu de session ou secret SMTP n'est consigné.

### Tests automatisés et garanties distinctes de cette recette

Les résultats antérieurs restent ceux des campagnes documentées plus bas : qualification PostgreSQL isolée réelle, concurrence à un seul gagnant et rollback ; authentification/identification restreinte ; expiration, révocation et usage unique ; isolation par entreprise ; aucune permission implicite ; refus des ressources métier sans permission. Les 14 tests e-mail simulés et les contrôles MIME/import du déploiement e-mail sont conservés, sans nouvel envoi ni relance dans CLOSE-01.

Seuls les 52 tests Angular directement concernés par le stylesheet partagé sont relancés ici. Les sources du backend, les migrations et les permissions n'ont pas changé. La recette manuelle confirme le parcours utilisé, mais ne remplace pas les tests de refus, d'isolation ou de concurrence.

### Limites résiduelles

- Le correctif de contraste n'est pas encore publié. Le build actif reste UI-FINISH-01.
- Les refus destinataire restent génériques : Angular ne peut pas certifier séparément code incorrect, expiration, révocation ou invitation déjà consommée. Aucun état privé n'est inventé, aucun assouplissement de la preuve d'identité.
- Gmail est validé manuellement par l'utilisateur ; Outlook n'est pas déclaré testé.
- Les compteurs de recette sont un état daté du 26 novembre, pas une propriété permanente.
- Une nouvelle validation visuelle dans Angular DEV sera nécessaire après publication autorisée du correctif CSS.

## C. Inventaire et proposition Git

Branche **feature/auth-b2b-identity-access** ; HEAD **7e67e5f2d4e746049221c1951764f070503a774c**. Index vide. Inventaire réel : **31 fichiers suivis modifiés et 46 fichiers non suivis**, soit 77 chemins. Aucun fichier supprimé, restauré, nettoyé ou indexé.

Les onze exclusions représentent quatre fichiers suivis modifiés et sept non suivis. Restent **66 chemins proposés : 65 sources/outils/tests et un document**. Les modifications ne sont pas toutes issues de CLOSE-01 : le manifeste englobe le travail RBAC-03 non consolidé, dont UI-FINISH, SMTP et LOGIN-FIX.

### Dépendances et découpage recommandé

Deux commits cohérents :

1. **feat(rbac): finaliser les invitations sécurisées et l’accès des collaborateurs** — 65 chemins sources/tests, y compris UI et e-mail.
2. **docs(rbac): consigner la recette DEV et la clôture des invitations** — ce document uniquement.

Un commit UI/e-mail supplémentaire n'est pas proposé : plusieurs fichiers communs contiennent à la fois contrats fonctionnels, gardes, intégration et présentation. Un découpage par fichiers créerait des dépendances artificielles ; aucun staging partiel de hunks n'est effectué.

Dépendances vérifiées statiquement :

- La migration inv_0001_company_invitations dépend des modèles, de l'environnement Alembic, des contrats ACL et du lanceur ; les révisions historiques déjà suivies restent conservées dans HEAD.
- Routes, modèle d'invitation, magasin PostgreSQL, identité restreinte et sessions locales sont inclus ensemble.
- Les routes Angular, adaptateurs, DTO, composants, styles et tests sont regroupés.
- Le rendu e-mail nécessite invitation_smtp, smtp_private et les outils de configuration/diagnostic ; seule leur source entre dans Git, jamais la configuration privée.
- Le harnais de qualification importe confirm_interactive depuis local_auth_backup : ce fichier et ses tests sont conservés. Les sources du mécanisme de sauvegarde ne sont pas des archives de données. Le mode de sauvegarde AUTH-MVP préparatoire est historique, épinglé à la révision pré-invitation ; ne pas le présenter comme une nouvelle sauvegarde de la révision active.
- b2b_deployment est déjà suivi dans HEAD ; son delta historique protégé n'est pas requis par l'appel sans qualification de InstalledDevBackup. Aucun des six outils historiques non suivis exclus n'est ajouté pour résoudre artificiellement une dépendance.
- Les 41 fichiers Python proposés ont passé une analyse AST sans import ni exécution. Le build vérifie les sources Angular ; aucun contrat SQL n'est appliqué.

Recherche ciblée de marqueurs de secrets dans les 66 chemins : aucun résultat. Les valeurs synthétiques de tests ne sont pas des identifiants DEV. Configurations et archives privées hors Git. Cette recherche ne justifie jamais l'ajout d'un fichier privé.

### Classification exacte des 66 chemins proposés

### Backend AUTH-MVP et sécurité — 11 fichier(s)

- backend/app/api/routes/company_invitations.py
- backend/app/application_session_store.py
- backend/app/company_invitation_store.py
- backend/app/core/b2b_browser.py
- backend/app/core/company_invitations.py
- backend/app/invitation_delivery.py
- backend/app/invitation_email_assurance.py
- backend/app/invitation_identity.py
- backend/app/local_auth.py
- backend/app/local_auth_runtime.py
- backend/app/restricted_invitation_identity.py

### PostgreSQL, migration additive et contrats ACL — 6 fichier(s)

- backend/app/auth_mvp.py
- backend/app/invitation_activation.py
- backend/app/models/company_invitation.py
- backend/app/models/invitation_identity.py
- backend/auth_mvp_migrations/env.py
- backend/auth_mvp_migrations/versions/inv_0001_company_invitations.py

### Angular RBAC-03 — 16 fichier(s)

- frontend/src/app/app.routes.ts
- frontend/src/app/features/auth/auth-mvp-invitation-flow.ts
- frontend/src/app/features/auth/company-invitations.model.ts
- frontend/src/app/features/auth/fastapi-professional-auth.service.ts
- frontend/src/app/features/auth/pages/company-users/company-users.component.html
- frontend/src/app/features/auth/pages/company-users/company-users.component.scss
- frontend/src/app/features/auth/pages/company-users/company-users.component.ts
- frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.html
- frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.scss
- frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.ts
- frontend/src/app/features/auth/pages/professional-login/professional-login.component.html
- frontend/src/app/features/auth/pages/professional-login/professional-login.component.scss
- frontend/src/app/features/auth/pages/professional-login/professional-login.component.ts
- frontend/src/app/features/auth/professional-auth.model.ts
- frontend/src/app/features/auth/professional-auth.service.ts
- frontend/src/app/features/auth/professional-workspace.guard.ts

### Tests automatisés et qualification isolée — 25 fichier(s)

- frontend/src/app/features/auth/company-invitations.spec.ts
- frontend/src/app/features/auth/company-users.spec.ts
- frontend/src/app/features/auth/invitation-identity.spec.ts
- frontend/src/app/features/auth/local-auth.spec.ts
- frontend/src/app/features/auth/professional-access.spec.ts
- frontend/src/app/features/auth/testing/rbac03-ui-preview.ts
- infra/development/test_auth_mvp_launcher.py
- infra/development/test_local_auth_backup.py
- tests/b2b_runtime/test_browser_auth.py
- tests/core/test_company_invitation_api.py
- tests/core/test_company_invitation_schema.py
- tests/core/test_company_invitation_store.py
- tests/core/test_company_invitations.py
- tests/core/test_invitation_activation.py
- tests/core/test_invitation_creation_limits.py
- tests/core/test_invitation_email.py
- tests/core/test_invitation_identity_admission.py
- tests/core/test_invitation_registration.py
- tests/core/test_local_auth.py
- tests/core/test_professional_access.py
- tests/core/test_rbac03_qualification_scope.py
- tests/core/test_restricted_invitation_identity.py
- tests/core/test_smtp_configuration.py
- tests/rbac03_pg_qualification.py
- tests/rbac03_pg_qualification.review.sql

### Template e-mail, transport et configuration privée — 5 fichier(s)

- backend/app/invitation_email_template.py
- backend/app/invitation_smtp.py
- backend/app/smtp_private.py
- infra/development/configure_smtp_gmail.ps1
- infra/development/smtp_diagnostic.py

### Documentation et recette — 1 fichier(s)

- docs/rbac-03-invitations.md

### Lanceur et sources de sauvegarde nécessaires aux procédures — 2 fichier(s)

- infra/development/auth_mvp.py
- infra/development/local_auth_backup.py

### Commandes proposées uniquement — ne pas exécuter sans approbation

Le lot fonctionnel comporte 65 chemins exacts. Le lot documentaire comporte un chemin. Ne pas utiliser git add ., git add -A, git commit -a, reset, restore, clean ou stash. Exiger un index vide avant chaque lot et arrêter si une liste diffère.

~~~powershell
$rbac03Paths = @(
  'backend/app/api/routes/company_invitations.py',
  'backend/app/application_session_store.py',
  'backend/app/auth_mvp.py',
  'backend/app/company_invitation_store.py',
  'backend/app/core/b2b_browser.py',
  'backend/app/core/company_invitations.py',
  'backend/app/invitation_activation.py',
  'backend/app/invitation_delivery.py',
  'backend/app/invitation_email_assurance.py',
  'backend/app/invitation_email_template.py',
  'backend/app/invitation_identity.py',
  'backend/app/invitation_smtp.py',
  'backend/app/local_auth.py',
  'backend/app/local_auth_runtime.py',
  'backend/app/models/company_invitation.py',
  'backend/app/models/invitation_identity.py',
  'backend/app/restricted_invitation_identity.py',
  'backend/app/smtp_private.py',
  'backend/auth_mvp_migrations/env.py',
  'backend/auth_mvp_migrations/versions/inv_0001_company_invitations.py',
  'frontend/src/app/app.routes.ts',
  'frontend/src/app/features/auth/auth-mvp-invitation-flow.ts',
  'frontend/src/app/features/auth/company-invitations.model.ts',
  'frontend/src/app/features/auth/company-invitations.spec.ts',
  'frontend/src/app/features/auth/company-users.spec.ts',
  'frontend/src/app/features/auth/fastapi-professional-auth.service.ts',
  'frontend/src/app/features/auth/invitation-identity.spec.ts',
  'frontend/src/app/features/auth/local-auth.spec.ts',
  'frontend/src/app/features/auth/pages/company-users/company-users.component.html',
  'frontend/src/app/features/auth/pages/company-users/company-users.component.scss',
  'frontend/src/app/features/auth/pages/company-users/company-users.component.ts',
  'frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.html',
  'frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.scss',
  'frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.ts',
  'frontend/src/app/features/auth/pages/professional-login/professional-login.component.html',
  'frontend/src/app/features/auth/pages/professional-login/professional-login.component.scss',
  'frontend/src/app/features/auth/pages/professional-login/professional-login.component.ts',
  'frontend/src/app/features/auth/professional-access.spec.ts',
  'frontend/src/app/features/auth/professional-auth.model.ts',
  'frontend/src/app/features/auth/professional-auth.service.ts',
  'frontend/src/app/features/auth/professional-workspace.guard.ts',
  'frontend/src/app/features/auth/testing/rbac03-ui-preview.ts',
  'infra/development/auth_mvp.py',
  'infra/development/configure_smtp_gmail.ps1',
  'infra/development/local_auth_backup.py',
  'infra/development/smtp_diagnostic.py',
  'infra/development/test_auth_mvp_launcher.py',
  'infra/development/test_local_auth_backup.py',
  'tests/b2b_runtime/test_browser_auth.py',
  'tests/core/test_company_invitation_api.py',
  'tests/core/test_company_invitation_schema.py',
  'tests/core/test_company_invitation_store.py',
  'tests/core/test_company_invitations.py',
  'tests/core/test_invitation_activation.py',
  'tests/core/test_invitation_creation_limits.py',
  'tests/core/test_invitation_email.py',
  'tests/core/test_invitation_identity_admission.py',
  'tests/core/test_invitation_registration.py',
  'tests/core/test_local_auth.py',
  'tests/core/test_professional_access.py',
  'tests/core/test_rbac03_qualification_scope.py',
  'tests/core/test_restricted_invitation_identity.py',
  'tests/core/test_smtp_configuration.py',
  'tests/rbac03_pg_qualification.py',
  'tests/rbac03_pg_qualification.review.sql'
)
# Après approbation explicite du lot ET de l'exception SQL décrite ci-dessous :
git add -- $rbac03Paths
$normalPaths = @($rbac03Paths | Where-Object { $_ -ne 'tests/rbac03_pg_qualification.review.sql' })
git diff --cached --check -- $normalPaths
git -c core.whitespace=-blank-at-eol diff --cached --check -- tests/rbac03_pg_qualification.review.sql
Get-FileHash -Algorithm SHA256 -LiteralPath tests/rbac03_pg_qualification.review.sql
git rev-parse ':tests/rbac03_pg_qualification.review.sql'
# Comparer exactement les 65 chemins ; vérifier exclusions, secrets et divergence source/index.
git diff --cached --name-only
git diff --name-only -- $rbac03Paths
git commit -m "feat(rbac): finaliser les invitations sécurisées et l’accès des collaborateurs"
# Vérifier les 65 chemins du commit et l'index vide avant le lot suivant.
git diff-tree --no-commit-id --name-only -r HEAD
git diff --cached --name-only

# Après approbation du second lot :
git add -- docs/rbac-03-invitations.md
git diff --cached --check
git diff --cached --name-only
git commit -m "docs(rbac): consigner la recette DEV et la clôture des invitations"
# Vérifier un seul chemin dans ce commit et l'index vide.
git diff-tree --no-commit-id --name-only -r HEAD
git diff --cached --name-only
~~~

Ces commandes sont préparées, non exécutées. Ne pas désactiver un hook s'il bloque. Aucun push proposé.

### Point de contrôle SQL indispensable avant consolidation

Le contrôle global git diff --check des fichiers suivis passe. Il ne couvre pas les nouveaux fichiers non suivis. Le plan tests/rbac03_pg_qualification.review.sql contient **135 lignes avec espaces finaux**, issus du DDL qualifié et approuvé. Aucun blanc final supplémentaire en fin de fichier. Son SHA-256 reste **9066a875a4f0cd5b2c0f425c10b303f39c809b60bb5b53f1abca49e8d6dd478b**.

Ne pas reformater ce SQL ni recalculer son contrat pour satisfaire un contrôle Git. Un contrôle staged standard incluant ce fichier signalerait ces espaces. **L'approbation de consolidation doit couvrir explicitement l'exception ciblée -blank-at-eol pour ce seul fichier**, limitée à l'invocation ci-dessus ; toutes les autres vérifications restent standard. Aucun changement de configuration Git globale ou locale.

Le SQL est UTF-8 sans BOM, LF (263 sauts), et le blob brut est identique au blob après filtres Git : **8b51a6f5abeaef93a77ca91dc6c423b29d83f7e4**. Les deux valeurs attendues doivent être vérifiées après staging. Aucun plan SQL ni fichier .sha256 n'a été modifié pendant CLOSE-01.

### Exclusions obligatoires

- infra/development/B2B_QUALIFICATION.md
- infra/development/b2b_deployment.py
- infra/development/b2b_install_diagnostic.py
- infra/development/b2b_install_recovery.py
- infra/development/b2b_qualification.py
- infra/development/local_auth_restore.py
- infra/development/test_b2b_install_diagnostic.py
- infra/development/test_b2b_install_recovery.py
- infra/development/test_b2b_qualification.py
- infra/development/test_local_auth_restore.py
- infra/development/test_qualification_cycles.py

Ces onze fichiers conservent leurs modifications et leur statut préexistants, hors index et hors commits. Ils ne doivent pas être restaurés pour rendre le dépôt « propre ».

Également exclus : frontend/dist (tous les builds et archives UI), frontend/.angular/cache, frontend/node_modules, backend/.venv, .env, logs, fichiers temporaires, archives de sauvegarde, preuves privées et configuration Gmail/DPAPI sous D:\integration. Les règles d'ignore des répertoires générés, du venv et de .env sont confirmées. Aucun de ces artefacts n'apparaît dans les 66 chemins.

## D. Environnement préservé

Serveur observé sur 4443 : **PID 11404**, parent 38060, démarré le 26 novembre à 10:51:40 UTC. Trois options métier conservées, diagnostic Python -X importtime du déploiement e-mail inchangé. HTTP 200 sur Connexion et les readiness ; status ready, identityAvailable et registrationAvailable vrais.

Aucun redémarrage ni publication. Le build actif UI-FINISH, ses archives, la configuration SMTP/Gmail/DPAPI et les sauvegardes ne sont pas modifiés. Aucun SQL direct, migration, ACL, compte, appartenance, permission, invitation, conteneur ou base n'est créé/modifié. Le constat des trois collaborateurs et des invitations existantes reste celui de l'utilisateur ; pas de nouvelle inspection de leurs données.

## E. Décision et point d'arrêt

RBAC-03 est fonctionnellement recetté selon l'attestation utilisateur. Le défaut de contraste est confirmé, corrigé et qualifié hors production. Aucun nouveau blocage fonctionnel identifié.

**La livraison est prête à la revue de consolidation, mais pas à un commit standard sans réserve : il faut approuver le manifeste et le contrôle ciblé du SQL immuable.** Aucune correction SQL automatique ou dérogation globale n'est effectuée. L'index reste vide.

Autorisations distinctes encore nécessaires :

1. Publication du candidat CSS CLOSE à la place du build actif, avec conservation intégrale du précédent ; aucun redémarrage backend n'est nécessaire.
2. Staging ciblé et deux commits locaux suivant les manifestes, avec approbation explicite du contrôle whitespace SQL limité. Aucun push.
3. Tout futur envoi, nouvel acte d'administration, changement de permission ou opération PostgreSQL reste hors de cette clôture.

---

# Historique antérieur conservé

# RBAC-03 UI-FINISH-01 — Reprise et clôture UI/UX

Clôture du 26 novembre 2026 ; réalisations et qualifications du 25 novembre conservées. **Candidat préparé et non publié. Clôture partielle par rapport à l'exigence initiale de distinguer individuellement tous les refus d'acceptation : le contrat API existant les masque volontairement.** Aucun défaut fonctionnel nouveau identifié par les tests ciblés.

## A. État de reprise

L'interruption de quota est intervenue après le développement UI, les tests, les rendus responsive et le build final. Restent retrouvés : les formulaires et tableaux harmonisés, le rendu e-mail HTML/texte, les tests ciblés, 27 captures hors ligne et le candidat local-auth. La documentation et le rapport de clôture restaient à produire ; la copie du script de rendu dans TEMP n'avait pas été exécutée faute de quota et a été finalisée à la reprise.

Branche feature/auth-b2b-identity-access, HEAD 7e67e5f2d4e746049221c1951764f070503a774c, index vide. Les changements non consolidés comprennent des travaux AUTH-MVP/RBAC antérieurs : ils ne sont pas tous attribuables à UI-FINISH-01.

À la reprise, l'empreinte du candidat correspond à celle du 25 novembre et aucune source Angular n'est postérieure au build. Les fichiers préexistants hors périmètre UI ont été comparés au relevé de début de mission ; aucun changement constaté. Les tests réussis et le build final ne sont donc pas relancés le 26 novembre.

## B. Réalisations par étape

| Étape | Statut de préparation | Réalisations et limites |
| --- | --- | --- |
| Invitation administrateur | Terminé | En-tête et actions séparés, formulaire vertical, rôle reader uniquement, validation associée aux champs, Annuler sans appel API et retour du focus, états chargement/succès/erreur, tableau avec statuts et dates locales lisibles, révocation des seules invitations pending, pagination conservée. Aucun code confidentiel exposé. |
| E-mail professionnel | Terminé | Identité textuelle et couleurs du produit, CTA, code inchangé, expiration UTC, consignes et alternative texte. HTML à tableaux et styles inline, sans image ni ressource distante. Le contrat ne fournit pas de nom d'entreprise : affichage Entreprise nº ID, sans nouvelle requête ni inférence depuis le domaine. |
| Création du compte invité | Terminé | Présentation et styles de Connexion réutilisés, champs verticaux, aides et erreurs accessibles, confirmation, code masqué, loading et navigation vers le compte existant. Règles et validations inchangées. |
| Acceptation | Partiel pour les refus individuels | Présentations prête/vérification/inscription/succès, disponibilité réactive conservée, erreur de format du code explicite. L'API refuse de façon générique les erreurs de code, expiration, révocation ou consommation : aucune de ces causes n'est inventée côté Angular. Une aide énumère les quatre situations. Leur distinction individuelle nécessite une décision de contrat et de sécurité hors mission UI. |
| Appartenance / Utilisateurs | Terminé | Rôles et états compte/appartenance lisibles, badges textuels, zone de tableau défilable au clavier, espacement et pagination conservés. Aucun nouvel acte d'administration. |
| Connexion professionnelle | Terminé | Design conservé ; champs alignés sur les tokens, messages et validation accessibles, loading, explication du parcours sur invitation. Aucun lien d'inscription sans invitation valide inventé. |
| Mes accès / restrictions | Conservé et vérifié | Écran existant inchangé ; lecteur à zéro permission rendu dans les tests et les captures. Gardes, modules protégés et absence de droits implicites conservés. |

Les références Shell, Dashboard, Entreprises, Sites, Mes accès, Connexion, composants partagés, docs/ui-design.md et docs/frontend-architecture.md ont été utilisées. Les tokens SCSS et le mixin navigation-action existants sont réutilisés. Le stylesheet de Connexion est partagé avec l'acceptation. Aucun nouveau thème, package ou design system. docs/ui-design.md reste inchangé car ses conventions ne changent pas.

### Manifeste exact de cette mission

Les ajouts UI sont relatifs au relevé de début UI-FINISH-01, indépendamment du statut Git global.

| Fichier | Intervention UI-FINISH-01 |
| --- | --- |
| frontend/src/app/features/auth/pages/company-users/company-users.component.ts | Indicateurs visuels de chargement/feedback, DatePipe, annulation du brouillon et focus ; contrats API et autorisations conservés. |
| frontend/src/app/features/auth/pages/company-users/company-users.component.html | En-tête, formulaire, tableau invitations, statuts et actions accessibles. |
| frontend/src/app/features/auth/pages/company-users/company-users.component.scss | Mise en page, formulaires, badges, responsive, focus et disabled. |
| frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.ts | Extraction du template, styles de Connexion réutilisés, feedback de présentation. |
| frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.html | Nouveau fichier de template du composant existant, inscription/acceptation et aide sûre. |
| frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.scss | Nouveau stylesheet local ; aucun second composant ou frontend. |
| frontend/src/app/features/auth/pages/professional-login/professional-login.component.html | Aides, erreurs accessibles, loading et textes du parcours invité. |
| frontend/src/app/features/auth/pages/professional-login/professional-login.component.scss | Champs et messages alignés sur les tokens existants. |
| frontend/src/app/features/auth/company-invitations.spec.ts | Contrôles de présentation, annulation/focus, loading, dates/statuts, états destinataire. |
| frontend/src/app/features/auth/invitation-identity.spec.ts | Délai du test de rendu initial porté à 15 s pour le chargement du thème Nebular. |
| frontend/src/app/features/auth/local-auth.spec.ts | Vérification du texte d'invitation et capture synthétique de Connexion. |
| frontend/src/app/features/auth/professional-access.spec.ts | Capture synthétique de Mes accès à zéro permission. |
| frontend/src/app/features/auth/testing/rbac03-ui-preview.ts | Nouveau helper de tests facultatif, export HTML hors ligne et suppression des valeurs de champs dans les captures ; absent du bundle de production. |
| backend/app/invitation_email_template.py | Nouveau rendu de présentation e-mail HTML + texte, valeurs dynamiques échappées. |
| backend/app/invitation_smtp.py | Construction du message déléguée au template ; transport SMTP/TLS, validation, secrets et envoi inchangés. |
| tests/core/test_invitation_email.py | Multipart/texte/HTML, échappement, ressources, code, logs et simulation SMTP. |
| docs/rbac-03-invitations.md | Présent rapport ajouté, historique antérieur conservé. |

## C. Tests et preuves

### Angular : 92 tests distincts réussis, aucun échec final

Commandes exécutées le 25 novembre, depuis frontend :

~~~powershell
node node_modules/@angular/cli/bin/ng.js test --watch=false --include=src/app/features/auth/company-invitations.spec.ts --include=src/app/features/auth/company-users.spec.ts --include=src/app/features/auth/invitation-identity.spec.ts
# 45 tests réussis
node node_modules/@angular/cli/bin/ng.js test --watch=false --include=src/app/features/auth/local-auth.spec.ts --include=src/app/features/auth/professional-access.spec.ts
# 47 tests réussis
~~~

Le premier lancement groupé avait rencontré cinq erreurs du helper d'export et un dépassement de délai de rendu initial. Le helper a été corrigé pour utiliser les écritures natives synchrones du processus de tests ; le délai du rendu initial Nebular a été ajusté. Les deux groupes ci-dessus ont ensuite réussi, et le groupe de 45 tests a été revalidé après les derniers ajustements disabled/focus. Aucun échec restant.

### E-mail : 14 tests réussis, aucun réseau SMTP réel

Depuis la racine du dépôt :

~~~powershell
.\backend\.venv\Scripts\python.exe -B -m pytest tests/core/test_invitation_email.py -q -p no:cacheprovider --tb=short
~~~

SMTP entièrement simulé. Contrôles : alternative multipart HTML/texte, échappement de l'adresse, code de 43 caractères conservé, URL sans code, expiration conservée, absence d'image/script/formulaire/ressource distante, absence de Cc/Bcc et de fuite dans les logs. Le contrôle existant de possession de l'adresse via mot de passe + code continue de réussir sur fixtures isolées. Aucune suite backend complète ni qualification PostgreSQL répétée, aucun e-mail réel.

### Responsive et accessibilité

Neuf états synthétiques : formulaire administrateur, liste des invitations, inscription, acceptation, vérification en cours, acceptation réussie, Connexion, Mes accès sans permissions et e-mail. Chrome headless existant, profil de test temporaire dédié, HTML statique issu de TestBed et styles du produit. Aucun deuxième frontend ou serveur applicatif.

- 27 captures réellement générées : 1280, 768 et 375 px.
- Zéro débordement horizontal de page. Les tableaux défilent dans leur région dédiée aux petites largeurs.
- Dix étapes Tab réellement vérifiées à 375 px sur les champs et actions administrateur/connexion/inscription : focus visible de 2 px.
- Labels, aria-invalid, erreurs associées, role status/alert, disabled/loading et annulation/focus vérifiés par les tests.
- Couleurs disabled et liens contrôlées dans le navigateur ; aucune anomalie finale.
- Contrastes des associations de tokens utilisées : texte principal/blanc 15,39 ; secondaire/blanc 5,93 ; secondaire/fond gris 5,48 ; blanc/bleu 5,17 ; texte secondaire de marque/fond marine 9,11.
- Inspection visuelle réalisée sur les captures desktop et mobile, notamment liste administrateur, inscription 375 px, acceptation desktop, e-mail 375 px et Mes accès 375 px.
- Les captures utilisent des données synthétiques et aucun secret réel. Toutes les requêtes HTTP/HTTPS des pages de preuve sont bloquées ; aucune requête de ce type observée.

Preuves locales : %TEMP%\industrial-predict-rbac03-ui-finish-20261125\responsive-results.json, les 27 PNG, les HTML et render-fixtures.mjs. Le script de rendu a été conservé le 26 novembre. Pour exporter à nouveau les fixtures des tests, définir RBAC03_UI_PREVIEW_DIR vers un répertoire temporaire et RBAC03_UI_GLOBAL_CSS vers le styles-SV2OJJ45.css du build local-auth conservé, puis utiliser les commandes Angular ciblées ci-dessus.

Limites : ces preuves ne constituent pas une nouvelle recette connectée Angular DEV ni une certification du rendu Outlook/Gmail. Restent à vérifier après publication autorisée : intégration au Shell réel, interactions complètes et lecture d'écran, zoom, rendu dans les clients de messagerie. Aucun envoi pour cette vérification n'est autorisé ici.

### Build final déjà exécuté après stabilisation

~~~powershell
node node_modules/@angular/cli/bin/ng.js build --configuration local-auth --output-path dist/industrial-predict-ui-local-auth-ui-finish-staged
~~~

Réussi le 25 novembre 2026 à 15:40 UTC. Aucun nouveau build à la reprise, afin de conserver l'unique candidat final qualifié et d'éviter une compilation redondante.

Candidat : D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-local-auth-ui-finish-staged\browser, 69 fichiers.
Empreinte du manifeste trié chemin relatif → SHA-256, JSON compact : **d9265dcb0ca2f336992a0c432e3620e2f670c319e00887b469b52745dd003fab**.
Marqueur local-auth conforme, helper d'export absent du JavaScript livré. Candidat vérifié identique le 26 novembre.

## D. Environnement protégé

26 novembre : serveur HTTPS 4443 porté par PID 30412, parent 12636, créé le 25 novembre à 12:10:26 UTC, options --companies-update --invitations-storage --invitations-enabled. HTTP 200 sur Connexion, Mes accès, Utilisateurs et readiness locale. Aucun redémarrage.

Build actif conservé : frontend/dist/industrial-predict-ui-local-auth/browser ; empreinte de la livraison LOGIN-FIX dc0def2438039e3d18add8c2eff83569603ee2551875863dde97b5415a90886e. Builds précédents inchangés.

Aucun déploiement, SQL direct, migration, ACL, modification de compte/appartenance/permission, invitation, e-mail, Docker ou nouvelle base. PostgreSQL et SMTP ne sont pas requalifiés : leur état fonctionnel antérieur est celui validé par l'utilisateur ; aucune modification de leur configuration, notamment Gmail/DPAPI. Le nouveau template e-mail reste préparatoire tant que le runtime n'est pas rechargé sous autorisation.

## E. Git et onze exclusions

Branche et HEAD indiqués plus haut conservés ; index vide ; aucun staging, commit ou push. État global retrouvé : 31 fichiers suivis modifiés et 46 fichiers non suivis, toutes missions confondues. Le manifeste UI ci-dessus isole les 17 fichiers de cette mission.

Les onze fichiers suivants sont préservés dans leur état préexistant, y compris leurs modifications/non-suivis antérieurs :

- infra/development/B2B_QUALIFICATION.md
- infra/development/b2b_deployment.py
- infra/development/b2b_qualification.py
- infra/development/test_b2b_qualification.py
- infra/development/test_qualification_cycles.py
- infra/development/b2b_install_diagnostic.py
- infra/development/test_b2b_install_diagnostic.py
- infra/development/b2b_install_recovery.py
- infra/development/test_b2b_install_recovery.py
- infra/development/local_auth_restore.py
- infra/development/test_local_auth_restore.py

### État Git détaillé à la clôture

~~~text
 M backend/app/application_session_store.py
 M backend/app/auth_mvp.py
 M backend/app/core/b2b_browser.py
 M backend/app/local_auth.py
 M backend/app/local_auth_runtime.py
 M backend/auth_mvp_migrations/env.py
 M frontend/src/app/app.routes.ts
 M frontend/src/app/features/auth/company-users.spec.ts
 M frontend/src/app/features/auth/fastapi-professional-auth.service.ts
 M frontend/src/app/features/auth/local-auth.spec.ts
 M frontend/src/app/features/auth/pages/company-users/company-users.component.html
 M frontend/src/app/features/auth/pages/company-users/company-users.component.scss
 M frontend/src/app/features/auth/pages/company-users/company-users.component.ts
 M frontend/src/app/features/auth/pages/professional-login/professional-login.component.html
 M frontend/src/app/features/auth/pages/professional-login/professional-login.component.scss
 M frontend/src/app/features/auth/pages/professional-login/professional-login.component.ts
 M frontend/src/app/features/auth/professional-access.spec.ts
 M frontend/src/app/features/auth/professional-auth.model.ts
 M frontend/src/app/features/auth/professional-auth.service.ts
 M frontend/src/app/features/auth/professional-workspace.guard.ts
 M infra/development/B2B_QUALIFICATION.md
 M infra/development/auth_mvp.py
 M infra/development/b2b_deployment.py
 M infra/development/b2b_qualification.py
 M infra/development/local_auth_backup.py
 M infra/development/test_auth_mvp_launcher.py
 M infra/development/test_b2b_qualification.py
 M infra/development/test_local_auth_backup.py
 M tests/b2b_runtime/test_browser_auth.py
 M tests/core/test_local_auth.py
 M tests/core/test_professional_access.py
?? backend/app/api/routes/company_invitations.py
?? backend/app/company_invitation_store.py
?? backend/app/core/company_invitations.py
?? backend/app/invitation_activation.py
?? backend/app/invitation_delivery.py
?? backend/app/invitation_email_assurance.py
?? backend/app/invitation_email_template.py
?? backend/app/invitation_identity.py
?? backend/app/invitation_smtp.py
?? backend/app/models/company_invitation.py
?? backend/app/models/invitation_identity.py
?? backend/app/restricted_invitation_identity.py
?? backend/app/smtp_private.py
?? backend/auth_mvp_migrations/versions/inv_0001_company_invitations.py
?? docs/rbac-03-invitations.md
?? frontend/src/app/features/auth/auth-mvp-invitation-flow.ts
?? frontend/src/app/features/auth/company-invitations.model.ts
?? frontend/src/app/features/auth/company-invitations.spec.ts
?? frontend/src/app/features/auth/invitation-identity.spec.ts
?? frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.html
?? frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.scss
?? frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.ts
?? frontend/src/app/features/auth/testing/rbac03-ui-preview.ts
?? infra/development/b2b_install_diagnostic.py
?? infra/development/b2b_install_recovery.py
?? infra/development/configure_smtp_gmail.ps1
?? infra/development/local_auth_restore.py
?? infra/development/smtp_diagnostic.py
?? infra/development/test_b2b_install_diagnostic.py
?? infra/development/test_b2b_install_recovery.py
?? infra/development/test_local_auth_restore.py
?? infra/development/test_qualification_cycles.py
?? tests/core/test_company_invitation_api.py
?? tests/core/test_company_invitation_schema.py
?? tests/core/test_company_invitation_store.py
?? tests/core/test_company_invitations.py
?? tests/core/test_invitation_activation.py
?? tests/core/test_invitation_creation_limits.py
?? tests/core/test_invitation_email.py
?? tests/core/test_invitation_identity_admission.py
?? tests/core/test_invitation_registration.py
?? tests/core/test_rbac03_qualification_scope.py
?? tests/core/test_restricted_invitation_identity.py
?? tests/core/test_smtp_configuration.py
?? tests/rbac03_pg_qualification.py
?? tests/rbac03_pg_qualification.review.sql
~~~

## F. Conclusion et opérations futures

Préparation UI/UX livrée et vérifiée dans le contrat actuel ; clôture partielle de l’exigence initiale des états de refus individuels. La présentation du refus reste générique et sûre ; une distinction supplémentaire ne doit pas être ajoutée en contournant l’authentification ni en modifiant les données. Aucun développement RBAC-04 engagé.

Après autorisation humaine distincte :

1. Revérifier le PID réel de 4443, l’empreinte d9265dcb0ca2f336992a0c432e3620e2f670c319e00887b469b52745dd003fab et les chemins sans réanalyse.
2. Conserver intégralement frontend/dist/industrial-predict-ui-local-auth sous un nom d’archive disponible, par exemple industrial-predict-ui-local-auth-before-ui-finish. Ne jamais écraser une archive existante.
3. Publier le répertoire candidat complet industrial-predict-ui-local-auth-ui-finish-staged à l’emplacement industrial-predict-ui-local-auth. Vérifier index/assets et routes HTTPS. Cette publication Angular ne requiert pas de redémarrage backend.
4. Pour utiliser le nouveau HTML dans les futurs e-mails seulement, obtenir séparément l’autorisation de recharger AUTH-MVP via le lanceur/configuration existants et les trois options actuelles. Si son arrêt gracieux reste bloqué, demander une confirmation ciblée avant toute terminaison forcée. Aucun e-mail automatique de recette.
5. Effectuer la validation visuelle connectée avec l’utilisateur ; tout envoi réel exige son autorisation propre.

Retour UI possible en conservant le nouveau build puis en remettant l’archive précédente au chemin actif, sous contrôle. Aucune restauration PostgreSQL ni changement de données n’est nécessaire.

---

# Historique antérieur conservé

# RBAC-03 PG-QUALIFY-01 — Qualification PostgreSQL réelle réussie

24 novembre 2026. **Dix groupes de contrôles d'intégration exécutés sur PostgreSQL réel, tous réussis ; schéma et rôles de qualification supprimés après succès. Activation DEV techniquement autorisable, sous nouvelle confirmation du basculement et revalidation des préconditions de release.** Aucune migration publique, invitation réelle, activation SMTP/Angular ou interruption de 4443.

## Compatibilité et confinement démontrés

Le code de production n'est pas nativement multi-schémas : INVITATIONS/PROOFS sont explicitement en public, le runtime réimpose search_path=public, les compteurs et verrous AUTH-MVP utilisent du SQL public qualifié, et Alembic/ACL/version sont épinglés à public. Trois EXPLAIN PostgreSQL réels, **sans ANALYZE**, en transaction READ ONLY avec search_path=pg_catalog ont confirmé les références à public.local_credentials, public.company_memberships et public.local_login_buckets. Aucun SELECT de leurs données ni DML cible n'a été exécuté par ces EXPLAIN. Un simple changement de search_path n'aurait donc pas isolé les essais.

La qualification utilise un **harnais de tests uniquement**, sans modifier les sources applicatives : copies des mêmes dix modèles dans un namespace dédié, FK toutes redirigées vers ce namespace, `schema_translate_map` SQLAlchemy pour le SQL construit et routage explicite des références littérales public/search_path pour le SQL texte. Toute référence public/b2b_lock non routée est refusée. Les paramètres restent liés ; aucune interpolation de credential ou code d'invitation. Les contraintes des copies sont ordonnées canoniquement pour rendre le SHA DDL stable entre processus ; leurs colonnes, contraintes et références ont été vérifiées hors ligne.

La deuxième barrière est PostgreSQL lui-même : deux rôles NOLOGIN, NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOINHERIT, NOREPLICATION, NOBYPASSRLS, sans appartenance à d'autres rôles. Les connexions d'essai prennent leur rôle avant les requêtes ; droits exclusivement sur les objets de qualification. Le contrôle réel exige zéro droit table/colonne sur les 17 tables publiques et aucune fonction SECURITY DEFINER accessible hors catalogues système. Une tentative explicite de lecture publique LIMIT 0 est refusée avec SQLSTATE **42501**. Les callbacks de scope contrôlent base, rôle et current_schema dans les transactions du magasin.

Ce mécanisme teste réellement le même adaptateur, l'identité, les contraintes et les transactions PostgreSQL avec un changement de namespace contrôlé. **Il ne prétend pas avoir exécuté le lanceur Alembic DEV dans un autre schéma**, et ne modifie ni ne contourne ses gardes d'identité. L'exécution future de la migration en public garde sa confirmation et ses pré/postcontrôles propres.

## Plan exact approuvé et exécution réelle

L'utilisateur a explicitement autorisé le schéma `rbac03q_20261124a`, les rôles `rbac03q_owner_20261124a` / `rbac03q_app_20261124a`, les dix tables/contraintes/index/protections copiés, les GRANT ciblés, les fixtures synthétiques et le nettoyage de ces seuls objets après succès. Aucun droit sur public ou sur une autre base autorisé.

Plan de revue : `tests/rbac03_pg_qualification.review.sql`, terminé par ROLLBACK ; **SHA-256 `9066a875a4f0cd5b2c0f425c10b303f39c809b60bb5b53f1abca49e8d6dd478b`**. Exécuteur : `tests/rbac03_pg_qualification.py`, SHA-256 **`b7801f643ef0a8fe25833dd9360f3a582cba3ed47b65c84ee7a4b72bade619d8`**. Les octets du SQL approuvé, y compris les espaces issus du compilateur DDL, sont conservés ; aucune normalisation après approbation. Confirmation transmise au mécanisme interactif existant après la réponse humaine :

```text
QUALIFY-RBAC03-SCHEMA 758d4d505a3a26d9524307df2e4b17afb32c63293570ab6a81a01fe46c21f903 none
```

Commande réellement exécutée, sans transformer le fichier de revue :

```powershell
.\backend\.venv\Scripts\python.exe -B tests/rbac03_pg_qualification.py --execute
```

Connexion administrative existante ui47_admin, instance DEV exacte, cluster `7697614558579179559`, révision source `perm_0001_companies_update`. Avant toute création : absence du namespace/rôles vérifiée et identité source contrôlée. DDL/ACL de qualification créés dans une transaction, puis tests sous les rôles restreints. Les rôles SQL temporaires ne sont pas des comptes applicatifs DEV. Les credentials des fixtures sont synthétiques, Argon2id, sans mot de passe/code dans les sorties. Aucun credential ou compte public modifié.

## Résultats réels

| Groupe exécuté | Résultat PostgreSQL |
| --- | --- |
| Création et persistance | Invitation créée, relue par connexion indépendante ; aucune appartenance immédiate |
| Permission, rôle et entreprise | Refus du lecteur sans memberships:manage, de l'entreprise étrangère et de company_admin comme rôle invité |
| Acceptation unique | Une acceptation crée une seule appartenance ; rejeu refusé |
| Deux acceptations concurrentes | Deux threads synchronisés, sessions séparées et connexions physiques fraîches via NullPool : **un seul gagnant**, une seule appartenance |
| Doublon d'appartenance | Appartenance concurrente préexistante dans la fixture ; acceptation refusée, aucun doublon |
| Atomicité / échec injecté | Échec atteint au hook de consommation après insertion d'appartenance : rollback, **zéro demi-appartenance** |
| Expiration / révocation | Deux invitations synthétiques correspondantes refusées par l'admission restreinte |
| Inscription invitée | Credential créé sans appartenance ; login métier refusé avant rattachement ; identification restreinte puis acceptation réussies |
| Permissions implicites | **Zéro octroi** pour les destinataires acceptés, inscrits ou refusés |
| ACL effectives | Lecture de public.local_credentials et UPDATE de credential non accordé refusés avec **42501** ; aucun droit public de table/colonne attribué au rôle d'essai |

Le transport de remise est **synthétique** dans cette qualification : états et accusés de fixture uniquement, aucun SMTP, aucune boîte prétendue vérifiée réellement. Le code, Argon2id, le magasin d'identité/session, les verrous et écritures SQL de ces fixtures sont réels. Il n'y a ni mock de connexion ni interpréteur de session pour ces dix groupes. Les huit tests hors ligne de confinement ont également réussi ; ils sont distincts des résultats PostgreSQL ci-dessus :

```powershell
.\backend\.venv\Scripts\python.exe -B -m pytest tests/core/test_rbac03_qualification_scope.py -q -p no:cacheprovider --tb=short
```

## Nettoyage approuvé et absence d'effet DEV

Après succès, vérification des droits et absence de FK extérieure dépendant du schéma, puis **DROP SCHEMA rbac03q_20261124a CASCADE**, **DROP ROLE rbac03q_app_20261124a**, **DROP ROLE rbac03q_owner_20261124a**, dans le seul périmètre confirmé. En cas d'échec, le harnais aurait arrêté sans nettoyage ni retry automatique ; aucun échec réel n'est survenu.

Inspection indépendante après clôture :

- Schéma et deux rôles de qualification **absents**.
- Révision publique toujours **perm_0001_companies_update**, deux tables RBAC-03 publiques absentes ; contrats sources conformes.
- Empreintes complètes des lignes publiques, catalogue et onze séquences **identiques à la sauvegarde complète antérieure à la qualification** ; aucune catégorie divergente. Comparaison réalisée dans le processus en READ ONLY, sans afficher les données ou empreintes de credentials individuelles.
- ACL publiques et b2b_lock **identiques à la sauvegarde**. Aucun compte, session métier, appartenance, invitation ou permission réelle ajouté.
- Readiness locale 4443 : **200 ready/local-auth**, sans création de session. Build actif et candidat préservés ; aucune relance, aucun e-mail, aucun changement Docker ou des autres bases.

## Décision et fichiers

**Le blocage de qualification fonctionnelle PostgreSQL réelle est levé.** L'activation coordonnée est techniquement autorisable : revalider sauvegarde/fraîcheur et manifestes, absence de migration concurrente, puis obtenir la confirmation distincte de basculement. La migration publique et ses ACL n'ont pas été appliquées ; son SQL approuvé conserve le SHA `fc65d93d100d1cfeed97bb349b84e2aeca9eb1a418b3c64ecf824e72f088aa60`. Le contrôle du schéma cible réel devra encore réussir avant son commit. Aucune restauration de sauvegarde n'a été testée ou autorisée ici ; les limites du retour arrière de DEV-RELEASE-01 restent applicables.

Créés : `tests/rbac03_pg_qualification.py`, `tests/rbac03_pg_qualification.review.sql`, `tests/core/test_rbac03_qualification_scope.py`. Seul document modifié : le présent fichier. **Aucun correctif applicatif nécessaire**, aucune production modifiée pour les tests. Branche/HEAD conservés, index vide ; onze exclusions, modifications non consolidées et SQL historiques préservés. Aucun commit ou push. **Arrêt avant activation DEV.**

---

# Historique RBAC-03 DEV-RELEASE-01 — Sauvegarde complète et candidat applicatif préparés

24 novembre 2026. **Sauvegarde complète réalisée et vérifiée ; runtime compatible préparé ; build candidat produit sans publication. Aucune migration ni activation RBAC-03.** Les deux blocages de couverture de sauvegarde et de préparation du runtime sont traités ; la qualification PostgreSQL réelle du parcours reste distincte et non réalisée.

## Sauvegarde réellement exécutée

Le lanceur existant `infra/development/local_auth_backup.py` reçoit un mode explicite `--auth-mvp`, sans changer son parcours historique de sauvegarde/restauration. Ce mode sauvegarde uniquement la source courante `perm_0001_companies_update`, refuse son action rehearse et réutilise identité DEV/TLS, confirmation administrative, pg_dump/pg_restore et reçus du projet. Le périmètre passe à **17 tables**, comprenant `local_credentials` et `local_login_buckets`. Aucun nouveau privilège, rôle, base, conteneur ou outil installé.

Avant écriture : identité/inventaire complets vérifiés READ ONLY, clients **17.12** sous `C:\Program Files\PostgreSQL\17\bin`, base d'environ **9,4 Mo**, environ **144 Go** disponibles. Destination neuve, hors Git et sans écrasement. Une DACL protège le nouveau répertoire et ses fichiers pour le seul SID Windows local. Les identifiants DB restent dans l'environnement du sous-processus pg_dump, jamais dans argv ou les sorties ; les credentials applicatifs ne sont sauvegardés que sous leur forme persistée Argon2id.

Commande exécutée, après adaptation et tests du lanceur :

```powershell
# PATH limité au processus/terminal d'exécution, aucun changement permanent.
$env:PATH = 'C:\Program Files\PostgreSQL\17\bin;' + $env:PATH
.\backend\.venv\Scripts\python.exe -B .\infra\development\local_auth_backup.py backup --auth-mvp --config D:\integration\industrial-predict\development\config.json --bundle D:\integration\industrial-predict\development\evidence\rbac03-pre-release-20261124T152458Z
```

La confirmation interactive existante a été conservée : l'utilisateur a confirmé explicitement la ligne `BACKUP-AUTH-MVP-COMPLETE abd33ab7d76265134b3fde96347993d3c867025d3884853440730600a190ce64 none`, liée à ce plan et à ce seul dossier. Aucune confirmation inventée ni garde désactivée.

| Preuve | Résultat |
| --- | --- |
| Source | `industrial_predict_dev`, OID 16384, cluster `7697614558579179559`, marqueur d'instance DEV validé, rôle migrateur, révision `perm_0001_companies_update` |
| Cohérence | Transaction REPEATABLE READ + READ ONLY, snapshot exporté réutilisé par pg_dump ; empreintes de données/catalogue/ACL et valeurs de séquences contrôlées avant/après dans ce contexte |
| Date UTC du reçu | **2026-11-24 15:27:02** ; fenêtre de fraîcheur de 24 h, jusqu'au 25 novembre à la même heure, sous réserve de la revue de l'état au moment du basculement |
| Archive | `D:\integration\industrial-predict\development\evidence\rbac03-pre-release-20261124T152458Z\before-b2b-locks.dump`, **85 702 octets** ; nom historique conservé par le protocole |
| SHA-256 archive | `b658877d922f90f8d29b56c08097ae81d4d2ae30a49715c09c4eae38ae18149d` |
| SHA-256 reçu scellé | `c92f5fca5242c59d59707865b65b64bddbb1116cbef839e9e675beeb801e19e3` |
| Couverture TOC | **17 TABLE + 17 TABLE DATA + 11 SEQUENCE SET**, inventaire exact ; entreprises, utilisateurs, appartenances, credentials, compteurs, sessions, OIDC, migrations et objets du schéma inclus |
| Lecture intégrale | `pg_restore --file=NUL` réussi : tous les blocs d'archive décodés sans écrire de SQL en clair ; catalogue TOC conservé dans le dossier privé |
| Vérification indépendante | Relecture du reçu avec contrôle de fraîcheur, recalcul SHA-256 de l'archive et vérification du manifeste, de la source et des ACL utilisateur seul réussis |
| Limite | **Aucune restauration exécutée ou qualifiée**. Le décodage intégral ne prouve pas une restauration complète. Sauvegarde de cette base, pas des mots de passe de rôles globaux du cluster ; une récupération exige les rôles/propriétaires et préconditions approuvés. |

Le dossier contient l'archive, `archive-toc.txt` et `backup.json`. Il est privé et ne doit pas être partagé ou ajouté à Git. Les anciens dossiers/archives n'ont pas été modifiés ou nettoyés. Le lanceur refuse confirmation absente, destination existante/reparse, mauvaise identité/inventaire, manque d'espace, client incompatible et couverture incomplète ; aucun reçu de succès n'est écrit en cas d'échec et aucune nouvelle tentative automatique.

## Runtime compatible : déjà préparé, contrôles confirmés

Le code de production `auth_mvp.prepare_app` possède déjà l'adaptation nécessaire ; aucune nouvelle modification du runtime ni assouplissement de révision n'est justifié :

- `--companies-update` conserve le profil AUTH-PERM et sa révision source exacte.
- `--companies-update --invitations-storage` exige précisément `inv_0001_company_invitations`, toutes ses tables/contraintes/ACL et ses postconditions ; aucune factory invitations par défaut.
- Révision inconnue, stockage ou ACL incomplets : refus avant montage, moteur fermé, sans fallback vers une autre révision.
- `--invitations-enabled` exige les deux flags précédents, une confirmation administrative et les dépendances stockage/identité/SMTP qualifiées. Seule la factory explicite délègue reader, sans permissions implicites.

Quatre tests supplémentaires vérifient succès storage-only, refus de mauvaise révision, schéma incomplet et ACL invalides. Le processus actuellement servi n'a été ni arrêté ni rechargé : il reste sur son ancien profil compatible avec la base source actuelle. Il ne faut jamais lui présenter la révision cible en le laissant servir.

## Build Angular candidat réellement préparé

```powershell
# Depuis frontend, exécuté avec succès :
npm.cmd run build -- --configuration local-auth --output-path dist/industrial-predict-ui-local-auth-staged
```

Artefact : `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-local-auth-staged\browser`, **69 fichiers**, profil exact `local-auth` / `https://127.0.0.1:4443`, aucun source map. Index et assets référencés présents. Marqueurs de la page Utilisateurs, de l'inscription, de l'acceptation, de l'autorisation restreinte et des états d'indisponibilité vérifiés dans les bundles. Le build compile les routes et modules existants ; il n'est pas servi et aucune recette visuelle authentifiée n'est prétendue.

Empreinte du manifeste du répertoire browser : **`2f18745fc6812a37b4febf26d8e856c823ed03b70588246b15969c90e0db4465`**. Calcul : dictionnaire chemins relatifs POSIX → SHA-256 de chaque fichier, sérialisé JSON UTF-8 avec clés triées et séparateurs `(',',':')`, puis SHA-256. Recalculer avant publication ; le HEAD seul ne fige pas les sources fonctionnelles non committées.

Le build actif `frontend/dist/industrial-predict-ui-local-auth` a été comparé par SHA-256 à son état initial et reste intégralement inchangé. Le candidat est un artefact de la même application, pas un second frontend/environnement. Aucune suppression ou copie de publication effectuée.

## Tests ciblés et état final réel

**105 tests ciblés réussis** : 72 du lanceur de sauvegarde (65 historiques préservés et 7 nouveaux cas de couverture/échecs) ; 33 sur profils de révision, connexion AUTH-MVP, dépendances RBAC-03, schéma et ACL préparées. Les premiers essais des nouveaux tests ont révélé des champs manquants dans la fixture synthétique ; fixture corrigée, tous les cas passent sans affaiblir les préconditions du code.

```powershell
.\backend\.venv\Scripts\python.exe -B -m pytest infra/development/test_local_auth_backup.py -q -p no:cacheprovider --tb=short
.\backend\.venv\Scripts\python.exe -B -m pytest infra/development/test_auth_mvp_launcher.py::test_rbac03_revision_requires_full_contract_before_mount_without_default_activation infra/development/test_auth_mvp_launcher.py::test_company_update_profile_qualifies_exact_revision_and_acl tests/core/test_invitation_activation.py tests/core/test_company_invitation_schema.py tests/core/test_local_auth.py -q -p no:cacheprovider --tb=short
```

Les fixtures de ces tests ne se connectent pas à DEV et ne contactent pas SMTP. Les 38 tests Angular et les résultats RBAC-01/RBAC-02 de J sont réutilisés, pas relancés sans changement de leurs sources. Le build candidat est la compilation nouvelle nécessaire. La seule opération SQL réelle est la sauvegarde/inspection en lecture seule, pas une qualification concurrente du parcours.

Après sauvegarde et build : inspection READ ONLY indépendante réussie, révision toujours `perm_0001_companies_update`, contrats sources conformes et tables d'invitation absentes. `/api/v1/auth/local/readiness` sur 4443 répond **200 ready/local-auth**, sans login automatique. Aucun compte, invitation, appartenance, permission, session métier, ACL, conteneur ou e-mail créé/modifié par la mission.

## Procédure unique de basculement — autorisation distincte requise

1. **Conditions d'entrée :** qualification réelle du parcours PostgreSQL isolé encore manquante à résoudre selon ACTIVATE-01, sauvegarde ci-dessus toujours fraîche/complète et SHA/identité concordants, méthode de récupération approuvée ; manifeste candidat vérifié, sources/configurations gelées. Aucun test concurrent/destructif sur DEV, aucune réutilisation implicite de la campagne ACT-5.
2. Dans un dossier privé de release à accès limité, conserver après autorisation la commande exacte/identité du processus courant, les sources non committées et paramètres/certificats privés nécessaires, ainsi qu'une copie intégrale et un manifeste du build actif. Ne pas afficher de secret, ne rien copier dans Git et ne pas écraser les sauvegardes. L'archive de base ne remplace pas ces éléments applicatifs.
3. Préparer le runtime cible **storage-only** et ses paramètres exacts ; prévoir le passage enabled seulement après contrôles. Fermer les accès applicatifs concernés dans le créneau approuvé, vérifier les autres connexions à la base et l'absence d'opération concurrente, puis arrêter uniquement le processus revalidé qui sert 4443. Ne jamais utiliser un PID ancien sans vérifier de nouveau commande/port/propriétaire. Aucun arrêt PostgreSQL/Docker.
4. Exécuter uniquement le lanceur préparé, après revue du SQL SHA **`fc65d93d100d1cfeed97bb349b84e2aeca9eb1a418b3c64ecf824e72f088aa60`** et confirmation interactive `MIGRATE-RBAC03 <empreinte du plan canonique affichée>` :

```powershell
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py migrate-invitations --config D:\integration\industrial-predict\development\config.json
```

5. Contrôler avant commit puis indépendamment après commit la révision cible, les deux tables/contraintes/index, ACL par colonnes, USAGE des trois séquences et préservation des données/autorisations antérieures. Aucun compte ou invitation de test créé par Codex. Au moindre échec ou commit incertain : arrêter et diagnostiquer READ ONLY, aucune relance automatique.
6. Démarrer le runtime compatible storage-only, avec l'ancien build encore conservé et les accès utilisateur maintenus fermés ; vérifier les readiness et modules existants. Ce runtime accepte le schéma cible sans activer les invitations :

```powershell
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update --invitations-storage
```

7. Dans le même créneau approuvé et sans requêtes utilisateur, arrêter ce seul processus pour publier l'artefact candidat selon les chemins exacts et contrôles anti-reparse/absence d'écrasement d'ACTIVATE-01. Conserver l'ancien build ; ne jamais mélanger des assets en copiant des fichiers partiels dans un répertoire servi. Puis démarrer une seule fois la version finale avec l'activation **séparément approuvée** :

```powershell
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update --invitations-storage --invitations-enabled
```

8. Confirmation `SERVE-RBAC03 <empreinte du plan affichée>`, DPAPI sous le même compte Windows, origine exacte et readiness locale/invitations ; vérifier connexion AUTH-MVP, entreprises/modification autorisée, Mes accès et Utilisateurs. Réouvrir les accès après validation. L'administrateur et le destinataire réalisent eux-mêmes la première invitation/inscription/acceptation autorisée ; aucune permission automatique, aucun e-mail technique à répéter.

**Retour arrière et limites :** avant commit SQL, rollback transactionnel ; après migration sans activation, conserver la révision/tables et utiliser le runtime storage-only, éventuellement avec l'ancien build. Ne pas relancer l'ancien runtime qui attend la révision précédente. Après de nouvelles écritures, une restauration complète de l'archive ferait perdre toutes les écritures postérieures au snapshot (entreprises, comptes, sessions, invitations, etc.) : elle n'est ni automatique ni présumée sûre. Geler les écritures, inventorier les deltas et faire approuver la récupération/réconciliation avant toute restauration ; aucune opération destructive, downgrade, retrait de compte/ACL ou nettoyage de preuve sans approbation spécifique. Aucune restauration n'a été réalisée dans DEV-RELEASE-01.

## État Git et protections

Modifiés dans cette mission : `infra/development/local_auth_backup.py`, `infra/development/test_local_auth_backup.py`, `infra/development/test_auth_mvp_launcher.py` et ce document uniquement. Nouveau livrable compilé : le répertoire candidat ignoré par Git. Onze exclusions, sources fonctionnelles préexistantes, anciens SQL/empreintes, fichiers privés Gmail/DPAPI, autres bases, volumes/conteneurs et build actif inchangés. Branche `feature/auth-b2b-identity-access`, HEAD `7e67e5f2d4e746049221c1951764f070503a774c`, index vide ; aucun staging, commit, push ou nettoyage. **Arrêt avant migration, publication ou redémarrage.**

---

# Historique RBAC-03 DEV-ACTIVATE-01 — Arrêt aux préconditions, aucune migration

24 novembre 2026. L'application persistante du seul stockage est autorisée sous conditions par la demande DEV-ACTIVATE-01. **Ces conditions ne sont pas satisfaites : arrêt avant toute écriture SQL.** Aucun appel à `migrate-invitations`, aucune confirmation fabriquée, aucun contournement du lanceur. Ce constat ne remet pas en cause l'autorisation donnée ; il applique ses conditions d'arrêt.

## PostgreSQL avant intervention et plan approuvé

Inspection via la configuration et le moteur existants, en transaction `READ ONLY` :

| Contrôle | Résultat |
| --- | --- |
| Destination exacte | `industrial_predict_dev`, cluster `7697614558579179559`, rôle `ui47_migrator`, TLS vérifié ; aucune autre instance/base ouverte |
| Révision | `perm_0001_companies_update` |
| Tables et ACL sources | `invitation_activation.before` réussi : contrats AUTH-MVP/AUTH-PERM et absence des deux nouvelles tables conformes |
| Droits administratifs | CREATE sur public présent, propriété des tables d'identité/credential et d'alembic_version vérifiée ; rôle non privilégié au-delà du profil validé par identity |
| Concurrence observée | Zéro requête active de migration visible, zéro requête active non observable, zéro verrou d'écriture tiers sur alembic_version au moment de la lecture ; ceci n'est pas un verrou empêchant un démarrage ultérieur |
| Plan SQL | SHA-256 `fc65d93d100d1cfeed97bb349b84e2aeca9eb1a418b3c64ecf824e72f088aa60`, conforme à J/ACTIVATE-01 ; deux CREATE TABLE, rendu de revue terminé par ROLLBACK |

La migration et ses droits ciblés restent additifs : aucun DROP/ALTER destructif de table existante, aucune transformation de donnée métier. Les nouveaux INSERT d'identité et USAGE de séquences sont ceux explicitement décrits dans J. Aucun plan SQL historique ou fichier `.sha256` modifié. Aucun SQL supplémentaire exécuté au-delà des inspections en lecture seule et réglages transactionnels nécessaires à ces inspections.

## Sauvegarde : archive existante, couverture insuffisante

Le reçu `auth-local-preinstall-20261120-185400/backup.json` est valide, daté du **20 novembre 2026 à 18:54:19 UTC**. L'archive `before-b2b-locks.dump` est présente et son SHA-256 correspond au reçu ; le reçu conservé dans le dossier d'installation renvoie aussi à une sauvegarde de cette date. Le reçu historique `b2b-backup-20261113-01` échoue à la validation du protocole courant et n'est pas retenu.

Les clients existants `C:\Program Files\PostgreSQL\17\bin\pg_dump.exe` et `pg_restore.exe` annoncent **17.12**, compatible avec le parcours de sauvegarde locale prévu pour le serveur 17.10. Ils ne sont pas dans le PATH courant ; aucun PATH permanent modifié, aucun outil installé. `pg_restore --list` a lu l'archive sans restauration : elle déclare `industrial_predict_dev` et contient les objets professionnels historiques, mais **pas `local_credentials` ni `local_login_buckets`**.

Deux raisons indépendantes interdisent de traiter cette archive comme sauvegarde fiable de l'état actuel : fenêtre de fraîcheur de **24 h** dépassée selon `read_receipt`, et couverture AUTH-MVP incomplète. L'identité de base déclarée, la lisibilité et le SHA ne prouvent ni l'exhaustivité actuelle ni une récupération complète réussie. Aucune donnée d'archive, session, identité ou empreinte de mot de passe affichée ; seul le catalogue des objets a été analysé. Aucune sauvegarde nouvelle ni restauration exécutée, conformément au point d'arrêt prévu.

## Autres préconditions bloquantes et état applicatif

1. La qualification PostgreSQL réelle des opérations d'inscription/preuve/acceptation et de leur concurrence reste non réalisée. Les résultats de fixtures J et contrats ACTIVATE-01 ne remplacent pas cette qualification ; aucun test concurrent ou destructif effectué sur DEV.
2. Le processus 4443 est toujours PID **32220**, lancé par Python312 avec `auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update`, sans `--invitations-storage`. `prepare_app` attend donc exactement `perm_0001_companies_update`. Après la seule migration, ses gardes rejetteraient la nouvelle révision. Cette mission interdit tout changement/rechargement du serveur : **compatibilité du processus actuel avec une migration isolée refusée**.

État HTTP réel après les inspections, avec la CA DEV existante : GET `/` = **200**, GET `/api/v1/auth/local/readiness` = **200**, ready/local-auth. Aucun compte connecté automatiquement. Le serveur, son build Angular et ses sessions n'ont pas été modifiés ; aucune option invitations activée, aucun e-mail envoyé.

## Résultat, retour arrière et reprise minimale

- **Changements appliqués : aucun.** Aucune transaction de migration commencée, aucun commit DDL/ACL ni rollback de migration nécessaire. Révision conservée : `perm_0001_companies_update`, stockage invitations toujours absent, ACL préexistantes inchangées par la mission.
- Non-régression : préconditions sources relues en READ ONLY et readiness locale saine ; aucun test redondant, aucun exercice d'inscription/acceptation et aucune comparaison exhaustive du contenu des tables prétendue. Les résultats SQL post-migration ne sont pas annoncés puisque la migration n'a pas eu lieu.
- Pour reprendre : disposer d'une sauvegarde fraîche couvrant l'état AUTH-MVP actuel, avec preuves d'identité/intégrité et procédure de récupération compatible approuvées ; résoudre la qualification isolée manquante ; autoriser une transition coordonnée du runtime en **storage-only** (`--companies-update --invitations-storage`, sans `--invitations-enabled`) pour ne pas activer Angular/FastAPI invitations. Aucun nouveau privilège de sauvegarde, nouvelle infrastructure ou assouplissement de garde n'est proposé dans cette mission.
- Retour arrière actuel : aucune action, état source conservé. Après une future application autorisée, fermeture de la factory et maintien d'un runtime compatible avec la révision nouvelle ; schéma et preuves conservés. Aucun downgrade/DROP/retrait d'ACL ou restauration automatique. Tout commit incertain imposerait diagnostic READ ONLY et absence de nouvelle tentative.
- Les invitations Angular demeurent hors périmètre : qualification du parcours, publication du build et activation reader/SMTP doivent encore être autorisées séparément ; création d'invitation et inscription/acceptation par les utilisateurs seulement.

État Git : branche `feature/auth-b2b-identity-access`, HEAD `7e67e5f2d4e746049221c1951764f070503a774c`, index vide. **Seul ce document est modifié**. Onze exclusions, toutes les sources et modifications préexistantes, fichiers SQL/empreintes, secrets DPAPI/configurations privées, artefact actif et services préservés ; aucun staging, commit ou push. Arrêt sans tentative de migration.

---

# Historique RBAC-03 ACTIVATE-01 — Qualification ciblée avant activation

24 novembre 2026. **Plan SQL conforme en revue statique ; qualification fonctionnelle PostgreSQL réelle bloquée. Aucune activation autorisée par ce constat.** Branche et HEAD attendus conservés. Seul ce document est modifié ; les résultats métier RBAC-03J sont réutilisés.

## Résultats des contrôles SQL

- Migration `inv_0001_company_invitations`, parent `perm_0001_companies_update` : création des seules tables `company_invitations` et `invitation_identity_proofs`, contraintes/index associés, retrait initial des accès PUBLIC/app sur ces seules tables nouvelles. Aucun ALTER/DROP de table existante, aucune transformation ou suppression de donnée métier. Alembic mettra à jour sa propre révision lors de l'exécution autorisée.
- FK RESTRICT vers entreprises, utilisateurs, credentials, sessions et appartenances ; états/empreintes/échéances/liaisons de consommation contraints ; index unique d'invitation pending par entreprise/adresse et unicité de preuve par invitation. Le schéma accepte les trois rôles persistés pour compatibilité : **la délégation reader uniquement est imposée par la politique backend**, pas par une fausse affirmation d'un CHECK SQL limité à reader.
- Nouvelles tables : SELECT/INSERT par colonnes, UPDATE limité aux champs d'état/remise/vérification/consommation. Appartenances : INSERT `(user_id, company_id, state, role)`. Inscription : INSERT `(state)` sur local_users, `(user_id,issuer,subject)` sur external_identities, les cinq colonnes du credential sur local_credentials. USAGE sur les trois séquences d'ID résolues et contrôlées ; aucun SELECT/UPDATE/grant option sur ces séquences, aucun GRANT ALL ou INSERT global ajouté. Les droits et données préexistants ne sont pas révoqués ; les nouveaux INSERT sont un élargissement explicite à approuver, pas une conséquence du rôle métier.
- L'adaptateur verrouille l'invitation, vérifie session restreinte récente, adresse/entreprise/auteur/délégation et doublon avant insertion d'appartenance. Son contrôle avant commit exige la consommation de l'invitation ; preuve consommée et session restreinte révoquée dans la même transaction. Toute erreur annule le travail, aucun retry automatique. Ces garanties sont codées/testées sur fixtures ; leur exécution concurrente PostgreSQL reste non qualifiée.

Rendu recalculé hors ligne : **SHA-256 `fc65d93d100d1cfeed97bb349b84e2aeca9eb1a418b3c64ecf824e72f088aa60`**, identique à J, deux CREATE TABLE, terminé par ROLLBACK. Aucun ancien plan SQL ou fichier d'empreinte modifié. Le rendu ne doit jamais être converti directement en COMMIT.

Contrôle réel **en lecture seule uniquement** avec les mécanismes existants : base `industrial_predict_dev`, cluster `7697614558579179559`, rôle `ui47_migrator`, TLS vérifié, révision `perm_0001_companies_update`, `transaction_read_only=on`. Gardes sources schéma/ACL/AUTH-PERM et absence des deux tables nouvelles réussies. Séquences identifiées : `public.company_memberships_id_seq`, `public.local_users_id_seq`, `public.external_identities_id_seq`. Il s'agit d'une vérification de préconditions, **pas** de l'application/qualification des tables nouvelles.

**10 tests de contrats SQL repassés, tous réussis** : les six cas de `test_invitation_activation.py` et les quatre de `test_company_invitation_schema.py`, connexions réelles interdites par fixtures. Aucun build ni suite métier redondante. Les 99 tests backend et 38 Angular de J restent le dernier résultat fonctionnel : création sans appartenance, memberships:manage, reader, zéro octroi, usage unique, expiration/révocation, doublons et entreprise étrangère y sont couverts en simulation.

## Qualification réelle bloquée : cible et méthode sûre

L'infrastructure existante comprend un contexte isolé ACT-5, documenté dans CLEANUP-01/02 sous `industrial-predict-b2b-deploy-qual-4h3-20261114`. Il n'est **pas déclaré libre ni autorisé pour RBAC-03** : campagne, preuves, profils et jeux de données à préserver. Le relais existant 55443 est lié à cette campagne ; il ne constitue pas un accès générique à détourner. Aucune ressource Docker n'a été réinventoriée, démarrée ou modifiée ici.

Les supports OIDC/B2B lus ne délivrent aucune autorité d'exécution RBAC-03 ; les fixtures PostgreSQL actuelles sont des interpréteurs/compilateurs avec interdiction de connexion réelle. Aucune cible de tests PostgreSQL correspondante configurée dans ce processus. Les bases historiques/restauration/DEV et le service Windows ne sont pas présumés jetables.

**Contrôles bloqués exactement :** persistance/rollback réels de l'inscription et de la preuve, ACL effectives des colonnes/séquences, verrouillage/uniqueness de pending et acceptation, puis deux connexions indépendantes acceptant la même invitation avec exactement un gagnant et une seule appartenance sans permission. Un mutex de fixture ne prouve pas ces résultats.

**Méthode minimale à autoriser :** désigner une base de tests déjà existante et sans consommateurs, éventuellement dans l'instance isolée existante si son responsable libère explicitement ce périmètre sans compromettre ACT-5 ; vérifier son identité/TLS/propriétaire, révision et données synthétiques avant écriture. Ne créer ni base ni conteneur. Si aucune telle base n'existe, la qualification reste bloquée dans les contraintes présentes : ne pas basculer sur DEV.

Dans ce seul périmètre approuvé, un test d'intégration ciblé devra charger les mêmes modèles/DDL et delta ACL sur un socle AUTH-MVP synthétique, utiliser les rôles réels propriétaire/app et le même adaptateur, puis :

1. Créer une invitation pending sans appartenance, relire depuis une connexion indépendante ; refuser auteur sans permission, rôle privilégié et entreprise étrangère.
2. Inscrire un destinataire synthétique avec code remis par un transport simulé, sans session métier ni appartenance ; contrôler le credential Argon2id et les ACL effectives.
3. Exercer expiration/révocation, preuve restreinte et usage unique, en vérifiant zéro permission implicite.
4. Lancer deux transactions sur la même invitation ; une seule consommation/appartenance doit être persistée. Injecter aussi une erreur entre insertion et consommation : aucune demi-appartenance après rollback. Vérifier les résultats depuis une troisième connexion.
5. Nettoyer uniquement les fixtures de ce périmètre selon autorisation, sans toucher aux preuves ACT-5 ou à DEV. Conserver les résultats, identités de cible et version SQL réellement testée.

Les tables TEMP propres à chaque connexion ne suffisent pas au test de concurrence partagé. Une création de schéma non committée ne serait pas visible de l'autre connexion ; committer des objets/fixtures dans DEV violerait le périmètre. Le lanceur Alembic DEV est épinglé à DEV et refuse une autre destination : **ne pas modifier sa configuration, ses gardes ou les fichiers ACT-5 pour le détourner**. Le test isolé devra avoir son raccordement de qualification explicite ; il n'existe pas encore de commande réelle RBAC-03 prête à lancer sur cette campagne. Aucun résultat de migration isolée n'est inventé.

## Activation future : opérations exactes préparées, non exécutées

Ordre recommandé après levée de la qualification et approbations : préparer le build sans toucher à l'actif, figer les opérations métier et arrêter **uniquement** le processus AUTH-MVP effectivement revalidé sur 4443, appliquer la transaction SQL, publier l'artefact puis relancer ce seul runtime. Le PID observé précédemment n'est pas une autorité durable pour arrêter un processus. Pas d'arrêt Docker/PostgreSQL. La migration change la révision attendue par l'ancien processus : ne pas prétendre qu'il restera qualifié sans transition coordonnée.

Depuis `D:\projets\industrial-predict`, rendu puis application du même plan approuvé :

```powershell
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py plan-invitations --config D:\integration\industrial-predict\development\config.json
# Après approbation distincte du plan/delta ACL et du créneau seulement :
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py migrate-invitations --config D:\integration\industrial-predict\development\config.json
```

Confirmation `MIGRATE-RBAC03 <empreinte du plan canonique affichée>`, dont les sources et le SHA SQL sont vérifiés avant exécution. Avant commit : cible/source exactes puis nouvelle révision, schéma/contraintes/index/ACL conformes et deux tables nouvelles vides. Après commit, inspection indépendante READ ONLY. Aucune commande upgrade head ou exécution d'un fichier de revue transformé.

Build **futur** dans un répertoire d'artefacts temporaire, même application/profil Angular :

```powershell
Push-Location D:\projets\industrial-predict\frontend
try {
    npm.cmd run build -- --configuration local-auth --output-path dist/industrial-predict-ui-local-auth-staged
    if ($LASTEXITCODE -ne 0) { throw 'ANGULAR_BUILD_FAILED' }
} finally { Pop-Location }
```

Exiger la réussite du build, `browser/index.html`, le marqueur `local-auth-profile.json` attendu et l'intégrité des assets ; comparer/manifester avant publication. Aucun nouveau frontend ou environnement n'est introduit. Après autorisation de publication, serveur arrêté et cibles revalidées, conserver l'ancien artefact et déplacer seulement les deux répertoires exacts :

```powershell
$distRoot = 'D:\projets\industrial-predict\frontend\dist\'
$activeBuild = $distRoot + 'industrial-predict-ui-local-auth'
$stagedBuild = $distRoot + 'industrial-predict-ui-local-auth-staged'
$previousBuild = $distRoot + 'industrial-predict-ui-local-auth-before-rbac03'
foreach ($candidate in @($activeBuild, $stagedBuild, $previousBuild)) {
    if ([System.IO.Path]::GetFullPath($candidate) -ne $candidate -or -not $candidate.StartsWith($distRoot, [System.StringComparison]::OrdinalIgnoreCase)) { throw 'UNSAFE_BUILD_PATH' }
    for ($ancestor = [System.IO.DirectoryInfo]::new($candidate); $null -ne $ancestor; $ancestor = $ancestor.Parent) {
        if ((Test-Path -LiteralPath $ancestor.FullName) -and ((Get-Item -LiteralPath $ancestor.FullName -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint)) { throw 'REPARSE_BUILD_ANCESTOR' }
    }
}
if (Test-Path -LiteralPath $previousBuild) { throw 'EXISTING_PREVIOUS_BUILD' }
foreach ($candidate in @($activeBuild, $stagedBuild)) {
    if (-not (Test-Path -LiteralPath $candidate -PathType Container)) { throw 'MISSING_BUILD' }
    if ((Get-Item -LiteralPath $candidate -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint) { throw 'REPARSE_BUILD' }
    if (@(Get-ChildItem -LiteralPath $candidate -Recurse -Force | Where-Object { $_.Attributes -band [System.IO.FileAttributes]::ReparsePoint }).Count) { throw 'REPARSE_BUILD_CONTENT' }
}
Move-Item -LiteralPath $activeBuild -Destination $previousBuild
Move-Item -LiteralPath $stagedBuild -Destination $activeBuild
```

Aucun déplacement exécuté ici. Au premier échec, arrêter et inspecter sans supprimer ni recommencer automatiquement. Une conservation d'artefact n'autorise pas à relancer un ancien backend attendant la révision précédente.

Délégation reader et raccordement du runtime/Gmail, **commande future uniquement** :

```powershell
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update --invitations-storage --invitations-enabled
```

Confirmation `SERVE-RBAC03 <empreinte du plan affichée>` avant chargement DPAPI et démarrage. Même compte Windows autorisé pour DPAPI, origine 4443, `bind_smtp_invitations`, garde de stockage sur chaque transaction, STARTTLS et vérification TLS inchangés. Aucun rôle autre que reader, aucun octroi automatique. Sans le flag enabled, la factory reste absente.

Après démarrage autorisé : HTTPS avec la CA DEV, GET `/`, `/utilisateurs`, `/invitation` et `/api/v1/auth/local/readiness`, puis readiness d'invitations active. Sans connexion automatique au compte administrateur. L'administrateur entreprise 2 disposant de memberships:manage effectue lui-même l'invitation dans Angular ; le destinataire contrôle sa boîte, s'inscrit si nécessaire puis s'identifie et accepte. Actualiser Utilisateurs et contrôler entreprise 2, reader, zéro permission, consommation unique et absence d'accès industriel anticipé. Ces créations et cet e-mail réel nécessitent une autorisation distincte ; Codex ne les remplace pas par des données de recette.

Retour arrière fonctionnel : factory fermée, schéma/preuves conservés et runtime compatible avec la nouvelle révision ; aucun downgrade/DROP ou retrait de compte/appartenance/ACL automatique. Commit incertain : arrêt, diagnostic READ ONLY, aucune relance de migration.

**Décision : autorisation d'activation complète encore bloquée par la qualification PostgreSQL réelle.** La revue SQL et les préconditions sources sont favorables, sans remplacer les essais réels. Seul le présent document a changé ; sources, plans/empreintes historiques, onze exclusions, configuration Gmail/DPAPI, build actif, serveur, PostgreSQL et Docker préservés. Aucun staging, commit ou push.

---

# Historique RBAC-03J — Inscription invitée et acceptation dans Angular

État courant au 24 novembre 2026 : parcours implémenté dans les sources, **aucune activation DEV**. Branche `feature/auth-b2b-identity-access`, HEAD `7e67e5f2d4e746049221c1951764f070503a774c`, index vide. Les anciennes procédures de provisionnement manuel de destinataire de RBAC-03I ci-dessous sont remplacées par l'inscription Angular décrite ici ; ne plus les utiliser pour cette recette. Codex ne crée aucun compte, invitation ou appartenance en DEV.

## Parcours disponibles dans le code

- **Administrateur :** page Utilisateurs existante, action affichée seulement avec capacité backend et `memberships:manage` dans l'entreprise courante. Formulaire d'adresse et sélecteur contenant exclusivement reader ; le backend fixe/vérifie aussi ce rôle. Liste persistée et états de remise/vérification conservés, révocation de pending autorisée et bouton d'actualisation des invitations/collaborateurs après acceptation. Pas de polling ni notification temps réel prétendue.
- **Destinataire avec compte :** `/invitation` hors du shell métier, identifiants publics d'invitation/entreprise seulement dans le lien. Adresse, mot de passe existant et code saisis séparément ; émission AUTH-MVP restreinte puis acceptation. Aucun login métier ni octroi implicite.
- **Destinataire sans compte :** même écran, bouton « Créer mon compte invité » uniquement avec capacité d'inscription explicite. Choix et confirmation d'un mot de passe 15–128 caractères, adresse correspondant exactement à l'invitation et code remis par e-mail obligatoires. Après traitement, mots de passe effacés du formulaire et adresse en lecture seule ; le destinataire s'identifie avec son credential pour accepter dans l'étape existante. Aucun rattachement ni session pendant la seule inscription.

L'adresse peut être saisie initialement pour ne pas publier le destinataire via une API de recherche ; elle ne peut pas détourner le rattachement, car FastAPI l'impose identique à l'adresse de l'invitation verrouillée. Ni domaine, ni rôle, ni booléen du navigateur ne vérifie une identité. Chargement et erreurs restent dans les écrans existants ; double soumission bloquée et aucun détail interne d'erreur affiché.

## API, preuve d'adresse et transactions

Nouveau `POST /api/v1/auth/invitations/register` : corps JSON exact `email`, `password`, `invitationId`, `companyId`, `token`. Même origine HTTPS, corps borné, champs additionnels/dupliqués interdits, aucune Authorization métier ou preuve empruntée, IP de requête réelle et limites AUTH-MVP partagées. Readiness ajoute `registrationAvailable` ; Angular conserve l'acceptation avec un ancien backend identity-only mais ferme l'inscription si ce champ manque.

`AuthMvpInvitationIdentity.register` vérifie la dépendance d'identité serveur, réserve les limites puis calcule Argon2id. Dans une transaction : configuration SQL existante, verrou de l'invitation exacte, état pending, entreprise/adresse, rôle reader, échéance, acceptation SMTP persistée, absence de preuve déjà réclamée et comparaison constante du code à son empreinte. L'autorité `DeliveredCodePossession` valide la correspondance identité/credential/adresse pour la création. Le mot de passe seul ou le code sans portée ne suffit pas.

Seuls `local_users`, `external_identities` et `local_credentials` sont insérés, liés par UUID/issuer/subject AUTH-MVP existants. Aucun credential antérieur n'est adopté ou réinitialisé. La réponse `{"registrationProcessed":true}` est identique pour un compte déjà présent et un compte nouvellement créé, après contrôle de l'invitation/code ; aucune API publique d'existence de compte. Le calcul Argon2id et les compteurs s'appliquent aux deux cas. Les refus restent génériques, sans refléter adresse, mot de passe ou code. Cela ne constitue pas une garantie de temps de réponse constant. Un doublon concurrent est arrêté par les contraintes uniques existantes et annule toute la transaction, sans retry automatique.

La preuve de possession à l'inscription est le contrôle du code issu de la remise confidentielle, dans la transaction créant le credential. Ce n'est pas un attribut permanent email_verified du compte. L'inscription ne marque pas `email_verified_at` et n'émet aucune attestation : elle ne consomme pas l'acceptation. Le même code reste requis avec le mot de passe lors de l'identification suivante ; celle-ci réclame une seule fois la date vérifiée et la preuve de cinq minutes liée à l'identité/invitation/entreprise. Des demandes répétées d'inscription ne créent pas plusieurs identités. Révocation/expiration avant identification empêchent l'acceptation, même si l'identité seule a déjà été créée.

L'acceptation conserve son verrouillage, contrôles d'auteur/entreprise/rôle/doublon, consommation unique et création atomique de l'appartenance reader **sans permission**. La preuve est consommée et sa session révoquée dans cette transaction. Un code ou une session restreinte ne donne aucun accès aux autres API. Échec avant commit = rollback ; commit incertain = refus non confirmé, inspection et aucune répétition automatique. Les transactions concurrentes PostgreSQL réelles restent à qualifier.

## Compléments SQL strictement préparés

Les modèles existants suffisent à l'inscription : **aucune table, colonne ou migration supplémentaire**. La même migration non exécutée `inv_0001_company_invitations` conserve ses deux tables additives. Seul le contrat opt-in et son delta d'ACL sont complétés ; les droits historiques par défaut ne changent pas :

```sql
GRANT INSERT (state) ON TABLE public.local_users TO ui47_app;
GRANT INSERT (user_id, issuer, subject) ON TABLE public.external_identities TO ui47_app;
GRANT INSERT (user_id, credential_id, external_identity_id, email, password_hash) ON TABLE public.local_credentials TO ui47_app;
```

USAGE uniquement sur les séquences d'ID de `local_users` et `external_identities`, en plus de celle d'appartenance déjà préparée. Le lanceur résout les trois séquences via `pg_get_serial_sequence`, vérifie public/propriétaire/provenance et absence de SELECT/UPDATE/grant option, avant puis après l'octroi. Aucun INSERT global, UPDATE d'identité/credential ou GRANT ALL ; aucun nouvel octroi de permission métier ni privilège de session.

**Nouvelle empreinte du rendu SQL de revue : `fc65d93d100d1cfeed97bb349b84e2aeca9eb1a418b3c64ecf824e72f088aa60`.** L'empreinte G/I précédente est historique et ne couvre pas ces nouveaux droits. Revue et autorisation distinctes indispensables. Le rendu se termine par ROLLBACK ; ne pas le convertir en COMMIT. Commandes `plan-invitations`/`migrate-invitations` existantes, confirmation `MIGRATE-RBAC03 <empreinte du plan canonique>` et contrôles atomiques/indépendants conservés. Aucune de ces opérations exécutée dans J.

## Branchement opérationnel explicite, désactivé par défaut

Le lanceur AUTH-MVP existant sait désormais composer la factory SMTP/identité/stockage ; aucun nouveau lanceur ou frontend :

```powershell
# À exécuter uniquement après qualification, approbation SQL, build et rechargement autorisés :
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update --invitations-storage --invitations-enabled
```

Le nouveau flag exige les deux flags de qualification précédents et la commande serve. Confirmation administrative interactive `SERVE-RBAC03 <empreinte du plan affichée>` **avant** chargement SMTP et démarrage. Les gardes de stockage relisent la révision, les contraintes et ACL sur la connexion de chaque opération. Factory fermée par défaut ; `--invitations-storage` seul ne délègue rien. Le mode explicite utilise uniquement `READER_CANDIDATE` et `load_smtp_config()` sous le même compte Windows ; origine attendue épinglée à 4443. Le fichier Gmail/DPAPI et son adaptateur STARTTLS ne sont pas modifiés, ni relus pendant cette mission. Le test technique réussi déclaré par l'utilisateur n'a pas été répété.

## Tests ciblés réalisés

**99 tests backend distincts réussis** : inscription invitée (16), admission restreinte existante (18), activation hors ligne/flags (6), schéma préparé (4), API d'invitation (18), magasin simulé (24), remise/preuve d'adresse (12), montage AUTH-MVP/RBAC-02 (1). Les cinq tests d'activation déjà compris dans le premier lot de 42 sont repassés dans le second lot de 60 sans être recomptés ; deux tests finaux ont été exécutés séparément.

Inscription : création Argon2id, refus invitation absente/expirée/révoquée/code réclamé, mauvaise entreprise/adresse/code, transport non confirmé, rôle non permis, mot de passe invalide, identité/autorité incomplète, rollback d'une insertion partielle, doublon sans changement de credential, fréquence partagée, réponse HTTP identique nouveau/existant et aucun accès métier. Le compte inscrit utilise ensuite le véritable émetteur AUTH-MVP dans le harness isolé. Usage unique, consommation et contrôles de rattachement sont couverts par les tests existants directement concernés.

**38 tests Angular réussis**, trois fichiers : formulaires/transport des invitations, identification/inscription et RBAC-02. Nouveau parcours : confirmation du mot de passe, état busy et double soumission, nettoyage, erreur assainie, adresse figée après traitement, absence d'acceptation automatique, capacité d'inscription explicite et seul rôle reader. Compilation de test seulement, aucun remplacement de `dist/...local-auth`.

```powershell
.\backend\.venv\Scripts\python.exe -B -m pytest tests/core/test_invitation_registration.py tests/core/test_invitation_identity_admission.py tests/core/test_invitation_activation.py tests/core/test_company_invitation_schema.py -q -p no:cacheprovider --tb=short
.\backend\.venv\Scripts\python.exe -B -m pytest tests/core/test_invitation_activation.py tests/core/test_company_invitation_api.py tests/core/test_company_invitation_store.py tests/core/test_invitation_email.py -q -p no:cacheprovider --tb=short
# Depuis frontend :
npm.cmd test -- --watch=false --include=src/app/features/auth/company-invitations.spec.ts --include=src/app/features/auth/invitation-identity.spec.ts --include=src/app/features/auth/company-users.spec.ts
```

Ces fixtures interdisent PostgreSQL et SMTP réels. Aucun résultat simulé n'est présenté comme qualification de verrous/commits concurrents réels, réception Gmail ou recette visuelle DEV. Aucun test complet redondant lancé.

## Recette DEV future et autorisations restantes

1. Qualifier réellement stockage/ACL/acceptations concurrentes sur une cible isolée existante expressément approuvée. Aucune création de base/environnement, aucun test destructif ou concurrent sur DEV.
2. Revoir et autoriser le nouveau plan SQL/delta ACL. Autoriser le build local-auth et le rechargement coordonné du seul serveur 4443 avec le flag explicite ; le runtime actuel attend la révision source. Pas de migration seule en supposant le service inchangé.
3. Administrateur entreprise 2 avec `memberships:manage` → Utilisateurs → adresse réellement contrôlée → reader → créer l'invitation. Vérifier liste réelle et absence de code/admin ou d'appartenance anticipée ; recevoir le code Gmail. Codex ne réalise pas ces actions de recette.
4. Compte absent : le destinataire ouvre le formulaire invité, choisit son mot de passe et confirme son adresse avec le code ; constater identité seule, aucune appartenance/session/permission. Il s'identifie ensuite avec ce mot de passe et ce code, puis accepte. Compte existant : utiliser directement ce dernier parcours ; aucune réinscription ou réinitialisation nécessaire.
5. Actualiser Utilisateurs : invitation acceptée, collaborateur reader entreprise 2, zéro permission, preuve consommée/session restreinte révoquée. Vérifier refus de rejeu, entreprise étrangère et accès métier anticipé. Aucun octroi automatique après rattachement. Les essais réels (invitation, envoi, inscription et acceptation) nécessitent autorisation distincte.

## Fichiers et protections

Créé : `tests/core/test_invitation_registration.py`. Modifiés dans J :

```text
backend/app/invitation_identity.py
backend/app/api/routes/company_invitations.py
backend/app/local_auth_runtime.py
backend/app/auth_mvp.py
backend/app/invitation_activation.py
infra/development/auth_mvp.py
frontend/src/app/features/auth/auth-mvp-invitation-flow.ts
frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.ts
frontend/src/app/features/auth/pages/company-users/company-users.component.html
frontend/src/app/features/auth/company-invitations.spec.ts
frontend/src/app/features/auth/invitation-identity.spec.ts
tests/core/test_invitation_activation.py
docs/rbac-03-invitations.md
```

PostgreSQL DEV, utilisateurs, permissions, sessions, SMTP réel, configuration privée, Docker, serveur et build actif inchangés. Onze exclusions et travail Git préexistant préservés ; aucun staging, commit ou push. **Arrêt avant toute activation ou création de données DEV.**

---

# Historique RBAC-03I — Première invitation réelle : plan d'exécution soumis à approbation

État au 24 novembre 2026 : Gmail configuré et message technique envoyé/reçu **selon la confirmation de l'utilisateur** ; essai non répété. Branche `feature/auth-b2b-identity-access`, HEAD `7e67e5f2d4e746049221c1951764f070503a774c`, index vide. Aucun défaut bloquant nouveau avéré nécessitant une modification de source ; les composants sont réutilisables. Les dépendances opérationnelles ci-dessous ne sont pas levées par les tests simulés.

## Prêt, manquant et preuves recueillies

| Point | Résultat courant |
| --- | --- |
| Gmail / identité Windows | Diagnostic **sans --send-one** exécuté : `SMTP_CONFIG_VALID; TRANSPORT_DISABLED; NO_NETWORK_CHECK`. Chargement réel ACL/DPAPI/paramètres réussi sans afficher les valeurs. Le serveur 4443 (PID 32220) appartient au même SID Windows que ce processus : le futur chargement devra rester sous ce compte. Aucun nouvel e-mail ni connexion Gmail. |
| PostgreSQL source | Lecture seule sur la connexion existante, base `industrial_predict_dev`, cluster `7697614558579179559`, rôle migrateur, révision `perm_0001_companies_update`. `transaction_read_only=on`, gardes sources `invitation_activation.before` réussies, deux tables nouvelles absentes. Aucun DDL/ACL exécuté. |
| Destinataire | **Manquant** : zéro credential local actif correctement lié sans appartenance à l'entreprise 2 ; zéro compte d'identité seule. Préparer un compte distinct, avec boîte réellement contrôlée et aucun rattachement/permission initial. Le succès Gmail technique ne certifie pas l'adresse de ce futur compte. |
| Qualification PostgreSQL | **Non réalisée**. Les tests du magasin interdisent les connexions réelles. Les supports OIDC/B2B relus ne fournissent pas de cible ni d'autorité d'exécution pour les invitations. Aucune variable de connexion PostgreSQL de tests/qualification correspondante présente dans ce processus. Aucune cible isolée existante et approuvée n'est identifiée ; cela ne prouve pas l'absence de tout serveur externe. |
| Runtime / Angular | Processus existant `auth_mvp.py serve ... --companies-update` conservé ; build local-auth inchangé. Le CLI ne fournit pas de factory invitations. Les fonctions `prepare_app`, `bind_smtp_invitations` et `load_smtp_config` permettent la composition explicite ci-dessous sans nouveau lanceur ni fournisseur. Les formulaires existants attendent les mêmes champs/états/API. Aucun build ni rechargement effectué. |

## 1. Destinataire : opération administrative ciblée à autoriser

Le `bootstrap` historique n'est **pas utilisable tel quel** : il exige des permissions et crée une appartenance ; son garde attend aussi la révision AUTH-MVP historique. Ne pas lui accorder artificiellement un droit, créer une entreprise ou retirer ensuite des octrois pour contourner cela.

Opération préparée : réutiliser `auth_mvp.engine(config,'migrator')`, `identity`, `confirm`, une transaction unique, ainsi que `normalize_email`, `hash_password` et le schéma des trois modèles AUTH-MVP. Saisir localement l'adresse du destinataire (la même pour l'invitation), puis son **mot de passe AUTH-MVP**, distinct du secret Gmail, par `getpass` avec confirmation et refus si terminal non interactif. Le titulaire contrôle son mot de passe ; ne pas le transmettre dans Codex. Calcul Argon2id via `hash_password`, qui impose 15–128 caractères ; aucune valeur brute persistée ou affichée.

Avant toute écriture future : vérifier l'identité DEV et la révision source ci-dessus, le schéma/ACL, l'absence d'un credential à cette adresse et d'une liaison locale au UUID neuf. Confirmation administrative propre à cette opération. Pas d'upsert, adoption, changement d'un compte existant ou e-mail supposé vérifié.

Delta SQL exact à préparer avec paramètres liés, **non exécuté ici** ; IDs issus des RETURNING, credential UUID généré par `uuid4()`, issuer fourni par `LOCAL_ISSUER` et empreinte fournie par `hash_password` :

```sql
INSERT INTO public.local_users (state) VALUES ('active') RETURNING id;
INSERT INTO public.external_identities (user_id, issuer, subject)
VALUES (:user_id, :local_issuer, :credential_uuid_as_text) RETURNING id;
INSERT INTO public.local_credentials
    (user_id, credential_id, external_identity_id, email, password_hash)
VALUES (:user_id, :credential_uuid, :external_identity_id, :normalized_email, :argon2id_hash);
```

Dans la même transaction, exiger exactement un compte/credential/lien concordants et zéro appartenance, permission et session pour cet utilisateur avant commit ; nouvelle inspection READ ONLY après commit. Aucun rôle initial, même reader, n'est créé : le rôle n'existera qu'après acceptation. Ce SQL paramétré n'est pas une commande psql autonome et ne doit pas être exécuté manuellement avec des valeurs en clair.

Invocation administrative préparée pour ce seul delta, **à ne lancer qu'après autorisation distincte**, avant la migration et sous le compte Windows approuvé. Elle ne crée aucun nouveau fichier ou lanceur ; elle réutilise le mécanisme de connexion/confirmation existant. Le SQL n'a pas été exécuté ni qualifié réellement dans cette mission :

```powershell
$recipientOperation = @'
import sys, getpass, warnings
from uuid import uuid4
sys.path[:0] = ['backend', 'infra/development']
import auth_mvp as launcher
from sqlalchemy import text
from app.local_auth import normalize_email, hash_password, LOCAL_ISSUER
from app.core.company_invitations import email
from app.invitation_activation import before
owner = None
try:
    launcher.policy.require(sys.stdin.isatty() and sys.stdout.isatty())
    address = email(normalize_email(input('Adresse du destinataire controlee localement : ')))
    cfg = launcher.manage.load_config(r'D:\integration\industrial-predict\development\config.json')
    launcher.confirm('PROVISION-INVITATION-RECIPIENT', {'operation':'identity-only',
        'recipient':address, 'database':cfg['database'], 'cluster':cfg['cluster_identifier']})
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        password = getpass.getpass('Mot de passe AUTH-MVP du destinataire : ')
        confirmation = getpass.getpass('Confirmer : ')
    launcher.policy.require(password == confirmation)
    digest = hash_password(password)
    password = confirmation = None
    credential = uuid4()
    owner = launcher.engine(cfg, 'migrator')
    def verify(c, uid):
        params = {'uid':uid, 'credential':credential, 'address':address, 'issuer':LOCAL_ISSUER,
                  'subject':str(credential), 'digest':digest}
        linked = c.execute(text("SELECT count(*) FROM public.local_users u JOIN public.local_credentials l ON l.user_id=u.id JOIN public.external_identities x ON x.id=l.external_identity_id AND x.user_id=u.id WHERE u.id=:uid AND u.state='active' AND l.email=:address AND l.credential_id=:credential AND l.password_hash=:digest AND x.issuer=:issuer AND x.subject=:subject"), params).scalar_one()
        launcher.policy.require(linked == 1)
        for sql in ("SELECT count(*) FROM public.company_memberships WHERE user_id=:uid",
                    "SELECT count(*) FROM public.application_sessions WHERE user_id=:uid",
                    "SELECT count(*) FROM public.membership_permissions p JOIN public.company_memberships m ON m.id=p.membership_id WHERE m.user_id=:uid"):
            launcher.policy.require(c.execute(text(sql), {'uid':uid}).scalar_one() == 0)
    with owner.begin() as c:
        c.exec_driver_sql("SET LOCAL lock_timeout='5s'")
        c.exec_driver_sql("SET LOCAL statement_timeout='15s'")
        c.exec_driver_sql('SET LOCAL search_path TO public,pg_catalog')
        launcher.identity(c, cfg, 'migrator', revision='perm_0001_companies_update')
        before(c)
        launcher.policy.require(c.execute(text('SELECT count(*) FROM public.local_credentials WHERE email=:address'), {'address':address}).scalar_one() == 0)
        launcher.policy.require(c.execute(text('SELECT count(*) FROM public.external_identities WHERE issuer=:issuer AND subject=:subject'), {'issuer':LOCAL_ISSUER, 'subject':str(credential)}).scalar_one() == 0)
        uid = c.execute(text("INSERT INTO public.local_users (state) VALUES ('active') RETURNING id")).scalar_one()
        identity = c.execute(text('INSERT INTO public.external_identities (user_id,issuer,subject) VALUES (:uid,:issuer,:subject) RETURNING id'), {'uid':uid,'issuer':LOCAL_ISSUER,'subject':str(credential)}).scalar_one()
        c.execute(text('INSERT INTO public.local_credentials (user_id,credential_id,external_identity_id,email,password_hash) VALUES (:uid,:credential,:identity,:address,:digest)'), {'uid':uid,'credential':credential,'identity':identity,'address':address,'digest':digest})
        verify(c, uid)
    with owner.connect() as c:
        c.exec_driver_sql('SET TRANSACTION READ ONLY')
        launcher.identity(c, cfg, 'migrator', revision='perm_0001_companies_update')
        verify(c, uid)
    print('RECIPIENT_COMMITTED_AND_VERIFIED; user_id=' + str(uid))
except (Exception, KeyboardInterrupt):
    print('RECIPIENT_REFUSED_OR_UNCONFIRMED; STOP_NO_RETRY')
    raise SystemExit(1) from None
finally:
    if owner is not None:
        owner.dispose()
'@
.\backend\.venv\Scripts\python.exe -B -c $recipientOperation
```

Réversibilité : erreur avant commit = rollback ; après commit, une annulation ciblée demande autorisation distincte pour suspendre **ce seul compte créé** et révoquer ses éventuelles sessions via les mécanismes existants. Ne pas supprimer automatiquement une identité ou ses preuves après invitation. Toute erreur ou commit incertain entraîne arrêt et inspection, sans retry.

## 2. Qualification PostgreSQL minimale encore nécessaire

Autoriser et désigner **une cible isolée déjà existante**, avec identité/base/rôles explicites et absence de consommateurs, sans création d'environnement. Les sources de tests actuelles ne fournissent pas ce raccordement réel ; elles ne doivent pas être réétiquetées en qualification. Si aucune cible existante n'est disponible, ce point reste bloquant : ne pas utiliser DEV comme substitut ni autoriser sa concurrence par défaut.

Sur cette seule cible, appliquer le même schéma/delta ACL avec les mécanismes existants puis exercer l'adaptateur réel : création/lecture et portée entreprise, expiration, révocation, preuve d'adresse liée au credential, consommation unique, appartenance et consommation dans un même commit. Avec deux connexions indépendantes, deux acceptations simultanées doivent produire exactement une appartenance/consommation et aucun octroi ; l'autre refuse. Injecter une erreur avant commit pour vérifier l'absence de demi-appartenance, puis inspection indépendante. Fixtures synthétiques confinées au périmètre approuvé ; aucune donnée DEV. Ces contrôles **restent à exécuter**, aucune réussite PostgreSQL réelle annoncée.

## 3. Activation SQL exacte, après qualification et approbation

Une seule révision préparée : `perm_0001_companies_update` → `inv_0001_company_invitations`. Deux tables additives `company_invitations` et `invitation_identity_proofs` ; contraintes de FK/états/temps/empreintes et unicité de preuve par invitation, index unique pending `(company_id,email)`. Modèles G, magasin PostgreSQL, attestation cinq minutes et API cohérents ; les permissions vides à l'acceptation sont conservées. Pas de nouvelle table de credentials ou sessions.

Plan rendu hors ligne et contrôlé : **SHA-256 `785203e2f6d4b5338464cd767dd41a818212ef2299e1033979a80aa391af70a2`**, exactement deux CREATE TABLE, revue terminée par ROLLBACK. Delta de droits exact, sans option de délégation :

```sql
GRANT SELECT (id, company_id, email, author_id, requested_role, secret_digest, created_at, expires_at, state, accepted_at, accepted_by, membership_id, delivery_state, delivery_requested_at, transport_accepted_at, delivery_channel_id, email_verified_at) ON TABLE public.company_invitations TO ui47_app;
GRANT INSERT (id, company_id, email, author_id, requested_role, secret_digest, created_at, expires_at, state, accepted_at, accepted_by, membership_id, delivery_state, delivery_requested_at, transport_accepted_at, delivery_channel_id, email_verified_at) ON TABLE public.company_invitations TO ui47_app;
GRANT UPDATE (state, accepted_at, accepted_by, membership_id, delivery_state, delivery_requested_at, transport_accepted_at, delivery_channel_id, email_verified_at) ON TABLE public.company_invitations TO ui47_app;
GRANT SELECT (session_digest, invitation_id, company_id, user_id, credential_id, email, created_at, expires_at, used_at, email_verified_at) ON TABLE public.invitation_identity_proofs TO ui47_app;
GRANT INSERT (session_digest, invitation_id, company_id, user_id, credential_id, email, created_at, expires_at, used_at, email_verified_at) ON TABLE public.invitation_identity_proofs TO ui47_app;
GRANT UPDATE (used_at) ON TABLE public.invitation_identity_proofs TO ui47_app;
GRANT INSERT (user_id, company_id, state, role) ON TABLE public.company_memberships TO ui47_app;
GRANT USAGE ON SEQUENCE public.company_memberships_id_seq TO ui47_app;
```

La dernière cible est celle constatée en lecture seule ; le lanceur la résout et vérifie propriétaire/public/provenance/absence de droits excessifs dans son bloc DO, avant le GRANT. Ne pas remplacer ce garde par la ligne isolée ci-dessus. Aucun INSERT de permission, UPDATE global, GRANT ALL ou changement des ACL des sessions préexistantes.

Commandes existantes depuis `D:\projets\industrial-predict`, **préparées et non exécutées** :

```powershell
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py plan-invitations --config D:\integration\industrial-predict\development\config.json
# Après approbation SQL et créneau de transition uniquement :
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py migrate-invitations --config D:\integration\industrial-predict\development\config.json
```

Confirmation interactive exacte : `MIGRATE-RBAC03 <empreinte du plan canonique affichée>`, différente de la seule empreinte SQL. Identité source/TLS/schema/ACL/empreintes sources recontrôlés ; Alembic et GRANT dans la même transaction. Avant commit : révision cible, contraintes/index/ACL exacts et nouvelles tables vides ; après commit : connexion indépendante READ ONLY. Tout échec/commit incertain = arrêt, pas de nouvelle tentative. Jamais remplacer ROLLBACK par COMMIT.

Retour arrière fonctionnel : fermer la factory invitations, conserver les tables/preuves et un runtime storage compatible avec la nouvelle révision. Aucun downgrade, DROP ou suppression d'appartenance automatique. Le serveur actuel attend l'ancienne révision : coordonner migration et rechargement autorisé, sans laisser croire que le processus actuel restera qualifié après le seul changement SQL.

## 4. Raccordement Gmail et délégation reader, sans nouveau lanceur

Ne pas relancer le test technique, recréer le fichier DPAPI ou demander le secret. La composition serveur suivante réutilise uniquement les fonctions existantes. Elle est une **procédure de service préparée**, non exécutée ni qualifiée ici contre le stockage réel. Elle doit être lancée sous le même compte Windows, après migration et autorisation de remplacement du seul processus 4443 ; elle ne l'arrête pas elle-même.

```powershell
$rbacRuntime = @'
import sys
sys.path[:0] = ['backend', 'infra/development']
import auth_mvp as launcher
from app import invitation_activation as activation
from app.api.routes.company_invitations import bind_smtp_invitations
from app.smtp_private import load_smtp_config
import uvicorn
cfg = launcher.manage.load_config(r'D:\integration\industrial-predict\development\config.json')
launcher.confirm('SERVE-RBAC03', {'operation':'serve-reader-invitations',
    'revision':activation.REVISION, 'origin':'https://127.0.0.1:4443'})
def factory(runtime, login):
    def storage_guard(db):
        launcher.identity(db, cfg, 'app', revision=activation.REVISION)
        activation.after(db)
    return bind_smtp_invitations(runtime, login, storage_guard=storage_guard,
        smtp_config=load_smtp_config(), expected_origin='https://127.0.0.1:4443', enabled=True)
launcher.manage.free_port(4443)
app, settings = launcher.prepare_app(cfg, companies_update=True,
    invitations_storage=True, invitation_factory=factory)
try:
    uvicorn.run(app, host='127.0.0.1', port=4443, log_level='warning', access_log=False,
        ssl_certfile=settings['certificate_file'], ssl_keyfile=settings['private_key_file'])
finally:
    app.state.sql_runtime.dispose()
'@
.\backend\.venv\Scripts\python.exe -B -c $rbacRuntime
```

Cette composition charge le secret seulement après confirmation et qualification du stockage, sans le journaliser ; ne pas activer de debug/capture des variables locales. La factory existante sélectionne exclusivement `READER_CANDIDATE`, avec `memberships:manage` et entreprise de l'auteur à chaque opération. Autres rôles non délégables ; permissions de l'appartenance créée vides. Le simple CLI `--invitations-storage` reste storage-only et n'est pas une activation complète. Prévoir auparavant un build local-auth à jour et son installation contrôlée, séparément autorisés ; aucun build lancé ici.

## 5. Recette Angular finale et décision

Après ces autorisations : administrateur entreprise 2 connecté → Utilisateurs → invitation de l'adresse retenue au rôle reader → invitation pending sans appartenance créée → message Gmail accepté puis code reçu par le titulaire → `/invitation` avec identifiants publics, adresse/mot de passe/code saisis séparément → authentification restreinte et vérification d'adresse → acceptation atomique → actualisation Utilisateurs → collaborateur reader de l'entreprise 2 avec **zéro permission**. Contrôler la consommation unique et l'absence de session métier anticipée ; sans octroi explicite, l'accès industriel reste refusé. Pas de code dans la liste, l'URL ou le rapport. En cas de remise non confirmée, arrêter sans renvoi automatique.

**Autorisations minimales restantes, dans l'ordre :** cible PostgreSQL isolée existante et qualification réelle ; provisionnement ciblé du destinataire sans appartenance/droits par l'invocation préparée ci-dessus ; transaction migration/ACL ; build local-auth et transition du seul serveur avec factory reader ; enfin première invitation, son e-mail et son acceptation. Le provisionnement d'identité seule n'a pas d'action CLI dédiée ; cette invocation administrative explicite conserve les règles historiques, sans nouveau système d'authentification. Aucun compte ou permission ne doit être ajouté par le bootstrap historique pour contourner ce point. Les deux programmes documentés doivent être revus dans ce périmètre avant leur exécution autorisée ; leur vérification syntaxique seule ne qualifie pas PostgreSQL.

Les deux programmes documentés ont été compilés hors ligne pour vérifier leur syntaxe Python, sans exécution. Cela ne constitue pas un test de leurs transactions réelles. Les résultats ciblés antérieurs sont réutilisés ; aucune suite de tests ni build redondant.

**Arrêt : Gmail prêt pour raccordement, plan SQL revu ; destinataire et qualification PostgreSQL restent bloquants.** La disponibilité SMTP ne suffit pas à autoriser la recette complète. Seul ce document a changé, onze exclusions, secrets privés, sources, build et serveur préservés ; aucun staging, commit ou push.

---

# Historique RBAC-03 SMTP-02 — STARTTLS et configuration Gmail privée

État courant au 24 novembre 2026 : adaptateur et chargeur implémentés, **aucune connexion Gmail ni émission réelle**. La configuration contenant les identifiants reste à saisir par l'utilisateur dans sa propre console. Aucun secret réel lu, demandé dans Codex ou enregistré par cette mission. Les sections SMTP-01 et H ci-dessous sont historiques pour les composants désormais ajoutés.

## Transport et paramètres

Le même `SmtpInvitationDelivery` conserve TLS implicite `SMTP_SSL` sur 465 et prend en charge `SMTP` + STARTTLS obligatoire sur 587. Le port sélectionne explicitement ces deux modes ; tout autre port est refusé. Sur 587 : EHLO réussi, extension STARTTLS exigée, négociation TLS avec certificat/nom d'hôte vérifiés, nouvel EHLO réussi, puis seulement login et envoi. Aucun fallback en clair ni retry. Le mode 465 conserve le connecteur et le contexte TLS existants.

Les six paramètres de `SmtpInvitationConfig` sont conservés : `host`, `port`, `sender`, `username`, `password`, `application_origin`. Pour Gmail : `smtp.gmail.com`, `587`, expéditeur et username égaux à l'adresse Gmail saisie localement, mot de passe d'application (sans les espaces visuels de groupement), origine `https://127.0.0.1:4443`. Aucun champ de configuration ne peut activer le transport. `enabled=False` reste le défaut. `validate_config()` contrôle hors ligne ; `qualify()` exige aussi une activation explicite.

## Configuration locale — intervention humaine uniquement

Fichier prévu et chargé explicitement : `D:\integration\industrial-predict\development\smtp-gmail\smtp.json`, hors du dépôt. Aucun fichier privé créé durant SMTP-02. L'adresse et les paramètres non secrets seront enregistrés dans ce fichier privé ; le champ `password` contient uniquement le blob hexadécimal DPAPI Windows produit par `ConvertFrom-SecureString`, pas le secret brut. `load_smtp_config()` déchiffre uniquement pour le compte Windows courant, puis construit l'objet en mémoire. Les valeurs sensibles ne sont jamais affichées. Le secret Python déchiffré n'est pas garanti effaçable physiquement ; limiter le processus et sa durée au besoin prévu.

Le script de saisie refuse un fichier préexistant, les répertoires reparse/jonctions et une ACL de répertoire inadéquate. Il crée un répertoire dédié dont l'héritage est coupé et l'accès limité au seul SID utilisateur courant ; fichier également protégé et revérifié. Aucune ACL métier ou PostgreSQL n'est concernée. Le chargeur refuse fichier/ancêtres reparse, propriétaire différent, héritage actif ou autorisation d'un autre SID sur le fichier ou son répertoire immédiat ; il refuse aussi fichier absent, trop volumineux, champs absents/supplémentaires/dupliqués, JSON invalide et déchiffrement DPAPI impossible. Aucun chemin arbitraire ni découverte d'identifiants navigateur. DPAPI lie le secret à l'utilisateur/machine Windows ; ce fichier n'est pas une configuration portable.

**À exécuter soi-même dans une console PowerShell locale, sans transcription ni débogage, depuis le dépôt :**

```powershell
& .\infra\development\configure_smtp_gmail.ps1
```

Le script demande l'adresse Gmail par `Read-Host`, puis le mot de passe d'application avec `Read-Host -AsSecureString`, sans écho. Aucun secret ne figure dans la commande, les arguments, l'historique ou les variables d'environnement. Ne pas copier ces réponses dans Codex. Si une politique PowerShell bloque le script, arrêter et signaler le blocage sans changer automatiquement la politique d'exécution. En cas d'échec après création partielle, inspecter localement : le script ne remplace pas ni ne supprime automatiquement le fichier.

Après saisie, lancer ce contrôle **sans réseau**, qui charge réellement la configuration et vérifie ACL, DPAPI et paramètres sans activer le transport :

```powershell
.\backend\.venv\Scripts\python.exe -B .\infra\development\smtp_diagnostic.py
```

Résultat attendu : `SMTP_CONFIG_VALID; TRANSPORT_DISABLED; NO_NETWORK_CHECK`. La configuration Gmail réelle n'a pas été chargée pendant cette mission, puisqu'elle n'existe pas encore. Le chargement a été exercé avec un fichier temporaire synthétique seulement.

## Diagnostic d'envoi préparé, non exécuté

Après autorisation humaine distincte pour un message technique vers une boîte contrôlée :

```powershell
.\backend\.venv\Scripts\python.exe -B .\infra\development\smtp_diagnostic.py --send-one
```

Le diagnostic exige stdin/stdout interactifs, demande localement une seule adresse destinataire et la confirmation exacte `SEND-ONE-SMTP-TEST` **avant de charger les identifiants**. Sans cette confirmation, aucun envoi. Il réutilise l'adaptateur existant et son unique méthode de transmission ; sujet/corps techniques fixes, sans jeton, lien ou objet d'invitation. Il n'importe aucun lanceur PostgreSQL, ne crée aucun compte, invitation, appartenance ou session. Il n'active pas les invitations du serveur 4443.

Succès : `SMTP_TRANSPORT_ACCEPTED; RECEPTION_NON_VERIFIEE`. L'utilisateur doit confirmer séparément la réception en boîte. Échec/confirmation refusée/résultat incertain : sortie constante `SMTP_OPERATION_REFUSED_OR_UNCONFIRMED; NO_AUTOMATIC_RETRY` et code retour 1 ; ne pas relancer automatiquement. Un message peut avoir été accepté avant une coupure, donc ne pas annoncer une absence d'émission certaine.

Autorisation proposée pour la prochaine opération, après configuration et contrôle hors ligne réussis : « J'autorise un seul e-mail technique Gmail SMTP DEV via smtp.gmail.com:587 avec STARTTLS, vers la boîte contrôlée saisie localement, sans invitation ni modification de compte et sans nouvelle tentative automatique. » **Cette autorisation n'est pas déduite de SMTP-02.**

## Vérifications réalisées et fichiers

- **25 tests SMTP/configuration distincts réussis** (lot de 24, puis refus de confirmation ajouté et exécuté séparément) : modes 465 et 587, ordre TLS/login, refus STARTTLS absent et certificat invalide, configuration invalide/incomplète, absence de sorties sensibles, transport désactivé, refus des reparse, contrôle privé, confirmation interactive et absence de retry après erreur d'envoi.
- Le test Windows utilise réellement DPAPI et les DACL avec un credential synthétique dans le répertoire temporaire pytest : chiffrement/déchiffrement et chargement réussis, puis ajout d'un accès Everyone sur ce seul fichier temporaire et refus par le chargeur. Aucun fichier privé DEV concerné. Le chemin des modules PowerShell 7 est isolé lors des appels Windows PowerShell 5.1 pour éviter un chargement incompatible ; aucune configuration système modifiée.
- **12 tests existants d'invitation/e-mail réussis** après adaptation : aucun affaiblissement du protocole. SMTP et transactions applicatives simulés uniquement. L'essai initial de ces tests dans le sandbox a été interrompu car son harness y restait bloqué ; le lot ciblé hors sandbox a réussi.
- Analyse syntaxique PowerShell du script réussie, sans exécuter la procédure de saisie. Le test de DACL a été corrigé pour modifier la DACL du fichier synthétique avec l'API dédiée, sans demander SeSecurityPrivilege.
- Aucun test réseau, Gmail, PostgreSQL ou nouvelle qualification de réception. Aucun build Angular nécessaire.

```powershell
.\backend\.venv\Scripts\python.exe -B -m pytest tests/core/test_smtp_configuration.py -q -p no:cacheprovider --tb=short
.\backend\.venv\Scripts\python.exe -B -m pytest tests/core/test_invitation_email.py -q -p no:cacheprovider --tb=short
```

Modifié : `backend/app/invitation_smtp.py`. Créés : `backend/app/smtp_private.py`, `infra/development/configure_smtp_gmail.ps1`, `infra/development/smtp_diagnostic.py`, `tests/core/test_smtp_configuration.py`. Seul document mis à jour : le présent rapport. Le runtime reste sans factory activée ; la configuration SMTP et ce diagnostic ne lèvent pas les autres préconditions RBAC-03H (destinataire, stockage, activation).

**Point d'arrêt : techniquement configurable, prêt pour saisie privée et contrôle hors ligne ; Gmail réel non qualifié.** Aucun e-mail réel, PostgreSQL, Docker, migration, redémarrage, remplacement du build, octroi métier, staging, commit ou push. Onze fichiers protégés et modifications préexistantes conservés.

---

# Historique RBAC-03 SMTP-01 — Préparation Gmail DEV, raccordement bloqué

État au 24 novembre 2026 : aucune connexion Gmail, authentification SMTP ou émission effectuée ; aucun secret demandé, lu ou enregistré. Seul ce document a été modifié. Le compte Gmail et son mot de passe d'application restent sous le contrôle de l'utilisateur. Le nom « Industrial Predict AI DEV » désigne le mot de passe dans Google, pas une valeur à configurer dans le transport.

## Paramètres attendus et incompatibilité précise

`SmtpInvitationConfig` attend exactement les six champs suivants, fournis en mémoire, sans chargeur privé existant :

| Champ actuel | Valeur ou provenance pour le mode demandé |
| --- | --- |
| host | `smtp.gmail.com` |
| port | `587` |
| sender | Adresse Gmail authentifiée, saisie localement |
| username | Même adresse Gmail |
| password | Mot de passe d'application Google, jamais le mot de passe principal ni le nom attribué à ce mot de passe |
| application_origin | `https://127.0.0.1:4443` |

**Le transport existant n'est pas compatible avec ce mode en l'état.** Il construit `smtplib.SMTP_SSL`, TLS implicite, et n'appelle jamais `starttls`. Choisir simplement 587 ne le transforme pas en STARTTLS. Aucun champ actuel ne sélectionne le mode TLS. Aucun chargeur SMTP privé, mode Gmail ou commande d'essai technique sans invitation n'est installé. `bind_smtp_invitations` reçoit seulement un objet déjà construit et qualifié.

L'exigence de ne mettre à jour que la documentation a été respectée : aucune adaptation du code n'a été faite et aucune configuration inutilisable n'a été enregistrée. Ne pas substituer 465 au port demandé, injecter un connecteur bricolé ou fabriquer une invitation pour tester le transport.

## Vérifications locales sans envoi

- Client Python existant disponible : `smtplib.SMTP`, `SMTP_SSL` et méthode `SMTP.starttls` ; aucune dépendance supplémentaire nécessaire.
- Contexte TLS par défaut : `CERT_REQUIRED` et vérification du nom d'hôte activés. L'adaptateur refuse un contexte non vérifiant ; debug SMTP explicitement à zéro, repr de configuration désactivé et erreurs remplacées par un message constant sans chaîne du pilote.
- Transport `enabled=False` par défaut ; qualification refusée dans cet état. Aucun runtime ou flag activé.
- Chargement réel des paramètres Gmail : **non vérifiable**, faute de chargeur et de fichier existants. STARTTLS obligatoire : **non implémenté**, donc non qualifié. Les seules vérifications ci-dessus sont hors ligne ; elles ne prouvent ni TLS Gmail, ni authentification ni remise.
- Le répertoire privé existant `D:\integration\industrial-predict\development` est présent, hors du dépôt. Aucun fichier `smtp-gmail.dev.json` présent, aucun fichier privé créé ou modifié. Aucune ACL privée n'a été changée.

## Saisie locale sécurisée — préparation uniquement

Ne jamais saisir le secret dans Codex, un argument de commande, une variable d'environnement ou une commande PowerShell littérale. Depuis une fenêtre PowerShell locale indépendante, sans transcription ni débogage, la saisie suivante masque le secret et ne l'enregistre pas dans l'historique :

```powershell
$gmailAddress = Read-Host 'Adresse du compte Gmail DEV'
$gmailAppPassword = Read-Host "Mot de passe d'application Google" -AsSecureString
$gmailCredential = [System.Management.Automation.PSCredential]::new($gmailAddress, $gmailAppPassword)
# Ne pas afficher ces variables et ne pas convertir le secret en texte à l'écran.
```

Cette saisie ne raccorde pas l'application. Fermer cette fenêtre si la configuration n'est pas poursuivie ; ne pas conserver inutilement le secret en mémoire. Pour une persistance future, privilégier un credential Windows DPAPI exporté par `Export-Clixml`, chiffré pour le seul compte Windows local, dans un sous-répertoire dédié `D:\integration\industrial-predict\development\smtp-gmail`. Avant création : vérifier le chemin absolu, l'absence de lien/jonction, l'emplacement hors Git et une DACL protégée n'accordant l'accès qu'au SID de l'utilisateur local ; vérifier ensuite les droits du fichier. Refuser un emplacement ou fichier préexistant inattendu. Ne pas exporter le mot de passe en JSON en clair.

**Aucun tel fichier n'a été créé ici et aucun chargeur DPAPI n'est actuellement implémenté.** Le choix du stockage et son chargement doivent être raccordés ensemble, plutôt que prétendre que ce credential serait déjà consommable par `SmtpInvitationConfig`. Le chargeur devra refuser les fichiers reparse, les ACL trop larges et les champs inattendus, imposer sender=username, conserver le transport désactivé et éviter toute sortie des valeurs privées.

## Adaptation minimale et essai distinctement autorisé

Prérequis de code à autoriser : étendre le même adaptateur, sans second transport, avec connexion `SMTP` puis EHLO, STARTTLS obligatoire avec le contexte TLS vérifiant, nouvel EHLO et seulement ensuite authentification. Absence de STARTTLS ou erreur de certificat = arrêt sans login, sans fallback en clair. Ajouter le chargement privé sécurisé et une opération technique d'envoi unique réutilisant cet adaptateur, sans `DeliveryProposal` fictif ni création d'invitation. Tests simulés requis pour l'ordre STARTTLS/login, les refus TLS et l'absence de fuite. Aucune de ces adaptations n'a été exécutée dans cette mission documentaire.

Après ces prérequis, préparer localement une seule destination contrôlée, un sujet et un corps techniques sans code d'invitation, utilisateur ou jeton. Revoir le destinataire et le contenu sans le mot de passe ; garder l'envoi désactivé jusqu'à cette autorisation explicite :

> J'autorise une seule opération d'essai Gmail SMTP DEV sur smtp.gmail.com:587 avec STARTTLS obligatoire, vers la boîte contrôlée sélectionnée localement, pour un unique message technique sans invitation. Aucun compte, appartenance, permission ou session ne doit être créé ou modifié. Aucun nouvel essai automatique en cas d'échec ou de résultat incertain.

L'opération future devra confirmer localement le destinataire, charger le credential sans affichage, vérifier TLS avant login, envoyer une seule fois et rapporter uniquement le statut SMTP assaini. L'utilisateur confirmera séparément la réception en boîte ; l'acceptation SMTP seule ne la prouve pas. Ne jamais journaliser le mot de passe, le dialogue AUTH ou le message. Aucun redémarrage du serveur 4443 n'est nécessaire pour cet essai technique indépendant.

**Point d'arrêt : Gmail non raccordé et non qualifié.** Les blocages sont STARTTLS absent, chargeur privé absent et opération d'essai sans invitation absente. PostgreSQL, Docker, build actif, onze exclusions et index Git préservés. Aucun envoi, staging, commit ou push.

---

# RBAC-03H — Préactivation opérationnelle

Vérifications du 24 novembre 2026, limitées à l'environnement existant. Branche et HEAD attendus conservés, index vide. Aucune invitation, session ou donnée créée, aucun envoi, migration, octroi, build ou redémarrage. Cette section constitue le dernier état opérationnel ; G et les rapports historiques ci-dessous décrivent les composants préparés.

### Préconditions réelles

| Élément | Constat vérifié |
| --- | --- |
| PostgreSQL DEV | Disponible sur la connexion existante 127.0.0.1:5434, base `industrial_predict_dev`, cluster `7697614558579179559`, rôle `ui47_migrator`, TLS vérifié ; transaction `READ ONLY` confirmée. Révision `perm_0001_companies_update`. |
| Schéma et ACL sources | Gardes existantes `invitation_activation.before`, AUTH-MVP et AUTH-PERM réussies. Contrôle indépendant avec `ui47_app` : identité, schéma, droits et postconditions AUTH-PERM conformes. Deux tables d'invitations absentes : stockage non activé. Aucun droit USAGE/SELECT/UPDATE applicatif sur la séquence des appartenances ; seul USAGE sera requis par le plan approuvé. |
| Administration entreprise 2 | Une appartenance administrative active avec `memberships:manage`, compte actif. Aucun changement de permission nécessaire pour cet initiateur. Aucun login ni contenu de session consulté. |
| SMTP | Aucun paramètre SMTP/mail dans le profil professionnel inspecté, aucun fichier SMTP/mail dans son répertoire privé et aucune variable SMTP_/MAIL_ dans le processus d'inspection. Le profil local-auth est fermé à ses seuls champs d'authentification/TLS. Aucun chargeur SMTP ni factory SMTP n'est branché par le CLI actuel. Aucun transport opérationnel identifié ou qualifié pour ce runtime ; les configurations d'autres applications n'ont pas été inventoriées. Aucun contact SMTP. |
| Destinataire | Un seul compte local actif avec lien credential/identité AUTH-MVP exact ; zéro compte ainsi lié sans appartenance à l'entreprise 2. Aucun destinataire admissible disponible. Aucune adresse personnelle affichée ni fiabilité de boîte supposée. |
| Serveur 4443 | PID `32220`, commande existante : Python312, `auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update`. HTTPS vérifié avec la CA existante `development/tls/dev-ca.crt` ; `/` et `/utilisateurs` répondent 200 avec l'index exact du build `frontend/dist/industrial-predict-ui-local-auth/browser` (136 fichiers, marqueurs RBAC-02 présents). `/api/v1/auth/local/readiness` : 200, ready/local-auth. Readiness invitations : 404, non chargées dans ce processus. |

La tentative initiale de confiance dans le seul certificat serveur échouait sur l'issuer ; l'utilisation de la CA DEV existante résout le contrôle, sans modification de certificat. Le 503 de `/api/v1/auth/readiness` concerne l'ancien chemin Google explicitement désactivé ; ce n'est pas la readiness locale. Aucune régression AUTH-MVP n'en est déduite.

### Plan SQL et raccordement : conformes en préparation, non activés

Rendu hors ligne contrôlé : exactement deux CREATE TABLE, contraintes et index des modèles G, ACL par colonnes sur les tables nouvelles, INSERT d'appartenance limité à `(user_id, company_id, state, role)` et USAGE de sa seule séquence vérifiée. Aucun GRANT ALL ni nouvel UPDATE global. Empreinte inchangée depuis G : `785203e2f6d4b5338464cd767dd41a818212ef2299e1033979a80aa391af70a2`. Revue terminée par ROLLBACK ; ne jamais transformer ce fichier en script COMMIT.

Chemin persistant existant, **non exécuté**, depuis le dépôt :

```powershell
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py plan-invitations --config D:\integration\industrial-predict\development\config.json
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py migrate-invitations --config D:\integration\industrial-predict\development\config.json
```

La seconde commande nécessite une autorisation distincte et la confirmation interactive exacte `MIGRATE-RBAC03 <empreinte du plan canonique affichée>`. Les gardes vérifient identité/révision source/schéma/ACL avant Alembic, puis révision cible, contraintes/index/ACL et tables nouvelles vides avant commit ; inspection indépendante READ ONLY après commit. Les résultats présents valident les préconditions sources et la cohérence statique, **pas l'exécution de la migration ni les transactions concurrentes PostgreSQL**. Pas de nouvelle suite de tests redondante lancée.

L'adaptateur et `bind_smtp_invitations` sont raccordables par `prepare_app(..., companies_update=True, invitations_storage=True, invitation_factory=...)`. Le CLI `serve --companies-update --invitations-storage` ne fait que qualifier le stockage : sa factory reste absente. Il manque donc le branchement minimal explicite du chargement SMTP privé, de la garde de stockage et de cette factory ; aucun simple flag existant ne permet aujourd'hui la première invitation réelle. Ne pas annoncer cette commande comme une activation complète. La politique générale reste fermée ; seul `reader` pourra être activé dans le binding qualifié, jamais company_admin ou plateforme, sans permissions implicites.

Retour arrière fonctionnel après activation autorisée : fermer la factory et conserver le mode stockage compatible avec la nouvelle révision, les invitations et preuves. Aucun downgrade/DROP, retrait d'appartenance ou changement ACL automatique. Une migration sans transition coordonnée du runtime ferait échouer ses attentes de révision ; prévoir le même créneau. En cas d'erreur ou commit incertain, arrêter sans nouvelle tentative et inspecter en lecture seule.

### Dépendances et autorisations minimales restantes

1. Fournir puis qualifier une configuration SMTP professionnelle privée et une boîte destinataire contrôlée, avec TLS vérifié, remise confidentielle, absence de journalisation du code ; aucun essai d'envoi avant autorisation. Brancher uniquement la composition serveur et le chargeur privé manquants, sans nouveau service ou fournisseur d'identité.
2. Disposer d'un destinataire local actif, correctement lié, sans aucune appartenance à l'entreprise 2, avec mot de passe connu de son seul titulaire. Aucun compte actuel ne satisfait cette condition. Son provisionnement demande une autorisation distincte ; le `bootstrap` existant exige une appartenance et des permissions, il ne fournit pas un provisionnement d'identité seule. Préparer cette adaptation ciblée si aucun compte admissible n'est fourni, sans contourner le parcours ni attribuer de droit industriel pour rendre la recette possible.
3. Qualifier les transactions/acceptations concurrentes sur une cible PostgreSQL isolée existante expressément autorisée ; la lecture de DEV n'est pas ce test. Revoir et autoriser migration/ACL minimales, binding reader et transition du seul serveur 4443. Autoriser séparément le build local-auth et son remplacement contrôlé. Aucun nouvel environnement requis ni créé par cette mission.
4. Autoriser la première création d'invitation, son e-mail réel et son acceptation, qui créera une appartenance reader sans permission. Pas d'autre octroi nécessaire pour cette recette.

### Première recette réelle, après ces autorisations uniquement

1. Vérifier la nouvelle révision `inv_0001_company_invitations`, les ACL exactes et les readiness locale/invitations, puis ouvrir l'Angular existant sur 4443.
2. L'administrateur disposant de `memberships:manage` ouvre Utilisateurs dans le contexte entreprise 2. Vérifier le destinataire admissible retenu et l'absence d'appartenance préalable, puis créer l'invitation reader.
3. Constater l'invitation persistée sans appartenance nouvelle ; aucun code dans la liste ou la réponse. Distinguer remise demandée, transport accepté et adresse encore non vérifiée. En cas d'échec, arrêter sans renvoi automatique.
4. Le destinataire reçoit le code confidentiel dans sa boîte, ouvre `/invitation` avec les seuls identifiants publics et saisit lui-même adresse, mot de passe AUTH-MVP et code. Authentification puis contrôle du code et de l'adresse créent une preuve restreinte de cinq minutes, sans accès métier.
5. Le parcours existant accepte avec cette preuve : consommation atomique invitation/preuve et création de l'appartenance reader ; révocation de la session restreinte. Aucun login métier automatique.
6. Actualiser Utilisateurs : invitation acceptée, date de vérification, appartenance reader active et **zéro permission**. Contrôler indépendamment la portée entreprise 2, absence d'autre appartenance/octroi et usage unique ; vérifier le refus d'accès métier avant et après acceptation tant qu'aucune permission n'a été explicitement accordée.

**Décision : préconditions PostgreSQL sources prêtes, plan SQL préparé conforme ; activation encore bloquée par SMTP non configuré/qualifié, destinataire absent et branchement opérationnel explicite non installé.** Aucune autorisation d'activation ne se déduit de ce rapport.

---

# RBAC-03G — Remise SMTP confidentielle et preuve de possession d'adresse

État courant au 24 novembre 2026 : code et tests isolés disponibles, **aucune activation DEV**. Branche `feature/auth-b2b-identity-access`, HEAD `7e67e5f2d4e746049221c1951764f070503a774c`, index vide. Cette section remplace les conclusions et empreintes opérationnelles des rapports A–F conservés plus bas pour historique.

## Canal et contrat effectivement implémentés

L'inspection ciblée des sources de notification et des exemples de configuration n'a identifié aucun expéditeur réutilisable. Aucun fichier privé n'a été ouvert ou modifié. `invitation_smtp.py` fournit un adaptateur minimal standard-library `SMTP_SSL`, sans fournisseur imposé, connexion à l'import ou sonde réseau. Il est désactivé par défaut. Un objet de configuration privé fournit hôte, port, expéditeur, authentification et origine HTTPS de l'application ; aucune valeur privée n'est enregistrée dans le dépôt.

TLS exige vérification du certificat et du nom d'hôte. Le connecteur utilise un délai borné, debug désactivé, un seul destinataire d'enveloppe, sans Cc/Bcc. L'adresse est validée comme boîte ASCII simple ; les injections d'en-tête sont refusées. Le message contient le code confidentiel et un lien ne portant que les identifiants publics invitation/entreprise. Aucun code dans URL, liste administrative ou accusé. Les erreurs du transport sont remplacées par un refus constant sans chaîne d'exception contenant le message ou les credentials. TLS protège la liaison SMTP, pas l'intégralité des relais ni le stockage de la boîte : ces conditions devront être examinées pour le fournisseur choisi.

`qualify()` vérifie uniquement la configuration et les gardes TLS ; ce n'est ni un test de connectivité ni une qualification de livraison réelle. `ConfidentialReceipt` est produit seulement après acceptation SMTP sans destinataire refusé. Il **ne prouve ni réception ni possession de la boîte**.

| État | Observation persistée et affichage |
| --- | --- |
| Invitation créée | Transaction de création terminée ; aucune remise prétendue |
| Remise demandée | État `requested` committé avant l'appel au transport |
| Transport ayant accepté | `transport_accepted` et date enregistrés après l'accusé ; adresse non vérifiée |
| Échec ou remise non confirmée | `failed`, réponse administrative `unavailable` ; aucun faux succès |
| Adresse vérifiée pour cette invitation | Date `email_verified_at`, après contrôle du mot de passe ET du code reçu |
| Invitation acceptée | Transaction séparée consommant preuve et invitation, créant l'appartenance sans permissions |

La création conserve ses contrôles `memberships:manage`, entreprise, rôle et transaction. Les transitions de remise relisent l'auteur autorisé et verrouillent l'invitation ; elles vérifient portée, empreinte, état et expiration. Une erreur après envoi ne permet pas d'affirmer que l'e-mail n'est pas parti. Aucun renvoi automatique : en cas de commit incertain ou d'état non confirmé, inspection distincte avant intervention.

## Preuve d'adresse et séparation AUTH-MVP

Le code existant de 256 bits est généré cryptographiquement ; seule son empreinte est persistée. Il n'est remis qu'au canal serveur après commit, jamais à l'administrateur. Le formulaire destinataire existant recueille séparément adresse, mot de passe et code. Il réutilise l'authentification locale réelle, sans compte, fournisseur d'identité ou session métier supplémentaire.

`DeliveredCodePossession` est l'autorité concrète du binding SMTP : elle intervient **après** validation du credential AUTH-MVP et comparaison constante du code avec l'empreinte de l'invitation verrouillée, dans la même transaction. Elle exige l'acceptation SMTP persistée, la même adresse exacte, les mêmes utilisateur/credential/issuer/subject, la même entreprise et une invitation valide. Ni le seul mot de passe, ni SMTP seul, ni un booléen client ne vérifie l'adresse.

La réclamation atomique de `email_verified_at`, accompagnée de l'unicité de `invitation_identity_proofs.invitation_id`, interdit la réémission de preuve avec le même code. La date est liée à la preuve et contrôlée à chaque chargement. L'attestation restreinte AUTH-MVP conserve sa durée de cinq minutes, son empreinte dans un domaine séparé et son en-tête `Authorization: Invitation`. Elle ne peut pas ouvrir les API métier. L'acceptation consomme la preuve et révoque sa session dans la transaction créant l'appartenance. Aucun octroi implicite.

Une preuve perdue, révoquée ou expirée après réclamation du code ne peut pas être recréée avec ce code : révoquer l'invitation et en créer une nouvelle par le parcours autorisé. Pas de provisionnement ni d'inscription simulée pour un destinataire sans credential local existant. La preuve établit la possession récente du code de cette invitation, pas une certification permanente ou légale de la personne.

La limitation réutilise les compteurs PostgreSQL AUTH-MVP et leur réservation indépendante : création, 5 tentatives par auteur/entreprise sur 15 minutes, 10 par IP sur 15 minutes et 30 globales par minute ; vérification, limites existantes adresse 5/15 minutes, IP 30/15 minutes, globales 60/minute. L'auteur et l'IP viennent du runtime/requête, pas du JSON. Un échec de mot de passe ou de code consomme la réservation. Les valeurs historiques de connexion sont préservées par l'extraction de `reserve_limits`.

## Raccordement et verrouillage de l'activation

`bind_smtp_invitations(..., storage_guard=..., smtp_config=..., expected_origin=..., enabled=False)` assemble le transport, l'autorité de possession et le limiteur. Il exige que l'origine configurée corresponde à celle du runtime. Aucun branchement automatique au serveur 4443. Le CLI conserve sa factory absente ; `--invitations-storage` seul ne monte pas les actions. La politique générale de délégation reste vide ; `reader` reste uniquement le candidat d'un binding explicitement approuvé. Aucun rôle plateforme ou administrateur délégable.

Angular réutilise les écrans existants. La réponse distingue honnêtement transport accepté et indisponible, la liste montre l'état et la date de vérification. Le code reste un champ séparé hors URL ; la preuve reste en mémoire et n'entre pas dans la session métier. Acceptation puis actualisation explicite de la liste administrative ; aucune promesse de notification temps réel. Sans readiness qualifiée, les actions restent fermées et RBAC-02 reste utilisable.

## SQL préparé, non exécuté

La même migration **non appliquée** `inv_0001_company_invitations`, fille de `perm_0001_companies_update`, reste additive et crée deux tables. Les modèles complètent `company_invitations` avec état/date de demande/date d'acceptation du transport, identifiant du canal et date de vérification. `invitation_identity_proofs` ajoute la date de vérification et l'unicité par invitation. Les contraintes vérifient la cohérence des états et des dates. Aucun changement du schéma des credentials, utilisateurs ou sessions existants.

Le contrat opt-in garde SELECT/INSERT par colonnes sur les deux nouvelles tables. UPDATE est limité aux états/dates/références de consommation et aux nouveaux champs de remise/vérification pour `company_invitations`, à `used_at` pour les preuves. L'INSERT d'appartenance reste limité à `(user_id, company_id, state, role)` et USAGE à sa seule séquence vérifiée. Aucun droit SQL global nouveau, aucun octroi de permission métier. Les droits des compteurs AUTH-MVP existants sont réutilisés.

Rendu SQL hors ligne recalculé avec `auth_mvp.invitation_sql()` : **SHA-256 `785203e2f6d4b5338464cd767dd41a818212ef2299e1033979a80aa391af70a2`**. C'est le rendu G actuel, terminé par ROLLBACK ; l'empreinte F ci-dessous est historique et n'autorise pas G. Aucun fichier SQL historique ou `.sha256` n'a été modifié. Le rendu ne qualifie pas l'exécution PostgreSQL.

Le chemin administratif existant reste `plan-invitations`, puis, après revue/autorisation distinctes, `migrate-invitations` avec la même configuration professionnelle et confirmation interactive `MIGRATE-RBAC03 <empreinte du plan canonique affichée>`. Ne jamais transformer le ROLLBACK en COMMIT. Identité DEV épinglée, garde de révision source, transaction contrôlée, postconditions et inspection indépendante restent requises. **Aucune de ces commandes d'activation n'a été exécutée.**

## Tests ciblés et limites

**86 cas backend distincts réussis**, sans PostgreSQL réel ni socket SMTP :

- 58 cas existants directement affectés : admission/attestation restreinte (18), API (17), magasin SQL simulé (23).
- 15 cas complémentaires : quotas de création (3), échec de transport API (1), limites AUTH-MVP historiques (2), activation hors ligne (5), schéma/migration (4). Deux attentes de fixture ont été corrigées pour utiliser le refus métier existant ; les deux cas ont ensuite réussi, sans assouplissement applicatif.
- 13 cas nouveaux : transport et possession du code (12), transition SQL scoped de demande avec commit et gardes d'expiration (1). Les deux gardes TLS/injection ont été repassées après réorganisation de leur test.

Les cas couvrent code valide/invalide, mot de passe invalide, destinataire et entreprise incorrects, expiration, révocation, remise absente, réutilisation, limites répétées, absence de permissions avant acceptation, erreurs SMTP sans fuite, absence du code dans les URL et réponses administratives, transport désactivé/TLS non vérifié et injection d'en-tête. Les tests du magasin et du schéma sont simulés/hors ligne : aucune concurrence PostgreSQL réelle ni ACL effective n'est qualifiée ici.

**34 tests Angular réussis**, trois fichiers : `company-invitations.spec.ts`, `invitation-identity.spec.ts`, `company-users.spec.ts`. Compilation de test uniquement, sans remplacer le build actif. États transport/adresse distincts et échec de remise couverts. `git diff --check` sans erreur ; avertissements de normalisation CRLF/LF préexistants conservés.

Commandes ciblées principales depuis la racine (exécutées en lots, sans suite complète) :

```powershell
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_invitation_identity_admission.py tests/core/test_company_invitation_api.py tests/core/test_company_invitation_store.py -q -p no:cacheprovider --tb=short
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_invitation_email.py tests/core/test_invitation_creation_limits.py tests/core/test_invitation_activation.py tests/core/test_company_invitation_schema.py -q -p no:cacheprovider --tb=short
# Depuis frontend :
npm.cmd test -- --watch=false --include=src/app/features/auth/company-invitations.spec.ts --include=src/app/features/auth/invitation-identity.spec.ts --include=src/app/features/auth/company-users.spec.ts
```

## Fichiers de cet incrément

Créés :

```text
backend/app/invitation_smtp.py
backend/app/invitation_email_assurance.py
tests/core/test_invitation_email.py
tests/core/test_invitation_creation_limits.py
```

Modifiés par rapport au début de G (les autres changements A–F préexistants sont conservés) :

```text
backend/app/api/routes/company_invitations.py
backend/app/auth_mvp.py
backend/app/company_invitation_store.py
backend/app/core/company_invitations.py
backend/app/invitation_delivery.py
backend/app/invitation_identity.py
backend/app/local_auth.py
backend/app/models/company_invitation.py
backend/app/models/invitation_identity.py
frontend/src/app/features/auth/company-invitations.model.ts
frontend/src/app/features/auth/company-invitations.spec.ts
frontend/src/app/features/auth/pages/company-users/company-users.component.html
frontend/src/app/features/auth/pages/company-users/company-users.component.ts
frontend/src/app/features/auth/pages/invitation-acceptance/invitation-acceptance.component.ts
tests/core/test_company_invitation_api.py
tests/core/test_company_invitation_store.py
tests/core/test_invitation_identity_admission.py
docs/rbac-03-invitations.md
```

## Conditions avant activation et recette future sur 4443

1. Choisir/configurer le SMTP dans le mécanisme privé approuvé ; qualifier réellement TLS, authentification, destinataire unique, absence de journalisation du code et politique de conservation. Aucun e-mail réel envoyé ici ; tout essai réel nécessite autorisation.
2. Autoriser une qualification PostgreSQL isolée déjà disponible : vrais verrous/transactions, double acceptation concurrente, annulation et ACL minimales. Aucun environnement ni base créé par cette mission.
3. Revoir le nouveau plan SQL et autoriser séparément migration/ACL et transition du runtime. La migration change la révision attendue : prévoir un créneau cohérent avec le rechargement, sans exécuter le SQL seul en supposant le serveur inchangé.
4. Approuver la délégation candidate reader et le binding SMTP avec origine exacte, le build local-auth puis son chargement. Aucun bouton activé avant qualification de toutes ces dépendances.
5. Recette future : administrateur autorisé crée pour un compte local existant ; liste sans code, transport accepté distinct de vérifié ; destinataire reçoit réellement le code, le saisit avec son mot de passe, vérifie puis accepte. Actualiser la liste : appartenance reader sans permission, preuve consommée/session restreinte révoquée. Vérifier refus d'autre entreprise, mauvais code/compte, expiration/révocation/réutilisation et absence d'accès métier anticipé. Les échecs de transport restent explicitement non confirmés.

Préservation : aucun SQL/ACL/migration DEV, compte, permission, Docker, e-mail réel ou redémarrage ; aucun remplacement du build local-auth, staging, commit ou push. Comparaison SHA-256 des 1 093 fichiers préexistants : aucune suppression, uniquement les modifications G listées ci-dessus ; onze exclusions inchangées, ainsi que les plans SQL historiques et leurs empreintes. Arrêt avant activation et avant RBAC-04.

---

# Historique RBAC-03F — Identité restreinte et ancien plan d'activation

Date du rapport : 24 novembre 2026. Branche `feature/auth-b2b-identity-access`, HEAD conservé : `7e67e5f2d4e746049221c1951764f070503a774c`.

**État : admission restreinte AUTH-MVP, liaison persistée, consommation et parcours Angular implémentés ; activation DEV fermée.** Vérification Argon2 et session réellement exercées dans les fixtures isolées ; aucune connexion, migration ou qualification PostgreSQL réelle. Deux composants opérationnels restent absents : une autorité serveur attestant la fiabilité de l'adresse destinataire et un canal confidentiel qualifié de remise. Leur absence entraîne un refus, jamais une identité ou une délivrance simulée.

**Ce plan RBAC-03F est la seule procédure courante.** Les sections RBAC-03A–E conservées plus bas sont historiques ; leurs anciennes propositions et limites ne sont pas des commandes d'activation à appliquer.

## 1. Éléments terminés et garanties

### Admission du compte existant, sans appartenance préalable

- `backend/app/invitation_identity.py` réutilise le `LocalPasswordLogin` créé par le runtime, ses contrôles de qualification, `reserve_attempt`, Argon2id et le même `PostgresApplicationSessionStore`. Aucun compte ou credential n'est créé.
- La vérification du credential et de son lien issuer/subject a été extraite dans `verify_locked_local_credential` et réutilisée par le login métier existant et l'admission restreinte. Le verrou utilisateur, l'état active/suspended et le lien local exact restent contrôlés par le magasin AUTH-MVP.
- Les limites globales/IP/adresse existantes s'appliquent aussi à cette admission, avec leur transaction de réservation indépendante. Les mots de passe invalides, comptes inconnus/inactifs et liens incohérents ne délivrent pas de secret.
- Le hook privé `_create` du magasin réutilise sa transaction, ses horloges et ses refus de commit incertain. L'API publique `create()` et le login professionnel conservent leurs comportements par défaut ; seul l'émetteur restreint choisit le domaine dédié et le callback de liaison.
- Le magasin peut ainsi créer une **session d'acceptation de cinq minutes**, sans demander d'appartenance métier. Il persiste simultanément sa liaison à une invitation, entreprise, utilisateur, credential et adresse. Aucun octroi ni profil métier n'est produit.

### Isolation de l'attestation

Le secret transitoire porte le préfixe `ia1.` et un secret aléatoire AUTH-MVP de 256 bits. La référence persistée est SHA-256 dans le domaine distinct `industrial-predict:invitation-identity:v1`, et non `b2b-session-v1`. Les API métier continuent d'exiger un Bearer canonique AUTH-MVP ; le secret complet est refusé et son contenu sans préfixe calcule une autre empreinte, sans session correspondante. Les tests couvrent ces deux tentatives, y compris l'admission de compte sans appartenance.

Le transport d'acceptation utilise uniquement `Authorization: Invitation …`, converti en `RestrictedAcceptanceReference` par le parseur serveur. Ce type ne peut pas être sélectionné par un champ JSON du navigateur. L'existence de la session seule n'est pas une preuve de finalité : le chargeur exige la liaison persistée dans `invitation_identity_proofs`, son identité/credential/adresse exacts, sa portée et ses délais.

Les sessions restreintes restent dans `application_sessions` : les révocations administratives existantes de toutes les sessions d'un utilisateur les incluent donc déjà. Leur durée absolue et inactive est de cinq minutes, sans prolongation par le parcours. La table de liaison ne stocke ni secret brut, mot de passe, nouvelle identité ni nouveau credential.

### Fiabilité de l'adresse : garde obligatoire, pas d'affirmation inventée

`local_credentials.email` est une adresse de login attribuée administrativement ; ce modèle ne porte pas de preuve de possession de boîte e-mail. Un mot de passe correct prouve le credential local, **pas automatiquement la boîte mail**.

L'émetteur exige donc un `recipient_assurance` serveur qualifié, qui atteste la fiabilité de la correspondance utilisateur/credential/adresse et de la destination de l'invitation à partir d'une source autorisée. Cette source ne doit être ni un booléen Angular, ni le domaine e-mail, ni le seul mot de passe ou jeton. Aucun fournisseur n'est installé par défaut. `None` refuse avant toute réservation d'essai ; un retour booléen est refusé et ne crée pas de session.

Les autorités des tests sont explicitement synthétiques. Elles ne constituent pas un registre d'adresses vérifiées ni une vérification d'e-mail en DEV. Le composant minimal encore requis est un adaptateur serveur vers une provenance d'adresse approuvée et vérifiable, éventuellement administrative après décision explicite, sans inventer un statut email_verified pour les comptes existants.

### Acceptation et révocation

Le chargeur `AuthMvpInvitationIdentity` réutilise les validations du chargeur préparé RBAC-03D et du magasin AUTH-MVP, puis attache invitationId/companyId depuis le stockage. La logique d'acceptation rejette une autre invitation ou entreprise, même avec la même adresse. Elle conserve les contrôles de secret, échéance, état pending, auteur autorisé, rôle reader et doublon d'appartenance.

Le contrat crée toujours une appartenance avec un ensemble de permissions vide. À la fin de la transaction d'acceptation, `consume_locked` marque la preuve utilisée et révoque sa session dans **la même transaction** que la consommation de l'invitation et l'insertion d'appartenance. Le contrôle avant commit revalide session, adresse et portée. Toute erreur ou nombre de lignes inattendu annule le travail ; aucun retry automatique.

Une révocation spécifique de la preuve est aussi disponible. L'expiration, la révocation, le changement de credential/lien ou la suspension du compte rendent le chargement invalide. Aucune méthode de ce composant ne réactive un compte ou une appartenance inactive.

## 2. API et Angular raccordés, non publiés

| Opération | Contrat courant |
| --- | --- |
| POST /api/v1/auth/invitations/identity | JSON exact email/password/invitationId/companyId/token, origine exacte, adresse réseau réelle ; refuse un Authorization métier. Vérifie le mot de passe et l'autorité d'adresse ; délivre proof/expiresAt uniquement après commit |
| POST /api/v1/auth/invitations/accept | Authorization Invitation ; JSON invitationId/companyId/token ; aucune session métier anticipée ni réponse de profil industriel |
| DELETE /api/v1/auth/invitations/identity | Même schéma d'autorisation restreinte ; révocation spécifique, jamais un logout arbitraire choisi par identifiant utilisateur |
| GET /api/v1/auth/invitations/readiness | Faux sans binding serveur complet ; cet indicateur ne remplace aucune preuve d'identité |
| Gestion professionnelle des invitations | Routes RBAC-03E conservées, memberships:manage et scope obligatoires ; aucun rôle privilégié délégué |

Les corps sont bornés, les champs supplémentaires/dupliqués refusés et les erreurs ne reflètent pas les entrées. En-têtes no-store et Referrer-Policy existants, transport HTTPS de même origine, aucun cookie ou stockage navigateur ajouté. Échec d'authentification : 401 constant ; limitation : 429 ; refus : 403 ; dépendance indisponible : 503. Une indisponibilité de l'option invitations ne désactive plus le backend AUTH-MVP ou RBAC-02 dans Angular.

`AuthMvpInvitationFlow` réutilise le transport Fetch privé et la qualification publique AUTH-MVP existants. Il vérifie la readiness restreinte, poste les credentials sur identity, garde la preuve uniquement en mémoire, puis accepte avec le schéma Invitation. Il ne passe ni par le login métier ni par /auth/me ou Dashboard. Il demande une révocation à la suite d'un refus ou d'une annulation après émission ; cette révocation cliente reste best-effort en cas de coupure réseau, avec échéance serveur de cinq minutes en dernier recours.

Le formulaire destinataire réutilise ce provider mais reste fermé si le serveur n'est pas prêt. Il recueille adresse, mot de passe et **code confidentiel saisi séparément**. Le secret n'est plus accepté dans une URL, même en fragment. Seuls invitation/company, non secrets, peuvent servir au routage ; une ancienne URL contenant token est rejetée et retirée par replaceUrl. Aucun lien secret n'est construit par le code de remise. Les champs sont effacés après succès/destruction ; aucune garantie d'effacement physique de mémoire n'est prétendue.

Le résultat accepté confirme seulement l'appartenance sans permissions automatiques. Aucune redirection industrielle n'est faite. L'administrateur actualise Utilisateurs pour relire invitation et collaborateur ; le login métier reste refusé pour un compte qui n'a toujours aucun octroi effectif.

## 3. Remise confidentielle, désactivée

`backend/app/invitation_delivery.py` définit le contrat, sans expéditeur. Le canal doit être qualifié côté serveur avant de permettre les actions et recevoir le `DeliveryProposal` seulement après commit. Il doit garantir confidentialité, destination approuvée, absence de secrets dans URL/historique/logs/tracing et une remise vérifiable.

L'accusé `ConfidentialReceipt` est lié à l'UUID, à l'adresse exacte, au créneau de validité et à un identifiant de canal. Une fonction vide, un accusé absent ou un destinataire différent ne vaut pas remise préparée. Aucun canal réel n'existe dans ce dépôt pour ce lot.

Si la création a été committée puis que la remise échoue ou ne fournit pas d'accusé valide, l'API annonce création avec transmission indisponible, jamais envoi d'e-mail réussi ni rollback imaginaire. Les réponses de liste et de création administratives n'exposent ni secret ni empreinte. Aucun e-mail réel envoyé.

## 4. Plan SQL/runtime unique, préparé et non exécuté

### Schéma et droits

Une seule révision préparée : `inv_0001_company_invitations`, fille de `perm_0001_companies_update`. Comme elle n'a jamais été appliquée, elle comprend désormais **deux tables additives** :

- `company_invitations` : modèle et contraintes RBAC-03B, index unique des pending entreprise/adresse, preuve d'acceptation.
- `invitation_identity_proofs` : empreinte de session en PK/FK vers application_sessions, portée invitation/entreprise, utilisateur et credential, adresse liée, dates et used_at. FK restrictives et borne de cinq minutes ; aucun secret en clair. Cette table n'est pas un deuxième magasin d'utilisateurs ou de mots de passe.

Aucune colonne ajoutée aux tables de comptes, credentials ou sessions existantes ; aucun compte, appartenance, octroi ou session délivré par la migration. Les deux tables sont créées owner-only ; le lanceur applique ensuite le delta approuvé dans la même transaction.

Contrat exact supplémentaire de ui47_app :

| Objet | SELECT / INSERT / UPDATE nécessaires |
| --- | --- |
| company_invitations | SELECT et INSERT sur ses colonnes déclarées ; UPDATE state, accepted_at, accepted_by, membership_id |
| invitation_identity_proofs | SELECT et INSERT sur ses colonnes déclarées ; UPDATE used_at uniquement |
| company_memberships | INSERT user_id, company_id, state, role uniquement ; aucune extension des UPDATE existants |
| Séquence d'id d'appartenance | USAGE sur la seule séquence résolue par pg_get_serial_sequence ; owner public/ui47_migrator et ACL contrôlés, aucun SELECT/UPDATE ni grant option |

Les droits existants de sessions (INSERT et UPDATE révocation/activité) et de lecture/verrouillage des comptes sont réutilisés. Aucun nouvel UPDATE de credential, aucun droit d'écriture sur membership_permissions, aucun INSERT global d'appartenance, aucun GRANT ALL, rôle, base, schéma ou privilège superuser créé. Un ACL de séquence inattendu impose une revue distincte, sans REVOKE spéculatif. Les ACL des autres rôles sont préservées.

`app.auth_mvp.invitation_contract()` est opt-in et ne modifie pas RIGHTS/TABLES par défaut. Les gardes historiques continuent de refuser l'INSERT d'appartenance hors mode qualifié. Le mode stockage ajoute les vérifications exactes des types/colonnes/PK/FK/owner/ACL, des contraintes validées et de l'index pending. La frontière AUTH-PERM de companies et sa contrainte sont relues sans modifier les plans SQL historiques ou leurs empreintes.

### Commandes exactes préparées — ne pas les exécuter dans cette mission

Depuis `D:\projets\industrial-predict`, avec le même lanceur et la configuration professionnelle existante :

```powershell
# Rendu hors ligne de revue ; aucune connexion SQL. Le contenu se termine par ROLLBACK.
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py plan-invitations --config D:\integration\industrial-predict\development\config.json

# UNIQUEMENT après approbation distincte du SQL, des droits et du créneau de maintenance :
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py migrate-invitations --config D:\integration\industrial-predict\development\config.json
```

SHA-256 du rendu de revue calculé hors ligne pour cette version : `707ca651bb50fa8e448ef4f945abfde9f10c03175263c61e38cee40ee64764ea`. Recalculer et comparer le plan au moment de sa revue ; ne jamais remplacer le ROLLBACK d'un fichier de revue par COMMIT. Le chemin persistant appelle Alembic et les GRANT dans un owner.begin(), pas le texte de revue transformé.

Le lanceur affiche le SQL et un plan contenant destination, révisions, empreinte SQL et empreintes des sources critiques. Il exige un terminal interactif et la saisie exacte de `MIGRATE-RBAC03 <empreinte du plan canonique affichée>`, puis recontrôle les sources avant toute connexion/mutation. Aucun paramètre ne permet de choisir upgrade head ou une autre destination.

Préconditions en lecture seule, avant DDL : configuration DEV épinglée/TLS verify-full et identité cluster/base/rôle migrateur via le mécanisme existant, public appartenant à ui47_migrator, révision source exacte perm_0001_companies_update, schéma/ACL AUTH-MVP et AUTH-PERM conformes, deux nouvelles tables absentes. En cas d'écart : arrêt, pas de correction automatique.

L'environnement Alembic exige auth_mvp_explicit, rbac03_schema_explicit, la cible exacte et la garde d'identité ; une connexion injectée ou un rendu hors ligne ne vaut pas autorisation d'exécution. Après DDL/ACL : révision cible, schéma/contraintes/index, ACL exactes et tables nouvelles vides vérifiés avant commit. Une nouvelle connexion en READ ONLY refait les contrôles après commit. Tout échec/commit incertain arrête le lanceur sans répétition ; ne pas conclure à une annulation si le commit a pu réussir.

### Raccordement runtime sans activation implicite

Le serveur courant n'est pas modifié. Après migration approuvée, il faut qualifier la nouvelle révision et ses ACL ; l'ancien processus attend la révision précédente et peut devenir indisponible après le commit. **La migration et le rechargement doivent donc faire l'objet d'un créneau et d'autorisations cohérents ; appliquer seulement le SQL en pensant préserver automatiquement 4443 serait incorrect.**

Commande préparée de service stockage seulement, à n'exécuter qu'après autorisation séparée de rechargement :

```powershell
.\backend\.venv\Scripts\python.exe -B .\infra\development\auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update --invitations-storage
```

Ce flag ne migre rien et n'active aucune invitation : il exige le profil companies-update et la révision/ACL préparées. La factory reste absente et la politique fermée. Sans ce flag, les attentes historiques restent strictes ; pas de fallback silencieux sur une révision inconnue.

Le branchement métier explicite réutilise `prepare_app(..., companies_update=True, invitations_storage=True, invitation_factory=...)`. La factory reçoit `(runtime, login)` et compose `bind_auth_mvp_invitations` avec garde de stockage, autorité d'adresse et canal qualifiés. Aucun fournisseur n'est découvert dans Angular, une URL, une variable ou un simple booléen. Le CLI storage-only ne fabrique pas ces composants. La politique candidate reader ne devient effective que dans ce binding serveur séparément approuvé.

### Retour arrière et opérations encore à autoriser

1. Faire qualifier une source fiable d'adresse et le canal confidentiel ; ils sont les deux dépendances opérationnelles encore absentes. Aucun e-mail vérifié ou canal de succès ne doit être simulé pour lever cette étape.
2. Faire revoir le plan SQL/sources ci-dessus et les vérifications PostgreSQL réelles manquantes, puis approuver distinctement la transaction de migration/ACL et la transition de service. Aucun test destructif ou concurrent sur DEV, aucune nouvelle infrastructure dans ce lot.
3. Faire approuver le binding métier, le build Angular et le rechargement minimal lorsque toutes les garanties sont réunies. Le build actif n'a pas été remplacé et aucune délégation DEV n'a été ouverte.

Retour arrière fonctionnel : fermer la factory métier et conserver le mode stockage qualifié sur la nouvelle révision ; conserver invitations et preuves, laisser expirer/révoquer les attestations par les mécanismes prévus. Aucun DROP, downgrade, suppression d'appartenance ou révocation de droits préexistants automatique. Toute correction de données, baisse d'ACL, migration inverse ou restauration de build nécessite une revue distincte.

## 5. Tests exécutés et portée des résultats

- 49 succès : admission restreinte initiale (14 cas), connexions AUTH-MVP (17), RBAC-02 (14), schéma/gardes de migration préparée (4). La vérification Argon2 est réelle ; les transactions et observations SQL viennent du harness existant sans connexion PostgreSQL.
- 46 succès : plan hors ligne/refus d'autorité (5), API d'invitation (17), adaptateur PostgreSQL simulé (23), montage AUTH-MVP (1). Le cas API utilise une preuve et un canal de test explicitement synthétiques.
- 14 succès complémentaires : portée stricte et accusé de remise (2), gardes historiques de schéma et ACL directement affectées (12).
- 2 succès supplémentaires : émission HTTP privée et révocation avec la vraie logique AUTH-MVP dans le harness, refus d'un Authorization métier sur l'entrée de mot de passe.
- Bilan : **111 cas backend distincts vérifiés**. Le plan a été rerendu après renforcement de la vérification des sources ; 5 tests de plan repassés, sans les recompter.
- **32 cas Angular distincts vérifiés** : transport d'identité et nettoyage/révocation (5), formulaire/transport/statuts d'invitation (14), RBAC-02 (13). Après suppression des secrets des URL, seuls les 19 cas de destinataire/invitations ont été relancés.

Commandes ciblées exécutées, depuis la racine :

```powershell
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_invitation_identity_admission.py tests/core/test_local_auth.py tests/core/test_company_users.py tests/core/test_company_invitation_schema.py -q -p no:cacheprovider --tb=short
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_invitation_activation.py tests/core/test_company_invitation_api.py tests/core/test_company_invitation_store.py infra/development/test_local_auth_launcher.py::LocalLauncherTests::test_local_without_google_uses_existing_runtime_and_real_angular_shell -q -p no:cacheprovider --tb=short
```

Les deux cas de portée/remise, les deux routes HTTP et les gardes historiques ont été exécutés séparément après leur ajout ; aucun besoin de relancer toutes les suites. Le premier essai de consommation a révélé une différence de clés entre UPDATE ORM et l'interpréteur de test : l'UPDATE de session utilise désormais le même Table Core que le magasin AUTH-MVP. Les 56 avertissements datetime.utcnow sont préexistants.

Depuis frontend :

```powershell
npm.cmd test -- --watch=false --include=src/app/features/auth/invitation-identity.spec.ts --include=src/app/features/auth/company-invitations.spec.ts --include=src/app/features/auth/company-users.spec.ts
```

Ces tests n'attestent ni PostgreSQL réel ni concurrence réelle : restent à qualifier contraintes/ACL effectives, séquence, commits et deux connexions concurrentes indépendantes sur une cible expressément autorisée à cette fin. Ne jamais substituer un test de concurrence ou destructif sur DEV. Le rendu SQL n'est pas une validation de syntaxe/exécution du serveur PostgreSQL.

## 6. Recette DEV après approbations

1. Vérifier avant/après migration les identités et postconditions ci-dessus. Ne pas lancer un profil historique incompatible avec la nouvelle révision. Vérifier TLS, santé, readiness et utilisateurs/entreprises existants après le rechargement explicitement autorisé.
2. En mode storage-only, vérifier que les capacités restent fausses et qu'aucun bouton/formulaire d'invitation actif n'apparaît ; le Dashboard et RBAC-02 doivent rester opérationnels. Sans memberships:manage ou pour une autre entreprise, la gestion reste refusée.
3. Après branchement qualifié, l'administrateur crée uniquement une invitation reader pour un compte de recette AUTH-MVP existant et autorisé pour cet essai. Vérifier pending et absence de secret/empreinte dans l'administration. Une absence d'accusé doit afficher transmission indisponible, pas e-mail envoyé.
4. Remettre le code par le canal confidentiel qualifié, séparément d'une URL contenant seulement les métadonnées non secrètes. Le destinataire prouve son identité avec son mot de passe existant et saisit le code. Un compte sans appartenance doit pouvoir réaliser cette étape sans session métier.
5. Vérifier la preuve courte liée à l'invitation, le refus des API métier avec cette preuve complète ou privée de son préfixe, puis l'acceptation unique et la révocation de la preuve. Vérifier absence d'octroi automatique et état accepted/collaborateur après actualisation administrateur.
6. Contrôler mot de passe erroné, compte inactif, destinataire/entreprise différents, rôle non déléguable, expiration/révocation/rejeu dans le périmètre de recette approuvé. Aucun compte ou octroi ne doit être ajouté pour contourner une garantie manquante, aucun test destructif ou de concurrence sur DEV.

## 7. Protections et état de livraison

Aucune connexion PostgreSQL DEV, migration, ACL ou permission DEV modifiée ; aucun compte ou session DEV créé/révoqué. Aucun e-mail, conteneur, volume, schéma ou environnement créé. Aucun redémarrage ni remplacement du serveur/build 4443. Configurations privées/TLS intactes, onze fichiers exclus et travaux Git préexistants conservés ; aucun staging, commit ou push.

Le plan SQL de revue est rendu en mémoire uniquement ; les anciens plans .review.sql et leurs .sha256 ne sont pas réécrits. Aucun rapport supplémentaire créé.

---

## Historique RBAC-03A à RBAC-03E — non opérationnel

# RBAC-03 — Invitations : intégration verticale préparatoire RBAC-03E

Date : 23 novembre 2026. Branche `feature/auth-b2b-identity-access`, HEAD de référence `7e67e5f2d4e746049221c1951764f070503a774c`.

**État : API et Angular intégrés dans les sources, capacités fermées par défaut ; parcours destinataire réel et PostgreSQL non encore qualifiés. Aucun changement DEV.**

## RBAC-03E — Intégration verticale préparée, activation fermée

Ce lot remplace la proposition d'infrastructure RBAC-03D comme prochaine étape : **aucune nouvelle base, instance, schéma de test permanent ou ressource Docker n'est prévue dans RBAC-03E**. La seule cible future du parcours métier est DEV, après approbation distincte des changements et sans tests destructifs ou concurrents sur ses données.

### État réellement livré

| Élément | Code livré | Disponibilité réelle sur 4443 |
| --- | --- | --- |
| API de création/liste/révocation | Routeur FastAPI, session professionnelle et permission explicite, origine/contexte stricts | Non chargée : aucun redémarrage |
| API d'acceptation | Composition du service existant avec un parseur de preuve restreinte qualifié obligatoire | Fermée, émetteur et attestation manquants |
| Stockage | Adaptateur PostgreSQL RBAC-03C réutilisé, transaction et contraintes existantes | Migration non appliquée, ACL inchangées |
| Politique | READER_CANDIDATE codée explicitement avec reader seul, sans permissions | DEFAULT_DELEGATION reste vide ; aucune activation |
| Angular administrateur | Formulaire d'adresse, rôle fixe reader, liste paginée/statuts, révocation et actualisation des collaborateurs | Sources seulement ; build actif conservé |
| Angular destinataire | Route /invitation et formulaire conditionnel derrière un adaptateur AUTH-MVP injecté | Indisponible par défaut, aucun fournisseur installé |
| Remise de l'invitation | Contrat confidentiel après commit ; secret jamais renvoyé dans une réponse administrative | Aucun transport réel, aucun e-mail envoyé |

Le parcours complet a été exercé en ASGI et mémoire avec des preuves destinataire **synthétiques explicites**. Cela ne constitue ni une authentification réelle du destinataire ni une qualification PostgreSQL.

### Contrats HTTP et raccordement

Routeur : `backend/app/api/routes/company_invitations.py`. Il est ajouté avant les routes métier génériques par `install_local_professional`. Le lanceur existant ne lui fournit aucun binding et reste donc fermé. Aucune option d'environnement, donnée HTTP, rôle ou bouton Angular ne peut installer ce binding.

| Méthode et chemin | Contrat |
| --- | --- |
| GET /api/v1/professional/invitations/readiness | Bearer professionnel et X-Company-ID, memberships:manage ; réponse companyId/available/roles. Sans binding : available=false et roles=[] |
| GET /api/v1/professional/invitations?page=1 | Même autorisation ; companyId/items/page/hasMore, 20 lignes maximum ; aucune empreinte ni secret |
| POST /api/v1/professional/invitations | JSON exact email/role, rôle reader uniquement ; 201 après commit, invitation publique et delivery=prepared ou unavailable |
| POST /api/v1/professional/invitations/{id}/revoke | Même autorisation, UUID, aucun corps ; réponse companyId/revoked |
| GET /api/v1/auth/invitations/readiness | Indicateur de capacité, sans valeur de preuve d'identité ; faux sans binding |
| POST /api/v1/auth/invitations/accept | Preuve restreinte vérifiée par le parseur serveur qualifié ; JSON exact invitationId/companyId/token ; réponse companyId/accepted, sans session métier émise |

Les écritures exigent l'origine exacte. Les requêtes JSON sont bornées à 4096 octets, les clés supplémentaires/dupliquées et paramètres non autorisés sont refusés, les erreurs de validation ne reflètent pas les valeurs reçues. Les réponses réutilisent les en-têtes de sécurité/no-store existants. Une session absente/invalide reçoit 401 sur la gestion ; permission/contexte/identité ou invitation refusés : 403 constant ; entrée structurellement invalide : 422 constant ; dépendance absente : 503.

Une readiness positive nécessite un `InvitationBinding` serveur explicite : même PostgresInvitationStore/runtime, politique reader exacte, chargeur d'identité présent, attestation d'un émetteur/finalité qualifiés, parseur de preuve séparé et canal de remise confidentiel. Le magasin est qualifié sur sa propre transaction avant d'annoncer sa disponibilité. Le chargeur local sans purpose_guard ne peut pas activer les actions. Ces points d'injection sont des frontières de confiance serveur ; les callbacks de test ne sont pas des qualifications de production.

Le runtime accepte une **factory serveur** optionnelle `invitations(runtime)` pour éviter de raccorder un magasin construit sur un autre runtime. Aucun appelant DEV existant ne fournit cette factory. Les contrôles historiques de lecture seule des API industrielles sont conservés ; seules les nouvelles routes exactes d'invitation sont distinguées. Le fallback /invitation rejoint le même build Angular.

Le service revérifie ses droits dans la transaction d'écriture, après le contrôle HTTP préalable. Un 201 signifie création persistée par l'adaptateur choisi, pas e-mail envoyé. Si la remise confidentielle échoue après commit, le serveur conserve 201 avec delivery=unavailable : ne pas prétendre que l'invitation a été annulée ni relancer automatiquement sa création. Le secret reste dans le seul DeliveryProposal interne ; aucun lien brut dans les listes ou confirmations Angular.

### Identité et interface destinataire

L'interface `InvitationIdentityFlow` n'a **aucun provider par défaut**. Un futur adaptateur doit réutiliser les credentials, limites d'essais et sessions AUTH-MVP, émettre une preuve à finalité restreinte attestée, puis appeler l'API d'acceptation. Le composant ne traite jamais le lien ou les credentials saisis comme une identité déjà vérifiée. Il ne fabrique aucun token, compte, preuve ou session métier.

Le destinataire peut ouvrir /invitation hors du shell métier. Sans adaptateur qualifié : message d'indisponibilité et aucun formulaire actif. Avec un adaptateur serveur/client approuvé : formulaire adresse/mot de passe existants, vérification d'identité et acceptation via ce seul contrat. L'absence de compte demeure un provisionnement administratif distinct, sans octroi pour rendre artificiellement le login possible.

Le lien futur transporte invitation/company/token **dans le fragment uniquement**, jamais dans une query HTTP. Le composant refuse les champs dupliqués, secrets en query et formats invalides ; retire query/fragment par navigation replaceUrl ; garde le token dans un champ privé non affiché ; efface mot de passe et cible après succès/destruction. Les callbacks de sortie ne réaffichent jamais les erreurs brutes. Aucun stockage navigateur de credentials ou de preuve.

Après succès, le composant confirme l'appartenance sans permission automatique, sans redirection vers Dashboard ni appel industriel. L'administrateur revient à Utilisateurs ou utilise Actualiser les invitations et collaborateurs pour relire les listes. Le changement d'entreprise annule les lectures/opérations clientes en cours, ferme le formulaire et réinitialise la page ; les réponses étrangères ou d'une autre génération de session sont refusées.

### Tests RBAC-03E

```powershell
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_company_invitation_api.py infra/development/test_local_auth_launcher.py::LocalLauncherTests::test_local_without_google_uses_existing_runtime_and_real_angular_shell -q -p no:cacheprovider --tb=short
```

**16 succès** lors de ce passage : 15 cas API et le montage AUTH-MVP directement concerné. Deux nouveaux cas de garde ont ensuite été ajoutés et exécutés seuls avec succès, soit **17 cas API + 1 qualification de montage** vérifiés. Ils couvrent création pending/liste/acceptation unique et état accepté en mémoire, aucun octroi, permission absente, entreprise étrangère, session révoquée, rôles interdits, révocation, expiration, destinataire incorrect, refus d'un bearer métier pour accepter, doublon/validation, origine étrangère, UUID non reflété et capacité fermée.

Le premier essai API avait révélé l'enregistrement de hooks SQLAlchemy sur le harness simulé ; la fixture a été adaptée au même mécanisme que RBAC-02, sans changement des gardes interdisant PostgreSQL/réseau. Aucune autorisation applicative n'a été assouplie.

```powershell
# Depuis frontend
npm.cmd test -- --watch=false --include=src/app/features/auth/company-invitations.spec.ts --include=src/app/features/auth/company-users.spec.ts
```

Le premier passage Angular corrigé a validé **21 cas** (8 nouveaux et 13 RBAC-02). Après ajout des tests de transport et du formulaire destinataire, seul company-invitations.spec.ts a été relancé : **13 tests réussis**. Bilan : **26 cas Angular distincts vérifiés**, dont les 13 RBAC-02 directement concernés. Le contrôle final de disponibilité 503 a été vérifié sur les cas de transport concernés.

Couverture Angular : actions indisponibles sans capacité, adresse invalide, rôle fixe reader, confirmation sans annonce d'e-mail, statuts et révocation, erreurs 401/403, rafraîchissement des collaborateurs, scope et DTO stricts sans secret, bearer privé existant et expiration de session ; destinataire fermé par défaut, formulaire sous provider synthétique uniquement, retrait du fragment et refus d'un secret en query. Les contrôles DOM mobile RBAC-02 restent distincts d'une recette visuelle réelle.

Une erreur de parenthèse du nouveau validateur TypeScript a été corrigée après le premier essai de compilation du runner. Aucun build de déploiement, navigateur authentifié ou remplacement du build actif. **Aucune validation PostgreSQL réelle ou concurrence réelle annoncée** ; les résultats RBAC-03B/C/D ci-dessous restent historiques.

### Liste courte des prérequis restants

1. **Identité et remise réelles** : qualifier l'émetteur AUTH-MVP à finalité restreinte, son attestation persistée et l'exclusion stricte des loaders métier ; implémenter le provider InvitationIdentityFlow et le parseur serveur correspondants ; qualifier un canal confidentiel de remise, sans mail réel dans cette mission. Les points d'injection seuls ne remplissent pas ces conditions.
2. **SQL et lanceur** : préparer le delta complet de schéma/qualification (inv_0001_company_invitations reste non exécutée), le mécanisme de finalisation limité, les droits exacts et le raccordement du lanceur Alembic. Le lanceur actuel ne sait pas activer cette révision de façon qualifiée. Ne pas inventer une commande --flag ou substituer une simple commande upgrade head aux contrôles existants.
3. **Autorisations distinctes et recette** : faire revoir les plans/empreintes, préconditions et postconditions, puis autoriser explicitement la migration/ACL nécessaires et, séparément, la factory serveur, le build et le rechargement. Tant que 1 et 2 restent incomplets, aucune activation ne doit être demandée comme prête.

Les droits de colonnes décrits plus bas sont un diagnostic du besoin de l'adaptateur direct, pas un mandat. Aucun INSERT global sur company_memberships, aucune écriture dans membership_permissions et aucun octroi lié au nom reader. La variante de finalisation à capacité SQL étroite doit être validée avant déploiement ; la migration de table seule ne rend pas le parcours utilisable.

### Procédure de validation DEV, après ces autorisations

1. Lecture seule préalable avec configuration existante : vérifier l'identité exacte du cluster/base/role migrateur, la révision source et les ACL approuvées. Toute divergence ou commit incertain impose l'arrêt sans relance automatique.
2. Appliquer uniquement le plan persistant complet préalablement revu par le lanceur qualifié ; vérifier les contraintes, la révision, les ACL exactes et zéro octroi métier automatique avant commit, puis dans une nouvelle inspection en lecture seule. Aucune de ces opérations n'a été effectuée ici.
3. Après publication/rechargement distinctement approuvés, vérifier TLS/santé, disponibilité fermée sans prérequis, 401 sans session, 403 sans memberships:manage, et refus des API industrielles avec une preuve restreinte.
4. L'administrateur autorisé sélectionne son entreprise, ouvre Utilisateurs, saisit une adresse de recette existante approuvée et crée une invitation reader. Vérifier pending et confirmation de création, jamais un e-mail annoncé envoyé sans fournisseur ; vérifier l'absence de secret dans la liste.
5. Le destinataire reçoit le lien par le canal qualifié, ouvre /invitation, prouve son identité avec les credentials professionnels existants, puis accepte. Vérifier une seule appartenance, aucune permission implicite et le refus du rejeu. Ne pas créer un compte DEV ou élargir ses droits pour contourner la recette.
6. Actualiser la page administrateur : statut accepté et collaborateur réel. Vérifier une autre entreprise refusée, révocation/expiration et affichage ordinateur/mobile dans les seules limites d'une recette métier approuvée ; aucun test destructif ou de concurrence sur DEV.

Pas de rollback automatique supprimant des invitations ou appartenances. Garder les preuves et désactiver la capacité ; toute correction de données/ACL, migration inverse ou restauration de build nécessite un périmètre revu. Aucun nettoyage ni nouvelle infrastructure inclus.

## Historique RBAC-03B à RBAC-03D

Les sections suivantes conservent les constats et résultats des lots précédents. Pour l'état courant et les prochaines opérations, se référer à RBAC-03E en tête de document ; aucune ancienne proposition d'infrastructure ne constitue le plan courant.

## Résultat RBAC-03D : PostgreSQL non exécuté, éléments indépendants livrés

L'autorisation d'utiliser une base de tests isolée est acquise. Elle n'identifie toutefois pas un serveur réservé et n'autorise ni la création d'un conteneur/volume, ni l'utilisation ou la modification d'une ressource existante non qualifiée.

L'inspection ciblée des configurations et supports existants n'a trouvé aucune cible réservée à RBAC-03D, ni connexion dédiée attestant serveur/base/rôles/absence de consommateurs. Aucune variable de cible PostgreSQL de tests correspondante n'est configurée ; les valeurs d'éventuels secrets n'ont pas été affichées ni consultées. L'absence de configuration ne prouve pas qu'aucun serveur existe ; elle interdit de choisir une base présumée disponible.

Références vérifiées : `tests/p101_postgres/conftest.py` interdit les connexions réelles ; `tests/oidc_postgres_support.md` et `tests/oidc_postgres_bootstrap/README.md` décrivent des supports sans autorité applicable, avec un périmètre OIDC distinct ; `tests/b2b_postgres_qualification/README.md` ne fournit pas une cible ni un exécuteur de migration d'invitations autorisé. Aucun garde existant n'a été levé.

| Qualification demandée | Résultat de cette mission |
| --- | --- |
| Cible PostgreSQL effectivement utilisée | Aucune ; aucune connexion, même en lecture seule |
| Schéma et migrations exécutés en test | Aucun |
| Création/lecture réellement persistées | Non exécutées, cible non qualifiée |
| Contraintes, révocation, expiration et isolation sur PostgreSQL | Non exécutées ; résultats unitaires antérieurs conservés séparément |
| Deux connexions et acceptations concurrentes réelles | Non exécutées ; aucun résultat simulé annoncé comme preuve PostgreSQL |
| Identité restreinte | Chargeur conditionnel de liaison au credential implémenté ; émetteur et attestation de finalité toujours absents |
| Délégation | Proposition reader sans octroi conservée ; DEFAULT_DELEGATION reste vide |

### Proposition RBAC-03D remplacée par RBAC-03E

La proposition d'une nouvelle instance/base de tests est retirée du plan courant. RBAC-03E interdit cette création et utilise uniquement les validations isolées sans PostgreSQL réel dans cette mission. Aucun nouveau chantier d'infrastructure n'est engagé.

## Règles effectivement codées

`backend/app/core/company_invitations.py` contient les propositions métier, les projections publiques et le service. `backend/app/company_invitation_store.py` fournit désormais son adaptateur PostgreSQL opt-in, non raccordé au runtime DEV. Les snapshots typés ne constituent pas une preuve d'authentification ; leur provenance et leurs verrous sont les obligations des adaptateurs serveur de confiance.

| Règle | Implémentation |
| --- | --- |
| Initier | Session vérifiée par le port, `CurrentCaller` frais et `decide_authorization` existant avec `memberships:manage`, entreprise active exacte. Le rôle company_admin seul ne suffit pas. |
| Délégation | `DelegationPolicy` ne reconnaît que les valeurs exactes de l'enum `Role`. `DEFAULT_DELEGATION` est vide. Aucun paramètre HTTP ou configuration cliente ne peut installer une politique. |
| Intentions sans délégation | Une invitation sans rôle demandé peut être proposée et stockée par un futur adaptateur. Elle n'est pas acceptable ; elle n'accorde rien. Pas d'acceptation suivie d'un choix silencieux de rôle. |
| Adresse | Réutilisation de `normalize_email` AUTH-MVP : ASCII borné, trim/lower, un seul @, pas d'espaces internes ; aucun alias, octroi par domaine ou adoption d'identité externe. Il s'agit de la validation MVP, pas d'une preuve de boîte mail ou d'une validation complète de délivrabilité. |
| Secret | `secrets.token_urlsafe(32)` ; seule une empreinte SHA-256 avec séparation de domaine est dans `Invitation`. Secret et snapshots exclus des repr. Le secret ne figure pas dans la projection publique. |
| Création | Vérification du doublon pending entreprise/adresse, échéance de 24 heures, aucun accès immédiat. Résultat `DeliveryProposal` remis uniquement après sortie réussie de la transaction. Ce résultat interne n'est ni une réponse API ni une preuve d'envoi. |
| Liste | Permission et entreprise revérifiées, pages de 20 bornées, contrôle de toutes les entreprises retournées par le port. Statut expired projeté à l'heure serveur sans prétendre avoir modifié le stockage. |
| Révocation | Permission et entreprise revérifiées ; invitation pending non expirée seulement, sous verrou. |
| Acceptation | Identité restreinte validée via les contrats de session existants ; liaison exacte user/issuer/subject/e-mail du credential local ; entreprise et auteur encore autorisés, état pending, délai exclusif, secret exact et rôle explicitement approuvé. |
| Appartenance | Unicité user/entreprise exigée, y compris contre une appartenance inactive ; aucune réactivation ou modification de rôle existant. Création et consommation dans une seule transaction. L'objet résultant a toujours `permissions=frozenset()`. |
| Accès métier | L'identité seule et l'appartenance sans octroi ne permettent pas d'ouvrir le profil métier ou d'obtenir une permission existante. Aucun bearer métier émis par ce module. |

Les erreurs de refus portent uniquement le code constant `INVITATION_REFUSED`, sans adresse, secret ou empreinte dans le message. Les routes futures devront reprendre les conventions 401/403/503 du projet ; aucune nouvelle convention HTTP n'est annoncée disponible.

## Délégations encore soumises à validation

| Rôle existant persisté | Plafond actuel | Décision RBAC-03B |
| --- | --- | --- |
| reader | Permissions de lecture possibles avec octrois explicites | Non délégable par défaut ; aucun octroi créé |
| technician | Lectures et maintenance:write possibles avec octrois explicites | Non délégable par défaut ; validation distincte requise |
| company_admin | Plafond administratif incluant memberships:manage, selon les contrats existants | Non délégable par défaut ; validation privilégiée distincte requise |
| Rôle plateforme, inconnu ou sept rôles cibles futurs | Aucun rôle correspondant dans le modèle courant | Refus inconditionnel |

Le plafond n'est pas un ensemble de permissions à copier. La politique synthétique reader utilisée dans les tests appartient uniquement au module de tests et ne constitue pas une approbation de délégation en production. Pour reprendre, approuver explicitement le ou les rôles déléguables ; ne pas convertir le rôle de l'auteur en autorité universelle.

### Proposition de liste blanche, à approuver

Proposition initiale : **reader uniquement**, pour enregistrer un rattachement de collaborateur au niveau de responsabilité le plus bas existant. Cette délégation ne donnerait aucune permission industrielle : ses octrois resteraient vides, comme dans le code actuel. Le collaborateur n'obtiendrait donc pas automatiquement un profil métier utilisable. Toute attribution de lecture effective relèverait d'une opération distincte explicitement approuvée.

`technician` est exclu de cette proposition : son plafond permet maintenance:write, une responsabilité opérationnelle qui nécessite une décision séparée. `company_admin` est exclu : son plafond permet la gestion des appartenances et d'autres écritures, ce qui dépasse une invitation de premier niveau. Aucun rôle plateforme n'est persisté ou sélectionnable.

Correspondance exacte des plafonds Python/ORM existants :

- reader : companies:read, assets:read, measurements:read, predictions:read.
- technician : mêmes lectures, plus maintenance:write.
- company_admin : mêmes lectures et maintenance:write, plus memberships:manage, predictions:analyze, companies:update.

Ces plafonds ne prouvent ni l'application d'une migration ni des octrois DEV. companies:create est hors plafond de tous ces rôles. **La proposition reader n'a pas été ajoutée à DEFAULT_DELEGATION, qui reste vide.**

## Identification restreinte sans appartenance : contrat et intégration restante

Le contrat `RestrictedIdentity` réutilise `SessionRecord`, `SessionReference` et `evaluate_session` AUTH-MVP : expiration, révocation et état du compte restent obligatoires. Le port `identity` doit charger une session **persistée pour l'acceptation uniquement**, puis relire le credential et son lien d'identité sous verrous. Un token d'invitation ne remplace jamais la preuve d'identité. L'e-mail client ou une session métier rebaptisée côté navigateur ne sont pas recevables.

Parcours conçu pour un compte local existant :

1. Recevoir l'invitation par un futur transport confidentiel approuvé.
2. Vérifier le mot de passe local avec le mécanisme Argon2id existant, les limites d'essais, le compte actif et le lien exact credential/identité. Ne pas modifier le comportement du login métier actuel.
3. Utiliser le même système de sessions avec une finalité persistée `invitation_acceptance`, distincte de `business`, et une séparation de référence/digest. Les loaders métier devront explicitement refuser cette finalité, même si le compte possède déjà des droits dans une autre entreprise. Ne pas appeler simplement `create(require_company_access=False)` dans le magasin actuel : ses sessions n'ont pas encore cette séparation.
4. Charger exclusivement cette preuve dans le futur endpoint d'acceptation. Relire le credential dans la transaction ; un changement d'adresse, de lien ou une révocation doit invalider la correspondance.
5. Ne pas convertir automatiquement la preuve restreinte en accès industriel après acceptation. Sans octroi effectif, la nouvelle appartenance reste sans accès métier ; la connexion normale ne doit pas être assouplie pour masquer cette situation.

**Non implémenté :** l'émetteur et le stockage de cette finalité, ses loaders distincts, sa qualification et le transport sécurisé du secret. Aucun mécanisme alternatif de session ou fournisseur d'identité n'a été créé. Le contrat est testable avec des snapshots synthétiques ; il ne certifie pas une authentification réelle.

Pour une adresse sans compte local, le provisionnement reste administratif, via les mécanismes existants et une autorisation distincte. Le bootstrap actuel n'est pas un endpoint d'inscription, exige des permissions explicites et n'est pas appelé par ce module. La politique d'onboarding d'un compte sans octroi reste à définir ; ne pas attribuer un droit de lecture uniquement pour rendre son login possible. Aucun rapprochement automatique avec une identité Google par e-mail.

## Stockage, atomicité et adaptation minimale des privilèges

`InvitationStore.transaction` et `InvitationTransaction` définissent une transaction unique avec verrous conservés, horloge serveur et confirmation de commit avant retour. Aucun adaptateur par défaut n'est monté. `PostgresInvitationStore` réutilise explicitement `B2BRouteRuntime`, son `SqlRuntime`, sa configuration de transaction et son chargeur de caller existants. L'opération `accept` n'autorise aucun appel d'attribution de permissions : le port ne comporte qu'une insertion d'appartenance sans octrois.

### Adaptateur PostgreSQL réellement codé

- Construction sans connexion, découverte de configuration ou moteur supplémentaire. PostgreSQL obligatoire ; echo/debug SQL interdits et hide_parameters exigé, y compris avant chaque transaction.
- Une session SQL existante par opération, search_path/délais/isolation configurés par le runtime existant ; garde de qualification serveur obligatoire sur cette même session. Cette garde doit attester la cible, la révision, le schéma et les ACL ; aucun drapeau de navigateur ne la remplace.
- Création : clé de verrou transactionnel `pg_advisory_xact_lock` dérivée de l'entreprise/adresse, clôture des anciens pending expirés et vérification de doublon. L'index unique partiel reste la dernière barrière contre une course d'insertion.
- Insert explicite des colonnes de l'invitation, uniquement empreinte de secret. Projection publique sans empreinte/jeton ; liste filtrée en SQL par company_id, ordre stable created_at/id, pagination bornée par le service et vérification défensive des lignes retournées.
- Acceptation/révocation : invitation chargée avec FOR UPDATE, filtrée par entreprise du gestionnaire ou par adresse issue de la preuve restreinte vérifiée. Aucune recherche non authentifiée par secret seul.
- Autorité de l'auteur : jointure des vrais compte/appartenance/octroi persistés, états actifs, rôle company_admin et octroi exact memberships:manage, verrouillés FOR SHARE. Pas d'identité vérifiée inventée à partir d'un user_id.
- Finalisation préparée : INSERT d'appartenance limité à user_id/company_id/state/role, sans écriture dans membership_permissions ; preuve de correspondance liée à l'invitation verrouillée. UPDATE de consommation conditionné à pending et expires_at > clock_timestamp(), avec contrôle d'une seule ligne modifiée.
- Contrôle avant commit : caller de gestion revérifié, ou preuve restreinte rechargée et comparée ; aucune appartenance insérée ne peut être validée sans consommation correspondante et délai encore valide. Rollback sur exception, erreurs de stockage publiques constantes et sans chaîne d'erreur SQL ; aucun retry automatique, même après erreur de commit.
- Les collisions de l'index pending et de l'unicité user/company deviennent un refus constant sans détails SQL. Les autres erreurs deviennent INVITATION_STORAGE_UNAVAILABLE. Un échec de commit n'est jamais annoncé comme définitivement annulé.

Le modèle Company ne possède pas de champ d'état active/suspended : `company_active` vérifie donc son existence sous verrou partagé, sans inventer un cycle de vie. L'appartenance active et l'état du compte sont vérifiés par les contrôles existants. Les verrous de ligne et l'index sont codés ; leur comportement concurrent réel et les interactions d'ordre de verrous avec les autres opérations restent à qualifier sur PostgreSQL isolé. Les délais configurés bornent les attentes ; une erreur de verrou entraîne un refus/rollback sans répétition.

### Point bloquant exact de l'identité restreinte

L'interface `RestrictedIdentityLoader.load_locked` dispose maintenant d'un composant conditionnel `LocalRestrictedIdentityLoader`, dans `backend/app/restricted_invitation_identity.py`. **Il ne constitue pas un émetteur ni une preuve de finalité restreinte à lui seul.** Par défaut, `identity_loader=None` dans le magasin et `purpose_guard=None` dans le chargeur provoquent un refus avant toute restitution d'identité ou insertion d'appartenance. Aucun de ces composants n'est monté dans DEV.

Garanties réellement codées dans le chargeur :

- Réutilisation de `PostgresApplicationSessionStore._load` sur la même transaction : verrous utilisateur/session/lien d'identité, compte actif, expiration absolue/inactive, révocation et rotation. Le loader ne crée pas de session et n'appelle pas l'admission de login.
- Transaction déjà ouverte, même moteur PostgreSQL que le magasin de sessions, absence d'objets ORM à flusher et paramètres SQL masqués. L'adaptateur d'invitations refuse un chargeur concret lié à un autre magasin de sessions.
- Lecture des seules colonnes d'identification du credential local et du lien externe exact (user_id, credential_id, external_identity_id, email, issuer, subject). Aucun password_hash lu, ni vérification de possession de boîte mail inventée.
- Comparaison stricte du credential_id avec le subject authentifié, du lien d'identité et de l'adresse normalisée. Le verrou utilisateur acquis par AUTH-MVP protège cette lecture selon le contrat administratif existant : toute modification de credential doit verrouiller cet utilisateur puis révoquer les sessions dans la même transaction. Pas de nouveau droit UPDATE sur local_credentials pour prendre un verrou de lecture.
- Heure serveur recontrôlée après lecture ; une session expirant pendant celle-ci est refusée. Les erreurs publiques détachent leurs chaînes SQL/driver.
- Obligation d'un `RestrictedPurposeGuard` serveur qualifié : il doit attester, à partir d'une source persistée sous verrous, l'émission pour invitation_acceptance, le destinataire, les délais/révocations et l'impossibilité d'accès par les loaders métier. Aucun booléen client, rôle ou jeton d'invitation ne remplace cette preuve. Un retour booléen est refusé. Les guards synthétiques des tests ne prouvent pas cette propriété.
- La comparaison finale de l'adresse invitée, de l'entreprise et du secret, ainsi que l'usage unique, restent dans la logique et la transaction d'invitation existantes. Aucun octroi de permissions ni rattachement d'un compte inconnu n'est réalisé par le chargeur.

AUTH-MVP ne persiste toujours pas une finalité invitation-only distincte et ses loaders métier ne sont pas qualifiés pour la refuser explicitement. Le stockage du secret d'invitation ne résout pas ce manque. Aucun émetteur, validation de boîte e-mail, ouverture du login sans appartenance ou nouveau fournisseur d'identité n'a été inventé. Ainsi, l'acceptation est codée derrière son contrat mais reste indisponible en exécution réelle.

Un compte local inexistant reste à provisionner par le mécanisme administratif approuvé ; le chargeur refuse l'absence de credential et n'effectue aucun INSERT de compte. Un compte existant avec une session métier valide ne devient pas restreint par simple appel à ce loader : l'attestation manque par défaut et doit explicitement refuser la finalité business. Une identité restreinte ne crée aucune permission industrielle avant ou après une appartenance sans octroi.

### Plan minimal des droits SQL, non appliqué

L'adaptateur direct est qualifiable avec un exécuteur de tests isolé autorisé ; il n'est pas utilisable avec les ACL DEV actuelles. Le plan suivant décrit **les droits de colonnes supplémentaires nécessaires au code direct**, à revoir avant toute exécution, et ne vaut pas autorisation pour ui47_app :

```sql
-- Stockage des invitations : seuls les droits de colonnes utiles.
GRANT SELECT (id, company_id, email, author_id, requested_role, secret_digest,
              created_at, expires_at, state, accepted_at, accepted_by, membership_id)
ON TABLE public.company_invitations TO ui47_app;
GRANT INSERT (id, company_id, email, author_id, requested_role, secret_digest,
              created_at, expires_at, state, accepted_at, accepted_by, membership_id)
ON TABLE public.company_invitations TO ui47_app;
GRANT UPDATE (state, accepted_at, accepted_by, membership_id)
ON TABLE public.company_invitations TO ui47_app;

-- Finalisation uniquement, à ne pas appliquer tant que l'identité n'est pas qualifiée.
GRANT INSERT (user_id, company_id, state, role)
ON TABLE public.company_memberships TO ui47_app;
```

Les droits UPDATE de quelques colonnes de la nouvelle table suffisent pour ses verrous FOR UPDATE ; aucun UPDATE global ou de son e-mail/rôle/empreinte n'est requis. Les SELECT et droits de verrouillage sur comptes, permissions, entreprises et appartenances existent dans le contrat AUTH-MVP ; aucun élargissement de ces lectures n'est proposé. Aucun droit d'écriture sur local_users, external_identities, local_credentials, membership_permissions ou application_sessions n'est ajouté par cet adaptateur.

L'id d'appartenance est généré par le mécanisme existant : si sa séquence exige un droit supplémentaire, identifier exactement cette séquence avec `pg_get_serial_sequence('public.company_memberships','id')` lors d'une future revue autorisée, vérifier ses ACL, puis prévoir **USAGE sur cette seule séquence** si manquant. Aucun GRANT sur toutes les séquences, aucune déduction de son nom et aucun SELECT de séquence inutile. Cette identification n'a pas été exécutée ici.

Le contrôle `app.auth_mvp.check_rights` attend actuellement l'absence d'INSERT d'appartenance ; il devra être adapté et qualifié séparément avant de pouvoir considérer ce plan pour DEV. Une solution limitant la finalisation à une fonction contrôlée reste préférable pour ne pas donner l'insertion directe d'appartenances au runtime : elle nécessitera un adaptateur et un contrat de preuve distinctement revus. Aucun SQL de fonction ni GRANT EXECUTE non qualifié n'est livré. La migration préparée reste owner-only et n'exécute aucun des GRANT ci-dessus. Aucun droit SQL global, superuser, DDL, DELETE ou modification des sessions n'est nécessaire au présent adaptateur.

Le futur adaptateur doit garantir :

- Verrous sur session, compte et credential ; état de l'entreprise et autorité effective de l'auteur relus dans la transaction. Le retrait de son droit invalide l'acceptation.
- Verrou exclusif de l'invitation et relecture de l'heure après attente ; une échéance atteinte est refusée.
- Sérialisation des doublons pending entreprise/e-mail. Un pending expiré doit être clôturé sous le même verrou avant renouvellement ; le service seul ne peut pas remplacer l'index unique.
- Unicité existante `(user_id, company_id)` comme protection finale, sans réactivation d'appartenance inactive.
- Insertion d'appartenance et transition accepted atomiques ; aucun retour de succès avant commit ; aucune répétition automatique après erreur ou commit incertain.
- Ordre global de verrous compatible avec AUTH-MVP, notamment si l'auteur et le destinataire sont deux utilisateurs différents. La preuve de concurrence PostgreSQL reste à qualifier.

### Schéma et migration préparés, non exécutés

- Modèle : `backend/app/models/company_invitation.py`.
- Révision : `backend/auth_mvp_migrations/versions/inv_0001_company_invitations.py`, fille de `perm_0001_companies_update`.
- Une seule nouvelle table : `company_invitations`, avec UUID, entreprise, e-mail normalisé, auteur, rôle demandé nullable, empreinte unique, état, dates et preuve d'acceptation (accepted_at, accepted_by, membership_id).
- FK restrictives vers entreprises, comptes et appartenance ; contraintes de rôle, état, temps et cohérence de l'acceptation ; index unique partiel pending sur entreprise/e-mail.
- La consommation doit vérifier que l'appartenance créée correspond au destinataire et à l'entreprise : les FK individuelles du schéma ne suffisent pas à prouver cette correspondance.
- La révision ne touche aucune table existante, session, appartenance ou permission. Aucun GRANT. Le SQL préparé retire les ACL de PUBLIC et ui47_app sur la seule nouvelle table, afin de ne pas hériter de droits par défaut.
- L'upgrade refuse toute opération sans autorisations serveur explicites `auth_mvp_explicit`, `rbac03_schema_explicit` et garde d'identité approuvée. Cette garde devra vérifier cluster/base/propriétaire/révision source exacte et absence de table préexistante.
- L'environnement Alembic et le lanceur actuels ne sont pas adaptés pour activer cette révision. Aucun chemin d'exécution DEV n'est annoncé qualifié. Les tests compilent le DDL PostgreSQL sans connexion ; seuls les refus de garde sont appelés.
- Le downgrade refuse toute suppression automatique, afin de conserver invitations et preuves d'acceptation. Un retour arrière éventuel devra être revu séparément, après contrôle des données.

Cette migration de table seule est insuffisante pour l'identification restreinte et la finalisation réelle. Une adaptation séparément revue des sessions/qualification et du chemin d'écriture restera nécessaire. Il n'est pas justifié de donner INSERT global sur company_memberships, UPDATE de ses rôles ou un droit d'écriture sur membership_permissions à ui47_app.

Option minimale à étudier pour la finalisation : une opération SQL étroitement contrôlée, appartenant au rôle propriétaire, avec seul droit EXECUTE applicatif, validation complète de la session restreinte et de l'invitation à l'intérieur de la transaction, search_path fixé et refus PUBLIC. Une fonction SECURITY DEFINER ne doit pas se contenter d'identifiants/assertions fournis par l'appelant. Aucun SQL de cette fonction ou GRANT EXECUTE n'est livré tant que le contrat de preuve restreinte n'est pas qualifié. Ne pas connecter le runtime avec les credentials migrateur.

## Intégration Angular préparée

La page Utilisateurs existante affiche, pour le contexte autorisé, un statut non interactif : « Invitations indisponibles : stockage et identification du destinataire non activés. » Aucun bouton actif, formulaire de fausse création, sélecteur de rôle ou lien secret n'est ajouté. La liste RBAC-02 reste disponible.

Cette modification est uniquement dans les sources et les tests. **Le build actif sur 4443 n'est pas remplacé** ; ce message n'est donc pas annoncé publié. Une activation future devra exiger permission et capacité serveur qualifiée, pas un simple indicateur client.

## Tests ciblés et limites

### RBAC-03D : identité et non-régression directement affectée

```powershell
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_restricted_invitation_identity.py tests/core/test_company_invitation_store.py -q -p no:cacheprovider
```

**46 tests unitaires réussis en 2,54 secondes : 23 nouveaux cas d'identité et les 23 cas d'adaptateur directement affectés par la liaison de runtime.** Connexions moteur/psycopg interdites par les fixtures ; sessions, SQL et attestations de finalité simulés explicitement. Couverture nouvelle : absence d'autorité de finalité, liaison locale exacte, credential inconnu ou incohérent, session rejetée/révoquée/expirée et compte inactif, refus de booléen de finalité, refus du parcours business, jeton d'invitation insuffisant, expiration pendant lecture, autre moteur/transaction sale/logging non sûr, assainissement des erreurs et rejet d'un autre runtime.

Tests PostgreSQL d'intégration : **non exécutés**. Tests de concurrence PostgreSQL réelle : **non exécutés**. Les suites RBAC-03B et Angular n'ont pas été relancées ; leurs résultats ci-dessous sont historiques. Aucun build, migration ou accès réseau n'a été nécessaire aux tests exécutés ici.

### RBAC-03C : tests nouveaux uniquement

```powershell
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_company_invitation_store.py -q -p no:cacheprovider
```

**23 tests réussis**, en 2,10 secondes. Aucune suite RBAC-03B/Angular déjà validée n'a été répétée. Couverture : transaction/qualification/configuration communes, revalidation avant commit, protections de logs SQL, erreurs et commit incertain sans retry, absence de chargeur restreint, isolation, SQL de verrouillage/expiration/doublons, insertion d'empreinte, refus des trois rôles par défaut, liste stable et filtrée, révocation conditionnelle, octroi réel de l'auteur, refus d'appartenance sans identité, refus d'appartenance orpheline, préparation de consommation sans permissions et conflits d'unicité assainis.

Ces tests compilent le vrai SQL PostgreSQL et injectent des résultats/transactions simulés ; ils n'attestent **ni création/lecture durable, ni usage unique concurrent sur PostgreSQL réel**. Le chargeur de preuve et la politique reader présents dans un seul cas positif sont synthétiques et confinés au test.

### Disponibilité PostgreSQL isolée

Aucune destination de tests ni autorisation opérationnelle applicable à RBAC-03C trouvée dans les mécanismes inspectés ; aucune variable de configuration de cible test correspondante n'est présente. `tests/p101_postgres/conftest.py` interdit les connexions réelles. Les supports OIDC inspectés décrivent une autorité indisponible et un périmètre propre à oidc_transactions ; ils ne peuvent pas autoriser des écritures d'invitations. Aucun inventaire Docker/PostgreSQL, sondage réseau, accès aux secrets, connexion DEV ou démarrage de conteneur n'a été entrepris.

Restent à exécuter sur une cible isolée explicitement attestée et autorisée : migration/gardes/ACL, création et relecture après commit dans deux sessions indépendantes, isolation de deux entreprises, renouvellement après expiration, révocation persistée, acceptation unique, deux acceptations concurrentes réelles, course révocation/acceptation et expiration pendant attente, doublon d'appartenance et contrôle indépendant d'absence d'octrois. Sans cette cible et sans chargeur de preuve qualifié, aucun de ces tests n'est déclaré réussi. Ne jamais substituer industrial_predict_dev.

### Résultats antérieurs RBAC-03B conservés, non réexécutés

Commandes depuis la racine :

```powershell
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_company_invitations.py tests/core/test_company_invitation_schema.py -q -p no:cacheprovider
```

Premier passage : **44 tests réussis**. Cinq cas supplémentaires ont ensuite été ajoutés et vérifiés séparément :

```powershell
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_company_invitations.py::test_default_service_cannot_persist_a_delegation tests/core/test_company_invitations.py::test_business_session_is_not_a_restricted_identity_proof tests/core/test_company_invitations.py::test_identity_only_and_zero_grant_membership_cannot_open_business_profile -q -p no:cacheprovider
```

**5 tests réussis**, soit **49 cas RBAC-03B réussis** au total (45 métier et 4 schéma/gardes). La suite complète n'a pas été répétée après ajout de ces seuls cas de tests.

Non-régression ciblée :

```powershell
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_company_users.py -q -p no:cacheprovider -o faulthandler_timeout=20
```

**14 tests RBAC-02 réussis**, avec les 56 avertissements existants `datetime.utcnow`. Un premier essai combinant les cinq nouveaux cas et RBAC-02 a été interrompu après blocage dans le bac à sable ; il n'est pas compté comme une suite réussie. Les cinq cas ont été exécutés seuls, puis RBAC-02 hors du bac à sable, avec ses gardes interdisant les accès réseau/PostgreSQL intactes. Aucun code ou contrôle de sécurité n'a été assoupli pour obtenir ces résultats.

Couverture : délégation refusée par défaut pour les trois rôles, permission absente, entreprise étrangère, session refusée, adresse invalide, doublon normalisé, destinataire/lien erronés, secret absent/invalide, expiration/révocation/réutilisation, absence d'octroi, auteur devenu non autorisé, entreprise inactive, appartenance préexistante, rollback et refus du profil métier. La projection publique refuse les lignes d'une autre entreprise et omet les secrets. Le repr n'expose pas le jeton.

Deux threads utilisent un adaptateur de test en mémoire avec verrou et restauration transactionnelle : un seul gagnant, une seule appartenance. Ce test valide l'orchestration et le contrat ; il ne prouve ni les verrous PostgreSQL ni le comportement d'un endpoint ou d'une preuve d'identité réelle. Les tests DDL ne créent aucune base/table.

Depuis `frontend` :

```powershell
npm.cmd test -- --watch=false --include=src/app/features/auth/company-users.spec.ts
```

**13 tests Angular réussis**, incluant le nouveau statut d'indisponibilité, l'absence d'action/formulaire trompeur et les cas RBAC-02 existants (permission, isolation, erreurs, pagination, contexte et contrôle DOM mobile). Ce n'est pas une nouvelle recette visuelle DEV. La compilation liée au runner de tests n'est pas un build de déploiement.

## Prochaine opération nécessitant une autorisation

**Aucune commande DEV à exécuter maintenant.** Le plan courant est celui de RBAC-03E en tête du document : pas de provisionnement d'infrastructure. La politique reader candidate est codée mais non activée ; identité restreinte, finalisation SQL et publication doivent être qualifiées et autorisées séparément.

Ensuite : implémenter/qualifier le chargeur et l'émetteur de preuve restreinte, tester réellement l'adaptateur PostgreSQL et son chemin final de privilèges, préparer le transport confidentiel de test et le delta complet de schéma/ACL avec ses empreintes, puis soumettre l'opération persistante exacte à approbation séparée. Ne pas appliquer la seule migration de table comme si elle activait la fonctionnalité.

Après stockage et sécurité qualifiés : tests de concurrence réels isolés autorisés, adaptation contrôlée du lanceur, publication approuvée du frontend et recette Angular. La recette devra vérifier création versus livraison, liste scoped, révocation/expiration, identité destinataire et usage unique, absence d'accès avant appartenance et absence de permissions implicites après. Aucun e-mail réel requis pour ce premier incrément.

Avant une future activation DEV, présenter dans une approbation distincte : identités/révisions exactes, schéma complet (dont finalité de preuve et exclusion métier), mécanisme restreint de finalisation, droits de colonnes/EXECUTE/éventuelle séquence exacts, qualifications et empreintes SQL, préconditions et postconditions transactionnelles et inspection indépendante. Aucun INSERT global sur company_memberships n'est proposé. La variante de droits de colonnes RBAC-03C ci-dessus reste une description des besoins de l'adaptateur direct, pas une autorisation de l'appliquer ; elle ne résout pas à elle seule le contrôle SQL de délégation. Le choix d'un mécanisme de finalisation restreint doit être revu avant toute attribution de ces droits.

Retour arrière : conserver invitations et preuves ; désactiver la capacité plutôt que supprimer les données. Pas de downgrade destructeur, de révocation spéculative de droits préexistants ni d'annulation automatique d'appartenances. En cas d'erreur ou de commit incertain, arrêt, diagnostic en lecture seule et aucune relance automatique.

## Périmètre et protections

Créés : module métier, modèle d'invitation, révision préparatoire, deux fichiers de tests backend. Modifiés : template Utilisateurs, tests Angular existants et présent document uniquement.

Delta RBAC-03C : création de `backend/app/company_invitation_store.py` et `tests/core/test_company_invitation_store.py` ; mise à jour du descriptif du module `backend/app/core/company_invitations.py` et du présent document. La migration, les sources Angular et tous les travaux RBAC-03B sont conservés sans autre modification. La page Utilisateurs reste sans bouton d'invitation actif et le build servi reste inchangé.

Delta RBAC-03D : création de `backend/app/restricted_invitation_identity.py` et `tests/core/test_restricted_invitation_identity.py` ; contrôle de liaison au même magasin dans `backend/app/company_invitation_store.py` ; mise à jour du présent document uniquement. Aucun émetteur, endpoint ou guard de finalité persistée activé. Branche et HEAD inchangés, index vide ; onze exclusions et travaux préexistants conservés.

Aucune modification PostgreSQL DEV, migration exécutée, attribution de permission, création de compte, connexion d'identité réelle, e-mail, Docker, remplacement du build actif ou redémarrage 4443. Les cinq ACT-5 et les six outils historiques restent préservés. Aucun staging, commit, push ou RBAC-04.

Delta RBAC-03E : routeur API d’invitations, raccordement optionnel au runtime et fallback Angular ; politique READER_CANDIDATE distincte du défaut fermé ; transport privé, DTO, formulaire et liste dans Utilisateurs ; composant d’acceptation conditionnel, tests API et Angular associés. Aucun fichier ACT-5 ou historique exclu touché, aucun staging/commit/push.
