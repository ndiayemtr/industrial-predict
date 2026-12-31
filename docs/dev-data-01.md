# DEV-DATA-01 — DEV multi-entreprises et multi-profils

## Clôture officielle — DEV-DATA-01, FIX-01 et FIX-02

L’utilisateur accepte la recette humaine sur les **périmètres testés** et autorise
la consolidation et la publication GitHub. DEV-DATA-01 et ses deux correctifs sont
clôturés sur ce périmètre ; aucune qualification globale supplémentaire n’en découle.
Branche conservée : `codex/dev-data-01` ; main initial :
`ab412f6f36a1523e6f0d7c70b47075345dd109a1`.

### Preuves humaines expressément déclarées

- Deux entreprises opérationnelles et huit comptes fonctionnels ; quatre profils
  par entreprise, consultation seule des lecteurs, restrictions des comptes sans
  accès métier et isolation interentreprises confirmée par l’utilisateur.
- Écritures Capteurs autorisées pour les administrateurs explicitement habilités ;
  masquage des boutons Capteurs non autorisés.
- Cycle **R102 #8 / intervention #22** : création, affectation, démarrage et clôture.
  Séparation des permissions d’affectation et d’exécution validée sur les parcours testés.
- Menu latéral dynamique et retour fonctionnel vers **Mes accès depuis la page 403**.

### Preuves techniques distinctes et limites de recette

Les derniers résultats techniques déjà acquis sont **224 tests Angular et 107 tests
Python réussis**, dont trois scénarios PostgreSQL isolés. Ils sont conservés sans
relance lors de la consolidation ; aucun test, build, redémarrage ou audit nouveau.
Les refus d’exécution sur autrui sont couverts par ces preuves automatisées,
**pas déclarés démontrés humainement**. La **persistance après rechargement de la
clôture #22 n’est pas déclarée vérifiée humainement** ; la clôture observée ne vaut
pas preuve de ce scénario supplémentaire.

### Consolidation et préservation

Commits distincts par périmètre : backend/peuplement DEV/migration/tests,
frontend/correctifs/tests, règles permanentes AGENTS.md, documentation/clôture.
Intégration autorisée dans main exclusivement par `--ff-only`, publication sans
force-push et conservation de la branche de mission. Commits déjà constitués :
`e62659f` (backend/DEV/tests), `20265ba` (frontend/correctifs), `6692a40`
(règles AGENTS.md), puis le commit distinct de documentation/clôture. Les hashes
publiés et la concordance main local/origin/main/main GitHub sont fournis au bilan
de livraison Git.

Le DEV publié **main-4B23ZCT3.js** et son index restent inchangés par empreinte
pendant la consolidation. ADMIN reste propre au HEAD
`d87acb28b7f3df7e790213236fdd9033e3584f2a`. Aucun outil de peuplement, migration,
vérification mutante ou publication applicative n’est exécuté pendant cette étape.
Les **17 capteurs, 153 mesures**, les interventions **#14, #18 et #22** et toutes
les modifications humaines sont conservés ; aucune opération de données PostgreSQL.
Les mots de passe, sessions, configurations privées, journaux, fichiers temporaires
et artefacts de build restent hors Git. Les adresses synthétiques `.test` documentent
les comptes de recette, sans publier leur secret d’authentification.

### Améliorations ergonomiques mineures différées

Pistes non bloquantes à prioriser séparément, sans développement dans cette consolidation :

- Distinguer plus finement les libellés d’affectation et de réaffectation dans les
  confirmations de maintenance.
- Harmoniser la présentation du responsable entre la fiche, l’historique et le
  récapitulatif de démarrage, notamment le libellé affiché à défaut de liste de candidats.

Ces pistes ne constituent ni une nouvelle recette humaine déclarée ni une nouvelle
mission engagée. Toutes les réserves historiques restent maintenues : acquisition
**PARTIELLE**, qualifications ML et industrielles, M12/restauration, sécurité et
performance opérationnelles, échec des budgets CSS du build combiné et restrictions
d’écriture directe Measurements. Le masquage UI complète les gardes Angular et les
contrôles FastAPI, sans jamais les remplacer ; ces règles sont inscrites dans AGENTS.md.

Les sections de livraison ci-dessous sont **historiques**. Leurs mentions de recette
attendue, de non-publication ou de non-clôture sont remplacées par la présente clôture,
uniquement sur le périmètre humain explicitement accepté et sans lever les réserves.

## Livraison initiale du 29 décembre 2026 — état historique avant consolidation

Branche `codex/dev-data-01`, base main
`ab412f6f36a1523e6f0d7c70b47075345dd109a1`. AGENTS.md respecté, sans Computer Use.
Peuplement réellement exécuté dans PostgreSQL du DEV quotidien, sans nouvel
environnement, base ou conteneur. Aucune clôture officielle, aucun commit, merge
ou push ; validation humaine de FIX-02 attendue.

## FIX-02 — quatre observations corrigées, recette humaine attendue

L’utilisateur confirme la recette humaine de DEV-DATA-01 et FIX-01 : huit comptes,
deux entreprises, quatre profils par entreprise, parcours principaux et isolation
croisée validés. Aucun de ces acquis n’est déduit des tests techniques ci-dessous.
FIX-02 reste en attente de sa propre recette et ne déclenche aucune consolidation Git.

### Maintenance : affectation distincte de l’exécution

- Nouvelle permission **maintenance:assign**, plafond limité à company_admin,
  avec deux octrois explicites seulement : memberships **16** et **20**, comptes
  `devdata01.admin.1@industrial-predict.test` et
  `devdata01.admin.2@industrial-predict.test`. Les administrateurs DEV concernés
  disposent maintenant de dix permissions RBAC. Aucun nouveau rôle ; aucun droit
  attribué aux autres administrateurs ou déduit automatiquement du rôle.
- `maintenance:write` reste nécessaire à l’exécution. Le serveur exige en plus
  que l’acteur soit le responsable affecté pour démarrer et clôturer. Un technicien
  ne consulte plus le sélecteur des responsables et ne peut affecter/réaffecter.
  Un administrateur explicitement habilité affecte avant démarrage ; le rôle seul
  ne permet ni l’affectation ni l’exécution.
- Table additive **maintenance_assignments** : versions successives et traces
  immuables (responsable, auteur, date UTC). Aucun backfill, effacement ou changement
  des anciennes exécutions. Une réaffectation est possible avant démarrage avec
  version attendue ; elle est fermée dès le démarrage. L’affectation ne démarre pas
  l’intervention et ne clôture pas une recommandation R102.
- Commande ASSIGN sur le transport d’exécution existant ; START utilise le
  responsable affecté et la version d’affectation attendue. Verrou de l’intervention
  parent, appartenance et habilitations du responsable verrouillées/revérifiées,
  contexte industriel et permissions de l’acteur recontrôlés avant commit.
  Concurrence/version périmée : refus stable 409 ; action sur autrui ou sans droit :
  403. Aucun détail SQL ni retry automatique après acquittement incertain.
- Migration SQL additive appliquée par `infra/development/dev_data_fix02.py` :
  table, clés étrangères, contraintes/trigger de cohérence, historique non modifiable,
  privilèges applicatifs limités à SELECT/INSERT sur cette table, extension du CHECK
  de plafond. Révision RBAC existante conservée, qualification de son plafond étendue
  à la permission séparée. Aucun changement d’ACL des autres modules.
- Le peuplement utilise maintenant des listes d’octrois explicitement fixées,
  indépendantes des extensions futures des plafonds de rôle. Le journal initial
  reste historique ; la réconciliation ne réécrit pas les données ni les octrois.
  Les sessions des deux administrateurs ont été révoquées lors du nouvel octroi,
  conformément au contrat existant : **reconnexion nécessaire**.

### Capteurs, navigation et page 403

- Nouveau capteur dépend uniquement de `can_create` ; Modifier uniquement de
  `can_update`, issus du serveur. Les deux capacités restent distinctes et fermées
  pendant la restauration. Les liens de validation sans enregistrement ne sont
  plus proposés dans la navigation métier normale des profils non habilités.
  Les protections et parcours explicites de vérification historiques sont conservés.
- Messages Sensors simplifiés en consultation seule. Écritures réelles des
  administrateurs explicitement habilités conservées ; aucun octroi Sensors modifié.
- Menu latéral DEV filtré avec les mêmes permissions et le contexte que les gardes,
  sans déduction de rôle ni rubriques interdites présentées « À venir ». Aucun menu
  métier pendant la restauration ; sans accès métier, Mes accès et déconnexion
  restent disponibles. La navigation ADMIN n’a pas été modifiée.
- La page 403 propose Retour au Dashboard uniquement pour le contexte autorisé ;
  sinon Retour à Mes accès, sans lever le refus ni provoquer de boucle.

### Validation technique et publication

- **224 tests Angular distincts réussis dans sept fichiers**, par exécutions
  ciblées et relances des seuls fichiers corrigés : maintenance/modèle, capacités
  distinctes Sensors, menus, session/restauration et navigation 403. Les échecs
  intermédiaires de compilation, doubles et attentes ajustées ne sont pas comptés
  comme preuves réussies ; les relances ne sont pas additionnées.
- **107 tests Python distincts réussis**, dont **trois scénarios PostgreSQL**
  dans des schémas temporaires du serveur existant, nettoyés ; 108 sous-tests RBAC
  également réussis. Affectation autorisée, refus des autres profils et d’un
  responsable étranger, exécution propre, refus sur autrui, réaffectation/version
  périmée, concurrence d’affectation et de démarrage (un seul succès), rollback
  du service après flush avec refus de commit, contraintes et historique immuable.
  Les avertissements datetime.utcnow préexistants restent signalés dans les logs.
- Après déploiement, huit authentifications HTTPS et permissions effectives relues :
  candidats accessibles seulement aux administrateurs, ASSIGN refusé aux six autres
  profils, refus interentreprises, capacités Sensors inchangées. Ces contrôles DEV
  n’affectent, ne démarrent et ne clôturent aucune intervention existante.
- Build **local-auth réussi**. Bundle DEV **main-4B23ZCT3.js**, SHA-256
  `0de716017a114c2651ee2e67e6c4677a168939e0c15bbbb0855693fa982d2b23` ;
  index `a86b9bd6fb76f8798c43cf0468fae8fe5771baabe49f71f105bccd822486ffe1`.
  Les 95 modules JavaScript sont vérifiés par HTTPS et trois health/readiness
  répondent 200. Un seul redémarrage backend nécessaire, PID **27016** ; PostgreSQL
  est resté en fonctionnement, même conteneur et mêmes volumes. Anciennes ressources
  conservées, un seul DEV quotidien.
- Empreintes de toutes les lignes métier avant/après identiques, notamment
  **17 capteurs, 153 mesures, interventions #14 et #18**, exécutions, événements
  et modifications humaines. Seuls les deux nouveaux octrois prévus sont ajoutés.
  ADMIN reste propre au HEAD d87acb28b7f3df7e790213236fdd9033e3584f2a.
- Contrôle du peuplement : **unchanged, new_writes=0**, quatre lignes possédées
  modifiées légitimement conservées. Le garde de bundle accepte les empreintes
  exactes de la version courante en plus des deux versions de livraison précédentes.
  Aucun secret dans Git ou dans les preuves publiques.

Preuves locales ignorées : `frontend/dist/dev-data-01-fix-02/` (tests ciblés,
migration, publication, comptes, idempotence et préservation). Aucun commit,
merge ou push ; HEAD demeure ab412f6, branche codex/dev-data-01 conservée.

### Recette humaine courte FIX-02

1. Recharger DEV et se reconnecter avec un administrateur DEV-DATA-01. Préparer
   une **nouvelle intervention de recette planifiée** via le parcours R102 existant
   (recommandation autorisant déjà sa création), titre identifiable DEV-DATA-01-FIX-02.
   Ne pas réutiliser les interventions historiques #3/#7 ni réécrire #14/#18 déjà
   travaillées. Affecter le technicien de la même entreprise ; constater le
   responsable et la trace d’affectation, sans démarrage.
2. Se connecter avec ce technicien : démarrer puis clôturer son intervention,
   vérifier la persistance et l’historique. Sur une intervention affectée à un autre
   utilisateur : aucun démarrage/clôture ni choix de responsable. Après démarrage,
   l’administrateur ne peut plus réaffecter. Ne pas transformer une intervention
   historique sans suivi en nouvelle exécution.
3. Vérifier Nouveau capteur/Modifier présents pour les administrateurs habilités,
   absents pour techniciens/lecteurs, sans altérer les écritures réelles validées.
4. Avec un compte sans accès, constater uniquement Mes accès et la déconnexion ;
   tenter une URL métier : 403 avec Retour à Mes accès, sans boucle. Avec un compte
   autorisé au Dashboard, constater le lien de retour au Dashboard. Rafraîchir une
   session pour vérifier l’absence de rubriques interdites transitoires.

Les preuves positives de transactions sont techniques et isolées PostgreSQL ;
la recette visuelle/fonctionnelle des quatre observations reste exclusivement
humaine. Restrictions Measurements, réserves M12, sécurité/performance, budgets
CSS du build combiné, ML/qualification industrielle et acquisition PARTIELLE
intégralement maintenues. Aucun GO global ni autre fonctionnalité engagé.

## FIX-01 — accès administrateur B corrigé et validé humainement

Le 29 décembre 2026, la recette humaine confirme une modification persistante
Angular de **DD01-C1-1-TEMP** par l’administrateur A ; l’administrateur B reste
bloqué en validation locale. Cette validation humaine partielle ne clôture pas
DEV-DATA-01 à cette étape. L’utilisateur a depuis confirmé la validation de FIX-01
et la recette des huit comptes, des deux entreprises, des quatre profils et des
tests croisés d’isolation. Ces acquis humains sont maintenus ; FIX-02 est distinct.

### Diagnostic et correction

- Les administrateurs A (user 17, membership 16) et B (user 21, membership 20)
  possèdent chacun neuf permissions RBAC et un octroi Sensors explicite
  `can_create=true`, `can_update=true`, dans leur seule entreprise respective.
  Les neuf permissions affichées dans Mes accès ne représentent pas cet octroi
  distinct. Aucune différence d’attribution à réparer, aucun octroi ajouté.
- Les huit comptes ont été relus en SQL et contrôlés par authentification HTTPS :
  administrateurs autorisés ; techniciens et lecteurs sans octroi Sensors ;
  profils sans accès refusés. Aucune permission déduite automatiquement du rôle.
  Les PATCH des six profils non habilités et les accès interentreprises sont refusés.
- L’URL humaine `/sensors/23/edit?company_id=2&site_id=12&equipment_id=14&page=1&page_size=20`
  ne contient pas `preview=1`. Le capteur 23 relève également de B, mais
  **DD01-C2-1-TEMP est le capteur 21**, équipement 13, site 11. Cette différence
  d’identifiant n’explique pas le refus d’enregistrement.
- Cause reproduite : après restauration de session, la sélection par le guard de
  l’entreprise unique déjà effective incrémentait à tort la génération de contexte.
  Une réponse de capacités Sensors en vol était rejetée comme périmée ; le contexte
  effectif restant identique, aucune nouvelle requête ne corrigeait ce faux refus.
  La course explique l’écart observé sans asymétrie des octrois A/B.
- `ProfessionalAuthService.selectCompany` et `selectAccessCompany` comparent
  maintenant l’entreprise effective. Une sélection identique ne périme plus la
  réponse ; un véritable changement d’entreprise conserve l’invalidation et le
  refus des réponses de l’ancien périmètre. Aucun guard ni contrôle serveur contourné.
- Aucun backend, droit SQL, modèle de données ou règle métier modifié pour FIX-01.
  Le peuplement conserve sa logique d’octrois explicites et sa réconciliation sans
  réécriture. Son garde de bundle et le vérificateur reconnaissent seulement les
  deux versions approuvées, avec empreintes exactes du main et de l’index : version
  initiale EZMLZW4E et version corrigée SFCVEQZI.

### Preuves techniques et publication

- Test de reproduction rouge avant correction, puis **167 tests Angular distincts
  réussis dans quatre fichiers** : capacités Sensors, session/authentification,
  formulaire de modification et transport d’écriture. Les doubles de lecture de
  l’intégration auth ont été actualisés aux contrats existants (capacités, provenance,
  lien vers le formulaire sans écriture). Les relances ne sont pas additionnées.
- **Quatre tests Python de garde/journal/plafonds/bundles réussis** lors du correctif.
  Le test PostgreSQL de peuplement, déjà réussi dans la livraison initiale, n’a pas
  été relancé. Aucun nouvel audit ou campagne générale.
- PATCH réel confirmé puis relu avec l’administrateur B sur le seul capteur 21 :
  ajout du marqueur `Validation API DEV-DATA-01-FIX-01.` à la description existante,
  avec version attendue. Aucune autre ligne métier modifiée, notamment la saisie
  humaine de l’administrateur A ; pas de restauration écrasant les changements humains.
- Build **local-auth réussi**, publication du frontend uniquement ; bundle servi
  **main-SFCVEQZI.js**, SHA-256
  `0e8515d7b70bebc2106a213acfa9896166b6e20865e87fe651dfc0f78daccce8`.
  Les 95 modules JavaScript sont vérifiés par HTTPS, les trois health/readiness
  répondent 200 ; FastAPI reste PID 24768, sans redémarrage PostgreSQL ou applicatif.
  Les anciennes ressources restent disponibles.
- Empreintes avant/après publication identiques pour les données : **17 capteurs,
  153 mesures**, dont les données de recette historiques ; ADMIN propre et inchangé.
  Le contrôle du journal sur le nouveau bundle reste `unchanged`, `new_writes=0`,
  avec conservation des modifications légitimes des capteurs DD01.
- Refus techniques maintenus : écritures directes Measurements, suppression Sensors
  et mutation équipements `403 READ_ONLY_WORKSPACE` ; écritures Sensors sans session
  `401`. Aucun élargissement aux autres utilisateurs ou modules.

Preuves locales ignorées : `frontend/dist/dev-data-01-fix-01/` (reproduction,
tests, capacités des huit comptes, PATCH, build, publication et préservation).

### Nouvelle recette humaine ciblée

1. Recharger DEV pour charger le nouveau bundle, puis se connecter avec
   `devdata01.admin.2@industrial-predict.test` et son secret local existant.
2. Menu **Capteurs** → **DD01-C2-1-TEMP** → **Modifier**. L’URL attendue vise
   `/sensors/21/edit?company_id=2` (le contexte de retour peut compléter l’URL),
   sans `preview=1`. Après chargement des capacités : bouton **Enregistrer**.
3. Modifier volontairement la description du capteur DD01, enregistrer ; attendre
   le succès serveur, recharger la fiche et confirmer la persistance.
4. En technicien ou lecteur B, vérifier le maintien du mode sans enregistrement.
   Aucun droit Sensors supplémentaire ne doit apparaître.

Aucun commit, merge ou push. Réserves historiques inchangées ; aucune validation
humaine du correctif ou clôture déduite des tests automatisés.

## Deux entreprises opérationnelles réutilisées

- **1 — INDUSTRIE DEMO A**, code UI47-COMP-A.
- **2 — INDUSTRIE DEMO B**, code UI47-COMP-B.

La troisième entreprise historique de qualification reste présente et inchangée ;
elle n'est ni convertie ni nettoyée. Les entreprises, comptes et accès existants,
dont l'administrateur entreprise 2, sont conservés sans modification.

## Profils exhaustifs et comptes de recette

Les seuls rôles RBAC d'entreprise implémentés sont **reader**, **technician** et
**company_admin** (`app/core/authorization.py`, contrats SQL de memberships).
Un rôle fixe un plafond, pas une attribution automatique de permissions.
**Sans accès** est une configuration existante de reader avec zéro permission,
pas un nouveau rôle. Les états suspended/inactive sont des états de compte ou
d'appartenance, pas des rôles supplémentaires ; les nouveaux comptes sont actifs.

L'**administrateur plateforme** constitue une autorité globale séparée, stockée
dans platform_administrators, avec ses capacités/entitlements explicites. Le
principal plateforme existant (user_id 4), son accès ADMIN et toutes ses données
sont préservés. Aucun compte entreprise n'a été promu administrateur plateforme.

| Profil | Entreprise 1 : compte local | Entreprise 2 : compte local | Login / restauration HTTPS |
| --- | --- | --- | --- |
| Administrateur d'entreprise | devdata01.admin.1@industrial-predict.test | devdata01.admin.2@industrial-predict.test | Vérifiés pour les deux |
| Technicien | devdata01.technicien.1@industrial-predict.test | devdata01.technicien.2@industrial-predict.test | Vérifiés pour les deux |
| Lecture seule | devdata01.lecture.1@industrial-predict.test | devdata01.lecture.2@industrial-predict.test | Vérifiés pour les deux |
| Sans accès métier | devdata01.sans-acces.1@industrial-predict.test | devdata01.sans-acces.2@industrial-predict.test | Vérifiés pour les deux, métier 403 |
| Administration plateforme | Non applicable au périmètre entreprise | Non applicable au périmètre entreprise | Accès existant inchangé, non réinitialisé |

Les huit nouveaux comptes ont une seule appartenance chacun. Aucun utilisateur
préexistant, mot de passe existant ou permission existante n'a été modifié.

| Profil | Permissions stockées / responsabilités |
| --- | --- |
| Lecture seule | companies:read, assets:read, measurements:read, predictions:read ; consultation métier, sans écriture |
| Technicien | Les quatre lectures + maintenance:write ; suivi et exécution maintenance, acquittement d'alertes ; aucun grant Sensors |
| Administrateur entreprise | Les quatre lectures + companies:update, maintenance:write, memberships:manage, permissions:manage, predictions:analyze ; administration dans sa seule entreprise |
| Sans accès | Aucune permission ; authentification possible et aucune lecture/écriture métier autorisée |

Deux grants Sensors explicites create/update ont été ajoutés uniquement pour les
deux nouveaux administrateurs, selon le mécanisme SEN-WRITE-01 existant. Aucun
grant dérivé du nom du rôle : les techniciens restent sans écriture Sensors.
Les suppressions Sensors, écritures directes Measurements et autres opérations
fermées par READ_ONLY_WORKSPACE restent interdites, même aux nouveaux admins.
companies:create demeure une capacité plateforme, jamais un droit des comptes
entreprise. Aucune nouvelle permission, rôle SQL, ACL ou habilitation préexistante
élargie. Les neuf droits du nouvel admin reproduisent le profil admin déjà utilisé.

## Connexion sécurisée

Ouvrir `https://127.0.0.1:4443/connexion` et utiliser l'un des comptes ci-dessus.
Chaque compte possède un mot de passe aléatoire distinct, haché avec l'Argon2id
existant en base. Les mots de passe initiaux sont uniquement dans le fichier local :

`D:\integration\industrial-predict\development\dev-data-01\comptes-recette.json`

Ouvrir ce fichier sur le poste et lire l'entrée correspondant à l'adresse choisie
dans `passwords`. ACL vérifiée : utilisateur Windows courant et SYSTEM uniquement,
dossier protégé sans héritage public. Ne pas copier le contenu dans GitHub, la
documentation ou les journaux. Le fichier privé n'est pas dans le dépôt.

L'authentification utilise les véritables `/auth/local/login`, restauration de
session et `/auth/me`, puis logout. Aucun jeton fixe, session fabriquée, bypass
OIDC, invitation fictive ou modification des contrôles. Les huit connexions et
restaurations ont réussi ; aucune identité externe n'est nécessaire pour ces
comptes locaux. Aucun secret/token réel affiché ou stocké dans les preuves publiques.

## Données métier avant / après

| Objet | Entreprise 1 avant → après | Entreprise 2 avant → après |
| --- | --- | --- |
| Sites | 3 → 5 | 1 → 3 |
| Équipements | 5 → 7 | 1 → 3 |
| Capteurs | 5 → 9 | 3 → 7 |
| Mesures | 12 → 59 | 36 → 83 |
| Sources d'acquisition | 0 → 1 | 5 → 6 |
| Alertes projetées | 0 → 2 | 2 → 4 |
| Recommandations R102 enregistrées | 0 → 2 | 7 → 9 |
| Maintenances / interventions | 3 → 7 | 6 → 10 |
| Exécutions gérées | 0 → 2 | 5 → 7 |
| Événements d'exécution | 0 → 3 | 10 → 13 |
| Appartenances utilisateurs | 0 → 4 | 3 → 7 |

Totaux globaux : **9 → 17 capteurs**, **59 → 153 mesures**. Les données de la
troisième entreprise sont conservées et expliquent l'écart avec les sommes des
deux colonnes. Les neuf capteurs et les 59 mesures d'origine, dont #46/#47/#48,
sont préservés individuellement par clés primaires et empreintes des lignes.
Les comptes, rattachements, autorisations et données plateforme d'origine ont
également été comparés. L'activité normale de sessions/throttling liée aux vrais
logins n'est pas assimilée à un changement des comptes ou données métier.
Les compteurs d'alertes avant sont obtenus sur les identifiants source initiaux
préservés, les alertes étant des projections existantes et non une table artificielle.

Ajouts identifiables : codes **DD01-**, titres/noms **DEV-DATA-01 SYNTHÉTIQUE**,
provenance DEV-DATA-01:v1, source synthetic_test, R102 synthetic=true. Pour chaque
entreprise : deux sites, pompe et compresseur, quatre capteurs température/vibration,
47 mesures historiques/récentes, deux anomalies thermiques et un résultat normal
calculés par le moteur statistique existant, deux recommandations R102, quatre
maintenances (planned/in_progress/completed/cancelled), une recommandation PENDING
et une ACTION_REQUIRED liée à une intervention, historiques réels de transition
et alertes NEW/ACKNOWLEDGED. Aucune situation n'est présentée comme industrielle.

Les calculs déterministes utilisent les projections SQL effectivement relues,
le contrat P101 existant, ses dix références quotidiennes, ses contrôles et la
règle R102 existante ; aucun score ou diagnostic de panne n'est inventé. Les
déclarations restent synthétiques, non authentifiées comme acquisition physique.
Les mesures de peuplement opérateur sont repérées par manifeste et capteur ; elles
ne reçoivent pas de faux reçu d'ingestion. Les deux nouvelles sources CSV_ONLY
sont destinées aux acquisitions de recette ultérieures, avec leur vraie provenance.
La table historique maintenance_recommendations n'a pas été artificiellement
remplie : les recommandations visibles utilisent le parcours R102 existant.

## Mécanisme et idempotence

Commandes opérateur, depuis le dépôt avec son Python backend :

```powershell
backend/.venv/Scripts/python.exe infra/development/dev_data_01.py plan --config D:/integration/industrial-predict/development/config.json
backend/.venv/Scripts/python.exe infra/development/dev_data_01.py apply --config D:/integration/industrial-predict/development/config.json --confirm-dev-data-01
backend/.venv/Scripts/python.exe infra/development/dev_data_01.py check --config D:/integration/industrial-predict/development/config.json
```

Le seed initial strict n'est pas modifié et n'est pas exécuté sur la base remplie.
Le nouveau mécanisme contrôle le conteneur/volume, l'identité cluster/base/instance,
TLS, la révision SQL, le DEV quotidien disponible et le bundle attendu. Confirmation
d'exécution explicite, verrou de transaction, insertions uniquement, refus d'adopter
un namespace DD01 non journalisé et comparaison de toutes les lignes initiales.
Les séquences sont consommées normalement, jamais réinitialisées.

Journal privé durable avant le commit unique, puis confirmation par connexion
indépendante. Aucun retry automatique après résultat incertain. Un état pending
non résolu impose une revue opérateur. Une exécution complète reconnue ne recrée
ni donnée ni permission : les modifications légitimes aux lignes appartenant au
jeu sont conservées ; une suppression de ligne journalisée bloque la reprise
au lieu de réattribuer des droits ou réparer arbitrairement la donnée.

La seconde exécution réelle a renvoyé **unchanged, new_writes=0**. Les deux
modifications applicatives de descriptions des nouveaux capteurs, effectuées lors
des contrôles HTTPS autorisés, sont conservées (deux empreintes du jeu différentes,
zéro ligne d'origine différente). Aucun nettoyage ni écrasement des données manuelles.

Les essais pré-commit arrêtés pendant l'adaptation n'ont persisté aucune insertion.
Deux particularités du schéma installé ont été respectées, sans migration :
contrat historique des prédictions sans p101_operation_id, et trigger du lien R102
exigeant une trace exacte (horodatages, statut et payload). Les tests isolés finaux
reproduisent ces types, CHECK et trigger ; aucun garde-fou DEV n'a été désactivé.

## Vérifications techniques ciblées

- Trois tests de garde/journal/plafonds réussis, puis un test PostgreSQL de
  peuplement complet, préservation et réconciliation idempotente réussi dans un
  schéma temporaire du serveur existant, nettoyé. Quatre tests distincts, pas de
  campagne générale. Les itérations échouées corrigées ne sont pas comptées comme
  preuves réussies ; avertissements de dépréciation préexistants conservés.
- Huit logins et restaurations HTTPS réels réussis ; profils et permissions relus,
  une seule entreprise par compte, sessions fermées ensuite.
- Tableaux de bord, capteurs, alertes, historiques R102 et exécutions maintenance
  retournent 200 aux profils habilités ; lecture seule sans droit de mutation.
- Refus 403 sans permission métier, refus interentreprises 403/404, accès plateforme
  refusé aux comptes entreprise, écritures directes Measurements et suppressions
  Sensors toujours 403 READ_ONLY_WORKSPACE.
- Deux PATCH Sensors autorisés, sur les seuls nouveaux capteurs DD01, vérifiés par
  relecture persistante. PATCH refusés aux techniciens/readers/sans accès. Acquittement
  d'alerte déjà effectué accepté de façon idempotente pour admin/technicien, refusé
  aux profils de lecture/sans accès ; aucune nouvelle histoire inventée pour le test.
- Aperçu CSV réel réussi pour chacune des deux nouvelles sources : une ligne valide,
  confirmation disponible, aucune importation automatique effectuée par Codex.
- Comparaison des identifiants et données d'origine réussie après ces contrôles ;
  vérification finale et idempotence réelle sans insertion supplémentaire.

Preuves locales ignorées par Git : `frontend/dist/dev-data-01/` ; journal et
identifiants initiaux privés dans le dossier protégé de la configuration DEV.

## Recette humaine courte Angular

1. Se connecter comme admin de l'entreprise 1, puis 2 : tableau de bord non vide ;
   retrouver les sites/équipements DD01, mesures récentes, alertes et recommandations
   synthétiques, maintenances et historiques. Modifier uniquement un nouveau capteur
   DD01 et vérifier la persistance après rechargement.
2. Se déconnecter puis essayer les profils technicien et lecture seule : le premier
   peut agir sur maintenance/acquittement, le second consulte sans écriture. Les deux
   restent sans droit d'enregistrement Sensors. Ne pas modifier les données initiales.
3. Avec un compte entreprise 1, tenter un parcours vers entreprise 2 : refus ou
   contexte non autorisé, aucune donnée étrangère. Le compte sans accès se connecte
   mais n'accède pas aux ressources métier. Aucun accès d'administration plateforme.
4. Facultatif : admin → Acquisition CSV → source **DEV-DATA-01 SYNTHÉTIQUE C1/C2**,
   profil UTF-8 virgule/décimale point. Fichiers locaux
   `frontend/dist/dev-data-01/recette/DEV-DATA-01-C1-recette.csv` et C2 équivalent :
   prévisualiser, puis confirmer volontairement une ligne si souhaité. Un succès
   confirmé ajoute une vraie mesure (153 → 154 pour un fichier) avec provenance
   d'ingestion ; aucune confirmation automatique. Ne pas dépasser la fenêtre
   d'âge de source de 30 jours sans préparer un fichier daté de nouveau.

## État et réserves

Livraison initiale du peuplement : trois health/readiness 200, bundle
**main-EZMLZW4E.js** et index inchangés, FastAPI PID 24768, sans modification
frontend ni build. FIX-01 publie ensuite **main-SFCVEQZI.js** sans redémarrage ni migration SQL.
FIX-02 publie désormais **main-4B23ZCT3.js**, avec la migration additive et le
redémarrage backend explicités dans sa section ; PostgreSQL et ADMIN conservés.
ADMIN propre, HEAD d87acb28b7f3df7e790213236fdd9033e3584f2a, inchangé. Git reste sur
codex/dev-data-01, HEAD ab412f6 ; aucun commit, merge ou push.

Aucun blocage d'identité externe pour les huit comptes locaux. La recette visuelle
et fonctionnelle demeure exclusivement humaine ; résultats techniques non assimilés
à une validation humaine ou à une clôture.

Toutes les réserves historiques restent maintenues : restrictions Measurements,
qualification globale d'acquisition **PARTIELLE**, M12/restauration, sécurité et
performance opérationnelles, budgets CSS du build combiné, limites ML et
qualification industrielle. Les profils P101/manifestes gelés ne sont pas étendus
aux nouveaux capteurs par ce peuplement : les calculs synthétiques de préparation
ne qualifient pas une analyse ML en ligne supplémentaire. Aucun parcours de
correction auditable ni version optimiste Measurements activé, aucun GO global
production, pilote industriel ou MVP commercial.
