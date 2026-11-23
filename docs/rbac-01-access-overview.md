# RBAC-01 — Consultation de mes accès professionnels

Date : 23 novembre 2026. Livraison de consultation uniquement, sur l'application Angular et le runtime AUTH-MVP existants.

## Contrats réutilisés et limites du stockage

L'identité est celle du bearer de session professionnelle, validé par `PostgresApplicationSessionStore`. Le serveur relit sous les verrous existants l'état du compte, la session, les appartenances et leurs permissions. Ni le domaine e-mail ni un rôle fourni par Angular ne constituent une preuve d'autorisation.

`company_memberships` connaît un rôle par couple utilisateur/entreprise : `reader`, `technician` ou `company_admin`. `membership_permissions` porte les octrois explicites, bornés par le plafond de ce rôle. Un plafond est une limite, jamais un octroi automatique. Aucun modèle, plafond, compte, permission ou schéma SQL n'a été modifié pour RBAC-01.

L'entreprise courante n'est pas enregistrée dans la session SQL. Angular conserve le contexte choisi et transmet `X-Company-ID` ; le backend vérifie l'appartenance active à cette entreprise à chaque consultation. Le nouvel écran peut aussi sélectionner une entreprise présente dans le profil professionnel, même si ses permissions ne suffisent pas au dashboard. Cela n'ouvre aucune route métier supplémentaire.

Le modèle actuel ne contient **aucune affectation utilisateur/site**. L'existence de sites métier rattachés à une entreprise n'est pas une affectation d'autorisation. `siteIds: null` signifie « information non disponible », jamais « tous les sites » ou « aucun site ». Aucun périmètre restreint de site ne peut être inventé ni qualifié avec ce stockage.

Les noms d'utilisateur/entreprise sont actuellement `null` dans le DTO professionnel existant. L'écran affiche donc les identifiants fiables (« Utilisateur nº … », « Entreprise nº … »), ou les noms du profil s'ils sont réellement fournis. L'endpoint ne divulgue ni e-mail, identité externe, jeton, cookie, hash de mot de passe ni autre donnée de session.

## Référentiel métier cible de sept rôles

Ce référentiel décrit les responsabilités attendues. **Seuls les trois identifiants historiques sont persistables aujourd'hui** ; aucune migration n'est lancée et aucun utilisateur ne reçoit un nouveau rôle. Les correspondances ci-dessous sont des intentions métier, pas une transformation exécutée ni une liste de droits accordés.

| Rôle cible | Responsabilité | Correspondance actuelle / capacité manquante |
| --- | --- | --- |
| `platform_super_admin` | Administration de la plateforme et des entreprises | Aucun rôle plateforme dans les appartenances B2B. `companies:create` existe comme constante réservée mais n'est autorisée dans aucun plafond B2B ; aucune administration plateforme livrée ici. |
| `company_admin` | Responsabilité des accès et informations de son entreprise | Identifiant existant. Peut recevoir explicitement les permissions de lecture, `companies:update`, `maintenance:write`, `memberships:manage`, `predictions:analyze`, dans les limites de la politique. Le nom du rôle n'accorde aucune de ces permissions. |
| `site_manager` | Pilotage d'un ou plusieurs sites autorisés | Ni rôle ni affectations de site persistés. Les lectures existantes restent à portée entreprise ; aucune nouvelle permission de gestion de site n'est définie ici. |
| `maintenance_manager` | Planification et coordination de la maintenance | Rôle non persisté. `maintenance:write` est un identifiant existant, mais ce rôle et son périmètre doivent être définis séparément. |
| `technician` | Consultation du parc et interventions autorisées | Identifiant existant, plafond de lecture et `maintenance:write`, uniquement avec octrois explicites. Aucun accès implicite ou affectation de site déduite. |
| `industrial_analyst` | Analyse industrielle et exploitation des prédictions | Rôle non persisté. `predictions:read` et `predictions:analyze` existent, mais aucune association automatique avec un rôle futur. |
| `viewer_auditor` | Consultation et vérification, sans administration | Rôle cible non persisté. `reader` est le rôle historique de lecture, affiché tel quel avec le libellé « Lecteur » ; il n'est pas renommé silencieusement. |

Les permissions futures de gestion des sites, validation de maintenance, audit/export ou administration des utilisateurs ne sont pas codifiées par cette livraison. Aucun identifiant de permission fictif n'est présenté comme accordé.

## Permissions connues et surface actuelle

| Permission connue | Situation dans le parcours professionnel actuel |
| --- | --- |
| `companies:read` | Consultation des entreprises autorisées. |
| `companies:update` | PATCH de sa propre entreprise avec session, appartenance et octroi explicite ; AUTH-PERM est conservé. |
| `assets:read` | Lectures des sites, équipements, capteurs et vues maintenance exposées par le shell professionnel. |
| `measurements:read` | Consultation des mesures ; fait aussi partie des permissions du dashboard. |
| `predictions:read` | Permission définie dans les contrats existants ; aucune nouvelle route de prédictions n'est ouverte par RBAC-01. |
| `predictions:analyze` | Permission définie par les contrats P101/B2B existants ; aucun parcours d'analyse ajouté ici. |
| `maintenance:write` | Permission existante dans les plafonds ; aucune nouvelle écriture maintenance ouverte dans le shell local par RBAC-01. |
| `memberships:manage` | Permission existante dans le plafond administrateur ; aucun écran ni endpoint de gestion d'utilisateurs livré ici. |
| `companies:create` | Réservée à une future administration plateforme ; non accordable par les trois rôles B2B actuels. |

« Mes accès » affiche **uniquement les permissions effectives retournées pour l'appartenance demandée**, pas ce catalogue ni le plafond du rôle. La consultation de ses propres accès ne demande pas une nouvelle permission métier ; une appartenance active et une session valide sont requises, y compris lorsque la liste des permissions est vide.

Limite préexistante : `/api/v1/auth/me` n'admet pas un profil sans aucune entreprise avec permission. Une perte de tous les droits peut être montrée sur une session déjà ouverte via le nouvel endpoint, mais un utilisateur initialement sans aucun octroi reste soumis au refus d'admission existant. RBAC-01 ne modifie pas cette politique de connexion.

## API et isolation

`GET /api/v1/auth/access`, installé uniquement dans l'assemblage professionnel local.

- Authentification : même `Authorization: Bearer …` que `/api/v1/auth/me`.
- Contexte obligatoire : un seul en-tête `X-Company-ID`, entier positif, appartenance active vérifiée côté serveur.
- Aucun paramètre de requête accepté, notamment aucun `user_id`, `company_id` ou `site_id` permettant de sélectionner une autre identité ou d'inventer une affectation.
- Gardes existantes de qualification DEV, identité du runtime, origine exacte et même origine navigateur.
- `401` : session absente, invalide, expirée ou révoquée ; `403` : appartenance inactive/étrangère, compte suspendu ou périmètre interdit ; `503` : qualification/runtime indisponible.
- Réponse minimale, `Cache-Control: no-store`, aucun commit de transaction ni octroi. Les permissions sont recalculées à partir des octrois courants avec `decide_authorization`.

Exemple de forme **synthétique**, sans représenter un compte DEV :

```json
{
  "userId": 17,
  "companyId": 101,
  "role": "reader",
  "permissions": ["companies:read"],
  "scope": { "companyId": 101, "siteIds": null }
}
```

L'appartenance entreprise constitue le périmètre effectivement connu. Un rôle `company_admin` sans octroi `companies:update` ne reçoit pas cette permission dans la réponse. Une sélection d'entreprise étrangère échoue même en appel direct, indépendamment du guard Angular.

## Page Angular

Route `/mes-acces`, enfant du shell existant, sous `professionalWorkspaceGuard`. Une entrée « Mes accès » est ajoutée dans la sidebar uniquement pour une session locale authentifiée ; les menus métier existants sont conservés.

L'écran réutilise `PageHeaderComponent`, `LoadingStateComponent`, `ErrorStateComponent`, `EmptyStateComponent` et les tokens du thème. Il affiche identité, entreprise consultée, rôle réellement enregistré, octrois effectifs et limite de connaissance du périmètre site. Le sélecteur propose seulement les entreprises du profil vérifié. Le guard refuse une entreprise étrangère, mais le backend reste la source de vérité.

`ProfessionalAuthService.loadAccess()` réutilise le bearer privé en mémoire et le transport professionnel dédié, sans stockage ni second mécanisme de session. L'adaptateur vérifie la provenance de réponse, JSON, absence de redirection et `no-store`. Le parseur de consultation exige le bon utilisateur et la bonne entreprise, des identifiants textuels valides et des permissions non dupliquées. Depuis FINALIZE, il conserve aussi les rôles/permissions inconnus comme texte brut, sans leur attribuer de signification ni les injecter dans le profil utilisé pour les décisions métier. Une réponse tardive après changement de session ou d'entreprise est refusée ; le composant annule sa requête lorsqu'il est détruit ou change de contexte.

L'actualisation ne modifie rien. La page distingue chargement, absence de permissions, refus de périmètre, session expirée et service indisponible. Aucun rôle futur du référentiel n'est ajouté à la réponse reçue ; un identifiant non référencé effectivement renvoyé serait présenté tel quel, sans droits déduits.

## Fichiers de la livraison

- Backend : `backend/app/api/routes/professional_access.py` ; méthode de consultation dans `backend/app/b2b_runtime.py` ; montage, allowlist et route de page dans `backend/app/local_auth_runtime.py`.
- Frontend : modèle `professional-access.model.ts`, méthode optionnelle du backend professionnel, transport/service existants, guard, route dans `app.routes.ts`, entrée du template sidebar et composant `features/auth/pages/my-access/`.
- Tests : `tests/core/test_professional_access.py`, `frontend/src/app/features/auth/professional-access.spec.ts` et qualification du montage dans `infra/development/test_local_auth_launcher.py`.
- Aucun modèle SQL, migration, plafond de rôle ou fichier ACT-5 modifié. Les six outils historiques et l'index Git sont préservés.

## Tests ciblés de l'implémentation et résultats

Résultats obtenus, sans PostgreSQL DEV ni identifiants d'un utilisateur réel :

| Contrôle ciblé | Résultat |
| --- | --- |
| Backend, trois fichiers de la commande ci-dessous | **40 tests réussis, 64 sous-tests réussis**, dont 16 tests RBAC ; 220 avertissements ORM préexistants sur `datetime.utcnow`. |
| Angular, nouveau `professional-access.spec.ts`, dernière exécution | **14 tests réussis**, dont refus de réponse tardive après changement d'entreprise. Compilation des tests réussie sans avertissement sur les nouveaux templates. |
| Angular, `local-auth.spec.ts` et `sidebar.component.spec.ts` | **39 tests de non-régression réussis** pendant l'exécution ciblée initiale ; ils n'ont pas été relancés après les corrections limitées au nouveau parcours. |
| Whitespace | `git diff --check` réussi ; nouveaux fichiers contrôlés également, sans espaces finaux ni ligne vide finale superflue. |
| Protections | Onze fichiers exclus et 65 fichiers du build local-auth conservés, empreintes identiques aux références ; HEAD et index inchangés. |

Cela représente 53 tests Angular distincts réussis dans les exécutions ciblées, pas une nouvelle suite globale. Les essais échoués/interrompus ne sont pas comptés comme validations.

Backend, depuis la racine :

```powershell
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_professional_access.py tests/core/test_professional_business.py infra/development/test_local_auth_launcher.py -q -p no:cacheprovider
```

Couverture RBAC : identité et rôle réels, isolation A/B, absence/invalidation/expiration/révocation de session, compte suspendu, appartenance inactive, rôle administrateur sans droit implicite, permissions vides après retrait, absence d'affectation de site et refus de filtres site/utilisateur/entreprise inventés. Les tests utilisent les fixtures ASGI/SQL synthétiques existantes ; un périmètre site réellement restreint n'est pas testable avec le stockage actuel et n'est pas déclaré supporté.

Frontend, depuis `D:\projets\industrial-predict\frontend` :

```powershell
npm.cmd test -- --watch=false --include=src/app/features/auth/professional-access.spec.ts --include=src/app/features/auth/local-auth.spec.ts --include=src/app/layout/sidebar/sidebar.component.spec.ts
```

Couverture : transport professionnel, permissions exactes, rôles non inventés, chargement, erreurs et absence de droits, accès sans droits dashboard, refus d'entreprise étrangère, guard, chargement de route et lien sidebar, refus de réponses d'un autre utilisateur/entreprise ou d'un périmètre site non supporté. Les tests existants protègent la connexion locale et les menus métier.

Le backend ASGI a nécessité une exécution hors bac à sable Windows après interruption du premier essai bloqué, sans arrêt du serveur applicatif. Les premiers essais Angular ont révélé des défauts de préparation du nouveau test et de présentation d'erreur, corrigés avant la validation finale. La qualification du lanceur a révélé le masquage de `/api/v1/auth/access` par la route métier générique : le routeur d'accès est désormais installé avant celle-ci, et la fixture RBAC reproduit cet ordre. Le test du lanceur attendait aussi historiquement 404 pour des lectures métier déjà exposées depuis AUTH-MVP ; son attente a été ajustée au refus 403 existant sans contexte d'entreprise, tout en conservant le refus des routes Google. Aucun comportement métier n'a été modifié pour satisfaire cette attente. Lors de l'implémentation initiale, aucun build de déploiement local-auth ni suite globale n'avait été exécuté. L'activation ciblée ultérieure est décrite ci-dessous.

## Première activation DEV — historique du 23 novembre 2026 à 10:39 UTC

**L'activation initiale de RBAC-01 a été réalisée sur `https://127.0.0.1:4443`. La version courante après FINALIZE est décrite dans la dernière section de ce document.** L'utilisateur avait explicitement autorisé cette première activation, le remplacement du build et le redémarrage indispensable du seul serveur AUTH-MVP. Aucun nouveau développement n'avait été réalisé pendant cette première activation.

### Version et sauvegarde de retour arrière

- Ancien lancement : PID **33552**, parent **28324**, arrêté après vérification exacte de sa commande et du port.
- Nouveau lancement : PID **12260**, parent **21540**, démarré le **23 novembre 2026 à 10:39:16 UTC**, même port, même configuration et mêmes arguments, dont `--companies-update`.
- Répertoire servi inchangé : `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-local-auth\browser`.
- Version frontend activée : `main-WUW5HGQX.js`, **67 fichiers / 1 300 260 octets** dans le build complet. HEAD de travail inchangé : `9bedb6f0ff3921f04f022bdcd0156ebbf086ac6c`, avec les modifications RBAC-01 non commitées.
- SHA-256 de l'index activé : `33d07e6a363d5834e09b482a10074fe6c6a6f9d5f4396def6773357798fe44f2`.
- SHA-256 du manifeste de contenu activé : `3b88cafc76bdd326baa9bf0a8335966be420837d1d29b499a7c220614f36c7ec`.
- Sauvegarde vérifiée de l'ancien build : `D:\projets\industrial-predict\frontend\tmp\rbac-01-activate-20261123T103549Z\previous`, **65 fichiers / 1 291 350 octets**, identiques octet pour octet à l'ancien build actif avant compilation.
- Ancien répertoire actif également conservé par déplacement sous `D:\projets\industrial-predict\frontend\tmp\rbac-01-activate-20261123T103549Z\displaced` ; il est identique à la sauvegarde. Aucun nettoyage supplémentaire.
- SHA-256 du manifeste de l'ancien build : `5d9f13aac0f1911bad3630426438c3e089e4075e6382f5d49d22cb9bbac693bc`.
- SHA-256 de son index : `b474d297a36ca7a026533eeed55b1ed501d5001904234f0e93176ef42784f150`.

Les manifestes SHA-256 ci-dessus utilisent la même convention que CLEANUP-03/04 : chemins relatifs triés, puis concaténation `chemin UTF-8 + NUL + contenu brut + NUL`. Les sauvegardes et journaux opérationnels sont sous `frontend/tmp`, hors répertoire servi et ignorés par Git ; ils ne constituent pas un nouvel environnement.

### Procédure exacte exécutée

1. Lecture des procédures RBAC-01 et CLEANUP-04, contrôle du PID et de son parent, du lancement, du profil `local-auth`, des dépendances déjà installées et des coordonnées locales. Les instances privées de configuration et certificats ont été préservées ; aucun secret affiché.
2. Vérification du raccordement réel : `auth_mvp.py serve --companies-update` appelle `install_local_professional` avec le build existant ; cet assemblage monte le routeur d'accès **avant** le routeur métier générique, autorise `/api/v1/auth/access` dans sa surface et sert `/mes-acces`.
3. Copie de l'ancien build dans `previous`, contrôle de tous ses chemins et fichiers, absence de liens/jonctions/points de réanalyse, comparaison complète des 65 empreintes. L'application est restée disponible pendant cette préparation.
4. **Un seul build**, depuis `D:\projets\industrial-predict\frontend`, avec le profil existant et un dossier de sortie de préparation distinct :

   ```powershell
   npm.cmd run build -- --configuration local-auth --output-path tmp/rbac-01-activate-20261123T103549Z/candidate
   ```

   Résultat : **réussi**, code de sortie 0, aucun second build. Aucun changement de `angular.json`, aucune installation de dépendances. Le candidat a été validé : marqueur local-auth IP, index et 11 assets directs, 59 références de modules JS, présence de la page, du lien, du contrat d'API et du texte indiquant l'absence d'affectations de site. Les marqueurs JS ont été vérifiés en tenant compte des échappements compilés `\\xNN`/`\\uNNNN`.

5. Avant interruption, nouvelle vérification des empreintes de l'ancien build actif, de la sauvegarde et du candidat, des chemins absolus dans le workspace, de l'absence de points de réanalyse et de l'identité exacte de 33552/28324. Un simple échange de frontend n'aurait pas suffi : l'ancien processus répondait **404** à l'API et n'avait pas chargé le nouveau code.
6. Arrêt du seul processus AUTH-MVP **33552** ; son parent **28324** est sorti automatiquement. Vérification du port libéré. Déplacement par `Move-Item -LiteralPath` de l'ancien build actif vers `displaced`, puis du candidat vers le chemin actif d'origine. Aucune suppression récursive ni nettoyage global. Contrôle de l'empreinte complète du build activé.
7. Relance via `Start-Process`, fenêtre masquée, répertoire de travail inchangé, avec la commande exacte :

   ```powershell
   .\backend\.venv\Scripts\python.exe -B D:\projets\industrial-predict\infra\development\auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update
   ```

   Les journaux stdout/stderr sont conservés sous `D:\projets\industrial-predict\frontend\tmp\rbac-01-activate-20261123T103549Z` (`auth-mvp.stdout.log`, `auth-mvp.stderr.log`) ; ils étaient vides après contrôle de disponibilité. Aucun hook ou commande de migration/bootstrap n'a été appelé.

8. Contrôles HTTP réels ci-dessous, sans bearer, cookie, connexion automatique, compte fictif ni réponse simulée. Vérification finale des sources, des onze exclusions, des configurations privées et du build activé. Seul ce document a été modifié par l'activation en dehors des artefacts compilés/sauvegardés autorisés.

Les contrôles de préparation ont été ajustés avant interruption pour une construction de chemin PowerShell et le décodage des caractères échappés dans les bundles. Cela n'a nécessité ni modification des sources ni nouvelle compilation. Aucune erreur de bascule ou de démarrage, aucun retour arrière effectué.

### Contrôles techniques après activation

Toutes les requêtes utilisent la CA DEV existante avec vérification du certificat et de l'adresse IP ; aucun contournement TLS.

| Contrôle réel, anonyme | Résultat | Portée de la preuve |
| --- | --- | --- |
| `/`, `/connexion`, `/mes-acces` | **200**, index activé exact | Le frontend RBAC-01 est servi ; le formulaire n'a pas été soumis. |
| `/entreprises/2/dashboard` | **200**, index activé exact | Route Angular préservée ; données du Dashboard **à valider après authentification**. |
| `/companies`, `/sites`, `/equipments`, `/sensors` | **200**, index activé exact | Pages et shell servis ; consultation réelle des données **à valider manuellement**. |
| `/health` | **200** | Serveur professionnel disponible. |
| `/api/v1/auth/local/readiness` | **200**, profil `local-auth`, statut `ready` | Qualification professionnelle existante opérationnelle. |
| `/api/v1/auth/me` | **401** sans session | Accès au profil toujours protégé. |
| `/api/v1/auth/access` | **401** sans session, challenge `Bearer`, `no-store` | Nouvelle API effectivement exposée par le serveur 4443, et non simple route déclarée sur disque. |
| Lectures API companies/sites/equipments/sensors avec contexte entreprise mais sans session | **401** | Les données métier ne sont pas rendues anonymement. |
| 11 assets de l'index + chunk de la page `chunk-ZGXCS7TZ.js` | **200**, octets identiques aux fichiers activés | La page et ses dépendances sont réellement téléchargeables. |

L'API authentifiée et le contenu exact de ses permissions n'ont **pas** été interrogés avec un compte DEV : aucun identifiant ni session utilisateur n'a été fourni. La navigation en session, le rôle réel, les permissions réelles, le message sur les sites et les refus inter-entreprises restent à valider humainement. Les tests synthétiques précédents ne sont pas présentés comme cette recette réelle.

Aucun octroi ni révocation de permission, modification d'utilisateur, révocation de session, migration ou action Docker/PostgreSQL administrative. La relance utilise la qualification en lecture seule déjà intégrée au lanceur. Les sessions persistées ne sont pas révoquées ; l'interruption et le rechargement de la page peuvent nécessiter une nouvelle connexion côté navigateur.

### Retour arrière disponible

Aucun retour arrière n'a été nécessaire. Si la connexion ou le démarrage deviennent inutilisables, réidentifier d'abord le processus 4443 et vérifier qu'il s'agit du même lanceur AUTH-MVP, puis arrêter uniquement ce lancement.

Après vérification de l'empreinte de `previous`, des chemins absolus sous le workspace et de l'absence de points de réanalyse, restaurer **uniquement le build**, en conservant le build RBAC déplacé et sans écraser une destination existante :

```powershell
# Seulement après arrêt contrôlé d'AUTH-MVP et validation des chemins/sauvegarde.
$actif = 'D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-local-auth'
$sauvegarde = 'D:\projets\industrial-predict\frontend\tmp\rbac-01-activate-20261123T103549Z\previous'
$retrait = 'D:\projets\industrial-predict\frontend\tmp\rbac-01-activate-20261123T103549Z\rbac-build-before-rollback'
if (Test-Path -LiteralPath $retrait) { throw 'Destination de retour arrière déjà présente' }
Move-Item -LiteralPath $actif -Destination $retrait
Copy-Item -LiteralPath $sauvegarde -Destination $actif -Recurse
```

Contrôler l'identité des 65 fichiers restaurés et relancer **la même commande AUTH-MVP** avec `--companies-update`, puis vérifier santé/readiness/connexion et l'index antérieur. Les sources backend restent celles présentes sur disque, compatibles avec l'ancien frontend ; cette procédure ne prétend pas annuler le code RBAC. Aucun rollback Git, restauration PostgreSQL ou changement de permission.

### Recette manuelle restante

1. Ouvrir `https://127.0.0.1:4443`, recharger la page pour charger le nouveau frontend, puis se connecter avec un compte professionnel déjà autorisé.
2. Vérifier le Dashboard et les pages Entreprises, Sites, Équipements et Capteurs.
3. Cliquer « Mes accès » ; vérifier l'utilisateur, l'entreprise courante et le rôle enregistré, sans rôle futur présenté comme réel.
4. Vérifier que les permissions affichées correspondent exactement aux octrois backend attendus, sans ajout lié au seul nom de rôle. Le compte déjà autorisé à modifier son entreprise doit conserver son octroi existant.
5. Vérifier le message explicite sur les affectations de site indisponibles ; ne pas l'interpréter comme une autorisation sur tous les sites.
6. Actualiser ; si plusieurs entreprises sont connues, sélectionner uniquement une entreprise autorisée. Vérifier le refus de `/mes-acces?company_id=<entreprise étrangère>` et d'un appel API avec un `X-Company-ID` étranger.
7. Vérifier le parcours « Modifier » déjà validé, sans modification métier supplémentaire non souhaitée. Ne pas créer de compte, permission ou affectation de démonstration.

**État Git :** branche et HEAD inchangés ; index vide, aucun staging, commit ni push. Les modifications RBAC-01 et les onze exclusions préexistantes sont conservées. Les empreintes de tous les fichiers préexistants sont identiques, sauf la mise à jour autorisée de ce document ; les configurations privées/certificats sont inchangés, et les métadonnées de la clé TLS sont préservées. Aucun RBAC-02 n'est engagé.

## FINALIZE — isolation, présentation et publication sans redémarrage

Finalisation du **23 novembre 2026**, après autorisation humaine explicite. Le contexte fourni par l'utilisateur confirme la consultation initiale : utilisateur nº 1, entreprise nº 2, rôle `company_admin`, octrois `assets:read`, `companies:read`, `companies:update`, `measurements:read`, `memberships:manage`. Ce contexte n'est pas une nouvelle inspection de PostgreSQL : aucune donnée DEV n'a été modifiée ou interrogée administrativement pour cette finalisation.

### Changements limités à la présentation

Six fichiers modifiés pendant FINALIZE, sans toucher au backend, au mécanisme de session, au profil d'autorisation ni aux plafonds de rôles :

- `frontend/src/app/features/auth/professional-access.model.ts` : libellés français et tolérance des identifiants inconnus dans le seul DTO de consultation.
- `frontend/src/app/features/auth/pages/my-access/my-access.component.ts` : correspondances de libellés, sans décision d'autorisation.
- `frontend/src/app/features/auth/pages/my-access/my-access.component.html` : sections identité, entreprise courante, rôle enregistré, permissions accordées, périmètre entreprise et périmètre site.
- `frontend/src/app/features/auth/pages/my-access/my-access.component.scss` : cartes et espacements issus des tokens existants, grilles adaptatives et mixin de bouton partagé `styles/actions`, sans harmonisation globale.
- `frontend/src/app/features/auth/professional-access.spec.ts` : adaptation des assertions de présentation et des cas inconnus.
- Ce document.

Les permissions connues ont un libellé français, leur code technique reste visible au second niveau. Toute permission inconnue valide conserve son code brut et un simple « Libellé non disponible ». Un rôle inconnu conserve son identifiant avec « Rôle non référencé ». Les identifiants vides, comportant des contrôles ou invalidant la structure de réponse sont toujours refusés. Les interpolations Angular affichent du texte, pas du HTML interprété.

Le parseur du **profil d'authentification** et les permissions servant aux actions métier restent inchangés. Le DTO consultatif n'ajoute rien à ce profil : afficher un octroi dans cet écran ne modifie ni `canUpdateCompany`, ni la session, ni la base. L'ordre et la totalité des permissions reçues sont préservés. Le sélecteur d'entreprise, le bouton Actualiser, les guards et les états chargement/erreur/absence de droits sont conservés.

La présentation passe à une colonne sur petit écran, à deux colonnes pour permissions/périmètres à partir de 48 rem et à trois cartes d'identité à partir de 70 rem. Le bouton Actualiser utilise le mixin existant et ses états de focus ; aucun composant global de bouton n'a été modifié.

### Vérifications d'isolation et tests exécutés

Les tests existants ont été réutilisés, sans nouveau scénario backend en doublon et sans base DEV :

```powershell
# Depuis D:\projets\industrial-predict
.\backend\.venv\Scripts\python.exe -B -u -m pytest tests/core/test_professional_access.py -q -p no:cacheprovider
```

**16 tests backend réussis** sur les fixtures ASGI/SQL synthétiques existantes :

| Cas d'isolation | Contrôle vérifié |
| --- | --- |
| Entreprise étrangère | Sessions de deux utilisateurs distincts : accès à leur propre entreprise, refus 403 sur l'autre. |
| Session absente/invalide | 401, challenge Bearer, aucune consultation accordée. |
| Session expirée/révoquée | 401 après expiration ou révocation dans les seules fixtures. |
| Administrateur sans octroi implicite | Le rôle reste `company_admin` sans apparition de `companies:update` ; retrait des octrois dans la fixture donne une liste vide, sans création de permission. |
| Appartenance inactive / compte suspendu | Refus 403. |
| Affectations de site absentes | `siteIds: null`, jamais une liste globale ; les paramètres de site inventés sont refusés. |
| Sélection arbitraire | Paramètres utilisateur, entreprise ou site non admis ; origine étrangère et contexte entreprise invalide refusés. |

```powershell
# Depuis D:\projets\industrial-predict\frontend
npm.cmd test -- --watch=false --include=src/app/features/auth/professional-access.spec.ts
```

**17 tests Angular réussis**, compilation du test runner réussie : libellés français et codes exacts des cinq octrois, rôle connu/inconnu, permission inconnue conservée sans ajout au profil métier, six sections, site indisponible, choix d'entreprise autorisé, chargement, erreur 403/503 et nouvelle tentative, absence de droits, expiration, lien/guard et refus d'entreprise étrangère. Le test de changement de contexte refuse aussi une réponse tardive de l'entreprise précédente. Aucun droit supplémentaire n'est créé lors de ce changement.

Aucune suite globale ni autre campagne redondante. Les précédentes qualifications AUTH-MVP/AUTH-PERM restent les preuves historiques indiquées plus haut. Les vérifications syntaxiques/whitespace ciblées sont conformes.

### Build et activation autorisée

- Serveur identifié avant/après : **PID 12260**, parent **21540**, démarré à 10:39:16 UTC ; même commande AUTH-MVP, configuration DEV, TLS et `--companies-update`.
- Sauvegarde complète de la version RBAC-01 précédente, vérifiée avant publication : `D:\projets\industrial-predict\frontend\tmp\rbac-01-finalize-20261123T140313Z\previous`, **67 fichiers** identiques à la version servie avant FINALIZE.
- Ancien index : `33d07e6a363d5834e09b482a10074fe6c6a6f9d5f4396def6773357798fe44f2`.
- **Un seul build local-auth ciblé**, réussi, vers le dossier de préparation :

```powershell
npm.cmd run build -- --configuration local-auth --output-path tmp/rbac-01-finalize-20261123T140313Z/candidate
```

Le candidat contient **67 fichiers / 1305530 octets**, marqueur IP correct, 11 assets directs et 59 références de modules vérifiées. Version courante : **`main-SPO7MU2T.js`**, page améliorée **`chunk-SX45WSMI.js`**. Index activé SHA-256 : **`809c50765f18eba8eb4bfc81ce0e6735d8859f8e7fa99a55dd292e4c59599d91`**.

Activation **sans redémarrage** : vérification des chemins et de l'absence de points de réanalyse, comparaison intégrale avec la sauvegarde, refus de tout conflit de contenu sur un nom d'asset déjà présent. Copie des **35 nouveaux fichiers** sans écraser les assets antérieurs, puis remplacement atomique de `browser/index.html` via `System.IO.File.Replace`. L'ancien index est conservé sous `D:\projets\industrial-predict\frontend\tmp\rbac-01-finalize-20261123T140313Z\index-before-swap.html`. Les 67 fichiers du candidat sont présents ; le dossier actif contient désormais **102 fichiers**, car les anciens assets sont volontairement conservés pour les onglets ouverts et le retour arrière. Aucun nettoyage.

Le retour arrière vers la version RBAC-01 précédente consiste à recopier l'index vérifié de `previous/browser/index.html` dans un fichier temporaire de ce même dossier de préparation, puis à le remplacer atomiquement sur le chemin actif ; les assets précédents étant intacts, aucun arrêt serveur ni restauration de base n'est nécessaire. Conserver le nouvel index dans un autre fichier de retour arrière, sans écraser une sauvegarde existante. Cette méthode est réservée à cette publication frontend sans conflit d'assets. Aucun retour arrière n'a été nécessaire.

### Contrôles techniques réels et recette restante

Contrôles HTTPS réels, avec CA et IP vérifiées, sans connexion automatique, bearer récupéré, compte de démonstration ni réponse simulée :

- **200** : `/`, `/connexion`, `/mes-acces`, route Dashboard, routes Angular Entreprises/Sites/Équipements/Capteurs, `/health` et readiness locale.
- **401** avec challenge Bearer : `/api/v1/auth/access` sans session, protection conservée.
- **200** et octets exacts : les 11 assets de l'index et le chunk de page améliorée ; l'ancien `main-WUW5HGQX.js` reste également disponible.
- Même processus 4443, aucune interruption/revocation de session, aucune opération administrative PostgreSQL/Docker, aucune modification de configuration/TLS.

La consultation initiale avait été observée par l'utilisateur. **La recette visuelle de la présentation finale reste à effectuer humainement** :

1. Recharger `https://127.0.0.1:4443/mes-acces` dans la session professionnelle, ou se reconnecter normalement si nécessaire.
2. Vérifier utilisateur nº 1, entreprise nº 2, libellé Administrateur d'entreprise et code `company_admin`, selon les données actuellement retournées.
3. Vérifier les cinq octrois attendus : libellés français, codes exacts, aucune permission ajoutée à partir du rôle. Ne pas créer de permission inconnue dans DEV pour tester son rendu : ce cas est couvert par les fixtures.
4. Vérifier la séparation des périmètres entreprise/site et le texte excluant toute déduction d'accès global aux sites.
5. Utiliser Actualiser et, si plusieurs entreprises autorisées sont présentes, leur sélecteur. Vérifier le refus d'une entreprise étrangère sans créer de compte ou modifier ses autorisations.
6. Vérifier la lisibilité sur écran étroit et large, le focus clavier du sélecteur/bouton, ainsi que la navigation métier et le parcours Modifier déjà autorisé, sans écriture réelle supplémentaire non souhaitée.

Limites inchangées : aucun stockage d'affectations de site ; absence d'écrans de gestion d'utilisateurs et de nouveaux rôles persistés ; catalogue de libellés purement consultatif. Le contenu authentifié final n'a pas été interrogé automatiquement avec un compte DEV.

**Git :** branche `feature/auth-b2b-identity-access`, HEAD `9bedb6f0ff3921f04f022bdcd0156ebbf086ac6c`, index vide. Les six fichiers ci-dessus sont les seuls contenus source/documentaires modifiés pendant FINALIZE ; les onze exclusions, le backend, les migrations, les autres modifications préexistantes et les configurations privées sont préservés. Aucun staging, commit, push, RBAC-02 ou nettoyage supplémentaire.
