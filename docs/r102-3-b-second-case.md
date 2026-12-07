# R102.3-B — Préparation du second cas synthétique

Préparation initiale du 7 décembre 2026, branche `codex/r102-3-b`. **Aucune écriture
PostgreSQL, activation de manifeste, modification de code fonctionnel ou de
configuration, redémarrage, build, publication ou opération Git d'intégration.**
Cet état décrit la préparation initiale. L'activation autorisée et exécutée ensuite
est consignée à la fin du rapport ; le second cas est désormais disponible pour
la recette humaine dans Angular DEV.

## Mécanisme existant et limite d'activation

`infra/development/p101_recipe_plan.py::recipe()` produit onze mesures quotidiennes
et un manifeste `p101-synthetic-recipe-v1`, avec `synthetic: true` et empreinte de
chaque ligne calculée par `row_digest()`. Son SQL d'import borne la destination,
le périmètre, la fenêtre et les opérations. **Ne pas exécuter ses scripts de
permissions ni son ancienne activation combinée** pour cette mission.

`backend/app/services/p101_recipe_provenance.py::ThermalRecipeVerifier` vérifie :

- Le SHA-256 du manifeste épinglé lors de la préparation du backend.
- L'identifiant imposé `p101-dev-recipe-thermal-20261202`, l'indicateur synthétique,
  entreprise 2 / site 3 / équipement 4 / capteur 5, température en °C.
- Exactement onze lignes quotidiennes, qualité `good` et empreintes conformes.
- En snapshot PostgreSQL READ ONLY REPEATABLE READ, la totalité de la fenêtre,
  sans lignes supplémentaires ou doublons ; la cible est sa dernière mesure.
- Une date limite entre la cible et l'instant serveur.

Le vérificateur **n'accepte qu'un seul manifeste actif**. Les dates et valeurs ne
sont pas codées en dur, mais l'empreinte et le chemin sont épinglés au démarrage.
Le manifeste proposé est accepté par sa validation structurelle actuelle, sans
changement du vérificateur. En revanche, insérer les mesures seules ne suffit
pas : le serveur actif continuerait de vérifier le manifeste initial et sa cible
#29. Écraser le manifeste initial échouerait aussi au contrôle d'empreinte.

La voie minimale sans changement de code applicatif est donc une **bascule
explicitement autorisée de la référence et du SHA-256 du manifeste**, puis un
redémarrage du seul backend. Cela dépasse les autorisations de cette préparation.
Le manifeste initial et son lanceur doivent rester conservés. Tant que le second
est actif, une nouvelle analyse P101 de l'ancienne cible #29 sera refusée ; la
consultation de la recommandation #1 et de ses preuves enregistrées reste indépendante
du manifeste actif. Conserver simultanément les deux recettes actives demanderait
un autre changement fonctionnel, non proposé dans cette mission.

## Jeu proposé

Réutilisation du capteur thermique **5**, équipement **4**, site **3**, entreprise
**2**, dont la chaîne et l'unité ont été vérifiées en lecture seule. Les onze
mesures reprennent les valeurs du générateur existant, décalées de vingt jours.

| Date et heure UTC | Valeur °C | Rôle |
| --- | ---: | --- |
| 21/11/2026 08:00:00 | 40 | référence |
| 22/11/2026 08:00:00 | 41 | référence |
| 23/11/2026 08:00:00 | 39 | référence |
| 24/11/2026 08:00:00 | 42 | référence |
| 25/11/2026 08:00:00 | 38 | référence |
| 26/11/2026 08:00:00 | 40 | référence |
| 27/11/2026 08:00:00 | 41 | référence |
| 28/11/2026 08:00:00 | 39 | référence |
| 29/11/2026 08:00:00 | 42 | référence |
| 30/11/2026 08:00:00 | 38 | référence |
| 01/12/2026 08:00:00 | 65 | cible |

Qualité `good`, cadence exacte de 86400 secondes, aucune acquisition physique.
La base n'a pas de colonne de provenance synthétique sur les mesures ; le caractère
synthétique est porté par le manifeste vérifié puis par les réponses P101/R102 et
leurs instantanés. Aucun champ ni migration n'est ajouté.

Le contrôle PostgreSQL **READ ONLY** trouve zéro mesure sur le capteur 5 entre
le 21 novembre et le 1er décembre à 08:00 UTC. Ce constat devra être renouvelé
dans la transaction d'import autorisée ; il ne réserve pas la fenêtre.

## Admissibilité et distinction

La validation structurelle du manifeste par le vrai `ThermalRecipeVerifier` et le
calcul P101/R102 purs, hors ligne, réussissent : moyenne **40**, écart-type
échantillon **1,4907119849998598**, écart **25**, seuil existant **4,47213595499958**,
indicateur **1**, recommandation **RECOMMENDED**, provenance synthétique. Aucun
nouveau seuil. Les identifiants 1001–1011 utilisés uniquement pour ce calcul hors
ligne sont des témoins de test ; **ce ne sont pas des identifiants DEV**.

Les futurs identifiants PostgreSQL seront attribués lors de l'import et relevés
dans son résultat. La cible, les horodatages, les références et l'empreinte du
manifeste diffèrent de #1. L'empreinte métier R102 inclut les entrées et la
provenance ; sa clé de déduplication inclut aussi l'identifiant de cible. Le cas
ne retrouve donc pas #1, tandis que deux enregistrements du nouveau cas restent
dédupliqués normalement. L'identifiant de la nouvelle recommandation n'est pas
prédit ni imposé.

Le champ `source_id` reste celui imposé par le contrat actuel ; aucun nouvel
identifiant incompatible n'est inventé. La distinction de la déclaration repose
sur le **nouveau manifeste épinglé et son SHA-256**, ses dates et ses futurs IDs.

## Artefacts de revue

- [Manifeste candidat](recipes/p101-second-case/recipe-manifest.candidate.json)
- [SQL d'import de revue](recipes/p101-second-case/import-review.sql)
- [Résultat de validation hors ligne](recipes/p101-second-case/offline-validation.json)

SHA-256 exact du manifeste UTF-8 :
`1583caa29a858c41533ef3f83926a5f6e8a1ac7a82bf8bee193eecf967fdb9f7`.

Lors de la préparation, le SQL n'avait pas été exécuté, même avec rollback. Il reprend les gardes du projet
(base, port via la connexion vérifiée, cluster, rôle migrateur, instance, TLS,
révisions AUTH/RBAC/ADMIN/R102) et le verrou court de la table de mesures. Il
échoue si la fenêtre n'est pas vide. Il contient **uniquement onze INSERT de
mesures** via un INSERT SELECT de onze lignes, sans UPDATE, DELETE, UPSERT, grant
ou insertion R102. Il vérifie l'état terminal de #1, conserve ses lignes complètes
en variables et les compare après import. Il se termine volontairement par
**ROLLBACK** : ce fichier n'est pas une commande d'activation prête à commiter.

## Procédure minimale après autorisation distincte

1. Vérifier destination DEV unique (`industrial-predict-postgres-ui47`, port 5434),
   les trois révisions, l'absence de collision sur la fenêtre, et relever les
   empreintes des données existantes, dont #1, son suivi et ses deux événements.
   Effectuer une sauvegarde fraîche selon la procédure privée existante, avec
   catalogue et lecture complète. Ne pas déclarer une restauration testée.
2. Copier le manifeste candidat vers un **nouveau chemin privé** dédié, par exemple
   `D:/integration/industrial-predict/development/p101-second-case-20261207/recipe-manifest.json`,
   vérifier son empreinte exacte et conserver le manifeste initial intact.
3. Via le mécanisme migrateur existant et ses gardes de connexion, exécuter dans
   une seule transaction la partie d'import revue. Comparer les onze lignes
   retournées au manifeste avec `row_digest`, vérifier cadence, qualité et périmètre,
   relever l'ID de la cible du 1er décembre et vérifier toutes les empreintes
   préexistantes. **COMMIT uniquement sous l'autorisation spécifique ci-dessous** ;
   sinon rollback. Ne pas lancer le SQL de permissions du générateur historique.
4. Préparer un lanceur équivalent au lanceur DEV actuel, en changeant seulement
   les deux arguments existants `p101_recipe` et `p101_recipe_sha256` vers le nouveau
   manifeste et l'empreinte ci-dessus. Conserver le précédent. Valider la factory
   sans listener, puis remplacer le seul backend sur 4443, mêmes configuration,
   TLS et fonctionnalités. Aucun build ou changement Angular.
5. Vérifier santé/readiness, la provenance du nouveau cas lors de sa recette, la
   conservation des anciennes mesures et de #1. Si la bascule échoue après import,
   garder les onze lignes synthétiques identifiées et rétablir le lanceur initial
   si cela est sûr ; aucune suppression automatique de mesures ni restauration
   destructive. La recommandation nouvelle sera créée seulement par l'utilisateur.

Le verrou de table est borné par les timeouts du SQL de revue. Les protections,
contraintes, déduplication et permissions ne doivent pas être affaiblies.

## Parcours Angular après activation autorisée

1. Se connecter comme utilisateur 1 via `https://127.0.0.1:4443/connexion` ; ouvrir
   `/predictions`, sélectionner entreprise 2, site 3, équipement 4.
2. Dans « Analyse statistique thermique P101 », choisir le capteur 5 puis la
   **nouvelle mesure à 65 °C du 01/12/2026 08:00 UTC**, identifiée au retour d'import.
   Charger d'autres mesures si nécessaire. Ne pas sélectionner l'ancienne #29.
3. Conserver la date limite proposée pour cette nouvelle cible, soit
   `2026-12-01T08:00:00Z`, puis « Lancer une analyse P101 ».
4. Vérifier COMPUTED, score 1, indicateur d'anomalie, provenance synthétique,
   nouvelles références/cible et nouvelle empreinte de déclaration.
5. Cliquer « Enregistrer la recommandation ». Relever le nouvel identifiant dans
   l'historique et ouvrir son détail. Vérifier PENDING, version logique 0, aucun
   responsable et aucun événement ; #1 doit rester REJECTED avec ses deux événements.
6. L'utilisateur pourra ensuite réaliser la recette de confirmation sur ce nouvel
   identifiant : « Confirmer l'action », commentaire facultatif et validation
   explicite. Une décision directe produit ACTION_REQUIRED avec version 1,
   responsable utilisateur 1 et un événement. Si une prise en charge est effectuée
   auparavant, la confirmation produit version 2 et deux événements. L'agent ne
   réalise aucune de ces décisions et ne commence pas R102.4.

## Autorisation proposée lors de la préparation, accordée ensuite

> J'autorise la sauvegarde fraîche et l'introduction transactionnelle des onze
> mesures synthétiques décrites dans ce plan, sur le capteur 5 de l'équipement 4,
> entre le 21/11/2026 et le 01/12/2026 à 08:00 UTC, après renouvellement des gardes
> et vérification des empreintes. J'autorise également la copie privée du manifeste
> candidat SHA-256 1583caa29a858c41533ef3f83926a5f6e8a1ac7a82bf8bee193eecf967fdb9f7,
> la bascule limitée des arguments de provenance du lanceur DEV et le redémarrage
> du seul backend existant pour utiliser ce manifeste. Le précédent reste conservé ;
> la cible #29 ne sera plus réanalysable pendant cette bascule, mais la recommandation
> #1, son suivi REJECTED et ses événements restent inchangés et consultables. Aucun
> changement du code applicatif, de permissions ou TLS, aucun enregistrement R102 ni
> aucune décision finale ne seront effectués à ma place.

La préparation s'arrêtait avant cette autorisation, désormais accordée par la
mission d'activation ci-dessous. Les mesures seules, sans bascule de provenance,
n'auraient pas satisfait l'objectif de recette Angular.

## Activation effective — 7 décembre 2026

L'utilisateur autorise la sauvegarde fraîche, les onze mesures prévues, la bascule
du manifeste épinglé, le redémarrage du seul backend et les contrôles ciblés.
Le contrôle préalable retrouve la branche attendue, les révisions
`rbac_042_permissions`, `admin_0001`, `r102_0003_decisions`, le conteneur
`industrial-predict-postgres-ui47` actif sur 127.0.0.1:5434 et le backend 20164
sur 127.0.0.1:4443. La fenêtre est encore vide ; #1 est REJECTED, version 2,
responsable 1, deux événements. Aucune autre modification n'est nécessaire.

### Sauvegarde et conservation de la configuration

Répertoire privé protégé par le mécanisme DACL existant :
`D:/integration/industrial-predict/development/p101-second-case-20261207T132717Z`.

Archive : `before-second-case.dump`, **195725 octets**.
SHA-256 : `d5b10380e8d4791dd7021d55a68cc0a471fea2f2865e780613e44eb3cfc744cb`.
Snapshot exporté REPEATABLE READ READ ONLY ; catalogue vérifié pour les **30 tables**
et leurs données ; lecture complète réussie avec pg_restore 17.12.
**Restauration effective non testée**, aucune nouvelle base ou infrastructure.

Le manifeste initial est copié sous `recipe-manifest.previous.json`, le lanceur
actif sous `serve-previous.py` et la configuration privée sous `config.previous.json`
dans ce répertoire protégé, avec vérification des empreintes. Aucun contenu de
configuration sensible, mot de passe, token ou clé privée n'est publié dans Git.
Les originaux sont conservés intacts. Le nouveau manifeste est copié sous
`recipe-manifest.json`, avec le SHA-256 prévu :

`1583caa29a858c41533ef3f83926a5f6e8a1ac7a82bf8bee193eecf967fdb9f7`.

### Import transactionnel et identifiants réels

Le mécanisme migrateur existant vérifie destination, cluster, base, rôle,
instance et TLS. L'import reprend le SQL de revue, dans une transaction pilotée
par SQLAlchemy : seuls BEGIN/ROLLBACK de revue sont retirés pour cette exécution
expressément autorisée. Les gardes, le verrou de table borné et les postconditions
sont conservés. Les onze lignes sont comparées au manifeste par `row_digest`
avant commit ; une nouvelle connexion confirme leur présence après commit.

| ID réel | Date UTC, 08:00:00 | Valeur °C |
| ---: | --- | ---: |
| 30 | 21/11/2026 | 40 |
| 31 | 22/11/2026 | 41 |
| 32 | 23/11/2026 | 39 |
| 33 | 24/11/2026 | 42 |
| 34 | 25/11/2026 | 38 |
| 35 | 26/11/2026 | 40 |
| 36 | 27/11/2026 | 41 |
| 37 | 28/11/2026 | 39 |
| 38 | 29/11/2026 | 42 |
| 39 | 30/11/2026 | 38 |
| **40** | **01/12/2026** | **65 — cible** |

Toutes sont de qualité `good`, capteur 5. Aucun UPDATE/DELETE, changement de schéma,
grant ou écriture R102. Les empreintes de toutes les anciennes mesures et des
tables métier/permissions protégées sont identiques avant/après ; les onze nouveaux
IDs sont les seuls exclus de la comparaison des mesures. Toutes les recommandations,
suivis et événements, dont l'intégralité de #1 et sa justification, sont inchangés.

### Admissibilité sur PostgreSQL réel

Avec le rôle applicatif et une transaction réelle READ ONLY REPEATABLE READ,
le vrai `ThermalRecipeVerifier` accepte le nouveau manifeste et sa fenêtre SQL.
Les onze empreintes, le périmètre, les dates, le caractère synthétique et l'ID
de cible correspondent. Le moteur P101/R102 exécuté sur ces lignes réelles donne :

- Cible **40**, références **30 à 39**, score **1**, anomalie thermique.
- Moyenne 40, écart-type 1,4907119849998598, écart 25, seuil 4,47213595499958.
- Recommandation **RECOMMENDED**, provenance **synthetic: true**.
- Empreinte métier : `ec65ba176d4c593c970b4869fb3b6409131fa5190ae5f1c82cbcf050d9fffe73`.
- Clé de déduplication calculée par le service existant :
  `d013aa48c867f7665fe7a8e2a8423b5a22484b843a670b386597c5f662396ef5`,
  différente de #1 et encore absente des recommandations enregistrées.

Il s'agit d'une validation du vérificateur de provenance réel et d'un calcul
métier sur les données SQL, **sans authentification HTTP simulée ou réelle**.
Aucune recommandation n'est enregistrée et aucune décision n'est effectuée.
Le parcours HTTP authentifié Angular reste à réaliser par l'utilisateur.

### Bascule du backend et contrôles finaux

`serve-second-case.py` dans le répertoire privé reprend le lanceur actif ; les
seuls changements sont les deux arguments existants `p101_recipe` et
`p101_recipe_sha256`. Une comparaison inverse vérifie cette limitation. La
factory est préparée sans listener avant l'import. Après qualification des données,
le seul backend 20164 est remplacé par le listener **20280**, lanceur **30472**,
sur **127.0.0.1:4443**. Journal stderr vide au contrôle final.

| Contrôle HTTPS | Résultat |
| --- | --- |
| /health | 200 |
| /api/v1/auth/local/readiness | 200 |
| /api/v1/platform/readiness | 200 |
| /connexion, /administration/connexion, /predictions | 200 |
| index.html, main-TMYTICOD.js, styles-SV2OJJ45.css | 200, empreintes conformes |
| POST P101 valide pour la cible 40, sans session | 401, protection conservée |
| GET suivi #1, sans session | 401, protection conservée |

Validation HTTPS avec la CA existante, aucun changement TLS. Les empreintes des
**323 fichiers du répertoire Angular servi** sont strictement identiques avant/après
(anciens chunks conservés compris). Aucun build ni republication. Les empreintes
des sources Angular/FastAPI, de config.json et des fichiers TLS restent identiques.
Seul le nouveau lanceur privé référence le nouveau manifeste ; aucun code applicatif
n'est changé. Les trois révisions Alembic sont inchangées.

État final de **#1** : **REJECTED**, version **2**, responsable **1**, date initiale
`2026-12-05 18:14:56.972440+00:00`, exactement **deux événements**. Instantané,
suivi et événements complets ont les mêmes empreintes qu'avant l'opération.
L'entreprise 2 ne contient toujours qu'une recommandation enregistrée : #1.

### Recette à réaliser maintenant dans Angular

1. Ouvrir `https://127.0.0.1:4443/connexion`, se connecter avec l'utilisateur 1,
   puis `/predictions` ; entreprise **2**, site **3**, équipement **4**, capteur **5**.
2. Choisir la **mesure #40 — 01/12/2026 08:00 UTC — 65 °C**. Charger les autres
   pages de mesures si nécessaire. Garder la date limite UTC proposée pour cette
   cible : **01/12/2026 08:00:00**, fraction vide ou zéro.
3. Cliquer « Lancer une analyse P101 ». Vérifier score 1, anomalie thermique,
   références 30–39, recommandation et provenance synthétique.
4. Cliquer « Enregistrer la recommandation », relever son nouvel identifiant et
   ouvrir son détail dans l'historique. Attendre PENDING, version logique 0,
   aucun événement. Ne pas rouvrir ou modifier #1, définitivement REJECTED.
5. Pour une confirmation directe : « Confirmer l'action », commentaire facultatif,
   puis confirmation explicite dans le dialogue. Attendre le succès serveur,
   ACTION_REQUIRED, responsable 1 et un événement (version métier 1). Recharger
   pour confirmer la persistance. Si une prise en charge a précédé la confirmation,
   attendre deux événements et version 2. La version reste masquée dans l'écran.

### Retour au manifeste précédent et limites

Le précédent lanceur reste :
`D:/integration/industrial-predict/development/r102-3-b-20261207T110415Z-backup/serve-r102-3-b.py`.
Sa copie privée vérifiée est `serve-previous.py` dans le répertoire de sauvegarde
du second cas. Il référence toujours le manifeste initial
`p101-activation-20261202/recipe-manifest.json`, SHA-256
`88a326118d70b71985bb4f92c0bbcc773beaa26cbe9a9122628cc54c1dd2ffe3`.

Une réactivation consiste, après vérification du listener courant et des empreintes,
à arrêter seulement le backend actif et relancer le précédent lanceur avec le même
Python et les mêmes paramètres HTTPS, puis contrôler health/readiness. Aucun
changement Angular ou SQL n'est nécessaire. Cette réactivation n'a pas été exécutée.
Les mesures 30–40 restent conservées ; ne pas les supprimer ni restaurer PostgreSQL
automatiquement. Le retour réautoriserait l'analyse de #29 et rendrait celle de #40
indisponible, sans modifier aucun instantané déjà enregistré.

Un seul manifeste reste actif à la fois. La restauration effective de la sauvegarde,
la révocation stricte Schannel et la recette authentifiée/visuelle de ce second cas
ne sont pas revendiquées. Aucune anomalie bloquante constatée dans les contrôles
techniques exécutés. Aucun Computer Use, test global, changement de permissions,
schéma, environnement ou début R102.4.

Preuves assainies et harnais sous `frontend/dist/p101-second-case-activation/`,
ignorés par Git : preflight, sauvegarde, plan de bascule, import, admissibilité et
état final. La mission s'arrête après activation technique ; aucun commit, merge
ou push et aucune création/confirmation de recommandation à la place de l'utilisateur.

## Recette humaine acquise et consolidation

L'utilisateur a généré et enregistré la recommandation **#4** par le parcours
Angular normal sur le second cas, puis confirmé l'action : **ACTION_REQUIRED**,
responsable utilisateur **1**, version **1**, **un événement**. Elle est candidate
à une future mission R102.4, qui n'est pas commencée. La recommandation #1 reste
définitivement REJECTED, version 2, responsable 1, avec ses deux événements.

L'affichage des identités et le styling sont validés humainement ; les contrôles
USER-IDENTITY-01 couvrent aussi #1 et #4. Ces confirmations actualisent l'état
historique « recette attendue » du présent rapport. La consolidation ne réanalyse,
ne réenregistre et ne décide aucune recommandation, et ne touche aucune mesure.

Les mesures 30–40 et le manifeste du second cas restent actifs et inchangés.
Le manifeste unique laisse #29 non réanalysable actuellement ; l'ancien manifeste
et sa procédure de réactivation restent conservés. Aucun redémarrage, restauration,
suppression, changement de configuration ou publication de build pendant la
consolidation Git autorisée. La restauration effective reste non testée.
