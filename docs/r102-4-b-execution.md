# R102.4-B — Exécution et clôture Maintenance

## Clôture R102.4-B — 9 décembre 2026

Livraison fonctionnelle validée humainement sur les interventions synthétiques
#8 et #9, puis validation visuelle finale limitée du 09/12/2026. Le cycle
planned → in_progress → completed, ses autorisations, versions et traces immuables
sont qualifiés. UI-FIX-01 corrige Actualiser et les dates métier à la seconde.

**La clôture prend effet à la publication sur main du commit portant ce rapport,
après vérification de l'identité des hashes local et distant.** Le compte rendu
Git de consolidation atteste cette condition ; aucun résultat technique n'est
réexécuté pour cette consolidation documentaire.

DEV à préserver : migration `r102_0005_execution`, FastAPI PID 11040, bundle
`main-ZILWHRWJ.js`, 76 ressources HTTPS précédemment vérifiées. Aucune opération
SQL, migration, modification de donnée, permission ou processus lors de la clôture.
Les sections suivantes conservent la chronologie et les résultats par étape ;
le bilan final en fin de document précise la portée des validations acquises.

## État de livraison avant activation — 8 décembre 2026

Implémenté sur `codex/r102-4-b`, depuis main
`78ac4c026030663bde134f8abc8df54442cf16bc`. Sources non commitées.
Aucune migration appliquée, connexion SQL DEV, modification de données/permissions,
publication Angular ou redémarrage. Les interventions #8/#9 et le worktree ADMIN
ne sont pas modifiés. Aucun nouveau conteneur, volume ou environnement.

## Modèle et règles retenus

- Réutilisation de `MaintenanceRecord.status`, `started_at`, `completed_at`,
  `action_taken`, `downtime_minutes`, `cost` et `updated_at`.
- La chaîne API conserve les valeurs existantes : `planned → in_progress → completed`.
  Pas de clôture directe, redémarrage, réouverture, annulation ou transition supplémentaire.
  L'état historique `cancelled` reste terminal en consultation.
- La nouvelle table `maintenance_execution` apporte la version (1/2), le responsable
  utilisateur, l'auteur du démarrage/de clôture, le compte rendu et le résultat.
  Les dates du suivi servent de trace de cohérence des dates Maintenance réutilisées.
  Aucun nom/e-mail n'est copié dans le champ libre historique `technician` (150 caractères) :
  son contenu est conservé, le responsable réel étant référencé par ID.
- `maintenance_execution_events` conserve ancien/nouvel état, version, acteur,
  date et données de l'affectation ou de la clôture. L'historique est ordonné par
  version, avec libellés actuels autorisés et fallback vers l'identifiant.
- Les interventions anciennes sans suivi restent en lecture ; une ancienne planned
  peut démarrer seulement si started_at/completed_at sont absents. Une ancienne
  in_progress/completed/cancelled sans suivi n'est pas adoptée/reconstituée par ce MVP.
  Aucun backfill ni événement historique fictif.
- Le responsable doit avoir un compte actif, une appartenance active dans la même
  entreprise, un rôle technician/company_admin et les grants effectifs assets:read
  et maintenance:write. Les fonctions B2B de verrouillage qualifiées existantes
  sont réutilisées pour compte/appartenance/grants, sans UPDATE général sur ces tables.
- Démarrage et clôture enregistrent la date serveur et l'acteur authentifié. Tout
  écrivain autorisé de l'entreprise peut clôturer ; aucune règle de propriété
  exclusive non demandée n'est ajoutée.
- Compte rendu et actions : obligatoires, normalisation Unicode/CRLF existante,
  1 à 5000 caractères, contrôles invalides refusés. Résultat parmi RESOLVED,
  PARTIALLY_RESOLVED, UNRESOLVED. Durée d'arrêt : entier 0..2147483647 ou null.
  Coût : nombre fini positif ou nul, ou null, sans devise fournie par le module.
  Pas de conversion ni calcul automatique de durée ; zéro reste distinct d'absent.
  La clôture renseigne les champs de coût/arrêt/action avec la déclaration reçue,
  sans supposer que d'anciennes valeurs déclarées constituaient un coût réel connu.
- Aucune modification automatique de la recommandation R102, de sa décision,
  de ses événements, de son instantané ou du lien de création.

## Contrats et sécurité

| Route professionnelle | Usage et permissions existantes |
| --- | --- |
| GET /api/v1/maintenance/{id}/execution | Lecture du suivi, assets:read |
| GET /api/v1/maintenance/{id}/execution-assignees?page=1 | Responsables éligibles, assets:read + maintenance:write ; 50 par page, has_more |
| POST /api/v1/maintenance/{id}/execution | Transition explicite, mêmes deux droits, origine autorisée |

Session professionnelle et X-Company-ID obligatoires. Le périmètre entreprise est
vérifié avant lecture de l'intervention et verrouillé via équipement/site. Les
nouvelles routes sont montées avant le routeur générique et leur filtre HTTP est
limité aux GET/POST exacts. PUT/PATCH/DELETE demeurent fermés. Aucun nouveau droit
RBAC, aucune modification de rôle, grant ou séparation plateforme/entreprise.

Corps START : action, expected_version et assignee_user_id. Corps COMPLETE : action,
expected_version, completion_report, action_taken, outcome, downtime_minutes, cost.
Les versions entières 0..2 sont admises dans le contrat puis comparées sous verrou ;
un conflit de version ou d'état renvoie 409. Les champs acteur/date/entreprise/état
imposés par le client sont refusés (422). Les refus restent 401/403 ; une ressource
absente du périmètre autorisé retourne 404. Les erreurs SQL 23505/40001/40P01/55P03
sont des conflits 409, sans retry automatique. Une erreur technique reste indisponible.

Un verrou FOR UPDATE sur MaintenanceRecord sérialise les transitions. Suivi,
champs Maintenance et événement sont flushés puis commités dans une même transaction,
avec recontrôle frais du caller et des droits avant commit. L'éligibilité du
responsable est vérifiée et verrouillée jusqu'à la fin de la transaction. Des
interblocages entre comptes affectés sont possibles ; ils sont annulés et exposés
comme conflits 409 plutôt que relancés automatiquement.

La réponse expose maintenance_id/company_id/equipment_id, statut, version, managed,
responsable et libellé, acteurs/dates, compte rendu/résultat, actions/coût/arrêt et
événements. managed=false/version=0 signifie absence de suivi créé par ce parcours,
pas un historique reconstitué. Les validateurs Angular vérifient clés exactes,
périmètre, chronologie/version, montants, événements, acteur et reçu de la commande.

## Migration préparée — non appliquée

`r102_0005_execution` dépend uniquement de `r102_0004_intervention` dans la chaîne
R102, sans toucher aux révisions AUTH/RBAC/ADMIN. Elle crée deux tables, contraintes
FK RESTRICT (dont utilisateur/entreprise vers l'appartenance), clé de suivi unique
et version d'événement unique. Elle ne modifie aucune ligne existante.

Les triggers protègent la progression 1→2, les métadonnées initiales, l'immutabilité
des événements et la cohérence différée du suivi/événement/champs Maintenance au
commit. Les états terminaux du suivi ne peuvent pas être réécrits. Les privilèges
SQL sur ces seules nouvelles tables/séquence sont préparés pour le rôle app existant ;
ils nécessitent la revue et l'autorisation de migration avant activation. Aucun
nouveau DML général Maintenance n'est accordé ; le DML historique demeure tel quel.
Le downgrade destructif est refusé pour préserver la traçabilité.

Revue : `backend/r102_migrations/r102_0005_execution.review.sql`, générée hors ligne
par `infra/development/r102_execution_migrate.py` ; ce helper n'a aucun mode apply.
Les nouveaux objets utilisent les protections B2B et fonctions R102 déjà présentes.
Leur syntaxe/fonctionnement transactionnel effectif, les ACL et la concurrence
restent à qualifier sur PostgreSQL réel après autorisation.

## Angular intégré

La fiche Maintenance existante compose `MaintenanceExecutionComponent` après
résolution du périmètre réel équipement/site. Le lien de provenance R102 et sa
navigation sont conservés. Badges sémantiques, icônes, tokens, actions et pipe
UserIdentity existants ; SCSS local, grille sur une colonne en écran étroit.

Le démarrage affiche la sélection réelle paginée des responsables, puis une
relecture explicite. La clôture propose les champs requis/facultatifs, puis une
confirmation. Pendant l'envoi les actions sont bloquées. Succès seulement après
reçu API cohérent, une notification Nebular, puis relecture de la fiche. Sur 409
ou résultat incertain, aucun POST répété ni faux succès : rechargement explicite.
Les réponses tardives après changement de contexte sont rejetées. Les états
terminaux et les états historiques non gérés restent en lecture seule, avec
historique chronologique et valeurs UTC précises.

## Vérifications exécutées — résultats séparés

- Dernier passage backend : **62 tests ciblés réussis** (contrats, transitions,
  montages HTTP, permissions/périmètres, chaîne Alembic et régressions R102 associées).
- Après ajout du traitement de contention : **4 cas SQL d'erreur ciblés réussis**,
  par doubles, pour confirmer le mapping 409 sans relance. Ne pas additionner
  arbitrairement les passages ou y inclure les tests historiques.
- Contrat HTTP 200 de lecture/démarrage : **1 test ciblé réussi** supplémentaire.
- Normalisation UTC et persistance ORM après ce renforcement : **2 tests ciblés
  réussis** (dont le test ORM déjà exécuté précédemment, donc recouvrement explicite).
- Angular : **168 tests ciblés réussis**, sur les modèles/validations, le composant,
  la fiche Maintenance (dont origine R102) et le transport/session local-auth.
- Persistance du service testée avec le véritable ORM sur SQLite en mémoire,
  en restituant dans la fixture le fuseau UTC perdu par SQLite. Atomicité/rollback et
  autorisations également testés par doubles ; concurrence métier sous verrou
  simulé et contraintes/version inspectées dans le SQL hors ligne.
- **Aucune qualification réelle PostgreSQL de R102.4-B n'est revendiquée.**
  Aucun essai de concurrence HTTP authentifiée, trigger, verrou ou durabilité DEV.
- Avertissements datetime.utcnow hérités : inchangés. Les 12 attentes de routage
  antérieures et les 13 anciens tests d'intégration SQLite bloqués restent hors périmètre.

## Build et limites DEV

Un seul build local-auth réussi, candidat non publié :
`frontend/dist/r102-4-b-candidate/browser`, main-YOJZYQBW.js.
La recette visuelle et fonctionnelle dans DEV n'est pas effectuée : migration,
activation backend et publication attendent une mission autorisée, avec sauvegarde
et qualification PostgreSQL sur données synthétiques dédiées. Ne pas utiliser
#8/#9 pour des mutations automatiques de qualification.

Le DEV quotidien reste R102.4-A. Contrôles HTTPS en lecture uniquement : health,
readiness professionnelle, readiness plateforme et /connexion retournent 200.
L'index servi conserve exactement l'empreinte du build main-AYCJCB5C.js déjà validé ;
le processus écoutant sur 4443 reste PID 1132. Aucun contrôle mutateur ni accès SQL.
Le manifeste ignoré `frontend/dist/r102-4-b-candidate/source-build-manifest.json`
conserve les empreintes des sources et des 76 artefacts pour la future activation.
 Aucun redémarrage, changement de configuration,
permission, TLS ou données. Aucun commit, merge ou push. Une future recette humaine
choisira explicitement une intervention synthétique autorisée, démarrera avec un
responsable éligible puis clôturera avec compte rendu/actions/résultat. Le statut
Maintenance, les deux événements et la conservation de la provenance R102 devront
être vérifiés après rechargement. Aucun acteur/date/coût fictif ne doit être injecté.

## Fichiers concernés

- Backend : modèles/schémas/services/routes `maintenance_execution.py` ; contexte
  `b2b_runtime.py` et montage/filtre `local_auth_runtime.py`.
- Migration : `versions/r102_0005_execution.py`, SQL et revue SQL dans
  `backend/r102_migrations/` ; helper offline sous `infra/development/`.
- Frontend : modèle, fixtures/tests et composant `maintenance-execution.*`, intégrés
  à `maintenance-detail.component.*` ; modèle/transport/façade auth et leurs tests.
- Tests : `tests/maintenance_execution/test_execution.py`,
  `tests/b2b_runtime/test_maintenance_execution_routes.py` ; tête Alembic attendue
  actualisée dans `test_r102_tracking.py`.
- Ce rapport, statut projet et roadmap. Aucun fichier du worktree ADMIN.


## Qualification et activation DEV — arrêt contrôlé du 8 décembre 2026

### Sauvegarde et préconditions

Branche `codex/r102-4-b`, HEAD `78ac4c026030663bde134f8abc8df54442cf16bc`,
modifications non commitées. Les sources Angular, le backend et les 76 artefacts
correspondent au manifeste du candidat ; aucun rebuild ni test existant relancé.
Les endpoints health/readiness répondaient 200. Révision initiale R102
`r102_0004_intervention`, AUTH/RBAC `rbac_042_permissions`, ADMIN `admin_0001`.
Les interventions #8/#9 ont été lues planned, sans date de début/fin, avec leurs
liens synthétiques respectifs vers #4 et #1900004102.

Sauvegarde fraîche privée :
`D:/integration/industrial-predict/development/r102-4-b-20261208T133150Z-backup/before-r102-4-b.dump`.
Taille **215455 octets**, SHA-256
`6ffc80dc513597fbf58d6cc63696e682090e75b3e660e936a1ea8f62ebeab422`.
Catalogue des **31 tables** et TABLE DATA vérifiés ; lecture complète par pg_restore
vers NUL réussie. **Aucune restauration effective testée.**

Avant migration : archive du backend R102.4-A issu de HEAD, lanceur
`rollback/serve-rollback.py` préparé avec succès et copie `previous-browser` du
build servi. Une reprise applicative est possible sans effacer la base. Aucune
restauration automatique ni downgrade destructif n'est exécuté ; le downgrade de
la révision est volontairement refusé. Une restauration PostgreSQL éventuelle
nécessiterait une décision distincte et la maîtrise des écritures depuis sauvegarde.

### Migration effective

Application transactionnelle de la **seule** révision `r102_0005_execution`, avec
lock_timeout local 5 s et statement_timeout 30 s. La révision courante est désormais :

| Chaîne | Avant | Après |
| --- | --- | --- |
| AUTH/RBAC | rbac_042_permissions | rbac_042_permissions |
| ADMIN | admin_0001 | admin_0001 |
| R102 | r102_0004_intervention | r102_0005_execution |

Les deux tables, contraintes et triggers attendus sont créés. Le catalogue expose
18 contraintes pour les deux nouvelles tables, **dont deux contraintes de trigger
différé**, et six triggers sur les tables concernées, en comptant le guard
Maintenance R102.4-A existant. Le décompte initial du harnais (17) était erroné ;
la lecture des définitions confirme les PK, FK (dont utilisateur/entreprise),
CHECK, unicité et contraintes différées prévues. Aucun défaut DDL n'a été constaté.
Les empreintes des interventions historiques, de R102 et de ses liens, des données
industrielles, appartenances, permissions et audit ADMIN sont conservées.

### Blocage réel et qualification interrompue

Quatre interventions de qualification **1900005101 à 1900005104** ont été créées
avec le préfixe `SYNTHETIC QUALIFICATION R102.4-B`. Deux sessions applicatives
éphémères, sans nouveau compte ni changement de droit, ont servi au harnais.
Aucun secret n'a été affiché ni conservé dans les preuves.

La lecture du service sur une fixture planned et le refus d'une clôture directe
ont été exercés. La vérification suivante, un START avec version obsolète, a
rencontré une erreur d'éligibilité avant la comparaison de version :
**`schema "b2b_lock" does not exist`**, exposée par le service comme
`CALLER_PROVIDER_UNAVAILABLE`.

Cause exacte : `eligible()` dans `backend/app/services/maintenance_execution.py`
appelle inconditionnellement `b2b_lock.lock_user_v1`, `lock_memberships_v1` et
`lock_membership_permissions_v1`. Or le lanceur DEV existant appelle
`auth_mvp.prepare_app()`, qui assemble explicitement le mode **locking='postgresql'**
(`infra/development/auth_mvp.py`). Le store existant adapte ses requêtes à ce mode ;
la nouvelle fonction d'éligibilité ne le fait pas. Le schéma b2b_lock n'existe pas
sur cette destination. Les neuf grants de l'utilisateur 1 sont présents, dont
assets:read et maintenance:write : aucune permission n'a été ajoutée.

L'implémentation supposait donc à tort la présence de ces fonctions dans tous les
modes. Aucun schéma de remplacement, grant, mode de serveur ou permission n'a été
créé pour contourner le problème. **Aucun correctif de code n'est appliqué dans
cette mission d'activation**, conformément à l'arrêt demandé en cas d'incompatibilité.

La qualification des transitions, triggers en écriture, atomicité et concurrence
PostgreSQL **n'est pas aboutie**. Les courses SQL prévues n'ont pas été exécutées ;
la concurrence HTTP avec bearer n'a pas été exécutée. Aucun succès global de
qualification R102.4-B n'est revendiqué. Les suites déjà réussies n'ont pas été
relancées et leurs résultats ne sont pas additionnés à ce contrôle interrompu.

### Nettoyage ciblé et état sécurisé

À l'arrêt, les deux nouvelles tables étaient vides : **0 suivi, 0 événement**.
Les quatre fixtures étaient encore planned, sans dates de début/fin ni lien R102.
Elles ont été supprimées par ID et préfixe exact, uniquement après vérification de
l'absence de suivi/lien. Les deux sessions temporaires avaient été supprimées par
le finally du harnais ; l'absence de session à leur horodatage exact a été vérifiée.
Aucune autre session ou donnée n'a été supprimée.

La comparaison finale retrouve **exactement les empreintes métier du précontrôle**.
Les interventions #8 et #9 restent planned, started_at/completed_at null, liées
respectivement à #4 et #1900004102 avec provenance synthétique. Elles n'ont aucun
suivi ni événement d'exécution. Les recommandations, instantanés et historiques
R102 n'ont pas été modifiés. Les données synthétiques antérieures sont conservées.
La migration additive est laissée en place, sans rollback de données.

### DEV conservé et reprise nécessaire

Le backend demeure **R102.4-A**, dernier PID **1132** ; aucun redémarrage effectué.
Angular sert toujours **main-AYCJCB5C.js**, dont l'index correspond au build précédent.
Le candidat R102.4-B **main-YOJZYQBW.js n'est pas publié**. Aucun changement TLS,
configuration serveur, rôle, permission effective ou worktree ADMIN ; aucun commit,
merge ou push. Health, les deux readiness, connexion et les pages Maintenance #8/#9
restent disponibles en HTTPS. Un statut SPA 200 ne valide pas un nouveau parcours
R102.4-B authentifié.

URLs de consultation conservées :
- https://127.0.0.1:4443/maintenance/8?company_id=2
- https://127.0.0.1:4443/maintenance/9?company_id=2

**La recette d'exécution R102.4-B est bloquée**, pas prête à démarrer. Le correctif
minimal proposé est de faire respecter par l'éligibilité le mécanisme de
verrouillage du runtime existant, avec les contrôles actifs et bornés, puis tests
ciblés des deux modes et reprise PostgreSQL. Ne pas créer b2b_lock ni élargir les
droits pour faire réussir la qualification. La migration 0005 étant déjà appliquée,
ne pas la réappliquer lors de cette reprise. Après correction et qualification,
les activations backend/Angular et la recette humaine pourront être reprises.

Les scripts et preuves assainies sont sous `frontend/dist/r102-4-b-activation/`,
ignoré par Git ; sauvegarde et retour applicatif restent dans le répertoire privé.

## R102.4-B-FIX-01 — correction et reprise réussie, 8 décembre 2026

### Cause et correctif ciblé

Le chemin `MaintenanceExecutionService.execute(START)` → `eligible()` utilisait
inconditionnellement les trois fonctions `b2b_lock`, contrairement au magasin de
sessions assemblé en mode `postgresql` par le lanceur DEV. Le schéma absent était
la cause réelle de `CALLER_PROVIDER_UNAVAILABLE`, pas un manque de permission.

`eligible(db, company, user, locking)` reçoit maintenant le mode du magasin de
sessions du runtime serveur (`runtime.sessions._locking`), jamais du client :

- `postgresql` : mêmes sources et verrous que le store existant, `local_users`
  avec `FOR UPDATE`, `company_memberships` avec `FOR SHARE`, grants
  `membership_permissions` avec `FOR SHARE OF p`. Aucun appel b2b_lock.
- `b2b` : conservation des fonctions de verrouillage étroites existantes.
- Mode inconnu : refus sécurisé, sans requête ni fallback. Une erreur de résolution
  annule l'opération et demeure une indisponibilité, sans création d'événement.

Le filtrage entreprise/compte actif/rôle technician ou company_admin/grants effectifs
assets:read et maintenance:write est conservé, puis revérifié sous verrou avant la
transition. L'autorisation de l'acteur reste dans `authorized_maintenance` avec ses
contrôles frais de session et d'entreprise ; aucun grant ou mode d'authentification
n'a été changé. Aucun nouveau système d'identité ni privilège SQL.

Fichiers du correctif : `backend/app/services/maintenance_execution.py` et
`tests/maintenance_execution/test_execution.py`. Rapports actualisés : présent
document, `docs/project-status.md` et `docs/roadmap.md`. Aucun fichier frontend ou
contrat API n'a été modifié pendant FIX-01.

### Tests ciblés du correctif

Commande : pytest sur `tests/maintenance_execution` et
`tests/b2b_runtime/test_maintenance_execution_routes.py`, sans cache pytest.
**69 cas distincts réussis** : 68 réussis au premier lancement ; seul le test du
rendu offline de migration avait échoué pour import introuvable. Ce test seul a
été réexécuté avec `PYTHONPATH=backend;tests;infra/development` et a réussi.
Aucun correctif applicatif requis pour cet incident de lancement. Deux warnings
préexistants de `datetime.utcnow()` SQLAlchemy dans le test ORM SQLite.

Les tests couvrent les deux modes, compte inactif, appartenance étrangère ou
inactive, rôle non éligible, grant absent ou de rôle incohérent, mode inconnu,
erreur de résolution/rollback, refus de l'acteur et transitions/versions/routes.
Le mode b2b est vérifié par doubles ; aucun runtime B2B distinct n'a été activé.
Les résultats antérieurs de 62 backend et 168 Angular sont conservés séparément,
sans addition. Aucun test Angular ni build supplémentaire.

### Sauvegarde, schéma et préservation

La sauvegarde précédente reste disponible et son SHA-256 a été revérifié :
`6ffc80dc513597fbf58d6cc63696e682090e75b3e660e936a1ea8f62ebeab422`.
Son catalogue et sa lecture complète étaient validés ; aucune nouvelle sauvegarde
inutile et **aucune restauration effective exécutée**. Le retour applicatif
préparé et le build précédent restent disponibles dans le répertoire privé de
sauvegarde décrit plus haut. En cas de problème, arrêter le seul backend,
relancer `rollback/serve-rollback.py` et restaurer le build `previous-browser` ;
conserver la migration additive et les données. Ne pas restaurer la base ni
supprimer un historique commité sans décision humaine.

Révisions avant et après cette reprise : AUTH/RBAC `rbac_042_permissions`,
ADMIN `admin_0001`, R102 **`r102_0005_execution`**. Aucune migration réappliquée.
Lecture du catalogue : 18 contraintes et six triggers attendus toujours présents.
Les empreintes historiques des interventions, recommandations, instantanés, liens,
suivis R102, mesures et autres données industrielles, identités, appartenances,
grants et audit ADMIN correspondent au précontrôle. Neuf grants effectifs de
l'utilisateur 1 conservés. Configuration et fichiers TLS inchangés par empreinte.

### Qualification PostgreSQL réelle

**13 contrôles réussis**, non additionnés aux suites backend :

1. Fixtures dédiées et sessions éphémères sans compte ni grant nouveau.
2. Refus de clôture directe et version obsolète.
3. Refus réels de permission, entreprise et responsable non éligible.
4. Affectation/démarrage commité, acteur, date UTC et événement.
5. Clôture commise, relecture, rapport/actions/résultat/montants et date UTC.
6. Refus du redémarrage terminal et de la double clôture.
7. Historique immuable, champs terminaux protégés, périmètre et FK.
8. Rollback complet : aucun état ni événement résiduel.
9. Guard différé : état sans événement impossible à commiter.
10. Unicité événement et refus des clôtures invalides par écriture directe.
11. Course PostgreSQL réelle au démarrage.
12. Course PostgreSQL réelle à la clôture.
13. Deux événements seulement, données initiales, liens et grants préservés.

Pour chaque course SQL, deux connexions PostgreSQL distinctes ont été utilisées :
la seconde attendait effectivement le verrou de la première, constaté via
`pg_blocking_pids`. La première transaction a réellement commité ; après libération
du verrou, la seconde voit la nouvelle version et reçoit un conflit (409 métier).
Aucun double événement ni retry automatique. Les fixtures du cycle service et des
courses sont distinctes des interventions humaines #8/#9.

### Qualification HTTP et compatibilité Angular

Cinq groupes de contrôles HTTPS réussis sur le backend activé : lectures réelles de
#8/#9 et responsables éligibles ; refus droits/entreprise/affectation/clôture
invalide/CRUD ; course START ; course COMPLETE ; unicité et préservation finale.
Chaque paire HTTP simultanée produit **un 200 et un 409**, une version gagnante,
un événement par transition. Une clôture terminale supplémentaire reste refusée.
Les routes CRUD Maintenance PATCH/PUT/DELETE répondent 403, sans mutation.

Admission du harnais **synthétique** : Bearers éphémères liés aux identités
existantes des utilisateurs 1 et 2, sans mot de passe, nouveau compte ou changement
de droit. Le serveur HTTPS réel valide session, acteur et permissions. Ces sessions
sont supprimées dans les finally ; aucun jeton n'est conservé dans les preuves.
Ce contrôle ne constitue pas une connexion humaine par mot de passe.

Les quatre réponses HTTP réelles (planned #8/#9, in_progress puis completed sur
la fixture HTTP) ont été passées au `parseExecution` TypeScript strict existant :
acceptées, y compris UTC, identités, versions et cohérence des événements.
Aucun relâchement des validateurs ni modification du contrat.

### Nettoyage contrôlé et données de recette

La fixture vide **1900005104** est supprimée par ID et titre exact après vérification
planned/sans dates/sans état/sans événement/sans lien. Les tests en savepoint et
les sessions éphémères sont nettoyés. Les fixtures commitées **1900005101,
1900005102 et 1900005103**, explicitement `SYNTHETIC QUALIFICATION R102.4-B`,
restent completed, version 2, deux événements chacune. Elles sont sans lien R102.
Leur suppression imposerait de contourner l'immutabilité de l'audit ; elle n'a pas
été exécutée. Leur conservation est une limite explicite, sans désactivation de
trigger ni suppression d'historique.

#8 et #9 restent planned, sans dates de début/fin, version de lecture 0,
managed=false, **aucun état ni événement d'exécution**. Leurs liens respectifs
vers #4 et #1900004102 et leurs provenances synthétiques sont intacts.

### DEV publié et vérifications techniques

Un seul redémarrage, avec le lanceur existant `serve-second-case.py`, sans changement
de configuration. Ancien PID 1132 → **PID FastAPI 8688** (wrapper de lancement 2752).
Le candidat existant `frontend/dist/r102-4-b-candidate/browser` a été vérifié par
empreintes des sources Angular/configuration de build et de ses fichiers avant
publication. Le changement backend seul ne modifie pas le contrat frontend.
Publication de **main-YOJZYQBW.js**, index remplacé atomiquement, anciens assets
et sauvegarde du build précédent conservés. **76 ressources HTTPS** vérifiées par
empreinte, MIME CSS/JavaScript et validation de CA, sans option TLS permissive.

Health, readiness locale et plateforme : **200**. Connexions entreprise/plateforme
et fiches Maintenance #8/#9 : **200**. Sans session, endpoints AUTH/ADMIN/RBAC,
Maintenance, responsables, exécution et R102 : **401** ; P101 avec corps valide :
**401**. Le premier contrôle P101 avec corps vide renvoyait 422 (validation du
corps), erreur d'attente du harnais corrigée par une requête conforme ; aucun
correctif serveur requis. Les lectures authentifiées des fiches/exécutions et les
candidats autorisés répondent 200 ; les cas interdits répondent 403/409/422 selon
leur contrat. Un 200 de page SPA seul ne vaut pas validation visuelle.

### Parcours préparé à FIX-01, réalisé ensuite par l’utilisateur

1. Ouvrir https://127.0.0.1:4443/connexion et se connecter avec
   **admin@entreprise2.com**, utilisateur 1, entreprise 2, sans communiquer le secret.
2. Ouvrir https://127.0.0.1:4443/maintenance/8?company_id=2 ou
   https://127.0.0.1:4443/maintenance/9?company_id=2. Vérifier planned et l'origine R102,
   puis la navigation bidirectionnelle ; choisir une fiche pour la recette.
3. Vérifier l'action de démarrage et la sélection des responsables autorisés,
   choisir le responsable, relire puis confirmer personnellement le démarrage.
4. Vérifier in_progress, acteur/date/responsable et événement unique ; recharger.
5. Renseigner compte rendu, actions réalisées, résultat et montants/durée éventuels,
   relire puis confirmer personnellement la clôture.
6. Vérifier completed, second événement unique, conservation après rechargement et
   impossibilité de répéter une transition. Vérifier aussi le rendu et le responsive.

Aucune transition de #8/#9 n'a été effectuée à la place de l'utilisateur. La
présence des actions est couverte par permissions, candidats et tests Angular
antérieurs ; elle n'est **pas déclarée validée visuellement** dans cette mission.
La recette finale reste humaine. Limites : restauration non testée, admission
synthétique du harnais, fixtures immuables conservées, révocation stricte Schannel
inchangée, anciens tests SQLite hors périmètre. Aucun commit, merge ou push.
Les preuves techniques restent sous `frontend/dist/r102-4-b-activation/`, ignoré.

## R102.4-B-UI-01 — harmonisation Maintenance publiée le 8 décembre 2026

### Recette humaine acquise, puis contrôlée en lecture seule

Les cycles planned → in_progress → completed ont été réalisés personnellement par
l'utilisateur dans Angular DEV avant cette harmonisation.

| Intervention | Origine R102 | Responsable | Démarrage UTC | Clôture UTC | Résultat | Arrêt déclaré | Coût, devise non fournie | Événements |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| #8, préventive | #4 | admin@entreprise2.com (1) | 08/12/2026 16:00:44.458425 | 08/12/2026 16:09:28.293894 | RESOLVED | 60 min | 25000 | 2 |
| #9, corrective | #1900004102 | admin@entreprise2.com (1) | 08/12/2026 16:22:25.170905 | 08/12/2026 16:23:40.181010 | RESOLVED | 120 min | 50000 | 2 |

Le choix RESOLVED de #9 est explicitement confirmé par l'utilisateur ; aucune
inférence contraire n'est faite à partir du texte des actions. Comptes rendus et
actions sont persistés. Leur contenu exact, les dates, acteurs, versions et tous
les événements ont été figés par empreinte avant le travail puis comparés après
publication : identiques. Recommandations, instantanés, suivis et liens R102
également identiques au précontrôle d'activation antérieur. Les décisions R102
n'ont donc pas été automatiquement modifiées par ces cycles Maintenance.

**UNRESOLVED n'a pas été réalisé humainement.** Le contrôle existant validait déjà
l'énumération dans le contrat. Un test ciblé supplémentaire vérifie maintenant une
transition de clôture avec cet outcome, sa conservation dans l'état et dans le
payload d'événement. Le formulaire Angular couvre aussi ce choix, sa confirmation
et son envoi, et le badge possède son libellé/tone danger. Aucune troisième
intervention DEV, réouverture de #8/#9 ni suppression des fixtures immuables.

### Traitement regroupé des 29 observations

| Observations | Corrections réalisées |
| --- | --- |
| MAINT-UI-01 à 05 | Badge commun liste/fiche/timeline : planned warning, in_progress info, completed success, cancelled basic ; priorités low/medium/high/critical conservées. Dates françaises lisibles, UTC/absence de fuseau explicite, ISO intégral dans datetime/title et détails sources. Actualiser, liens, tableau défilable et pagination harmonisés. Tri corrigé sur le serveur, jamais localement sur une page. |
| MAINT-UI-06 à 10 | En-tête avec numéro/titre/statut/type/priorité, blocs d'exécution et résultat avec badge. Répétitions principales déplacées dans « Données du dossier et détails techniques », fermé par défaut ; aucun champ distinct retiré. Technicien historique séparé du responsable affecté. Liens R102/équipement conservés et références site/entreprise rendues navigables. États terminaux toujours en lecture seule. |
| MAINT-UI-11 à 14 | Sous-titre demandé, sélecteurs et critères compacts, recherche mieux identifiée, période regroupée dans un disclosure. Tous les contrôles temporels et fractions sont conservés ; ouverture automatique des disclosures nécessaires pour focaliser une erreur. Début inclus/fin exclue et pagination inchangés. Le texte d'aide de recherche décrit les colonnes effectivement recherchées par le contrat professionnel (titre/description), sans changer sa requête ni retirer de champ du dossier. |
| MAINT-UI-15 à 20 | Responsable obligatoire, libellés accessibles, contrôles de pages masqués seulement sur la première et unique page ; navigation avant/arrière des pages conservée. « Continuer », récapitulatif intervention/responsable/transition Planifiée → En cours et boutons Modifier/Annuler/Confirmer le démarrage. Pas d'écriture avant confirmation. |
| MAINT-UI-21 à 22 | Grille d'exécution plus compacte, récit lisible et timeline alignée. Toast Nebular existant confirmé dans la configuration et par test : un seul toast après réponse API confirmée, pas de duplication inline. Erreurs et conflits 409 préservés, aucun retry POST automatique. |
| MAINT-UI-23 à 26 | Coût : espaces ordinaires, insécables et fines entre groupes de trois chiffres ; point décimal, normalisation en number avant envoi. Formats ambigus/incomplets, virgule en saisie, notation scientifique, négatifs, NaN/infinis et décimales impossibles à représenter sans perte refusés avec message. Valeurs affichées sans arrondi imposé ni devise. Erreurs précises par champ, aria-invalid/describedby, compteurs Unicode 5 000 caractères, champs requis/facultatifs conservés. |
| MAINT-UI-27 à 29 | Relecture du compte rendu/actions/résultat/durée/coût ; badges En cours → Terminée ; Modifier/Annuler/Confirmer la clôture et rappel R102 non clôturée automatiquement. Montants groupés, minutes avec unité, historique vertical avec auteur, date UTC, transitions et compteur. Lecture seule après clôture. |

**Point non applicable volontairement :** aucune durée d'exécution calculée n'est
ajoutée. Les dates réelles sont visibles et l'indisponibilité déclarée porte son
unité ; elle n'est jamais déduite de l'écart entre les dates.

Les espacements, surfaces, contrastes, actions, focus et breakpoints reprennent
les tokens SCSS, `navigation-action`, `MaintenanceBadgeComponent`, `IconComponent`,
`UserIdentityPipe` et la configuration `NbToastrModule` déjà utilisés dans
Companies/Sites/R102/Shell. Les tons des badges réutilisent la palette Nebular.
Grilles minmax, retours à une colonne sur écran étroit, contrôles border-box,
actions flexibles et région de tableau défilable au clavier : responsive préparé
sans modifier Shell ni styles globaux. **La vérification visuelle aux différentes
largeurs reste humaine** ; les tests DOM ne mesurent pas les pixels du navigateur.

### Défaut de tri constaté et correction backend minimale

Le parcours local-auth monte `professional_business.read_business()`, qui
appliquait `ORDER BY model.id` croissant à toutes les ressources, y compris
Maintenance. La liste annonçait création décroissante puis identifiant décroissant.
La correction applique uniquement à Maintenance :
`ORDER BY maintenance_records.created_at DESC, maintenance_records.id DESC`,
**avant OFFSET/LIMIT**. Les autres ressources et tous les prédicats de filtrage,
les bornes temporelles, les counts et autorisations restent conservés.

Le test utilise volontairement des identifiants discordants avec les dates de
création, des dates ex æquo, deux pages, une autre entreprise et une période
semi-ouverte. Sur PostgreSQL DEV, en transactions READ ONLY avec le rôle app,
les deux premières pages correspondent au même ORDER BY SQL, et l'équipement
d'une entreprise étrangère reste refusé. Aucune écriture de qualification DEV.

### Fichiers du lot UI-01

- Angular : `frontend/src/app/features/maintenance/components/maintenance-badge.component.ts`
  et nouveau `.spec.ts` ; `maintenance-execution.component.ts/.html/.scss/.spec.ts`.
- Angular : `pages/maintenance-list/maintenance-list.component.ts/.html/.scss/.spec.ts`
  et `pages/maintenance-detail/maintenance-detail.component.ts/.html/.scss/.spec.ts`
  dans ce même module.
- Nouveaux utilitaires locaux : `frontend/src/app/features/maintenance/utils/maintenance-presentation.ts`
  et `.spec.ts` (dates, affichage exact des montants/minutes, parsing du coût).
- Backend : `backend/app/api/routes/professional_business.py` pour le seul tri.
- Tests backend : `tests/core/test_professional_business.py` et
  `tests/maintenance_execution/test_execution.py` (UNRESOLVED).
- Documentation : présent rapport, `docs/project-status.md`, `docs/roadmap.md`.

Les modifications R102.4-B non commitées antérieures sont conservées. Aucun
changement au worktree ADMIN, à une migration ou au modèle PostgreSQL.

### Tests ciblés et reprises

Résultats par fichier/périmètre, **sans addition avec les anciennes suites** :

| Périmètre Angular | Résultat final |
| --- | --- |
| Liste Maintenance | 58 réussis |
| Fiche Maintenance | 69 réussis |
| Exécution / formulaires / confirmations / notifications / pagination | 12 réussis |
| Présentation et normalisation coût/dates/minutes | 26 réussis |
| Badges statut/priorité/résultat | 11 réussis |

Lancement limité aux cinq fichiers spec concernés, puis reprise des quatre fichiers
ayant un helper partagé modifié, puis de la seule fiche. Le premier passage a
révélé une erreur de fonction de restitution des minutes (corrigée avec un export
fonction explicite) ; assertions adaptées aux nouveaux groupes et à la sélection
explicite du formulaire de période. Dernier échec : un groupe de milliers manquant
dans la valeur attendue du test de 10^25 ; le rendu était exact. La fiche seule
réexécutée passe ses 69 cas. Aucun test en échec restant sur le périmètre.

**Backend : 15 tests ciblés réussis** dans `tests/core/test_professional_business.py`
et le seul nouveau test UNRESOLVED. Les warnings existants `datetime.utcnow()`
SQLAlchemy restent documentés. Les autres suites backend/Angular déjà qualifiées
ne sont pas relancées ni additionnées. Aucune suite globale.

### Build, publication et disponibilité DEV

Un seul build final : `ng build --configuration local-auth --output-path
 dist/r102-4-b-ui-01-candidate`, réussi. Candidat
`frontend/dist/r102-4-b-ui-01-candidate/browser`, **main-IV5NHQKY.js**.
Sources et fichiers du build épinglés par SHA-256 dans son manifeste ignoré.
Ancien build servi main-YOJZYQBW.js sauvegardé et vérifié avant publication sous
`frontend/dist/r102-4-b-ui-01/previous-browser`. Index remplacé atomiquement après
copie des assets ; anciens assets conservés. Retour frontend possible en restaurant
ce précédent index et ses fichiers, sans migration ni changement de données.

Le défaut serveur confirmé rendait nécessaire **un seul redémarrage FastAPI**,
PID 8688 → **11040** (wrapper 32236), même lanceur, même configuration. Copie
pré-correctif de la seule route également conservée dans les preuves ignorées pour
un éventuel retour ciblé du tri. Aucun autre redémarrage, environnement ou conteneur.

**76 ressources effectivement servies en HTTPS** contrôlées par empreinte ; MIME
CSS/JavaScript conformes, validation de CA active. Health et readiness
locale/plateforme : 200. Liste Maintenance, fiches #8/#9 et connexions : 200.
Endpoints Maintenance/détail/exécution/responsables sans session : 401.
Les pages 200 sont des réponses SPA et ne constituent pas une recette visuelle ou
une lecture HTTP authentifiée. Celle-ci reste à l'utilisateur ; aucune session
synthétique n'a été insérée pour ce lot sans écriture PostgreSQL.

La comparaison après publication confirme tous les hashes protégés et l'ensemble
des états/événements d'exécution inchangés, y compris les fixtures conservées.
Révisions AUTH/RBAC `rbac_042_permissions`, ADMIN `admin_0001`, R102
`r102_0005_execution` inchangées. Configuration et fichiers TLS identiques par
empreinte. Aucun droit modifié. Aucun commit, merge ou push ; branche
`codex/r102-4-b`, diff --check sans erreur.

### Dernière validation visuelle à effectuer et limitations

Se connecter normalement à https://127.0.0.1:4443/connexion, entreprise 2, puis :

- Liste : https://127.0.0.1:4443/maintenance?company_id=2&site_id=3&equipment_id=4
- Préventive : https://127.0.0.1:4443/maintenance/8?company_id=2
- Corrective : https://127.0.0.1:4443/maintenance/9?company_id=2

Vérifier le nouveau rendu liste/fiche/timeline, montants 25 000 et 50 000 sans
devise supposée, arrêts 60/120 min, états terminaux sans action de transition,
liens et détails sources, ainsi que les largeurs étroites et le clavier.
Les formulaires de démarrage/clôture ont été validés automatiquement ; #8/#9
étant terminées, elles ne permettent plus une nouvelle recette de ces formulaires.
Aucun nouveau cas métier DEV n'a été créé pour cela. Ni ce nouveau rendu ni ses
breakpoints ne sont déclarés validés humainement avant retour utilisateur.

Limites antérieures conservées : restauration réelle de sauvegarde non testée,
révocation stricte Schannel non satisfaite, admission des courses HTTP précédentes
par Bearers de qualification (pas de login par mot de passe qualifié), fixtures
commitées immuables conservées, anciennes attentes de routage et tests SQLite hors
périmètre. Aucun chantier supplémentaire ouvert. Mission arrêtée après publication,
en attente de validation visuelle finale et sans consolidation Git.

## R102.4-B-UI-FIX-01 — Actualiser et dates, 9 décembre 2026

### MAINT-UI-30 — cause exacte et bouton réutilisé

La règle globale de `frontend/src/styles/_buttons.scss`, sous `.shell-layout`,
cible `.refresh-button:not(:disabled):not([aria-disabled='true'])` et donne au
libellé la couleur blanche des actions primaires (`$sidebar-text`). Le bouton
Maintenance portait uniquement `refresh-button` : son style local conservait le
fond blanc des actions secondaires. La cascade produit donc **texte et icône
blancs sur fond blanc**, avec contour bleu ; le libellé était présent dans le DOM.

Le bouton porte maintenant **`primary refresh-button`**, variante déjà utilisée
par « Appliquer la période » et les autres actions primaires validées. Le fond
bleu du bouton primaire et le texte blanc global sont cohérents, sans modifier les
styles globaux. Icône locale conservée, libellé dans un span. Pendant le chargement,
« Actualisation… », `aria-busy=true` et disabled ; retour à Actualiser une fois
chargé. La méthode refresh et les filtres/page/contexte conservés sont inchangés.

Le contrôle DOM/CSS utilise les véritables SCSS global/local compilés :

| État | Texte et icône | Fond | Contrôle |
| --- | --- | --- | --- |
| Avant correctif, normal | blanc #ffffff | blanc #ffffff | Défaut reproduit |
| Normal corrigé | blanc #ffffff | bleu #2563eb | Contraste rétabli |
| Hover | blanc #ffffff | #14243d | Couleurs cohérentes |
| Focus | blanc #ffffff | bleu #2563eb | Outline 2px solid #2563eb |
| Disabled / loading | #56657b | #f4f6fa | Libellé/icône présents et action désactivée |

Les états hover/focus sont simulés par sélecteurs dans le harnais de cascade ;
ce n'est pas une observation graphique Chrome. Le test Angular exerce focus
clavier, clic, état loading/disabled puis retour disponible, sans changer la page
ou les critères appliqués. Aucun toast ni comportement métier ajouté.

### MAINT-UI-03 — secondes affichées, sources exactes préservées

`maintenanceTime()` réutilise le formateur UTC existant, puis retire seulement la
fraction de seconde dans le texte de présentation, **sans arrondir**. Par exemple :
`2026-12-08T16:22:25.170905Z` → `08/12/2026 à 16:22:25 UTC`.
Les dates administratives sans fuseau restent explicitement « fuseau non fourni »
et n'acquièrent aucun Z ou conversion inventée ; leurs fractions sont aussi
masquées dans le texte métier.

Le composant d'exécution utilisait directement `formatMeasurementUtc`, en
contournant le helper Maintenance : il réutilise maintenant `maintenanceTime`,
comme la liste et la fiche. Démarrage, clôture et événements sont donc cohérents.
Les chaînes ISO intégrales restent dans `datetime`, les title existants, et les
« Valeur source exacte » de la fiche. Dans le suivi, un disclosure **« Horodatages
sources exacts »**, fermé par défaut, conserve les dates complètes de démarrage,
clôture et de chaque événement, avec leurs microsecondes. Ses code peuvent se
replier sur écran étroit. Aucun objet API, événement ou donnée source transformé.

Aucune modification des fonctions de comparaison/sérialisation temporelle, des
bornes UTC ou des contrôles de fractions : les filtres gardent toute leur précision.
Les tests de période existants conservent les six décimales et les offsets exacts.

### Fichiers concernés par ce seul correctif

Sous `frontend/src/app/features/maintenance/` :

- `utils/maintenance-presentation.ts` et `.spec.ts`.
- `pages/maintenance-list/maintenance-list.component.html` et `.spec.ts`.
- `pages/maintenance-detail/maintenance-detail.component.ts` (import devenu inutile)
  et `.spec.ts`.
- `components/maintenance-execution.component.ts`, `.html`, `.scss` et `.spec.ts`.
- Présent rapport `docs/r102-4-b-execution.md`.

Les changements antérieurs R102.4-B/UI-01 restent conservés. Aucun fichier backend,
contrat API, migration ou style global modifié dans UI-FIX-01.

### Qualification ciblée

**167 tests Angular réussis en un lancement, quatre fichiers uniquement** :
liste 59, fiche 69, exécution 13, présentation 26. Résultat non additionné aux
anciennes suites. Nouveaux contrôles : bouton primaire/texte/icône, focus/clic,
loading/disabled et conservation de page/filtres ; dates métier à la seconde,
sources exactes dans attributs/disclosures fermés, ouverture du disclosure,
absence d'arrondi de 23:59:59.999999 et maintien des filtres à six décimales.
Aucun test backend ni suite globale relancé.

La cascade Sass/DOM reproduit le défaut initial et valide couleurs et focus,
avec héritage correct du texte et du SVG. Les dispositions flex-wrap/min-width/
max-width existantes et les retours à une colonne sont conservés ; les nouvelles
données techniques utilisent overflow-wrap/white-space adaptés. Les tests DOM
et l'inspection CSS ne valident pas les pixels ni les largeurs réelles du navigateur :
**la dernière recette visuelle, y compris responsive, reste humaine**.

### Publication DEV et garde-fous

Un seul build `local-auth`, sorti dans
`frontend/dist/r102-4-b-ui-fix-01-candidate/browser`, réussi.
**Bundle publié : main-ZILWHRWJ.js**. Sources et assets épinglés par SHA-256.
Les 76 fichiers servis sont vérifiés en HTTPS par empreinte et MIME CSS/JavaScript,
avec validation de la CA active. La feuille globale reste styles-SV2OJJ45.css.
Build précédent main-IV5NHQKY.js vérifié et sauvegardé dans
`frontend/dist/r102-4-b-ui-fix-01/previous-browser`, anciens assets conservés ;
publication par remplacement atomique de l'index.

Health, readiness locale/plateforme, connexions et pages Maintenance/liste/#8/#9 :
200. Endpoints Maintenance sans authentification : 401. Ces pages sont des réponses
SPA ; le 200 ne constitue pas une validation fonctionnelle ou graphique authentifiée.
**FastAPI PID 11040 inchangé, aucun redémarrage.** Les empreintes des sources
backend sont identiques avant publication. Configuration/TLS inchangés par
empreinte. Aucune connexion SQL de qualification ni écriture PostgreSQL dans ce
correctif ; #8/#9, permissions et fixtures de qualification ne sont pas touchées.
Aucune migration, nouveau conteneur/environnement, commit, merge ou push.
Les scripts/preuves et builds restent ignorés par Git. `git diff --check` sans erreur.

### Validation visuelle finale restante

- Liste : https://127.0.0.1:4443/maintenance?company_id=2&site_id=3&equipment_id=4
- Fiche #8 : https://127.0.0.1:4443/maintenance/8?company_id=2
- Fiche #9 : https://127.0.0.1:4443/maintenance/9?company_id=2

Vérifier Actualiser normal/hover/focus/chargement, les dates sans fraction dans
liste/fiche/timeline et les ISO complets dans les sections techniques ; vérifier
sur écran étroit et au clavier. Les interventions restent terminées, en lecture
seule. Aucun scénario de transition ou nouvelle intervention à créer pour cette
recette. UNRESOLVED reste automatisé uniquement, non validé humainement.

Les autres réserves antérieures restent inchangées : restauration effective de
sauvegarde non testée, Schannel strict, login par mot de passe non qualifié par les
anciennes courses HTTP, fixtures immuables conservées, anciens tests SQLite et
attentes de routage hors périmètre. Arrêt après publication, sans consolidation Git.

## Bilan final et consolidation — 9 décembre 2026

### Validations humaines acquises

Les cycles des interventions #8 et #9 ont été réalisés manuellement le 08/12/2026
avec admin@entreprise2.com : completed, responsable utilisateur 1, version 2,
deux événements chacune, résultat RESOLVED. #8 est liée à R102 #4, #9 à R102
#1900004102. Les dates réelles, comptes rendus, actions, coûts 25000/50000 sans
devise fournie et indisponibilités déclarées 60/120 minutes sont persistés.
La qualification antérieure en lecture seule a confirmé leur conservation et
l'absence de modification automatique des recommandations, instantanés et liens.
Aucune vérification SQL n'est répétée pendant la consolidation.

Le retour utilisateur du **09/12/2026** confirme :

- Actualiser visible, avec contraste correct.
- Dates affichées à la seconde en UTC.
- Badges harmonisés et tri décroissant correct.
- Présentation de la fiche **#9** satisfaisante.
- Historique et provenance visibles.

Cette validation ne couvre **ni une inspection spécifique de #8 après le dernier
correctif, ni une qualification responsive complète**. UNRESOLVED n'a pas été
réalisé humainement ; le choix RESOLVED sur #9 reste celui explicitement confirmé
par l'utilisateur. Aucune déduction nouvelle à partir des textes de recette.

### Résultats techniques conservés, sans addition

| Étape | Résultat déjà acquis |
| --- | --- |
| Implémentation backend initiale | 62 tests ciblés ; compléments SQLSTATE/contrat/UTC documentés séparément, avec chevauchements possibles |
| Implémentation Angular initiale | 168 tests ciblés |
| FIX-01 éligibilité | 69 cas backend distincts, dont le rendu offline relancé seul avec son chemin d'import |
| PostgreSQL réel R102.4-B | 13 groupes de contrôles, dont courses START et COMPLETE : attente réelle, premier gagnant commité, second en conflit, événement unique |
| HTTPS authentifié de qualification | 5 groupes ; chaque paire simultanée START/COMPLETE donne un 200 et un 409 ; admission synthétique sur comptes existants |
| UI-01 backend | 15 tests ciblés (tri et UNRESOLVED) |
| UI-01 Angular | Liste 58, fiche 69, exécution 12, présentation 26, badges 11 : résultats par fichier, sans total inter-suites |
| UI-FIX-01 Angular | 167 tests, quatre fichiers, en un lancement |
| Build final et publication DEV | Un build UI-FIX-01, main-ZILWHRWJ.js ; 76 ressources HTTPS vérifiées |

Aucun test, build, publication Angular ou redémarrage n'est exécuté pour cette
consolidation. Les contrôles Git, l'examen des seuls fichiers changés et les
contrôles HTTPS anonymes nécessaires à la disponibilité ne constituent pas une
nouvelle recette authentifiée.

### Périmètre consolidé

Le service d'exécution utilise MaintenanceRecord et ses deux tables compagnons,
une transaction pour état/événement, expected_version et verrous PostgreSQL.
Compte et appartenance actifs, même entreprise, rôle technician/company_admin et
grants effectifs assets:read/maintenance:write déterminent l'éligibilité du
responsable. L'acteur est autorisé avec ses droits frais, y compris avant commit.
La résolution respecte le mode de verrouillage existant postgresql/b2b et échoue
sans fallback permissif. Routes spécifiques montées avant le routeur générique ;
CRUD Maintenance ne permet pas de contourner les transitions.

La présentation Angular compose ces opérations dans la fiche existante, avec
confirmations explicites, reçus stricts, toasts après succès API, conflits sans
retry automatique et lecture seule des états terminaux. Le tri professionnel
Maintenance est corrigé côté serveur en created_at DESC, id DESC avant pagination.
Les dates métier masquent les fractions uniquement à l'affichage ; ISO et filtrage
restent précis. Coût normalisé sans devise ni arrondi imposé, détails sources,
badges, formulaires et timeline suivent les conventions existantes.

Commits cohérents prévus dans l'ordre : backend cycle/migration/qualification ;
intégration Angular et présentation avec le tri serveur ; documentation finale.
La séparation garde ensemble les composants, modèles, transport et helpers
interdépendants. Aucun fichier de build, sauvegarde, certificat, secret ou script
temporaire n'est destiné à GitHub. Les branches et le worktree ADMIN sont conservés.
Intégration autorisée uniquement par avance rapide, publication sans force-push ;
arrêt en cas de divergence ou conflit inattendu. Les hashes exacts sont ceux du
compte rendu final et de Git, sans auto-référence impossible du commit documentaire.

### Limitations conservées à la clôture

- Restauration effective de la sauvegarde PostgreSQL non testée.
- Limitation de révocation Schannel inchangée.
- Connexion par mot de passe non qualifiée lors des courses HTTP : admission par sessions éphémères de qualification.
- UNRESOLVED couvert automatiquement, sans recette humaine spécifique.
- Trois fixtures synthétiques immuables conservées : 1900005101, 1900005102, 1900005103.
- Responsive non qualifié visuellement de manière complète.
- Fiche #8 non spécifiquement validée visuellement après UI-FIX-01.
- Douze attentes de routage en échec et treize tests d'intégration SQLite bloqués préexistants : aucune résolution nouvelle démontrée.

Ces réserves ne sont pas déclarées résolues. Leurs chantiers éventuels restent
hors R102.4-B. Aucun développement supplémentaire n'est ouvert par cette clôture.
