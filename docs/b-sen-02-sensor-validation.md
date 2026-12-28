# Phase 17 — B-SEN-02 : fiabilisation de la saisie des capteurs

## Clôture officielle — validation humaine finale et consolidation du 28 décembre 2026

L'utilisateur déclare validée la recette humaine de **B-SEN-02, FIX-01, FIX-02,
FIX-03 et de l'harmonisation finale des boutons**. Ces lots sont officiellement
**clos sur leur périmètre validé** : contrats d'écriture corrigés et vérifiés en
isolation ; parcours Angular DEV de création/modification en validation locale,
navigation protégée, erreurs, contexte, attente asynchrone et boutons recettés.
La recette humaine est celle de l'utilisateur ; elle n'est pas attribuée à Codex.

**Les écritures réelles Sensors restent interdites en DEV et non qualifiées
humainement.** Le mode DEV valide la saisie sans POST/PATCH ni enregistrement.
Le refus `403 READ_ONLY_WORKSPACE` reste conservé. Les succès d'écriture des
tests isolés et transports HTTP simulés ne sont pas une recette d'écriture DEV.
Aucune autorisation, ouverture de route CRUD non protégée ou migration n'est ajoutée.

### Consolidation Git autorisée

Périmètre vérifié : **27 fichiers**, dont cinq backend/tests, dix-neuf frontend
et trois documents. Artefacts de build/publication, configuration privée, seed,
migrations et worktree ADMIN exclus. Base main
`013f9e6d25878c42e0aa4bb8f203ea9912b37c47`.

| Commit | Référence |
| --- | --- |
| Backend et tests isolés | `f71c6c3e3cff2224a8a3aa42fb13abe2225aade3` |
| Frontend, FIX-01/02/03 et boutons | `cc4272d3ce48384311c2bcbd1c9d60e9dda92e7c` |
| Documentation et clôture | Commit contenant le présent bilan ; hash final communiqué après publication |

Intégration main exclusivement par `--ff-only`, publication GitHub sans force-push,
branche `codex/b-sen-02` conservée. L'effectivité de la consolidation Git est
conditionnée à la publication réussie et à l'identité vérifiée de main local,
origin/main et de la référence main directement lue sur GitHub. Aucun nouveau
test, build, redémarrage, déploiement, migration ou audit applicatif pour consolider.
Contrôles de périmètre/index Git et de préservation uniquement, PostgreSQL en
lecture seule. Les traces locales restent sous `frontend/dist/b-sen-02-consolidation/`.

### Preuves et réserves conservées

Les résultats antérieurs sont réutilisés, **sans relance ni cumul** : 86 tests
backend ciblés, deux PostgreSQL isolés ; campagnes Angular initiale 195,
FIX-01 241, FIX-02 144, FIX-03 148 et boutons 230 cas distincts dans leur campagne.
Les quatre cas backend de refus READ_ONLY_WORKSPACE et leurs revérifications
restent des campagnes séparées, pas un supplément artificiel aux 86 tests.
Le build habituel `local-auth` et sa publication finale sont acquis.

**Échec du build combiné `production,local-auth` maintenu** : `monitoring.scss`
9,56 kB et `ingestion.scss` 9,80 kB au-dessus du seuil d'erreur de 8 kB.
Ces CSS sont hors B-SEN-02 et inchangés ; aucun budget relevé. Dépassement du
budget initial et autres avertissements conservés. La limite JSDOM sur
font:inherit/font-weight reste une limite des preuves automatisées ; les boutons
sont acceptés humainement sur les scénarios vérifiés, sans qualification WCAG exhaustive.

**B-SEN-03 reste ouvert et non commencé.** B-MES-01 à B-MES-04, ING-01.3, seed
strict Sensor 1 et toutes les réserves historiques restent maintenus, notamment
transactions/concurrence, PostgreSQL, sécurité opérationnelle/Google/Schannel,
performance, accessibilité/responsive, multi-comptes et restauration effective M12.
La qualification globale X01–X09 reste PARTIELLE : X03, X05, X08 SATISFAITS
techniquement ; X01, X02, X04, X06, X07, X09 PARTIELS. Q-MVP-03 et Phase 14
restent non globalement clos. Failure Risk
NO-GO opérationnel, Health Score descriptif uniquement, RUL NO-GO prédictif et
industriel, fraîcheur NOT_QUALIFIED ; aucun GO global MVP/client/industriel déduit.

Référence DEV conservée : **main-JZB5YLIA.js**, SHA-256
`c8a28f3d1c4010b7d249bca9bef864e7e1b6040b6c2ded2acdd98ef871c70486`, index
`f184a91bf9d18b8b25f70561635de8ed653f75083a21dd6ced1de0997510ba2e`.
PID FastAPI 4740, assets publiés, PostgreSQL, huit lignes Sensors et ADMIN à
préserver sans redémarrage ni écriture. Les bilans ci-dessous restent l'historique
daté : leurs attentes de recette ou mentions non commitées sont remplacées par
la présente décision, uniquement dans sa portée ; leurs preuves et réserves restent conservées.

## Harmonisation finale des boutons — validation humaine finale attendue

**Retour humain acquis : FIX-03 validé**, sur la recette locale sans
enregistrement. Cette validation n'ouvre pas les écritures Sensors et ne vaut
pas qualification d'écriture réelle ou industrielle.

Libellés harmonisés : « Nouveau capteur » avec l'icône + habituelle de 20 px,
« Modifier », puis « Valider la saisie » dans le formulaire DEV. Le mode de
sauvegarde existant hors prévisualisation utilise « Enregistrer » en création
comme en modification, avec « Enregistrement en cours… » pendant la sauvegarde.
Aucune permission, route, API ou capacité d'écriture n'est ajoutée : les guards,
l'intercepteur et le backend demeurent responsables du refus des écritures non
autorisées, notamment READ_ONLY_WORKSPACE en DEV.

Les liens conservent leurs RouterLink et paramètres de prévisualisation protégés.
Le bouton DEV déclenche les validateurs locaux existants et affiche leur résultat,
sans événement submitted/updated ni POST/PATCH. Le bouton Enregistrer conserve
les handlers de sauvegarde existants, vérifiés avec transport HTTP simulé ;
aucun succès d'écriture en DEV réel n'est revendiqué. Tous les messages explicatifs,
champs immuables et le blocage pendant la vérification du rattachement restent présents.

Les boutons du formulaire réutilisent le mixin partagé `navigation-action` :
géométrie 2,75 rem minimum, espacement, graisse, coins, hover et focus existants,
comme les actions Nouveau/Modifier. L'état disabled reste neutre même au survol,
et le bouton principal expose aria-busy pendant vérification/sauvegarde.
Aucun style global, règle métier, backend, seed, donnée PostgreSQL ou ADMIN modifié.

**230 cas Angular distincts réussis dans six fichiers concernés** : liste,
fiche, formulaire partagé, création, modification et navigation professionnelle.
Les tests exercent les clics réels des liens/boutons, les libellés, l'icône +,
la géométrie, les états bloqué/chargement, la validation locale sans écriture
et les sauvegardes existantes avec transport HTTP simulé. Le premier passage
avait 228 succès et deux assertions de graisse bloquées par une limite JSDOM
(`font: inherit` suivi de `font-weight: 600`, reproduite isolément). Le style
commun a été conservé ; après remplacement de cette assertion par la géométrie
et display, seuls les 25 tests du formulaire ont été relancés, tous réussis.
205 autres cas déjà réussis, aucun cumul des passages. La graisse et les états
visuels restent à confirmer humainement ; aucune recette navigateur par Codex.
Aucun test backend/PostgreSQL, audit transversal ou suite globale supplémentaire.
Build `local-auth` réussi après les tests, candidat
`frontend/dist/b-sen-02-buttons-final-candidate`, sans changement des budgets.
Publication statique réussie le **28 décembre 2026**, index atomique et anciens
assets/index conservés pour retour arrière ; 97 ressources contrôlées sur disque
et sept JS concernés conformes en HTTPS/SHA-256.

Frontend effectivement servi : **`main-JZB5YLIA.js`**, SHA-256
`c8a28f3d1c4010b7d249bca9bef864e7e1b6040b6c2ded2acdd98ef871c70486` ;
index SHA-256 `f184a91bf9d18b8b25f70561635de8ed653f75083a21dd6ced1de0997510ba2e`.
Health/readiness locale/plateforme 200 ; GET Sensors sans session 401,
POST/PATCH 403 et corps READ_ONLY_WORKSPACE exacts vérifiés. Aucun redémarrage :
PID FastAPI 4740, PostgreSQL/conteneur/montages inchangés ; huit lignes Sensors
et empreinte identiques, ADMIN et lanceur préservés. Contrôles PostgreSQL en
lecture seule. Traces : `frontend/dist/b-sen-02-buttons-final-activation/publication.json`
et fichiers de sauvegarde. Ces contrôles ne constituent pas une recette humaine.
Branche `codex/b-sen-02`, sans commit/merge/push et réserves historiques maintenues.
Recette finale attendue : clic Nouveau puis validation locale, clic Modifier
puis validation locale, icône + et libellés exacts, styles/focus/hover/disabled,
absence de soumission pendant vérification et absence de création/modification réelle.

## B-SEN-02-FIX-03 — vérification du rattachement sans erreur prématurée

Retour humain acquis : recette de FIX-02 favorable, avec anomalie d'affichage
transitoire pendant la vérification asynchrone du rattachement. Portée toujours
limitée aux scénarios vérifiés en validation locale sans enregistrement.

Cause : la vérification efface temporairement les références confirmées ; les
champs déjà touchés interprétaient ces valeurs nulles comme un rattachement refusé.
Le formulaire reçoit désormais explicitement l'état de vérification : pendant
cet état, pas de message de champ ni d'aria-invalid/bordure rouge, pas de résultat
de validation locale affiché. Seul l'indicateur de chargement existant signale
l'attente, sans notice de contexte supplémentaire. Les validateurs et leur état
interne sont conservés ; les erreurs effectivement présentes redeviennent visibles
à la fin de la vérification, selon les règles existantes de champ touché/refus.

La soumission reste bloquée par bouton désactivé et garde dans submit, sans
marquer de nouveaux champs comme touchés pendant l'attente. Les pages création
et modification transmettent le même état ; les gardes d'enregistrement et les
protections READ_ONLY_WORKSPACE restent inchangées. Aucun travail de performance,
changement métier, backend, autorisation, seed, donnée PostgreSQL ou ADMIN.

**148 tests Angular réussis dans quatre fichiers concernés** : formulaire,
création, modification et navigation professionnelle sans enregistrement.
Requêtes de référence maintenues en attente dans les tests, puis réussite ou
refus explicite : aucun rouge pendant l'attente, clic/submit sans effet ni
nouveau champ touché, maintien des saisies et réapparition des erreurs réelles
après vérification. Aucun test backend/PostgreSQL, audit ou suite globale.
Build `local-auth` réussi après les tests, candidat
`frontend/dist/b-sen-02-fix-03-candidate`, sans modification des budgets.
Republication statique réussie le **28 décembre 2026** : 97 ressources contrôlées
sur disque et sept JS concernés vérifiés en HTTPS/SHA-256. Frontend servi
**`main-HYW7344F.js`**, SHA-256
`c591102ce83fbff8d765f52036a84ee1fdc9cc8e94913c4ccf1cfdb6e0e98232` ;
index SHA-256 `e4d10d3440d894622a5e7c1e522a85026120e9a22002b2497e0b56f33d79d8c0`.
Health/readiness locale/plateforme 200 ; GET Sensors sans session 401,
POST/PATCH 403 et corps READ_ONLY_WORKSPACE exacts vérifiés. Aucun redémarrage :
PID FastAPI 4740, conteneur/montages PostgreSQL et huit lignes Sensors/empreinte
inchangés ; ADMIN et lanceur préservés. Contrôles PostgreSQL en lecture seule.
Traces locales : `frontend/dist/b-sen-02-fix-03-activation/publication.json`,
script statique et sauvegarde de l'index précédent. La recette humaine de FIX-03
reste attendue ; ces contrôles ne constituent pas une validation visuelle.
Aucun commit, merge ou push ; branche `codex/b-sen-02` conservée et toutes les
réserves historiques maintenues. Recette finale attendue : changer un rattachement
déjà touché et vérifier chargement seul/bouton bloqué, puis absence de rouge après
confirmation valide ou erreurs seulement après constat d'invalidité. Même contrôle
pendant la vérification des références en modification, sans écriture réelle.

## B-SEN-02-FIX-02 — deux ajustements UI/UX, validation finale attendue

**Retour humain acquis :** recette favorable des formulaires de création et de
modification sur les scénarios vérifiés, en mode validation locale sans
enregistrement. Cette appréciation ne constitue ni une validation d'écriture
réelle, ni une levée des réserves serveur/industrielles. Les deux anomalies UX
signalées restent à recetter après la présente correction.

- Le formulaire partagé n'avait aucune couleur d'erreur explicite pour les
  champs ou les messages. Les bordures suivent désormais `aria-invalid=true`
  avec `color-danger-600`, et les messages utilisent `color-danger-800`, comme
  la validation Maintenance existante Angular/Nebular. Portée limitée à Sensors,
  textes/ARIA/focus et règles de validation inchangés ; style normal rétabli
  après correction. Aucun style global ou composant Nebular modifié.
- Le message de contexte était une constante calculée depuis l'URL initiale.
  Il suit désormais les signaux de vérification du rattachement : incomplet,
  vérification en cours, puis disparition après résolution cohérente des trois
  références. Une sélection effacée réaffiche l'indication d'incomplétude ; en
  cas d'erreur, le composant d'erreur existant expose le refus, sans conserver
  un avertissement initial devenu trompeur.

FIX-02 ne modifie ni backend, PostgreSQL, seed, ADMIN, champs immuables,
permissions, guards, intercepteur ou mode de vérification sans enregistrement.
READ_ONLY_WORKSPACE reste requis. Tests Angular ciblés, build local-auth et
republication statique uniquement. Aucun commit, merge ou push ;
branche `codex/b-sen-02` conservée. Toutes les réserves historiques restent ouvertes.

**Vérifications FIX-02 :** 144 tests Angular réussis dans quatre fichiers
(formulaire partagé, création, modification et navigation professionnelle en
prévisualisation). Les tests contrôlent les couleurs calculées et leur retour à
l'état normal, les notices pendant résolution/complétude/effacement/erreur,
les champs immuables et l'absence d'écriture en mode DEV. Aucun test backend,
PostgreSQL, suite globale ou audit supplémentaire. Ces contrôles techniques
ne remplacent pas la recette visuelle humaine des deux corrections.
Build `local-auth` **réussi** après les tests, candidat
`frontend/dist/b-sen-02-fix-02-candidate` ; initial 810,49 kB, dette de budget
et seuils inchangés. Republication statique réussie le **28 décembre 2026**,
avec index atomique et sauvegarde de l'index précédent. 97 ressources contrôlées
sur disque, sept JS concernés vérifiés en HTTPS/SHA-256.

Frontend effectivement servi : **`main-SVAPG4AB.js`**, SHA-256
`96b923e0a4c5d4da98e14405306ea29311099e43e2c6f3352411333c3f489e19` ;
index SHA-256 `1979d8e536d2dc051d7bde45071301955a1144e7c4d84f47b0e15a766a347160`.
Health/readiness locale/plateforme 200 ; GET Sensors sans session 401,
POST/PATCH 403 et corps exact READ_ONLY_WORKSPACE vérifiés techniquement.
PID FastAPI 4740 inchangé, aucun redémarrage PostgreSQL ; conteneur/montages et
huit lignes Sensors/empreinte identiques avant/après. ADMIN et lanceur inchangés.
Contrôles PostgreSQL uniquement en lecture seule, sans nouvelle campagne de tests.
Traces locales : `frontend/dist/b-sen-02-fix-02-activation/publication.json` et
fichiers de sauvegarde. La confirmation visuelle humaine de FIX-02 reste attendue.

Recette finale proposée : vérifier le rouge des champs/messages invalides en
création et modification, puis son retrait après correction ; partir d'un
contexte partiel, compléter le rattachement, vérifier la disparition du message,
puis effacer un parent et vérifier son actualisation. La validation locale
conforme ne doit toujours créer ni modifier aucun capteur.

## B-SEN-02-FIX-01 — navigation et recette sans enregistrement, 28 décembre 2026

Le retour humain signale un clic sans effet depuis `/sensors?company_id=2`.
Cause directe identifiée dans les sources : `data-write-action` projette le lien
« Nouveau capteur » dans `.page-write-actions`, rendu `inert` et
`aria-disabled=true` par PageHeader en profil local DEV. Le style de l'ancre
reste pourtant celui d'une action disponible. Aucun gestionnaire métier du clic
n'est en cause ; RouterLink est présent et les routes lazy `new`/`:sensorId/edit`
existent dans le bon ordre. Second blocage : le guard professionnel n'autorisait
que les listes/détails numériques, pas ces deux chemins de formulaire.
La modification présentait les deux mêmes obstacles. Enfin, l'intercepteur
professionnel et le backend refusent déjà les écritures Sensors avec 403.
Les HTTP 200 des pages lors de la livraison initiale prouvaient la livraison de
l'index, pas l'accès Angular authentifié. Les anciens tests de formulaire sans
guard professionnel ne couvraient pas cette combinaison ; leur portée n'est
pas étendue rétroactivement. FIX-01 ajoute le guard et le PageHeader réels aux
tests de clic, avec une session synthétique et des réponses HTTP isolées.

### Correctif borné

- PageHeader et son inert global restent inchangés. En profil DEV, seuls des
  liens de **vérification sans enregistrement** sont présentés hors du slot des
  écritures : création depuis la liste, modification depuis la fiche.
- Le guard reste actif : session, runtime, sélection d'entreprise autorisée,
  `companies:read` et `assets:read`, et exactement un `preview=1` sont exigés
  pour ces chemins précis. Sans ce mode, entreprise étrangère, paramètres
  dupliqués, chemins supplémentaires ou droits manquants : refus conservé.
- Les pages DEV réutilisent le vrai formulaire et ses validations. Le bouton
  « Vérifier la saisie sans enregistrer » n'émet ni submitted ni updated ; les
  handlers save des deux pages refusent aussi tout enregistrement en profil DEV.
  Le message de conformité locale est effacé après une nouvelle saisie.
- Aucun appel POST/PATCH Sensors, aucune création/modification réelle. Les GET
  de références restent protégés et contextualisés comme auparavant. L'unicité
  du code et les autres contraintes serveur ne sont pas prétendues vérifiées
  par la prévisualisation. Droits insuffisants : indication explicite et lien
  de recette non proposé.
- Aucun changement backend, intercepteur HTTP, permission, seed, migration ou
  configuration pour FIX-01 ; B-SEN-02 reste sur la même branche non commitée.

### Recette manuelle FIX-01 à effectuer

1. Recharger DEV, ouvrir `/sensors?company_id=2` avec un compte autorisé. Cliquer
   « Nouveau capteur — vérifier le formulaire » : navigation attendue vers
   `/sensors/new?...&company_id=2&preview=1`, avec explication du mode DEV.
   Accès direct équivalent : `/sensors/new?company_id=2&preview=1`.
2. Choisir entreprise/site/équipement accessibles. Vérifier vide, blancs, Unicode,
   limites 150/100/100/30 et description. Une saisie invalide affiche les erreurs
   locales ; une saisie valide affiche « Saisie conforme aux validations locales »
   et confirme l'absence d'enregistrement. Aucun succès de création réel annoncé.
3. Revenir à une fiche capteur accessible. Cliquer « Vérifier le formulaire de
   modification » : navigation vers `/sensors/{id}/edit?company_id=2&preview=1`.
   Rattachement/type/unité immuables, vérification locale des modifications,
   conservation des valeurs et absence de PATCH attendues. Annuler ensuite.
4. Sans les permissions de lecture requises : explication explicite et aucun lien
   actif de recette. Les accès directs non autorisés restent refusés ; aucune
   attribution de droit ni ouverture d'écriture n'est demandée par ce parcours.

### Contrôles ciblés FIX-01

- **241 cas Angular distincts réussis dans huit fichiers** : 222 cas des sept
  fichiers existants et 19 nouveaux cas de navigation/guard/prévisualisation.
  Le premier lancement a été arrêté par une erreur de typage de la liste de
  permissions, corrigée sans modifier les permissions. Le lancement suivant
  avait 239 succès et deux assertions de test confondant élément racine et
  descendant ; ces assertions corrigées, seuls les 19 cas du nouveau fichier
  ont été relancés, tous réussis. Aucun cumul des passages.
- **4 tests backend réussis** : POST et PATCH Sensors restent en 403 avec le
  corps exact `{"detail":"READ_ONLY_WORKSPACE"}`, avec ou sans session dans
  l'assemblage professionnel isolé. Ces quatre cas ont été revérifiés avec
  l'assertion sur le corps, sans cumul. Aucun test PostgreSQL
  supplémentaire, aucune nouvelle écriture de données de test dans DEV.
- Les nouveaux tests exercent RouterLink depuis les vraies liste/fiche,
  PageHeader et guard professionnel, présence des notices, navigation vers les
  vraies pages, validation locale et absence de toute requête d'écriture même
  en appelant directement save. Session synthétique et GET simulés, sans recette
  navigateur ni preuve humaine nouvelle.
- **Build `local-auth` réussi**, après les tests Angular, dans
  `frontend/dist/b-sen-02-fix-01-candidate`. Initial 810,49 kB ; budgets/configuration
  inchangés et dette de taille conservée. Aucun nouvel essai production.
- **Republication statique réussie le 28 décembre 2026**, avec index atomique et
  ancien index/assets conservés pour retour arrière. 97 ressources contrôlées
  sur disque ; sept JS (entrée, guard et modules Sensors concernés) vérifiés par
  HTTPS/SHA-256, dont `main-ZJFXRCVR.js` et `chunk-2LOHHFTL.js`.
- Main effectivement servi : `main-ZJFXRCVR.js`, SHA-256
  `321321e4b7aeb6e1c85a0bef8dfdd5fe3ac3f39393a88446a3af7e4128e00a75`.
  Index SHA-256 `9aaf936083cdd545b0ffec648cccc2de6149afdfc1968e610747e347cfce1059`.
  Health, readiness locale et plateforme HTTP 200 ; index des deux URLs de
  prévisualisation conforme. Ces réponses ne remplacent pas la recette humaine.
- Aucun redémarrage : PID FastAPI **4740** avant/après ; PostgreSQL, conteneur,
  démarrage et montages inchangés ; huit lignes Sensors et empreinte identiques.
  ADMIN au même HEAD et propre, lanceur inchangé. GET Sensors sans session 401 ;
  POST/PATCH 403 et corps READ_ONLY_WORKSPACE exacts vérifiés en HTTPS.
- Traces locales non versionnées : `frontend/dist/b-sen-02-fix-01-activation/`
  (`publication.json`, `before.json`, index précédent, script statique).
  Aucun commit, merge ou push ; `codex/b-sen-02` conservée, recette humaine attendue.

Cette recette n'est pas effectuée par Codex. Les instructions initiales plus bas,
notamment la soumission attendue en 403, décrivent l'état avant FIX-01 : le nouveau
parcours ne soumet plus la saisie au serveur. Les réserves historiques restent ouvertes.

## Périmètre et état

Mission du 27 décembre 2026, branche `codex/b-sen-02`, base main
`013f9e6d25878c42e0aa4bb8f203ea9912b37c47`. Développé et publié en DEV ; recette
humaine attendue, non exécutée par Codex. Aucun merge main ni publication GitHub autorisés avant
validation humaine. Ce rapport ne clôture aucune qualification globale.

## Divergences reproduites et contrat corrigé

Avant correction, une reproduction directe des schémas constate : nom, code et
type vides ou blancs acceptés ; unité blanche acceptée, mais unité vide déjà
refusée ; valeurs de 151/101/101/31 caractères acceptées ; six champs PATCH
non nullables en SQL acceptant pourtant `null` dans Pydantic.

| Champ | Création et valeur fournie en PATCH | Omission PATCH |
| --- | --- | --- |
| name | Texte non vide/non blanc, 150 points de code Unicode maximum | Conserve la valeur |
| code | Texte non vide/non blanc, 100 maximum ; égalité exacte et unicité globale inchangées | Conserve la valeur |
| sensor_type | Texte non vide/non blanc, 100 maximum | Conserve la valeur |
| unit | Texte non vide/non blanc, 30 maximum ; aucune conversion physique | Conserve la valeur |
| status | Valeurs existantes active/inactive ; null refusé | Conserve la valeur ; active reste le défaut de création |
| equipment_id | Contrat entier et contrôle d'existence existants ; null refusé | Conserve le rattachement |
| description | Texte, chaîne vide, espaces ou null conservés ; aucune limite métier ajoutée | Conserve la valeur |

Les limites viennent des colonnes PostgreSQL existantes. Le refus des blancs
reprend la règle déjà appliquée dans les formulaires. Aucun CHECK SQL ajouté,
aucune migration, modification de donnée existante, nouvelle règle d'identifiant,
normalisation Unicode ou normalisation de code. Les blancs sont reconnus comme
dans `String.trim()` Angular, y compris NBSP et BOM.

L'API conserve exactement les textes acceptés, espaces périphériques et casse
compris. Le formulaire de création conserve son trim avant validation de la
longueur et émission ; l'édition conserve son absence de trim et n'envoie que les
différences. Les contraintes d'écriture ne sont pas ajoutées à SensorRead : la
consultation et une modification d'un autre champ ne réécrivent ni ne bloquent
les textes historiques laissés inchangés.

## Modifications

- Backend : `backend/app/schemas/sensor.py`, types de textes bornés, validation
  des blancs et refus explicite des null PATCH non autorisés. Erreurs FastAPI 422
  localisées sur `body/champ`. L'omission reste déterminée par `exclude_unset`.
- Frontend : traducteur local `models/sensor-validation.ts`, utilisé par les pages
  de création et d'édition. Messages français pour limites, blanc, null, type et
  statut ; aucun affichage de message brut ou de valeur serveur. Formulaire,
  Nebular, navigation, conservation des saisies, confirmations et champs immuables
  réutilisés sans refonte.
- Tests : schémas, HTTP/service en SQLite isolé, gardes du runtime professionnel,
  catalogue et schéma PostgreSQL transactionnel isolé ; formulaires et transport
  Angular. La fixture CRUD historique ne crée plus les tables d'authentification
  étrangères à Sensors, dont les CHECK PostgreSQL bloquaient SQLite.

## Vérifications automatisées

- Backend : **86 tests ciblés réussis**, ensemble de 78 succès initiaux et des
  huit cas CRUD revérifiés après correction de leur fixture. Les huit échecs de
  préparation initiaux ne sont pas présentés comme des défauts de production.
- PostgreSQL : **2 tests réussis**. Lecture du catalogue public confirmant
  longueurs/nullabilité ; valeurs Unicode aux limites, refus SQL des dépassements
  et null, création/modification via le service dans un schéma isolé. Schéma,
  lignes et séquences locales supprimés ensemble par rollback, absence vérifiée.
  Les commits du service sont des savepoints dans cette transaction externe :
  aucune qualification de concurrence/commit durable n'en est déduite.
- Le premier accès PostgreSQL dans le sandbox a expiré sans connexion ; les
  deux cas ont ensuite réussi avec l'accès local autorisé. Aucun assouplissement TLS.
- Angular : **195 tests réussis dans cinq fichiers** (formulaire partagé,
  création, édition, transport et traduction des erreurs). Le premier passage
  avait détecté 16 échecs et deux erreurs non gérées après extraction d'une
  constante du formulaire. Cette extraction a été retirée ; la configuration
  originale et tous les contrôles ont été conservés, puis les cinq fichiers
  sont passés ensemble. Aucun cumul des deux passages.
- Le premier build, lancé en combinant `production,local-auth`, a échoué sur
  les budgets CSS de `monitoring.scss` (9,56 kB) et `ingestion.scss` (9,80 kB),
  pour un seuil d'erreur de 8 kB. Ces fichiers sont identiques à HEAD et hors
  B-SEN-02. Bundle initial 810,04 kB pour 500 kB d'avertissement ; autres
  avertissements CSS conservés. Aucun budget/configuration modifié.
- Build DEV habituel **réussi**, commande
  `npm.cmd run build -- --configuration local-auth --output-path dist/b-sen-02-candidate`,
  après les tests Angular, sans exécution concurrente test/build.

Les avertissements existants datetime.utcnow et Starlette/TestClient restent
hors périmètre. Aucune suite globale, nouvelle campagne X01–X09 ou audit transversal.

## Publication DEV du 27 décembre 2026

Publication réussie dans le runtime existant, sans migration ni modification du
lanceur, de TLS ou des profils. Copie/vérification disque des 96 ressources du
candidat, conservation des anciens assets et de l'index précédent pour retour
arrière, remplacement atomique de l'index. Redémarrage du seul FastAPI DEV :
PID 32756 → **4740**. PostgreSQL n'a pas été redémarré : conteneur, instant de
démarrage et montages identiques. Huit lignes Sensors et empreinte globale
identiques avant/après, aucune écriture métier DEV ni modification du seed.
ADMIN conserve son HEAD et son état Git propre.

| Contrôle technique | Résultat |
| --- | --- |
| Health, readiness locale, readiness plateforme | HTTP 200, DEV prêt |
| Frontend servi | `main-RCUN4I56.js` |
| SHA-256 main, disque et HTTPS | `6078a8f4c7e2c07a021bb693b139354683c46103cadecd0cd96963ff2fd07d39` |
| SHA-256 index, disque et HTTPS | `3f858956d5215c49094abfe0b77e33979da1901ca671f2feb57a7d93e6c92a23` |
| Module des erreurs B-SEN-02 | `chunk-SEDNQ3OQ.js`, SHA-256 `3b826bb059dcbf431e1417fa87f2dd7d1aff37d9dbe0b1483ec0de1781649bf1` |
| Modules Sensors création/édition/formulaire | Quatre ressources JS au total, avec main et traducteur, conformes par HTTPS/SHA-256 |
| Pages `/sensors/new` et `/sensors/1/edit` | HTTP 200, index candidat conforme ; ne vaut pas recette authentifiée |
| GET `/api/v1/sensors` sans session | 401 |
| POST/PATCH Sensors | 403, protection historique conservée |

Traces locales non versionnées : `frontend/dist/b-sen-02-activation/publication.json`,
`before.json`, `previous-index.html` et script de publication. La publication
des sources backend nécessite le redémarrage effectué ; le contrat CRUD reste
couvert par les tests isolés puisque ces endpoints ne sont pas exposés en DEV.
Les sources restent non commitées sur la branche dédiée ; aucun merge ou push.

## Limite DEV à préserver

Le runtime professionnel local n'expose que les GET Sensors. Son middleware
retourne **403 READ_ONLY_WORKSPACE** sur POST/PATCH Sensors, même avec un corps
invalide ; le routeur CRUD historique n'est pas monté dans ce runtime. B-SEN-02
ne l'ouvre pas et n'attribue aucun droit. Les tests isolés démontrent les écritures
du contrat corrigé, pas un parcours d'écriture autorisé dans Angular DEV réel.
L'ouverture sécurisée des écritures serait une mission distincte.

## Recette initiale proposée avant FIX-01 — historique remplacé par le parcours ci-dessus

Recette exclusivement par l'utilisateur et son mentor ; sans mutation des données
DEV existantes. Les étapes suivantes sont des résultats attendus, pas une recette acquise.

1. Recharger l'application DEV et ouvrir `/sensors/new`, puis sélectionner les
   références accessibles. Soumettre nom/code/type/unité vides puis blancs :
   erreur française, focus sur le premier champ invalide, aucune création.
2. Vérifier 150/100/100/30 points de code Unicode, puis limite +1 : limite acceptée
   localement, dépassement bloqué. Les emoji comptent pour un point de code.
   Les espaces périphériques sont retirés à la création avant la longueur.
3. Avec des valeurs localement valides, soumettre une fois : le DEV actuel refuse
   l'écriture. Vérifier l'absence de succès et la conservation des saisies.
4. Ouvrir la modification d'un capteur accessible depuis sa fiche : rattachement,
   type et unité restent en lecture seule. Champs inchangés : aucune requête PATCH.
5. Modifier nom/code avec blanc ou dépassement : refus local. Une modification
   localement valide conserve ses espaces ; une soumission reste refusée en DEV,
   sans perte de saisie. Annuler pour laisser les données existantes intactes.
6. Vérifier la description facultative : texte/vide/retrait explicite, sans
   enregistrement réussi en DEV. La distinction null/omission et les succès SQL
   sont couverts par les tests isolés, pas revendiqués comme recette DEV.

## Réserves maintenues

B-SEN-03, B-MES-01 à B-MES-04, ING-01.3, seed strict Sensor 1 et toutes les autres
réserves historiques restent ouverts. Aucune nouvelle qualification des droits,
de l'isolation industrielle, des courses ou des transactions n'est déduite de ce lot.
Phase 16 clôturée mais qualification X01–X09 PARTIELLE ; Q-MVP-03 et Phase 14
non globalement clos ; M12/restauration effective non démontrée.

Failure Risk NO-GO opérationnel ; Health Score descriptif uniquement ; RUL NO-GO
prédictif/industriel ; fraîcheur NOT_QUALIFIED. Réserves industrielles, PostgreSQL,
performance, sécurité opérationnelle/Google/Schannel, accessibilité/responsive,
couverture humaine multi-comptes et autres limites historiques intégralement maintenues.
