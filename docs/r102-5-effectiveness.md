# R102.5 — Évaluation de l’efficacité des interventions

## Bilan final — parcours principal validé, consolidation autorisée

Le 09/12/2026, l’utilisateur valide le parcours principal R102.5 et FIX-01 dans
l’application DEV réelle, après rechargement du document Angular :

- Résultat déclaré **Résolu**, résultat observé **Données insuffisantes**.
- Troisième évaluation réellement créée sur l’intervention **#8**, conservation
  des précédentes et persistance après actualisation.
- Badges, boutons et sections harmonisés, nouvelle timeline verticale et
  ouverture du détail de l’évaluation **n°3**.
- Fenêtres avant/après, critères de décision et limitations consultés.
- Sources et preuves : version des règles d’efficacité et P101, acteur,
  identifiant technique, SHA-256 visible, instantané JSON et horodatages accessibles.

Cela qualifie le parcours principal, pas chaque scénario ou chaque contrôle
d’accessibilité. Le bundle publié demeure `main-BG6VJKIY.js` ; son hash actif
après le dernier rechargement n’a pas été relu par la console, bien que FIX-01
soit visible humainement. Ce point est distinct de la concordance des 76 fichiers
construits/publiés/servis déjà vérifiée.

### Réserves de clôture conservées

| Limitation | Portée de la preuve disponible |
| --- | --- |
| Restauration effective de sauvegarde non testée | Catalogue et décodage intégral vérifiés, sans restauration réelle. |
| Aucune preuve physique d’efficacité sur les données synthétiques | INSUFFICIENT_DATA attendu ; les autres états sont couverts par les tests isolés, pas par des preuves industrielles DEV. |
| Refus d’écriture par compte actif de lecture seule non testé en DEV | Couverture isolée, aucun changement RBAC pour fabriquer un cas réel. |
| Consultation manuelle des évaluations n°1 et n°2 non attestée | Tests automatisés de sélection et preuves ; validation humaine limitée au détail n°3. |
| Fermeture effective du détail et restitution du focus non attestées manuellement | Couverture DOM/automatisée, sans revendication de recette humaine. |
| Responsive et navigation clavier non entièrement qualifiés manuellement | Règles CSS et tests ciblés, pas de qualification graphique exhaustive. |
| Aucune nouvelle recette humaine spécifique à #9 | Qualification technique antérieure conservée, sans nouvelle validation humaine déduite. |
| Hash du bundle actif non confirmé après le dernier rechargement | Visibilité réelle de FIX-01 confirmée ; fichier servi BG6VJKIY déjà vérifié, sans nouvelle preuve console post-rechargement. |
| Limites antérieures | Schannel strict, admission des courses par sessions techniques, UNRESOLVED non réalisé humainement, fixtures immuables 1900005101/102/103 conservées ; 12 attentes de routage et 13 intégrations SQLite préexistantes non déclarées résolues. Autres réserves de R102.4-B maintenues dans leur périmètre. |

### Vérification et Git de clôture

Résultats conservés **sans addition** : 137 backend ciblés, 163 Angular initiaux,
47 Angular FIX-01 avec recouvrements ; qualifications PostgreSQL/HTTPS et cascade
CSS consignées séparément. Aucune suite, aucun build ou accès SQL nouveau pour
la consolidation ; seuls Git, les documents et les contrôles non mutateurs de
préservation nécessaires sont concernés.

DEV conservé : FastAPI **PID 19804**, bundle **main-BG6VJKIY.js**, migration
**r102_0006_effectiveness**, PostgreSQL, ACL/RBAC et évaluations historiques.
Consolidation en commits cohérents backend/migration/tests, Angular R102.5/FIX-01,
puis ces sept documents. Aucun secret, certificat privé, sauvegarde, bundle ou
preuve temporaire destiné au dépôt. Branche `codex/r102-5-effectiveness` et
worktree ADMIN conservés, main par avance rapide seulement, push sans force.

Commits de code préparés pour la publication :
`016f577` (backend, migration et tests), `183b276` (Angular R102.5 et timeline
FIX-01, contrats et tests). Le commit documentaire final et les hashes exacts
local/distant sont identifiés dans le compte rendu de publication Git.
Le SQL de revue Alembic est conservé octet pour octet dans l’arborescence DEV,
y compris ses espaces générés en fin de ligne, pour ne pas changer l’empreinte
du document approuvé. Le contrôle de whitespace des autres chemins est propre ;
cette exception de formatage n’altère ni le SQL ni la migration active.

**Clôture officielle effective à publication réussie de ce bilan sur main et
vérification de l’identité des hashes local et distant dans le compte rendu Git
final.** Cette condition ne requiert aucune nouvelle opération DEV. Les sections
suivantes conservent l’historique ; leurs attentes de validation sont remplacées
uniquement pour les points humains explicitement confirmés ci-dessus.

Suite de roadmap identifiée, sans démarrage : **Equipment monitoring**, premier
écran métier non livré listé. Aucun R102.6 ou nouvel ordre métier n’est défini ;
les prérequis de données/provenance P101 restent ouverts, sans chantier lancé.

## Mise à jour frontend FIX-01 — 9 décembre 2026

Frontend actuel **main-BG6VJKIY.js**, timeline/détails explicites, badges et actions
harmonisés ; 47 tests Angular ciblés réussis, un seul build et 76 assets HTTPS
qualifiés. Aucun changement backend, PostgreSQL, permissions ou évaluations pour
ce correctif. Le retour humain initial #8 est acquis ; la nouvelle présentation
et son responsive graphique attendent validation. Voir le
[rapport FIX-01 et ses instructions de recette](r102-5-fix-01-ui.md).
La section suivante conserve le bilan historique de l’activation R102.5 initiale.

## Activation DEV autorisée et exécutée — 9 décembre 2026

**R102.5 est activé dans le DEV existant. La recette fonctionnelle et visuelle
humaine reste attendue de l’utilisateur. Aucun commit, merge ou push.**
Les sections de préparation ci-dessous restent historiques ; cette section
décrit l’état actuel et remplace leurs mentions « non appliqué/non publié ».

### Protection préalable et sauvegarde

- Révision initiale vérifiée : R102 `r102_0005_execution`, AUTH/RBAC
  `rbac_042_permissions`, ADMIN `admin_0001`.
- Candidat et ses 26 sources/tests contrôlés contre le manifeste ; 76 fichiers
  Angular conformes. SQL de migration reproduit à l’identique et ACL revues :
  seuls les nouveaux objets R102.5 sont concernés.
- Archive :
  `D:/integration/industrial-predict/development/r102-5-20261209T111751Z-backup/before-r102-5.dump`.
  **237 367 octets**, 33 tables, `pg_dump`/`pg_restore` 17.12 contre serveur 17.10.
  Catalogue et présence TABLE/TABLE DATA vérifiés pour toutes les tables ;
  décodage intégral de l’archive vers NUL réussi, SHA-256 :
  `98360c0be5b86205284c38dec7a3b0686a1c45df33d96f6faa18f0aca4260a9b`.
  Répertoire privé protégé. **Restauration effective non exécutée/non démontrée** ;
  aucun environnement supplémentaire créé.
- Dans ce même répertoire : `previous-browser` (copie vérifiée de tous les
  fichiers précédemment publiés), `previous-code.zip` (base Git précédente,
  archive contrôlée), `previous-launcher.py` et reçu `backup.json`.
- Empreintes de toutes les tables historiques protégées, ACL/propriétaires des
  objets existants, rôles/appartenances SQL, configuration, lanceur et TLS relevées
  puis comparées après migration et qualification. Les sessions applicatives et
  compteurs temporaires de login ne sont pas des données métier figées ; seule
  une nouvelle session de qualification a été créée puis supprimée.

### Migration et disponibilité

Migration appliquée une seule fois avec le migrateur existant, dans une transaction
gardée par identité de destination, révision attendue et sauvegarde vérifiée :
**`r102_0006_effectiveness`**. Relecture indépendante : 9 contraintes et 2 triggers,
table initialement vide. AUTH/RBAC et ADMIN restent inchangés.

ACL effectives du rôle existant `ui47_app` : SELECT/INSERT sur
`public.maintenance_effectiveness`, USAGE seul sur
`public.maintenance_effectiveness_id_seq`. UPDATE, DELETE, TRUNCATE, REFERENCES et
TRIGGER refusés ; aucune ACL d’objet existant ou permission RBAC modifiée.

FastAPI redémarré une fois, **PID 11040 → 19804**, wrapper 10928, toujours
`https://127.0.0.1:4443`, même lanceur `serve-second-case.py` et même configuration.
Chargement des trois opérations R102.5 vérifié avant arrêt du serveur précédent.
PostgreSQL **17.10**, base `industrial_predict_dev`, port 5434, TLS vérifié ;
postmaster démarré le 01/12/2026 à 11:41:27 UTC, donc aucun redémarrage PostgreSQL.

Publication du candidat déjà validé **`main-R4WRELS5.js`**, sans rebuild : copie
des nouveaux fichiers puis remplacement atomique de l’index. Tous les anciens
assets sont conservés, et l’ancien index est sauvegardé. **76 ressources HTTPS**
contrôlées par SHA-256 et MIME JS/CSS, avec validation de la CA active.
`/health`, readiness locale et plateforme : **200**. Les routes R102.5 sans
session : **401**, y compris le POST avec corps valide. Les pages #8/#9 répondent
200 en SPA ; cela ne constitue pas une recette humaine authentifiée.

### Qualification technique ciblée

Pas de relancement des 137 tests backend ni des 163 tests Angular, aucun nouveau
build. Quatre groupes de contrôles PostgreSQL/HTTPS réels et un contrôle de contrat
Angular sur leurs réponses ont réussi :

| Contrôle | Résultat observé |
| --- | --- |
| Lecture et commande authentifiées | Admission par Bearer technique éphémère du compte existant utilisateur 1, appartenance/grants réels fraîchement vérifiés. Aucun compte, rôle ou permission ajouté. Session supprimée après qualification, aucun secret conservé. |
| Isolation | Entreprise étrangère : 403 en lecture/écriture ; intervention #1 d’une autre entreprise sous contexte 2 : 404 ; détail d’une évaluation d’une autre intervention : 404. |
| État et version | Intervention #7 non clôturée : 409 ; version obsolète sur #8 : 409, sans création d’évaluation. Fixtures laissées inchangées. |
| Répétition et concurrence | Deux POST HTTPS simultanés sur #8 : deux 201, évaluations #1/#2, séquences 1/2 distinctes, aucune ligne écrasée. Pas de prétention d’avoir mesuré une attente effective sur le verrou SQL. |
| Persistance #9 | Évaluation #3, séquence 1, `INSUFFICIENT_DATA`, commit et relecture indépendants réussis. |
| Déclaré/observé | #8/#9 restent completed, version 2, déclaration RESOLVED, deux événements de clôture/exécution chacune. Les trois observations sont INSUFFICIENT_DATA. |
| Preuves | Empreintes recalculées après persistance JSONB, détail/historique inchangés à la relecture, versions de règles et P101 présentes. |
| Immutabilité | UPDATE, DELETE et TRUNCATE refusés par les triggers avec SQLSTATE P0001, même avec le migrateur ; essais sous savepoints annulés. Les preuves restent intactes. |
| ACL et cohérence | UPDATE/DELETE par le rôle app : 42501 ; tentative d’insertion d’une évaluation d’entreprise discordante : P0001, aucune ligne créée. |
| Contrat Angular | Les trois réponses HTTPS et la page d’historique réelle sont acceptées par les parseurs TypeScript livrés ; aucune UI indépendante ni faux résultat affiché. |

Les évaluations de qualification sont volontairement conservées, comme historique
immuable. Trois lignes au total à la fin de la qualification :

| Intervention | Évaluation | Séquence | Résultat observé |
| --- | --- | --- | --- |
| #8 | #1 | 1 | INSUFFICIENT_DATA |
| #8 | #2 | 2 | INSUFFICIENT_DATA |
| #9 | #3 | 1 | INSUFFICIENT_DATA |

Limites effectivement observées pour ces fenêtres de 72 h : fenêtre après clôture
encore incomplète, aucune cible thermique avant/après pour le capteur #5,
capteur #6 non pris en charge par P101. Il n’y a donc ni moyenne physique ni
anomalie P101 calculée à présenter dans ces évaluations. Le garde-fou synthétique
et les trois autres états restent couverts par les tests isolés antérieurs ;
aucune fixture, mesure ou provenance n’a été changée pour produire EFFECTIVE.

Un seul membre actif qualifié est disponible (administrateur entreprise 2) :
le refus spécifique d’un membre actif doté des seules permissions de lecture
n’a pas été rejoué en DEV. Les refus sans session, interentreprises et les ACL
SQL sont réels ; le manque de grant métier reste couvert par les tests isolés.
Aucun changement de RBAC pour fabriquer ce scénario. La session technique ne
qualifie pas une connexion humaine par mot de passe.

Les données historiques protégées, recommandations, liens, mesures, interventions
et événements sont identiques par empreinte avant/après. Configuration, TLS,
ACL/propriétaires existants et rôles SQL identiques. Worktree ADMIN toujours propre,
HEAD du dépôt principal inchangé. Aucun échec critique restant. Deux erreurs du
harnais de contrôle ont été corrigées avant mutation concernée : échappement
d’un motif SQL en lecture, puis inspection des routeurs différés via OpenAPI ;
aucune correction applicative, nouvelle migration ou nouvelle compilation requise.

Preuves locales ignorées par Git : `frontend/dist/r102-5-activation/`
(`backup-reference.json`, `preflight.json`, `migration.json`, `publication.json`,
`https.json`, `qualification.json`, `session-cleanup.json`, `angular-contract.json`,
`final-state.json`). Ces preuves techniques ne valent pas validation humaine.

### Recette manuelle à effectuer par l’utilisateur

1. Se connecter normalement à `https://127.0.0.1:4443/connexion` et sélectionner
   l’entreprise 2. Ouvrir :
   [intervention #9](https://127.0.0.1:4443/maintenance/9?company_id=2), puis
   [intervention #8](https://127.0.0.1:4443/maintenance/8?company_id=2).
2. Dans **« Efficacité de l’intervention »**, vérifier les deux blocs distincts :
   **Résultat déclaré : Résolu**, **Résultat observé : Données insuffisantes**.
   L’historique doit déjà présenter #3 sur #9 et #2/#1 sur #8.
3. Conserver **72 h avant / 72 h après**, puis cliquer **« Évaluer l’efficacité »**.
   Attendre la fin du chargement : une nouvelle évaluation doit être conservée,
   sans écraser l’ancienne. Résultat attendu avec ces données :
   **« Données insuffisantes »**, message neutre, aucun toast de réussite métier.
4. Consulter les périodes UTC, critères et limitations explicites. Ouvrir
   **« Sources et preuves conservées »** : versions `r102-effectiveness-v1` et
   `p101-dev-stat-v1`, acteur autorisé, empreinte SHA-256, dates et preuve JSON.
   Pour ces données sans cibles exploitables, aucune moyenne ni amélioration
   physique ne doit être inventée.
5. Dans l’historique, sélectionner une évaluation antérieure, vérifier son détail,
   puis utiliser **« Actualiser l’historique »** et vérifier sa persistance.
   Vérifier lisibilité, absence de chevauchements/débordements sur écran étroit,
   repli des preuves, focus et navigation au clavier. Le déclaré, l’intervention,
   les deux événements et les liens de provenance doivent rester inchangés.

**Attente du retour humain avant toute déclaration de recette validée et avant
commit, merge ou push.**

### Récupération disponible

Ancien frontend disponible dans le `previous-browser` privé ci-dessus ; anciens
assets conservés dans l’hébergement. Le retour consiste à restaurer son index
et ses fichiers sous contrôle des empreintes. Le code/backend précédent et son
lanceur sont sauvegardés. Toute remise en service de cette version nécessite le
même canal de lancement et un contrôle de compatibilité du schéma additif.
Conserver les évaluations et leur table : aucune suppression ou migration
descendante automatique. La sauvegarde PostgreSQL n’a pas été restaurée et ne
doit pas être restaurée sur DEV sans procédure et autorisation spécifiques.

## État et vérification initiale

Préparation sur `codex/r102-5-effectiveness` depuis main propre, référence
`d98ec4032a3bd88721cdc51913c64af7ff1b6607`, identique à la référence locale
`origin/main` au début (aucun fetch ni publication). La clôture R102.4-B est
présente dans ce commit ; aucune autre priorité explicite ne remplace cette mission.
Les mentions anciennes de branches non consolidées dans les documents restent
des éléments historiques, pas l’état Git courant. Aucun audit général du dépôt.

Écart signalé avant implémentation : P101 est limité à la température en °C,
avec dix références quotidiennes exactes par cible, sans modification de cadence,
de qualité ni de seuil. Le fournisseur de recette existant vérifie onze mesures
synthétiques épinglées, pas une acquisition physique générale avant/après.
Il ne peut pas justifier une efficacité physique. Cette livraison conserve ce
verrou : données synthétiques, provenance indisponible, abstention ou rejet P101
empêchent toute conclusion favorable ou défavorable sur l’efficacité.

## Contrat métier et architecture backend

`MaintenanceRecord`, équipements, capteurs, mesures, `MaintenanceExecution` et
la provenance R102 sont réutilisés. Aucune modification des interventions,
recommandations, liens, décisions ou preuves R102 existants. Les anciennes
interventions clôturées sans suivi sont évaluables avec version 0 si leurs dates
UTC sont cohérentes ; aucun suivi ni résultat déclaré n’est reconstitué.

`MaintenanceEffectivenessService` collecte les mesures candidates dans le
périmètre entreprise autorisé, puis appelle exclusivement
`runtime.analysis.analyze_with_evidence`, donc le vérificateur serveur, le loader
et le calcul P101 existants. Aucun nouveau détecteur. La qualité, l’unité, les
dix références, la cadence, la variance non nulle et le seuil restent décidés
par P101. Ses fichiers et son comportement ne sont pas modifiés.

Fenêtres configurables : entiers de 1 à 720 heures, 72 par défaut de chaque côté.
Avant : `[début - durée, début[`. Après : `]clôture, clôture + durée[`.
L’exécution et ses deux bornes sont exclues. Aucune cible future n’est sélectionnée.
Une fenêtre après incomplète impose l’abstention. L’historique de référence de
dix jours peut précéder les fenêtres de sélection ; aucune référence située
pendant l’exécution n’est admise. Des trous, une cadence incompatible ou une
variance nulle ne sont ni réparés ni masqués. L’exclusion peut donc rendre une
évaluation impossible avec certaines dates et fenêtres ; elle ne change pas P101.

Le périmètre de cette version est l’ensemble des capteurs de l’équipement :
un capteur non pris en charge, sans cible, ou des effectifs non comparables
empêchent une conclusion globale. Limites explicites : 100 capteurs, 100 cibles
par capteur/période et 100 cibles au total. En cas de dépassement global, pas
d’analyse tronquée présentée comme représentative. Aucune extrapolation de couverture.

Après collecte, une transaction distincte verrouille `MaintenanceRecord` avec
`FOR UPDATE`, recontrôle état, dates, équipement et version d’exécution, attribue
la séquence suivante puis ajoute l’évaluation. Le contexte d’autorisation existant
recontrôle l’identité et les grants frais avant commit. Une modification pendant
la collecte produit 409. Les répétitions sont des lignes distinctes ; le verrou
sérialise leur numérotation, une contrainte unique protège la séquence.
SQLSTATE 23505/40001/40P01/55P03 : 409, sans retry automatique.

Chaque cible possède un instantané P101 READ ONLY REPEATABLE READ distinct.
Cette livraison ne prétend pas fournir un instantané SQL unique de toutes les
cibles. La preuve conserve la date observée, les valeurs candidates collectées
(non authentifiées par leur seule présence SQL), les diagnostics P101 et, pour
les résultats calculés, les dix références, statistiques, règles, provenance,
empreintes et limites de disponibilité historique. Un changement de cible entre
collecte et calcul impose l’abstention. La disponibilité au moment historique et
la causalité de l’intervention ne sont pas démontrées.

## Décision observée v1

Pour chaque capteur, comparer la fraction de cibles signalées par P101 avec des
effectifs avant/après égaux et non nuls. Les moyennes de valeurs affichées sont
descriptives ; elles ne créent pas une nouvelle règle de détection.

| État | Critère |
| --- | --- |
| EFFECTIVE | Au moins une anomalie initiale, aucune anomalie après sur tous les capteurs couverts. |
| PARTIALLY_EFFECTIVE | Une fraction diminue et aucune n’augmente ; des anomalies persistent après. |
| INEFFECTIVE | Anomalies initiales établies, mais aucune amélioration globale au sens précédent, ou aggravation/nouvelle anomalie. |
| INSUFFICIENT_DATA | Preuves, provenance physique, couverture ou comparabilité insuffisantes ; fenêtre incomplète ; aucune anomalie initiale permettant d’évaluer une disparition. |

Ces critères d’efficacité sont versionnés `r102-effectiveness-v1`, séparément du
modèle inchangé `p101-dev-stat-v1`. Le résultat déclaré RESOLVED /
PARTIALLY_RESOLVED / UNRESOLVED reste la déclaration de clôture, jamais remplacée
par le résultat observé. Une observation rétrospective n’est pas une preuve causale.

## API, HTTP et autorisations

Session professionnelle, origine autorisée et `X-Company-ID` unique obligatoires,
mêmes contrôles origine/CSRF que R102.4-B. Montage avant le routeur générique et
filtre de surface strict ; aucune ouverture PUT/PATCH/DELETE. Aucun droit RBAC ajouté.

| Route | Usage |
| --- | --- |
| POST `/api/v1/maintenance/{id}/effectiveness` | Évaluation explicite ; `expected_version`, `before_hours`, `after_hours`, aucun résultat ni acteur client. |
| GET `/api/v1/maintenance/{id}/effectiveness?page=1` | Historique décroissant, 20 lignes, `has_more`. |
| GET `/api/v1/maintenance/{id}/effectiveness/{evaluation_id}` | Détail immuable dans le même périmètre intervention/entreprise. |

Lecture : `assets:read`, `measurements:read`, `predictions:read`.
Évaluation : mêmes droits, plus `maintenance:write` et `predictions:analyze`,
existants et vérifiés dans la même entreprise. Les preuves contiennent des mesures
et résultats P101, ce qui justifie leurs droits de lecture propres. Les libellés
acteurs utilisent le résolveur existant, groupé et borné ; ils sont actuels, les
IDs historiques restent stables.

201 confirme la création d’une évaluation, y compris une abstention conservée ;
le champ `outcome` est toujours explicite. Une abstention n’est jamais une réussite
métier ni une notification de succès. Refus 401/403 ; absence dans le périmètre
autorisé 404 ; état/version/concurrence 409 ; corps invalide 422 ; infrastructure
indisponible 503. Un timeout est un résultat incertain : relire l’historique avant
de relancer, aucune répétition automatique du POST.

## Schéma et migration — préparation initiale avant activation

Révision séparée R102 `r102_0006_effectiveness`, après `r102_0005_execution`.
Une seule nouvelle table `public.maintenance_effectiveness` :

- Identifiant, intervention, entreprise, équipement et séquence unique par intervention.
- Acteur membre de l’entreprise, horodatage serveur, résultat et version des règles.
- Preuve JSONB figée et SHA-256 du JSON canonique applicatif ; contrôle d’empreinte à la lecture.
- FK RESTRICT, contrôles de cohérence du périmètre et de l’intervention clôturée.
- Triggers refusant UPDATE, DELETE et TRUNCATE ; sérialisation et contrôle de séquence à l’insertion.
- Pas de backfill ni modification de tables/données métier existantes ; downgrade destructif refusé.

ACL proposées sur ces seuls nouveaux objets pour le rôle existant `ui47_app` :
SELECT/INSERT sur la table, USAGE sur sa séquence. Aucun UPDATE/DELETE/TRUNCATE,
nouveau rôle, permission RBAC, appartenance ou grant métier.

Revue exacte : `backend/r102_migrations/r102_0006_effectiveness.review.sql`.
Génération hors ligne, sans connexion :

```powershell
backend/.venv/Scripts/python.exe infra/development/r102_effectiveness_migrate.py
```

Ce helper ne comporte aucun chemin apply. Le SQL de revue est transactionnel et
avance uniquement `public.r102_alembic_version`. L’application doit utiliser le
canal migrateur déjà qualifié du DEV existant, jamais le rôle applicatif.
Les triggers et ACL ne sont pas déclarés qualifiés sur PostgreSQL réel.

## Intégration Angular

`MaintenanceEffectivenessComponent` est composé dans le détail existant, uniquement
pour une intervention `completed`, après résolution du rattachement réel.
Transport professionnel existant, Bearer mémoire, entreprise courante, réponses
tardives rejetées après changement de contexte et validation des reçus : acteur,
version, fenêtres et périmètre. Aucun mock ou preview dans le parcours réel.

Bloc « Efficacité de l’intervention », résultat déclaré et observé distincts,
fenêtres validées, action autorisée, états loading/error/absence, historique paginé,
détail, indicateurs avant/après, moyennes en °C, critères et limites expliqués.
Preuves complètes et empreinte dans un disclosure. Identités, notifications,
composants loading/error, tokens et mixin d’actions existants réutilisés.
Deux colonnes puis une à 640 px ; tableau défilable accessible au clavier,
retour des textes/preuves à la ligne. Aucun nouveau style global ni budget relevé.
Les contrôles DOM ne constituent pas une recette graphique responsive réelle.

## Qualification automatisée

Derniers passages finaux uniquement ; les campagnes précédentes ne sont pas
additionnées aux reprises portant sur les mêmes tests.

| Périmètre | Résultat |
| --- | --- |
| Backend : R102.5, HTTP R102.5, régression tracking R102 et exécution R102.4-B/HTTP | 137 réussis en un lancement final, 69 warnings hérités datetime.utcnow. |
| Angular : transport/session local-auth | 76 réussis. |
| Angular : nouveau bloc efficacité | 9 réussis. |
| Angular : contrats efficacité | 9 réussis. |
| Angular : fiche Maintenance existante | 69 réussis. |

Les quatre fichiers Angular appartiennent à **un même passage final de 163 tests**
exécutés séquentiellement, zéro échec. Leurs résultats ne sont pas additionnés aux
campagnes précédentes ni aux tests backend.

Commandes finales :

```powershell
backend/.venv/Scripts/python.exe -m pytest tests/maintenance_effectiveness tests/b2b_runtime/test_maintenance_effectiveness_routes.py tests/p101_integration/test_r102_tracking.py tests/maintenance_execution/test_execution.py tests/b2b_runtime/test_maintenance_execution_routes.py -q
```

Depuis `frontend`, avec le runner Vitest séquentiel conservé dans le répertoire
ignoré `dist/r102-5-checks/vitest.config.mjs`
(`export default {test:{fileParallelism:false,maxWorkers:1}}`) :

```powershell
npm exec ng -- test --watch=false --runner-config dist/r102-5-checks/vitest.config.mjs --include=src/app/features/maintenance/components/maintenance-effectiveness.component.spec.ts --include=src/app/features/maintenance/models/maintenance-effectiveness.model.spec.ts --include=src/app/features/maintenance/pages/maintenance-detail/maintenance-detail.component.spec.ts --include=src/app/features/auth/local-auth.spec.ts --reporters=json --output-file=dist/r102-5-checks/angular-tests.json
npm exec ng -- build --configuration local-auth --output-path dist/r102-5-candidate
```

Build final réussi : **main-R4WRELS5.js**, initial **730,56 ko**, fiche Maintenance
différée **69,36 ko**. Budgets et styles globaux inchangés, candidat non publié.
76 fichiers et 26 sources modifiées/tests épinglés par SHA-256 dans
`frontend/dist/r102-5-checks/source-build-manifest.json`, ignoré par Git, ainsi que
le rapport JSON Angular. Le code de base est identifié par le commit initial.
SQL de revue SHA-256 :
`0eeb1def99366f39245a181f9d3dbfee8d24c413ff6d8ffc30d69640f6d2d112`.

Les tests isolés couvrent calcul P101 réel, quatre états, qualité, fenêtres et
exclusion de l’exécution/futur, provenance/version, répétition, transactions ORM,
permissions/périmètre, révocation avant commit, modification pendant la collecte,
empreinte, concurrence par double et rendu SQL hors ligne. Les tests HTTP montent
la vraie surface AUTH-MVP avec admission synthétique, sans connexion réelle.

Un blocage sandbox Windows a été diagnostiqué dans `asyncio.new_event_loop()` /
`socket._fallback_socketpair`, avant l’exécution des routes. La relance autorisée
hors sandbox passe les tests HTTP puis le passage final de 137 tests ; ce n’est pas un défaut
HTTP applicatif ni une qualification PostgreSQL. Les avertissements hérités
SQLAlchemy `datetime.utcnow()` restent présents.

Angular : quatre fichiers ciblés (nouveau composant, contrats, fiche existante,
transport/session local-auth), exécution séquentielle pour limiter les timeouts
de concurrence déjà documentés dans le projet. Les défauts de montage de test
et d’initialisation de libellés observés pendant ce lot sont corrigés, pas classés
comme échecs préexistants. Les anciennes 12 attentes de routage et 13 intégrations
SQLite signalées par R102.4-B ne sont ni relancées globalement ni déclarées résolues.

## Plan DEV autorisé — technique exécutée, recette humaine attendue

L’autorisation explicite du 09/12/2026 a permis l’exécution des étapes techniques
1 à 4 et la qualification ciblée décrite en tête de ce rapport. La recette
humaine de l’étape 5 reste à l’utilisateur ; elle n’est pas déclarée validée.

1. Dans l’unique DEV existant, contrôler la cible et la révision R102
   `r102_0005_execution` via le canal qualifié, puis réaliser/vérifier la sauvegarde
   selon le dispositif existant. Pas de nouvel environnement, rôle ni conteneur.
2. Appliquer uniquement le SQL revu `r102_0006_effectiveness.review.sql`, dans sa
   transaction, avec le migrateur existant. Cela crée la table, la séquence, les
   index, fonctions/triggers et ACL listés ci-dessus, puis avance la révision R102.
   AUTH/RBAC et ADMIN restent inchangés. Vérifier les protections et grants par
   lecture de catalogue ; pas de changement de permissions métier.
3. Redémarrer une fois le FastAPI existant avec son lanceur et sa configuration
   actuels pour charger les nouvelles routes. Conserver la configuration de
   provenance actuelle ; aucune activation d’une nouvelle acquisition physique.
4. Publier le candidat Angular `frontend/dist/r102-5-candidate/browser` dans
   l’hébergement existant, après sauvegarde/empreinte du bundle actuellement servi,
   puis remplacement atomique de l’index et vérification des ressources HTTPS.
   Ne pas modifier TLS, proxy, services ou ports. Le candidat est construit mais
   n’est pas servi avant cette autorisation.
5. Avec une connexion normale autorisée dans Angular réel, ouvrir une intervention
   clôturée, vérifier déclaré/observé, erreurs, historique, preuves, clavier et
   largeurs étroites. Autoriser explicitement les nouvelles lignes d’évaluation
   sur les interventions de recette choisies ; #8/#9 étant synthétiques, attendre
   `INSUFFICIENT_DATA`, jamais un résultat physique. Pas de nouvelle mesure ni
   réécriture de ces dossiers. Les essais de concurrence/immutabilité PostgreSQL
   nécessitent aussi autorisation des transactions et lignes d’évaluation utilisées.

Une qualification physique des états EFFECTIVE/PARTIALLY_EFFECTIVE/INEFFECTIVE
nécessitera des mesures et une provenance physique vérifiables par P101 ; elle
n’est pas obtenue par modification de marqueur, élargissement du manifeste
synthétique ou faux résultat. Cette limite reste explicite après activation.

Retour frontend : restaurer l’index et les assets sauvegardés. Retour backend :
sources/lanceur précédents après accord, table d’historique conservée. Aucune
migration descendante destructive ou suppression d’évaluation.

## Git et clôture restante

Sources et documentation en branche dédiée ; aucun commit, merge ou push avant
la validation fonctionnelle demandée. Préparer ensuite les commits cohérents :
backend/migration/tests ; Angular/contrats/transport/tests ; documentation finale.
Revue des seuls changements, diff propre et contrôle du worktree ADMIN conservé.
La consolidation et la publication restent soumises à validation explicite.
