# R102.3-B — Décisions finales de maintenance

## Périmètre et état de livraison

Développement du 7 décembre 2026 sur `codex/r102-3-b`, créée depuis
`97de87be30b4079c98b582ed95c60cb5ff036290` (`main`). Backend, Angular,
styling et tests ciblés sont intégrés dans l'application existante. Aucun
commit, merge ou push. L'état initial avant activation est décrit ci-dessous ;
la mission d'activation autorisée et exécutée le même jour est consignée dans
la dernière section. La recette humaine R102.3-B reste attendue.

La mission de développement initiale n'a exécuté aucune migration, connexion SQL
DEV, modification des permissions, publication Angular, modification TLS ou
redémarrage backend.
La recommandation #1 et les données synthétiques de qualification ne sont pas
modifiées. Le worktree ADMIN reste intact. Aucune intervention n'est créée.

## Contrat et règles

Les GET et POST existants restent sous
`/api/v1/equipments/{equipment_id}/r102-recommendations/{record_id}/tracking`.
Le contexte entreprise et l'admission de session/origine sont inchangés.
Toute écriture nécessite les permissions de lecture R102 existantes et
`maintenance:write` effectif dans l'entreprise de l'équipement.

| État initial | Action | État obtenu | Version obtenue |
| --- | --- | --- | --- |
| PENDING, version 0 | TAKE_OWNERSHIP | UNDER_REVIEW | 1 |
| PENDING, version 0 | CONFIRM_ACTION | ACTION_REQUIRED | 1 |
| PENDING, version 0 | REJECT | REJECTED | 1 |
| UNDER_REVIEW, version 1 | CONFIRM_ACTION | ACTION_REQUIRED | 2 |
| UNDER_REVIEW, version 1 | REJECT | REJECTED | 2 |

Les états ACTION_REQUIRED et REJECTED sont terminaux : toutes les écritures
suivantes sont refusées. Le responsable et la date initiaux restent inchangés
lors d'une décision après prise en charge. Depuis PENDING, le décideur devient
le responsable. Tout utilisateur autorisé dans le périmètre peut décider,
même s'il n'est pas le responsable initial.

Exemple de POST :

```json
{
  "action": "REJECT",
  "expected_version": 1,
  "comment": "Contrôle complémentaire nécessaire avant de retenir cette recommandation."
}
```

Le commentaire est facultatif pour CONFIRM_ACTION et obligatoire après
normalisation pour REJECT. Limite commune backend/frontend : **500 points de
code Unicode après normalisation** ; CRLF/CR deviennent LF et les espaces
Unicode aux extrémités, y compris FEFF, sont retirés. Les caractères de contrôle
ASCII hors tabulation et LF sont refusés. Une confirmation vide devient une
absence de commentaire. TAKE_OWNERSHIP conserve son corps existant sans
commentaire. Aucun identifiant d'acteur ni horodatage n'est accepté du client.

L'acteur provient de la session serveur et la date de l'horloge serveur UTC.
Le retour conserve le suivi, son responsable, sa date initiale et ses événements
ordonnés par version puis identifiant. Chaque nouvel événement contient action,
ancien/nouveau statut, version, acteur, date et commentaire s'il existe. Les
anciens événements sans commentaire conservent leur forme JSON ; le champ
facultatif `comment` est omis lorsqu'il vaut null. Les validateurs vérifient
également l'enchaînement, les identifiants uniques, la chronologie et la
correspondance du dernier événement avec l'état courant.

Versions obsolètes, état terminal et arbitrage perdu produisent HTTP 409.
Commandes invalides : 422. Les refus de session, permissions et périmètre
conservent les contrats existants. État et événement sont enregistrés dans la
même transaction ; les sessions et grants sont revérifiés avant commit par le
runtime existant. Une erreur annule l'ensemble.

## Persistance et migration préparée

Révision **`r102_0003_decisions`**, parent **`r102_0002_tracking`**, dans la chaîne
Alembic R102 existante. Aucune nouvelle table ni modification des chaînes ADMIN
et RBAC. La migration ajoute seulement le commentaire nullable aux événements,
étend les contraintes de cycle de vie et remplace les gardes de transition du
suivi et de cohérence état/événements. Les anciennes lignes ne sont pas réécrites.

L'immuabilité des instantanés R102.2 et des événements est conservée. Seules les
colonnes `status` et `version` du suivi reçoivent UPDATE pour le writer existant
`ui47_app` ; son responsable, sa date et son périmètre restent protégés. Un trigger
interdit DELETE, réouverture, changement de responsable et transition arbitraire.
La contrainte différée vérifie l'historique complet au commit. La justification
normalisée et sa longueur sont également contrôlées en PostgreSQL.

Le service verrouille la ligne du suivi avant mise à jour et utilise un UPDATE
conditionné par périmètre, statut et version. Une première décision concurrente
est arbitrée par l'INSERT unique ON CONFLICT DO NOTHING. Les lectures utilisent
un verrou partagé pour ne pas combiner un ancien état avec de nouveaux événements
en READ COMMITTED. Un suivi absent est projeté PENDING au point de lecture.

`infra/development/r102_decisions_migrate.py --sql` ne propose qu'un rendu hors
ligne de la plage 0002 → 0003. Le SQL correspondant est livré dans
`backend/r102_migrations/r102_0003_decisions.review.sql`. Aucun de ces contrôles
ne prouve l'exécution réelle des triggers ou la concurrence PostgreSQL.
Le downgrade automatique est refusé pour préserver les décisions ; une éventuelle
restauration doit être explicitement préparée et autorisée avant activation.

## Angular et design system

Le composant de suivi intégré au détail R102 existant est étendu, sans nouvelle
application. Les deux décisions ouvrent un dialogue Nebular réel (`NbDialogService`,
`NbDialogModule`, `NbCardModule`) avec formulaire Angular réactif, validation locale,
annulation, confirmation explicite et protection contre les doubles soumissions.
Un changement de recommandation ou de permissions ferme le dialogue et abandonne
sa réponse tardive. Les décisions disparaissent pour un état terminal ou un lecteur.

Le design R102.3-A-UI est conservé : en-tête, blocs responsable/date, timeline,
acteurs, dates, badges et compteur. ACTION_REQUIRED utilise success et REJECTED
danger ; PENDING warning et UNDER_REVIEW info restent inchangés. Les commentaires
gardent leurs retours à la ligne et peuvent se répartir sur plusieurs lignes.
Les tokens locaux, la palette Nebular et le mixin d'actions existant sont réutilisés.
Formulaire et actions s'adaptent aux petits écrans ; focus visible, libellés et
attributs ARIA sont prévus. Aucun CSS global ni bibliothèque ajoutée.

La notification unique de succès n'intervient qu'après une réponse validée du
backend, y compris l'action, l'acteur, la version et le commentaire reçus. Pendant
la requête les boutons sont désactivés ; une erreur ne simule aucun résultat.
HTTP 409 déclenche seulement une relecture, sans répéter le POST. Les sessions
plateforme/entreprise et les validateurs P101/R102 restent séparés et stricts.

## Fichiers créés et modifiés

Backend :

- `backend/app/api/routes/r102_history.py`
- `backend/app/models/r102_tracking.py`
- `backend/app/schemas/r102_tracking.py`
- `backend/app/services/r102_tracking.py`
- `backend/r102_migrations/versions/r102_0003_decisions.py` (créé)
- `backend/r102_migrations/r102_0003_decisions.review.sql` (créé)
- `infra/development/r102_decisions_migrate.py` (créé, rendu hors ligne)

Angular :

- `frontend/src/app/app.config.ts` (activation des dialogues Nebular)
- `frontend/src/app/features/auth/fastapi-professional-auth.service.ts`
- `frontend/src/app/features/auth/professional-auth.service.ts`
- `frontend/src/app/features/auth/local-auth.spec.ts`
- `frontend/src/app/features/predictions/models/r102-tracking.model.ts`
- `frontend/src/app/features/predictions/models/r102-tracking.fixture.ts`
- `frontend/src/app/features/predictions/models/r102-tracking.model.spec.ts`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.ts`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.html`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.scss`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.spec.ts`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-decision-dialog.component.ts` (créé)
- `frontend/src/app/features/predictions/components/p101-analysis/r102-decision-dialog.component.html` (créé)
- `frontend/src/app/features/predictions/components/p101-analysis/r102-decision-dialog.component.scss` (créé)
- `frontend/src/app/features/predictions/components/p101-analysis/r102-decision-dialog.component.spec.ts` (créé)

Tests backend et rapport :

- `tests/p101_integration/test_r102_tracking.py`
- `tests/p101_integration/test_r102_decisions.py` (créé)
- `tests/b2b_runtime/test_r102_tracking_routes.py`
- `docs/r102-3-b-decisions.md` (créé)

## Qualification ciblée exécutée

Backend : **113 tests réussis**, sans PostgreSQL DEV, avec :

```text
tests/p101_integration/test_r102_decisions.py
tests/p101_integration/test_r102_tracking.py
tests/b2b_runtime/test_r102_tracking_routes.py
tests/b2b_runtime/test_platform_routing.py
tests/p101_integration/test_r102_history.py
```

Ils couvrent les deux décisions depuis les deux origines, la justification,
les limites Unicode, le responsable conservé et l'acteur distinct, les terminaux,
les versions obsolètes, les annulations après échec d'événement/commit/arbitrage,
les droits, les périmètres et la préservation des instantanés. Les tests
structurels contrôlent le rendu SQL et les routes complètes existantes.
Les conflits et transactions utilisent le harnais hors ligne ; ils ne qualifient
pas les nouvelles transitions en concurrence PostgreSQL réelle.

Angular : **113 tests distincts réussis** : 81 tests de `local-auth.spec.ts` et
`r102-tracking.model.spec.ts`, puis 32 tests de `r102-tracking.component.spec.ts`,
`r102-decision-dialog.component.spec.ts` et `r102-history.component.spec.ts`.
Un premier passage a révélé un appel de fonction invalide depuis le template ;
le composant expose désormais une méthode dédiée, et les trois suites affectées
ont été réexécutées avec succès. Le test de dialogue ouvre et annule réellement
l'overlay Nebular dans le layout Angular. Aucune recette visuelle réelle n'est
revendiquée par ces tests DOM.

## Build candidat et préservation de DEV

Un seul build candidat a été exécuté avec succès après les tests, avec :

```text
npm run build -- --configuration=local-auth --output-path=dist/r102-3-b-candidate
```

Le résultat contient **74 fichiers** dans
`frontend/dist/r102-3-b-candidate/browser`. Les empreintes SHA-256 de ces fichiers
et de **430 fichiers sources, assets et configurations** sont consignées dans
`frontend/dist/r102-3-b-evidence.json`, ignoré par Git. Le CSS global produit est
identique au CSS servi `styles-SV2OJJ45.css`.

Le dossier servi `frontend/dist/industrial-predict-ui-local-auth/browser` est
inchangé : les empreintes des 74 fichiers du manifeste de publication R102.3-A-UI
correspondent toujours. Une vérification HTTPS avec la CA publique existante
retourne 200 pour `/health`, `/connexion`, `/api/v1/auth/local/readiness`,
`/api/v1/platform/readiness` et le CSS global ; index précédent
`main-VTHNKPTH.js` et contenu CSS confirmés. Le processus backend reste **28912**,
démarré le 5 décembre. Aucun paramètre TLS n'est modifié ; ce contrôle ne constitue
pas une qualification de révocation stricte Schannel ni un parcours authentifié.
Les logs et artefacts sous `frontend/dist` sont ignorés par Git.

Contrôles de livraison : 17 fichiers modifiés et 9 nouveaux, uniquement ceux
énumérés ci-dessus. `git diff --check` et la vérification d'espacement des nouveaux
fichiers réussissent ; aucun build, sauvegarde, clé privée ou fichier temporaire
n'entre dans les fichiers de livraison. HEAD reste la base indiquée, sans commit.

## Plan initial d'activation et limites avant qualification

Les contraintes/triggers, verrous, libération et arbitrages concurrents des
nouvelles décisions restent à qualifier sur PostgreSQL réel, avec un premier
gagnant effectivement commité et un seul événement de décision. L'atomicité
réelle du writer et ses privilèges de colonnes doivent également être vérifiés.
Ni la compilation ni les tests simulés ne remplacent ces preuves.

L'activation nécessitait une mission autorisant précisément :

1. Une sauvegarde fraîche adaptée à l'état DEV, ses contrôles d'exploitabilité et
   une procédure de retour arrière sûre, tenant compte de la rétention des décisions.
2. La vérification des révisions actives, puis uniquement `r102_0003_decisions`,
   sans réappliquer les migrations ADMIN, RBAC ou R102 précédentes.
3. La qualification PostgreSQL ciblée des nouvelles transitions, terminaux,
   justifications, droits et périmètres, immuabilité et concurrence réelle, avec
   des données synthétiques dédiées ; ne pas décider à la place de l'utilisateur sur #1.
4. Après succès, l'activation du backend et la publication du candidat dont les
   sources/empreintes auront été revérifiées, avec sauvegarde du build précédent.
5. Les contrôles HTTPS/endpoints, puis la recette humaine authentifiée et visuelle
   des décisions, lecture seule, annulation, historique, conflits et responsive.

Les limitations antérieures restent inchangées : restauration effective des
sauvegardes non testée, Schannel, anciens tests SQLite hors périmètre, présentation
structurée des preuves P101/provenance et simplification du démarrage/arrêt DEV
reportées. Aucun de ces chantiers n'est ouvert ici.

## Activation et qualification DEV — 7 décembre 2026

L'utilisateur autorise la sauvegarde fraîche, la seule migration 0003, la
qualification PostgreSQL ciblée, le redémarrage du backend et la publication du
candidat existant. Aucun code fonctionnel, style ou contrat n'est modifié pendant
cette activation. Les 430 empreintes de sources/assets/configurations et les
74 fichiers du candidat correspondent toujours aux preuves de développement.

### Sauvegarde et retour arrière

Archive privée protégée avec le mécanisme DACL existant :
`D:/integration/industrial-predict/development/r102-3-b-20261207T110415Z-backup/before-r102-3-b.dump`.
SHA-256 : `d9452408e21023d3186194cfab7d82613b12d3545d697806801f6413d54f1cb3`.
Taille : **186899 octets**. Les **30 tables**, leurs entrées de schéma et de données
sont présentes au catalogue. La lecture intégrale par `pg_restore --file=NUL`
réussit. Le dump utilise un snapshot exporté REPEATABLE READ READ ONLY ; les
gardes existantes vérifient destination, cluster, rôle, révision et TLS PostgreSQL.
**Aucune restauration effective n'est testée.** Aucune nouvelle base ou conteneur.

Les sources validées de HEAD sont conservées sous `application-rollback/source`
dans ce répertoire privé. La factory du lanceur `application-rollback/serve-rollback.py`
a été préparée dans un processus séparé sans listener, avant la migration. Le
build précédent est sauvegardé sous `previous-browser`, avec toutes ses empreintes
vérifiées. Un retour applicatif consiste à arrêter le seul backend actif, lancer
cette factory avec les mêmes paramètres et republier le build sauvegardé.
Cette procédure n'a pas été exécutée.

Le retour à l'application A n'est pas une rétrogradation du schéma. Après une
décision terminale dans une entreprise cliente, A ne saurait pas présenter cet
état : ne pas revenir automatiquement à A. Le downgrade 0003 reste refusé. Une
restauration SQL pourrait perdre les actes postérieurs à la sauvegarde et exige
une décision humaine spécifique ; aucune restauration ou suppression n'est lancée.

### Migration effective et conservation

| Chaîne Alembic | Avant | Après |
| --- | --- | --- |
| principale AUTH/RBAC | rbac_042_permissions | rbac_042_permissions |
| plateforme | admin_0001 | admin_0001 |
| R102 | r102_0002_tracking | r102_0003_decisions |

Le rendu Alembic correspond au SQL de revue. Seule la révision 0003 est appliquée,
dans une transaction DDL bornée par les timeouts existants. Les **13 contraintes**
des deux tables de suivi/événements et les **5 triggers** des trois tables R102
sont inspectés après commit. La colonne nullable, les CHECK de transition et de
commentaire, les gardes d'immuabilité et la complétude différée sont présents.

Les empreintes de toutes les lignes préexistantes des instantanés, suivis et
événements sont conservées. Pour les événements anciens, la comparaison omet
uniquement le nouveau champ `comment` null ; toutes leurs anciennes colonnes
restent identiques. Les tables des entreprises/sites/équipements/capteurs/mesures,
appartenances, grants, versions de permissions et autorité/audit plateforme sont
également comparées avant/après et inchangées. Les seuls droits SQL ajoutés sont
ceux explicitement prévus dans la migration du writer, sans changement RBAC.

### Qualification PostgreSQL réelle : 16 contrôles réussis

Les neuf recommandations de qualification **1900003101 à 1900003109** sont
conservées dans l'entreprise synthétique dédiée préexistante **1900003001**,
sans appartenance ni délégation. Elles réutilisent ses onze mesures synthétiques
existantes, sans modifier ni créer de données industrielles. Les résultats sont
calculés par P101/R102 sur ces entrées déclarées, avec provenance distincte
`r102-3-b-pg-qualification-20261207-{id}`. Ce sont des fixtures de stockage
explicitement identifiées, et non des analyses HTTP ou des acquisitions physiques.

1. Création contrôlée des neuf fixtures, sans changement des mesures, appartenances
   ou permissions existantes.
2. CHECK du rejet obligatoire/canonique, maximum 500 points de code (dont 500 emojis
   acceptés et 501 refusés), unicité des événements, garde terminale et privilèges
   UPDATE limités à status/version. Les cas invalides sont annulés sous savepoints.
3. Même le propriétaire SQL ne peut changer le responsable, supprimer le suivi,
   modifier/supprimer un instantané ou un événement : triggers effectivement exécutés.
4. Un commit réel de suivi initial sans événement est refusé ; connexion indépendante
   confirmant l'absence de suivi et d'événement.
5. Comparaison de la normalisation et du comptage entre le vrai helper TypeScript
   chargé par transpilation en mémoire, Python et PostgreSQL : null, espaces Unicode
   dont FEFF/NEL, retours de ligne, limites et emojis cohérents.
6. Échec d'insertion de l'événement et commit différé sans nouvel événement : état,
   responsable et événement initial inchangés après rollback réel de l'UPDATE.
7. CONFIRM_ACTION depuis PENDING : commit, version 1 et responsable égal au décideur.
8. CONFIRM_ACTION depuis UNDER_REVIEW : commit, version 2, responsable/date initiaux
   et premier événement conservés ; décideur distinct.
9. REJECT depuis PENDING : justification normalisée, commit et responsable attribué.
10. REJECT depuis UNDER_REVIEW : justification, commit, acteur distinct, propriétaire
    initial conservé. Dans ces quatre cas, relecture durable, versions obsolètes et
    toutes les transitions ultérieures depuis le terminal sont vérifiées/refusées.
11. Refus de périmètre entreprise/recommandation étrangère par le service réel et
    refus du port d'admission de fixture, sans modification des permissions réelles.
12. Concurrence confirmation/rejet depuis PENDING.
13. Concurrence rejet/rejet depuis PENDING.
14. Concurrence confirmation/rejet depuis UNDER_REVIEW.
15. Concurrence confirmation/confirmation depuis UNDER_REVIEW.
16. Comparaison finale de toutes les données et permissions protégées, #1 inchangée
    et verrou de mesure à nouveau disponible (SELECT FOR UPDATE NOWAIT puis rollback,
    sans UPDATE de la mesure).

| Fixture concurrente | Origine | Gagnant | Second refusé | État/version final |
| --- | --- | --- | --- | --- |
| 1900003106 | PENDING | CONFIRM_ACTION | REJECT | ACTION_REQUIRED / 1 |
| 1900003107 | PENDING | REJECT | REJECT | REJECTED / 1 |
| 1900003108 | UNDER_REVIEW | CONFIRM_ACTION | REJECT | ACTION_REQUIRED / 2 |
| 1900003109 | UNDER_REVIEW | CONFIRM_ACTION | CONFIRM_ACTION | ACTION_REQUIRED / 2 |

Pour chacun des quatre scénarios, l'attente du second PID sur `pg_locks` derrière
le premier non commité est observée. Le premier est ensuite libéré et **commite
réellement**, puis le second reçoit le conflit métier. Une connexion indépendante
vérifie état, version, un seul nouvel événement de décision et absence de verrous
restants des deux connexions. Les transactions utilisent le writer applicatif réel
et `Session.join_transaction_mode=control_fully`.

**Limite d'admission :** le harnais de service fournit une identité/admission
fixée aux fixtures, avec acteurs SQL 1 et 4. Il ne prétend pas que ces comptes
possèdent de véritables droits industriels sur l'entreprise de qualification,
et n'émet aucun token/session. Les permissions réelles et l'authentification HTTP
restent celles du runtime strict ; aucun HTTP authentifié n'est exécuté ici.
Les 113 tests backend et 113 tests Angular de développement ne sont pas relancés.

Deux interruptions du harnais ont été corrigées sans modification du produit :
lecture de la sortie Node explicitement en UTF-8 pour les emojis, puis restauration
de la variable d'identifiant dans le script de reprise. Les contrôles réussis et
fixtures existantes n'ont pas été recréés ; les contrôles restants passent.

### Backend, publication et HTTPS

La nouvelle factory est préparée sans listener avant la bascule. Le seul backend
28912 est ensuite arrêté et remplacé via le mécanisme de lancement existant par
le listener **20164** (lanceur 15028), sur **127.0.0.1:4443**. Le lanceur privé
`serve-r102-3-b.py` utilise les mêmes options, configuration, factory et TLS que le
précédent ; aucun deuxième serveur permanent ni configuration serveur nouvelle.

Le candidat existant est publié dans le répertoire servi habituel, assets avant
remplacement atomique de l'index. Les anciens chunks sont conservés pour les pages
déjà ouvertes. **Aucun rebuild.** Les **74 fichiers du candidat** sont relus en
HTTPS et correspondent par SHA-256 ; types CSS/JavaScript contrôlés. L'index sert
**main-TMYTICOD.js** ; le CSS global reste **styles-SV2OJJ45.css**.

| Contrôle HTTPS | Résultat |
| --- | --- |
| /health | 200 |
| /connexion, /administration/connexion, /predictions | 200 |
| /api/v1/auth/local/readiness | 200 |
| /api/v1/platform/readiness | 200 |
| /api/v1/auth/me | 401 sans session |
| /api/v1/platform/profile et /platform/companies?page=1 | 401 sans session |
| /api/v1/professional/users/1/permissions | 401 sans session |
| GET détail et suivi de #1, équipement 4 | 401 sans session |
| POST P101 valide sans session | 401 |
| POST CONFIRM_ACTION valide sans session sur le suivi de #1 | 401, aucune mutation |

Une première sonde ADMIN envoyait à tort X-Company-ID et a reçu 403 conformément
à l'isolation plateforme. La sonde a été corrigée pour respecter ce contrat,
sans modification du serveur ; les contrôles finaux ci-dessus passent.

Les empreintes de configuration et des fichiers TLS restent identiques. HTTPS
est vérifié avec la CA publique existante, sans option d'ignorance des certificats.
Cela ne lève pas la limitation antérieure de révocation stricte Schannel.

### État de #1 et recette humaine

Après migration, qualification, redémarrage et publication : **#1 UNDER_REVIEW**,
responsable **utilisateur 1**, version **1**, un seul événement initial ; date
inchangée **2026-12-05 18:14:56.972440 UTC**. Instantané et ancien événement préservés.
Aucune décision sur #1 n'est exécutée par l'agent.

Confirmation à effectuer par l'utilisateur :

1. Ouvrir `https://127.0.0.1:4443/connexion`, se connecter avec le compte professionnel
   utilisateur 1, puis ouvrir `/predictions` et sélectionner entreprise 2, site 3,
   équipement 4.
2. Dans « Historique des recommandations », ouvrir **#1**. Vérifier le suivi
   UNDER_REVIEW, responsable 1 et un événement avant toute action.
3. Cliquer « Confirmer l'action », examiner le dialogue, saisir éventuellement un
   commentaire, puis confirmer seulement si cette décision est souhaitée.
4. Attendre le succès serveur ; vérifier ACTION_REQUIRED, responsable/date initiaux
   conservés, deux événements et commentaire dans la timeline. Recharger et vérifier
   la persistance et l'absence de boutons de modification. La version attendue côté
   contrat est 2 ; elle reste masquée dans l'affichage principal.

**Recette de rejet : seconde recommandation accessible non disponible.** La lecture
SQL en entreprise 2 ne trouve que #1. Les fixtures 1900003101–1900003109 sont
volontairement inaccessibles aux comptes clients et ne constituent pas un second
scénario Angular. Aucun élargissement des droits n'est effectué.

Pour générer normalement un second scénario depuis Angular, il faudrait disposer
d'une **autre cible synthétique avec provenance acceptée et dix références valides** :
la sélectionner dans P101, lancer l'analyse, puis utiliser « Enregistrer la
recommandation » si le résultat est éligible. Ouvrir ensuite son nouvel identifiant
dans l'historique, cliquer « Rejeter », vérifier qu'une justification vide est
refusée, annuler une première fois, puis saisir le motif et confirmer le rejet.
Le résultat attendu est REJECTED, un événement de décision supplémentaire, état
persistant au rechargement et aucune action de modification.

**Avec le vérificateur DEV actuellement épinglé, cette génération n'est pas
réalisable sur les seules données présentes.** Il accepte uniquement la recette
équipement 4/capteur 5 et la fenêtre de onze mesures dont la cible est #29.
Réenregistrer cette même analyse retrouve #1 par déduplication ; changer seulement
la date d'observation ne crée pas un autre cas métier. Préparer une autre source
synthétique admissible nécessitera une autorisation distincte hors de cette
activation. Ne pas réinitialiser, dupliquer artificiellement ou rejeter #1 pour
contourner ce manque ; la confirmation de #1 est terminale.

### Arrêt et preuves

Activation technique réussie. La recette humaine fonctionnelle et visuelle reste
attendue ; celle du rejet est limitée par l'absence du second cas admissible décrit
ci-dessus. Les limites historiques restent inchangées, notamment restauration
effective, Schannel et anciens tests SQLite hors périmètre.

Preuves assainies et harnais de qualification sous
`frontend/dist/r102-3-b-activation/`, ignorés par Git : preflight, référence de
sauvegarde, migration, contrôles PostgreSQL, plan applicatif et état final. Les
sauvegardes privées, builds et scripts temporaires ne sont pas livrés dans Git.
Branche `codex/r102-3-b`, HEAD inchangé `97de87be30b4079c98b582ed95c60cb5ff036290` ;
aucun commit, merge ou push. Le worktree ADMIN n'est pas modifié.

## Recette humaine et préparation du second cas

L'utilisateur confirme ensuite le rejet réel de #1 depuis Angular : REJECTED,
responsable initial 1, deux événements et justification enregistrée ; styling
validé. Le contrôle PostgreSQL READ ONLY de la mission suivante confirme REJECTED,
version 2, responsable 1 et deux événements. L'agent n'effectue aucune mutation
sur cette recommandation désormais terminale.

Un [plan de second cas synthétique](r102-3-b-second-case.md) est préparé pour la
recette de confirmation, sans écriture SQL ni modification du serveur actif.
Il identifie la nécessité d'une autorisation distincte pour importer onze mesures,
basculer le manifeste de provenance épinglé et redémarrer le seul backend. Le
parcours initial de confirmation sur #1 décrit dans le rapport d'activation est
historique et ne doit plus être exécuté : #1 reste définitivement REJECTED.

## R102.3-B-IDENTITY — Identités d'affichage et activation DEV

Mission du 7 décembre 2026, sur la même branche `codex/r102-3-b`, sans commit.
Les libellés du responsable et de tous les acteurs de la timeline sont désormais
résolus côté serveur, sans modifier les identifiants historiques ni les données
enregistrées. Le design et les transitions métier sont conservés.

### Sources et contrat minimal

Le modèle `LocalUserRecord` contient seulement l'identifiant et l'état du compte :
aucun prénom, nom ou nom complet n'est actuellement stocké. Le profil professionnel
ne fournit pas de nom utilisable et ne résoudrait que l'utilisateur connecté.
Les sujets d'identité externe et les invitations ne sont pas des sources fiables
pour déduire une adresse ou un nom ; ils ne sont pas utilisés.

L'adresse locale existante est lue dans `LocalCredentialRecord.email`, sans
sélectionner password_hash, credential_id ou d'autre information d'authentification.
Le helper de libellé normalise les valeurs vides et privilégie prénom+nom lorsqu'ils
sont tous deux disponibles, puis nom complet, puis e-mail ; son appel actuel ne
reçoit que l'e-mail, seule donnée existante. Aucun nom n'est inventé, aucune colonne
n'est créée et aucune information n'est déduite de l'adresse.

GET/POST du suivi conservent leurs champs et ajoutent, uniquement lorsque des
libellés sont disponibles, une projection facultative :

```json
{
  "identities": [
    { "user_id": 17, "label": "person@example.test" }
  ]
}
```

Cet exemple est contractuel, sans données personnelles DEV. Le serveur transmet
un seul libellé par utilisateur ; l'e-mail n'est pas fourni séparément d'un nom.
`owner_user_id` et `actor_user_id` restent inchangés et définissent l'identité
historique. Les libellés sont des **informations actuelles d'affichage**, sans
valeur d'instantané historique. Le tableau est omis s'il est vide ; les anciens
événements et réponses sans ce champ restent compatibles.

### Confidentialité, périmètre et requêtes

La résolution intervient seulement après l'autorisation R102 et la vérification
du périmètre équipement/entreprise existantes. Elle est bornée à l'union du
responsable et des acteurs de ce suivi, en **une seule requête SQL**, sans N+1.
La requête joint les appartenances de l'entreprise consultée, exige une appartenance
active et un compte actif, puis ne sélectionne que l'identifiant et l'e-mail local.
Un acteur sans adresse locale, inactif, suspendu, parti de l'entreprise ou
extérieur au périmètre n'obtient aucun libellé ; son identifiant est conservé.

Aucun endpoint d'annuaire ni permission générale `memberships:manage` n'est requis
ou ajouté. Les permissions de lecture/écriture R102 restent identiques. Un compte
plateforme sans appartenance cliente ne voit pas son identité exposée via cette
projection, même si son ID est demandé au helper de résolution.

Les schémas backend et validateurs Angular refusent les IDs de projection étrangers
aux participants, doublons, champs supplémentaires, libellés vides, caractères de
contrôle et libellés de plus de 254 points de code. Une identité absente produit
`Utilisateur nºX`, pas une identité prise dans un autre contexte. Une panne SQL
reste une erreur de service, sans faux succès ni identité inventée.

### Angular et styles locaux

Le bloc Responsable et tous les événements (prise en charge, confirmation, rejet)
utilisent le libellé associé à leur ID dans la réponse du suivi. Ils ne dépendent
plus du nom du profil connecté. Aucun nouvel appel HTTP pour résoudre un acteur.
Les noms/e-mails longs se répartissent sur plusieurs lignes ; l'icône ne rétrécit
pas. Typographie, badges, blocs et timeline restent ceux validés ; aucune feuille
globale, bibliothèque ou interface métier supplémentaire.

### Fichiers de cette mission

- `backend/app/schemas/r102_tracking.py` : projection et cohérence des participants.
- `backend/app/services/r102_tracking.py` : résolution groupée et filtrée.
- `tests/p101_integration/test_r102_tracking.py` : adaptation du double de requête.
- `tests/p101_integration/test_r102_tracking_identity.py` : nouveaux tests ciblés.
- `frontend/src/app/features/predictions/models/r102-tracking.model.ts`
- `frontend/src/app/features/predictions/models/r102-tracking.model.spec.ts`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.ts`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.html`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.scss`
- `frontend/src/app/features/predictions/components/p101-analysis/r102-tracking.component.spec.ts`
- Le présent rapport.

Les modifications R102.3-B antérieures non committées sont conservées. Aucune
migration, modification de modèle persistant ou de règle RBAC nécessaire.

### Tests ciblés et qualification

Backend : **83 cas distincts réussis**. Premier passage réussi de 82 tests dans
les quatre fichiers `test_r102_tracking_identity.py`, `test_r102_tracking.py`,
`test_r102_decisions.py` et `test_r102_tracking_routes.py`. Après précision du cas
prénom seul/nom complet disponible, les 12 tests d'identité sont rejoués avec
succès (11 déjà comptés, un nouveau). Les autres sources testées restent inchangées.
Le premier lancement dans le sandbox avait bloqué ; seul son processus pytest a
été arrêté, puis le même périmètre a réussi hors sandbox. Aucun test global.

Les tests couvrent la priorité des libellés, valeurs vides, plusieurs acteurs,
acteur distinct du responsable, cohérence du contrat, refus des champs sensibles,
états/permissions/périmètres R102 existants. Un test SQL unitaire en SQLite mémoire
exécute la vraie requête avec des comptes dans deux entreprises, membres inactifs,
compte suspendu et adresse absente, puis vérifie sa projection et le nombre de
requêtes. Il est indépendant des treize anciens tests d'intégration SQLite, non relancés.

Angular : **123 tests réussis** dans les suites ciblées `local-auth.spec.ts`,
`r102-tracking.model.spec.ts`, `r102-tracking.component.spec.ts`,
`r102-decision-dialog.component.spec.ts`, `r102-history.component.spec.ts`.
Nom et adresse autorisés, fallback, profil connecté différent, plusieurs acteurs,
libellé long, validateurs stricts, anciens contrats, statuts et timeline sont couverts.

Qualification PostgreSQL DEV strictement **READ ONLY** : la vraie projection des
suivis #1 et #4 résout l'utilisateur 1 ; la requête sur les participants {1,4}
en entreprise 2 ne retourne pas le compte plateforme 4 sans appartenance. Aucune
mutation ni session d'authentification n'est créée. Cela ne constitue pas une
recette HTTP authentifiée ou une validation visuelle.

### Build, retour arrière et publication DEV

Un seul build réussi :
`npm run build -- --configuration=local-auth --output-path=dist/r102-identity-candidate`.
Les 74 fichiers du candidat `frontend/dist/r102-identity-candidate/browser` sont
publiés et relus en HTTPS avec comparaison SHA-256 et types CSS/JavaScript.
L'index servi référence **main-K476ACL4.js** ; le CSS global reste
**styles-SV2OJJ45.css**.

Avant publication, le build précédent est copié sous
`D:/integration/industrial-predict/development/r102-identity-20261207T145026Z/previous-browser`.
Une copie des sources précédant uniquement les changements d'identité, accompagnée
des contrats de schéma lus par les gardes, et `serve-rollback.py` sont conservés
dans ce même répertoire privé protégé. Les factories précédente et nouvelle sont
préparées avec succès sans listener. La première copie de retour arrière omettait
ces fichiers de contrat : elle a été complétée avant toute bascule, sans modifier
les gardes. Aucun retour arrière n'est exécuté.

Le nouveau client accepte l'ancien contrat ; ses assets sont copiés avant
remplacement atomique de l'index, puis seul le backend 20280 est redémarré. Le
listener final unique est **29560**, lanceur **34564**, sur 127.0.0.1:4443.
Il réutilise exactement le lanceur du second cas, son manifeste P101, la configuration
et les certificats existants. Journal stderr vide au contrôle final.

Résultats HTTPS : `/health`, les readiness professionnelle et plateforme, les deux
pages de connexion et `/predictions` retournent **200**. Les GET de suivi #1 et #4
sans session retournent **401**. Les 74 ressources correspondent au candidat.
L'affichage authentifié de l'identité depuis Angular reste à confirmer par l'utilisateur.

Les empreintes des tables métier, mesures, recommandations, suivis, événements,
appartenances, permissions et audit plateforme sont identiques avant/après :

| Recommandation | État conservé | Responsable | Version | Événements |
| --- | --- | ---: | ---: | ---: |
| #1 | REJECTED | 1 | 2 | 2 |
| #4 | ACTION_REQUIRED | 1 | 1 | 1 |

Instantanés et justifications complets préservés. Aucun accès SQL en écriture,
changement de mesure, permission, schéma, manifeste P101, configuration ou TLS.
Les empreintes de ces derniers sont également vérifiées. Aucun nouveau conteneur,
environnement, bootstrap, R102.4, commit, merge ou push.

Retour arrière applicatif : vérifier le listener courant, arrêter uniquement le
backend, relancer `serve-rollback.py` avec le même Python et les mêmes paramètres,
puis republier le build précédent sauvegardé et contrôler santé/readiness/HTTPS.
Aucune opération PostgreSQL, modification du manifeste ou restauration SQL nécessaire.
Les preuves assainies restent sous `frontend/dist/r102-identity-activation/`, ignorées
par Git ; aucune donnée personnelle résolue n'est reprise dans ce rapport.

### Recette humaine attendue et limites

Se reconnecter dans le parcours professionnel, ouvrir `/predictions`, entreprise 2 /
site 3 / équipement 4, puis consulter successivement les détails #1 et #4. Vérifier
que Responsable et chaque événement affichent l'adresse autorisée de l'utilisateur 1,
avec statuts, compteur, dates et justification conservés. Recharger et contrôler
les libellés longs et les petits écrans, sans nouvelle décision métier.

Les noms ne peuvent pas être affichés tant qu'ils ne sont pas stockés dans le
modèle existant ; aucune migration n'est introduite pour cela. Un acteur ayant
perdu son appartenance active garde son ID technique. La recette visuelle reste
humaine ; aucun Computer Use. La mission s'arrête après cette activation DEV.

## USER-IDENTITY-01 — Généralisation après validation humaine

L'utilisateur confirme que l'e-mail autorisé est correctement affiché pour le
responsable et les acteurs de #4. Le diagnostic précédent d'incompatibilité
possible d'un onglet ancien ne justifie aucune suppression de validation ni
correction de données ; le parcours est déclaré fonctionnel par l'utilisateur.

La mission [USER-IDENTITY-01](user-identity-01.md) factorise la résolution et la
présentation, enrichit l'auteur R102.2 par une métadonnée courante `author_label`
hors de l'instantané, et harmonise les autres occurrences autorisées de l'application.
Les règles industrielles de confidentialité R102 restent actives ; les contextes
administratifs et le profil personnel ont leurs politiques propres. #1 et #4,
leurs instantanés et leurs événements restent inchangés. Le rapport lié consigne
les tests, les limites et la publication `main-LHQFLWZG.js`, sans commit.

## Consolidation finale — validations humaines acquises

L'utilisateur valide R102.3-B, R102.3-B-IDENTITY et USER-IDENTITY-01. Le rejet réel
de #1 et la confirmation réelle de #4 sont acquis, ainsi que le styling et les
identités autorisées. L'incident de chargement est résolu après actualisation du
navigateur ; aucune correction supplémentaire de code n'a été nécessaire.

État validé à conserver : #1 REJECTED/version 2/responsable 1/deux événements ;
#4 ACTION_REQUIRED/version 1/responsable 1/un événement. #4 est candidate à R102.4,
qui n'est pas commencé. Aucun nouvel acte métier n'est réalisé pour consolider.

L'utilisateur confirme également les neuf contrôles USER-IDENTITY-01, dont les
deux recommandations et la console Chrome sans nouvelle erreur. Les résultats
113/113, 83/123 et 205/234 restent attachés à leurs missions respectives, sans
addition trompeuse de cas susceptibles de se recouper. Les seize contrôles et
quatre scénarios de concurrence sont PostgreSQL réels ; admission des harnais
simulée, concurrence HTTP authentifiée non qualifiée.

Cette consolidation est limitée aux rapports, à la qualification ciblée des
douze anciennes attentes de routage et à Git. Aucun code ou style validé, donnée,
permission, manifeste, certificat, service ou build n'est changé. Les détails de
la comparaison des douze attentes sont dans [USER-IDENTITY-01](user-identity-01.md).
Les autres réserves restent celles des rapports, notamment restauration effective,
Schannel, anciens tests SQLite, manifeste unique, preuves/provenance et démarrage DEV.
