# Industrial Predict AI - Project Status

## SKILLS-01 — clôture validée par Matar NDIAYE

Phase 18 : création validée des trois Skills Codex propres au projet,
issus de main `c8fb1c07e8f447e2538ebb2f231c17d21b0ceb72`, sur `codex/skills-01`.
Le périmètre de développement contient exclusivement :

- [industrial-dev](../.agents/skills/industrial-dev/SKILL.md) : développement ciblé Angular/FastAPI/PostgreSQL et réutilisation des contrats et composants existants.
- [industrial-rbac](../.agents/skills/industrial-rbac/SKILL.md) : permissions effectives, isolation interentreprises et navigation autorisée, avec protections frontend/backend.
- [industrial-qa](../.agents/skills/industrial-qa/SKILL.md) : validation ciblée, publication DEV nécessaire et autorisée, préparation de recette humaine et distinction des preuves.

Vérifications acquises à la création : trois fichiers conformes au validateur
Skill Creator ; liens internes valides ; découverte effective par Codex depuis
la racine, backend et frontend, avec portée repo, enabled=true et aucune erreur.
La revue finale confirme la cohérence avec AGENTS.md et les restrictions existantes.
Ces résultats portent sur les Skills, sans qualification métier supplémentaire.

Consolidation autorisée en deux commits distincts : les trois SKILL.md, puis
la documentation et la clôture dans la roadmap et le statut uniquement.
Main exclusivement par `--ff-only`, publication GitHub sans force-push,
branche `codex/skills-01` conservée localement et à distance, références comparées.
Aucun test applicatif, build, audit, redémarrage, déploiement ou accès PostgreSQL.
AGENTS.md, fonctionnalités métier, ADMIN et DEV sans modification ni intervention.
Les restrictions Measurements et l'absence de purge automatique restent inchangées.

Toutes les réserves historiques sont maintenues : X01–X09 PARTIELLE,
qualifications ML, industrielles et opérationnelles, conservation des refus à
valider, limite de journalisation en cas de panne du stockage, M12/restauration,
sécurité/performance, accessibilité et budgets CSS. Aucun GO global déduit.

### Prochaine mission prioritaire — M12, non commencée

**M12 — Restauration effective** devient la prochaine priorité sur instruction
de Matar NDIAYE. Son exécution nécessite une autorisation de mission distincte ;
aucune sauvegarde, restauration ou préparation opérationnelle M12 n'est engagée
par SKILLS-01. Le cadrage du premier pilote précédemment proposé reste au backlog ;
cette priorité M12 remplace l'ordre proposé dans les sections antérieures.


## ING-REFUS-01 et FIX-01 — clôture officielle sur les périmètres testés

Matar NDIAYE valide définitivement ING-REFUS-01 et les treize corrections FIX-01.
Preuves humaines : tableau/motifs/filtres, réinitialisation, diagnostic structuré
et libellés français, persistance après rechargement, historique A/B isolé
(**A : 1 refus, B : 2**), Import CSV par défaut pour l’administrateur B habilité,
CSV masqué pour Lecture seule B avec Refus accessible, masquage conservé après
F5 et menu Acquisition masqué pour Sans accès métier. Le refus quality manquante
et la concordance de la référence restent acquis de la recette initiale.

**Non vérifiés humainement** : refus API, refus de confirmation CSV, accès directs
interentreprises, contenu Source interentreprises et informations techniques dépliées.
Aucune validation d’autres profils ou parcours n’est inférée des tests automatisés.

Résultats de livraison historiques conservés séparément : **ING-REFUS-01 : 87 tests
Python et 96 tests Angular ; FIX-01 : 78 tests Angular ciblés**. Aucun cumul artificiel,
aucun nouveau test/build/audit. Consolidation autorisée en trois commits distincts
backend/migration/tests, frontend/FIX-01/tests et documentation/clôture ; main
exclusivement par `--ff-only`, GitHub sans force-push, branche conservée des deux côtés.
[Bilan ING-REFUS-01](ing-refus-01.md) et [bilan FIX-01](ing-refus-01-fix-01.md).

Bundle **main-A6TMULCF.js** conservé par empreinte locale. Aucun redémarrage,
déploiement ou appel PostgreSQL pendant cette consolidation. Trois refus, huit
comptes, 17 capteurs, 153 mesures, données métier et ADMIN sans intervention.
Écritures directes Measurements interdites, aucun nouveau droit ni purge automatique.
Toutes les réserves historiques restent maintenues, notamment **X01–X09 PARTIELLE**,
ML, conservation des refus à valider, panne du stockage, M12/restauration,
qualifications industrielles/opérationnelles, sécurité/performance et budgets CSS.
Aucun GO global MVP, industriel ou commercial.

### Prochaine mission prioritaire proposée — à autoriser, non commencée

**Cadrage documentaire du premier pilote borné et plan de levée des réserves MVP**,
conformément à la priorité conservée de la qualification X01–X09. Inclure politique
de conservation des refus, restauration M12, source/interface réelle, horloges/unités,
volumes/reprise, responsabilités/habilitations et preuves attendues. ING-01.3 demeure
conditionné aux besoins réels du pilote. Aucun développement de cette mission commencé.
Les attentes de validation des livraisons ci-dessous sont historiques et remplacées
uniquement sur les périmètres humains expressément clos ci-dessus.


## Historique ING-REFUS-01-FIX-01 — livraison avant clôture

Recette humaine initiale acquise sur les seuls scénarios déclarés par Matar NDIAYE :
quality manquante, référence durable/F5, filtres, lecture seule, masquage Sans accès
et isolation de l’historique A/B (un refus A, deux B). Accès directs, refus API,
refus de confirmation CSV et contenu Source interentreprises non confirmés humainement.
Treize corrections Angular, sans modification backend ou migration ; aucune
permission nouvelle. [Bilan et recette limitée](ing-refus-01-fix-01.md).
78 tests Angular ciblés et build local-auth réussis. Bundle `main-A6TMULCF.js`,
97 contrôles HTTPS d’empreinte conformes. Trois refus inchangés (A : 1, B : 2),
29 tables, 17 capteurs/153 mesures, comptes, habilitations et ADMIN préservés.
PID FastAPI 20204 conservé sans redémarrage ; trois health/readiness HTTP 200.
Validation définitive attendue avant tout commit, merge ou push ; toutes les
réserves historiques, dont X01–X09 PARTIELLE et qualifications ML, sont maintenues.


## Historique ING-REFUS-01 — livraison avant clôture

Sur `codex/ing-refus-01`, base main `daa79c0b48d96d9be32e5bedcd995a1526093760`.
Journal des refus API/aperçu CSV/confirmation CSV, consultation professionnelle
paginée et onglet intégré au module Acquisition. Permissions effectives et
isolation entreprise, aucune permission de compte ajoutée, aucune purge automatique.
[Bilan, sécurité, tests et procédure de recette](ing-refus-01.md).
87 tests Python distincts, 96 tests Angular et build local-auth réussis ; huit
comptes vérifiés par HTTPS, deux refus CSV persistés sans import. Empreintes de
29 tables inchangées, 17 capteurs/153 mesures et ADMIN préservés. Bundle
`main-XXD6AT3H.js`, trois health/readiness HTTP 200, 96 fichiers JS/CSS vérifiés.
Recette humaine attendue ; aucun commit, merge ou push avant validation.
Toutes les réserves historiques restent maintenues, dont X01–X09 PARTIELLE,
qualifications ML et interdiction des écritures directes Measurements.


## DEV-DATA-01 et FIX-01/FIX-02 — clôture officielle sur les périmètres testés

L’utilisateur accepte les deux entreprises opérationnelles et les huit comptes,
les écritures Capteurs des administrateurs habilités, les lecteurs en consultation
seule, les restrictions sans accès métier et l’isolation interentreprises. Le cycle
**R102 #8 / intervention #22** (création, affectation, démarrage, clôture), la
séparation affectation/exécution, les boutons Capteurs masqués, le menu dynamique
et le retour 403 vers Mes accès sont validés humainement sur les parcours testés.

Preuves automatisées conservées séparément : **224 tests Angular et 107 tests Python
réussis**, dont trois scénarios PostgreSQL isolés. Les refus d’exécution sur autrui
ne sont **pas démontrés humainement** ; la persistance de la clôture #22 après
rechargement n’est **pas déclarée vérifiée humainement**. Aucun scénario humain
supplémentaire n’est déduit des résultats automatisés.

Consolidation par périmètres backend/DEV/tests, frontend/correctifs, règles AGENTS.md
et documentation. Intégration main exclusivement `--ff-only`, publication sans
force-push, branche `codex/dev-data-01` conservée ; base initiale `ab412f6`.
Bundle **main-4B23ZCT3.js** conservé ; aucun test, build, audit ou redémarrage relancé,
aucune publication applicative ou opération PostgreSQL pendant la consolidation.
ADMIN, **17 capteurs, 153 mesures**, interventions **#14/#18/#22** et modifications
humaines préservés. Secrets, fichiers temporaires et artefacts hors Git.

AGENTS.md impose désormais le masquage des éléments non autorisés/non implémentés,
la lecture seule sans actions interdites, les permissions effectives et le contexte,
l’absence d’apparition transitoire, et le maintien des contrôles Angular/FastAPI.
Améliorations ergonomiques mineures consignées au bilan (libellés d’affectation/
réaffectation et présentation du responsable), différées sans développement.
[Bilan de clôture et distinction des preuves](dev-data-01.md).

Réserves intégralement maintenues : acquisition **PARTIELLE**, qualifications ML et
industrielles, M12, sécurité/performance, budgets CSS du build combiné et restrictions
Measurements. Aucun GO global MVP/production ni nouvelle mission engagé.
Les états de livraison ci-dessous sont historiques ; leurs attentes de recette ou
mentions de non-clôture sont remplacées uniquement sur le périmètre accepté.


## DEV-DATA-01 — recette initiale/FIX-01 validées ; FIX-02 à recetter

Mission Phase 17.2 sur `codex/dev-data-01`, base main `ab412f6`.
Les entreprises **1 INDUSTRIE DEMO A** et **2 INDUSTRIE DEMO B** ont été réutilisées.
Huit nouveaux comptes locaux couvrent reader, technician, company_admin et la
configuration reader sans permission. Administration plateforme séparée et
inchangée ; comptes, mots de passe et permissions préexistants conservés.

Peuplement synthétique réel, idempotent et non destructif du DEV quotidien :
quatre sites, quatre équipements, huit capteurs, 94 mesures, deux sources CSV_ONLY,
quatre recommandations R102, huit maintenances et leurs traces, six calculs
statistiques réels de recette alimentant les alertes/vues existantes.
Totaux globaux **17 capteurs et 153 mesures** ; les neuf capteurs et 59 mesures
initiaux, notamment #48, sont préservés par identifiants et empreintes.
[Bilan, matrice des comptes, quantités et recette](dev-data-01.md).

Quatre tests ciblés distincts réussis, dont le peuplement PostgreSQL isolé.
Huit connexions/restaurations HTTPS et leurs permissions vérifiées ; refus
interentreprises et d'écritures non autorisées, deux PATCH limités aux nouveaux
capteurs, deux aperçus CSV sans import. Seconde exécution réelle **unchanged,
new_writes=0**, en conservant les changements applicatifs légitimes. Mots de passe
distincts dans un fichier local protégé hors Git, aucun secret publié.

**FIX-01 validé humainement par l’utilisateur** : les octrois Sensors des
administrateurs A/B sont identiques et explicites. Une course de restauration/
sélection de l’entreprise déjà active invalidait la réponse de capacités ; corrigée
dans Angular sans ajout de permission. Huit comptes vérifiés, PATCH réel B confirmé,
saisie humaine A préservée ; 167 tests Angular ciblés et quatre tests Python de garde
réussis pour le correctif. Build local-auth réussi, bundle **main-SFCVEQZI.js** publié
et vérifié par HTTPS. ADMIN, les 17 capteurs, 153 mesures et le processus DEV sont
préservés ; aucune migration, nouveau droit SQL ou redémarrage. Le garde de bundle
du peuplement reconnaît les empreintes exactes initiales et corrigées ; contrôle
idempotent inchangé, zéro nouvelle écriture. Voir le bilan FIX-01 pour la recette.
La livraison initiale du seul peuplement avait conservé main-EZMLZW4E.js sans build.
Les essais pré-commit arrêtés n'ont laissé aucune insertion ; le mécanisme respecte
le contrat SQL installé et ses triggers, sans les modifier ni les désactiver.

**FIX-02 publié, recette humaine attendue.** La recette initiale des huit comptes,
des deux entreprises, des quatre profils et de l’isolation croisée est validée par
l’utilisateur. Maintenance : affectation préalable versionnée et tracée, permission
maintenance:assign explicitement octroyée aux seuls administrateurs DEV-DATA-01
(memberships 16/20), exécution limitée au responsable habilité. Aucun nouveau rôle
ni octroi implicite. Table/contraintes additives qualifiées, réaffectation fermée
après démarrage ; anciennes interventions et historiques préservés.
Boutons Sensors filtrés séparément par création/modification ; navigation sans
rubriques interdites ni apparition transitoire ; retour 403 vers Mes accès si le
Dashboard n’est pas autorisé. Parcours de vérification historiques conservés.
224 tests Angular et 107 tests Python distincts réussis, dont trois scénarios
PostgreSQL isolés ; huit comptes contrôlés par HTTPS après déploiement sans mutation
métier. Build local-auth réussi, bundle **main-4B23ZCT3.js** servi et vérifié ; un seul
redémarrage backend nécessaire, PostgreSQL resté actif. Empreintes métier conservées,
dont **17 capteurs, 153 mesures, interventions #14/#18** et modifications humaines ;
ADMIN inchangé. Contrôle idempotent unchanged/new_writes=0. Reconnexion nécessaire
pour les deux administrateurs après révocation liée au nouvel octroi. Voir le bilan
FIX-02 pour les preuves techniques et la courte recette humaine, encore attendue.

Aucune clôture officielle, aucun commit, merge ou push avant validation humaine.
Toutes les réserves historiques restent maintenues : READ_ONLY_WORKSPACE des
écritures directes Measurements, acquisition globale PARTIELLE, M12, sécurité/
performance opérationnelles, budgets CSS et qualifications ML/industrielles.
Les recettes P101 gelées ne sont pas élargies ; données synthétiques sans preuve
d'acquisition physique. Aucun GO global déduit de l'enrichissement.

La prochaine mission DEV-DATA-01 non commencée des sections historiques ci-dessous
est remplacée par cette livraison, uniquement sur son périmètre exécuté.

## B-MES-04 — clôture officielle du 29 décembre 2026

L'utilisateur valide la recette humaine du parcours CSV : conflit détecté,
importation du lot bloquée, aucune nouvelle mesure visible et **#48 intacte**.
B-MES-04 est officiellement clos sur le périmètre livré, avec ses limites.
[Bilan, distinction des preuves et réserves](b-mes-04-transactions.md).

La preuve humaine concerne uniquement l'acquisition CSV testée. Les contraintes,
transactions, rollback, verrous et acquittements du service historique Measurements
reposent sur les preuves automatisées PostgreSQL isolées antérieures
(164 tests hors ligne et 13 PostgreSQL, dont quatre régressions acquisition/accès).
Ni ces tests ni la recette CSV ne qualifient humainement les écritures directes
Measurements. Les contrôles techniques de publication sont également distingués.

Consolidation des neuf fichiers validés en deux commits cohérents : backend/tests,
documentation/clôture. Aucun fichier frontend modifié ni commit frontend artificiel.
Intégration main exclusivement par `--ff-only`, publication GitHub sans force-push,
branche `codex/b-mes-04` conservée et concordance des hashes main local/origin/main/
GitHub contrôlée après publication. Aucun test, build, audit, déploiement,
redémarrage ou opération PostgreSQL relancé pendant la consolidation.

DEV conserve **main-EZMLZW4E.js**, ADMIN, PostgreSQL, les neuf capteurs et les
59 mesures, dont #48. Écritures Sensors et protections multi-entreprises préservées.
Les écritures directes Measurements restent interdites (READ_ONLY_WORKSPACE).

Toutes les réserves historiques sont maintenues : absence de version optimiste
et de parcours de correction auditable, absence d'idempotence propre au service
historique, autres dettes Measurements, M12/restauration, sécurité opérationnelle,
performance/pagination concurrente, unité non historique, seed strict, accessibilité,
échec des budgets CSS du build combiné, observation de lecture HTTPS incomplète,
Q-MVP-03/Phase 14, X01–X09 PARTIELLE, ML, qualifications industrielles et
opérationnelles. Aucun GO global production ou MVP commercial déduit de la clôture.

### Prochaine mission décidée — DEV-DATA-01, non commencée

Enrichissement du DEV quotidien avec **deux entreprises opérationnelles, tous les
profils RBAC existants et des données métier cohérentes**, conformément à la
décision de l'utilisateur. Aucun développement, compte, rôle ou donnée créé pour
cette mission pendant la consolidation.

Les mentions de B-MES-04 non commencé ou de recette attendue dans les sections
historiques ci-dessous sont remplacées par cette clôture sur le périmètre validé ;
les résultats techniques antérieurs et les réserves restent conservés.

## B-MES-04 — transactions développées, recette humaine attendue

Mission du 29 décembre 2026 sur `codex/b-mes-04`, base main `e3e26e1`.
Le service historique Measurements centralise commit unique et rollback,
traduit les contraintes PostgreSQL et conflits en erreurs métier fixes, recharge
les lignes sous verrou et protège la chaîne industrielle. Aucun refresh après
commit ; résultat non confirmé explicite en cas d'acquittement incertain, sans
retry automatique. Principes B-SEN-03 réutilisés sans modifier Sensors.

164 tests backend hors ligne et 13 tests PostgreSQL ciblés réussis. Acquisition
API/CSV, atomicité, reçus et rejeux conservés, avec seulement quatre régressions
d'acquisition/accès pertinentes, sans rouvrir ING-01.1/01.2.
[Bilan, codes, limites et recette de conflit CSV](b-mes-04-transactions.md).

Frontend inchangé : diagnostics français existants réutilisés, fichier conservé
et confirmation bloquée après refus. Aucun test Angular ou build frontend inutile.
Backend publié dans le DEV quotidien, FastAPI PID 33200 et trois health/readiness
200 ; bundle **main-EZMLZW4E.js** inchangé et vérifié HTTPS/SHA-256.
Les neuf capteurs et 59 mesures, dont #48, sont inchangés par empreintes ; ADMIN,
PostgreSQL, lanceur et écritures Sensors préservés. Détails techniques au bilan.

Les écritures directes Measurements restent interdites. Aucune unicité nouvelle
sensor/timestamp ni migration ; l'idempotence qualifiée reste celle de
l'acquisition. Édition historique sans version client ni parcours de correction
auditable : limites maintenues, aucune ouverture de ces écritures déduite des tests.
Validation humaine B-MES-04 attendue avant tout commit, merge ou push.

DEV-DATA-01 non commencé. Toutes les réserves historiques restent maintenues :
M12/restauration, sécurité opérationnelle, performance, budgets CSS du build combiné
en échec, ML, qualifications industrielles/opérationnelles et absence de GO global.
La proposition B-MES-04 non commencée des sections historiques ci-dessous est
remplacée par cette livraison, sans clôture anticipée.

## B-MES-03 et FIX-01 — clôture officielle du 29 décembre 2026

L'utilisateur déclare B-MES-03 et FIX-01 définitivement validés humainement :
refus des valeurs nulles, vides et omises lorsqu'elles sont interdites,
enregistrement réel de **#48**, valeur zéro, qualité Manquante, persistance après
rechargement et diagnostic précis de colonne obligatoire absente. Clôture limitée
aux parcours testés et déclarés, distincte des résultats automatisés.
[Bilan, preuves déclarées et réserves](b-mes-03-null-omission.md).

Consolidation des 23 fichiers validés en trois commits distincts : backend/tests,
frontend/correctif, documentation/clôture. Intégration main exclusivement par
`--ff-only`, publication GitHub sans force-push et branche `codex/b-mes-03`
conservée. Concordance main local/origin/main/GitHub contrôlée après publication.
Aucun test, build, audit, déploiement, redémarrage ou opération PostgreSQL relancé
pour consolider.

DEV conserve **main-EZMLZW4E.js**, son index, ADMIN, PostgreSQL, les neuf capteurs
et les 59 mesures, dont #48. Aucun nettoyage ni retour aux données antérieures à la
recette. Les écritures Sensors validées, les habilitations et l'isolation
multi-entreprises sont préservées ; les écritures directes Measurements restent
interdites (READ_ONLY_WORKSPACE).

Toutes les réserves historiques restent maintenues : B-MES-04 et autres dettes
Measurements, DEV-DATA-01, M12/restauration, sécurité opérationnelle, performance
et pagination concurrente, unité non historique, seed strict, accessibilité,
échec des budgets CSS du build combiné, Q-MVP-03/Phase 14, X01–X09 PARTIELLE,
réserves ML, industrielles et opérationnelles. Aucun GO global production, pilote
industriel ou MVP commercial déduit de cette clôture.

### Prochaine priorité confirmée — B-MES-04, non commencée

Traduire les IntegrityError et assurer le rollback, traiter les conflits et la
concurrence, préciser doublons/idempotence et corrections auditables selon le
backlog Measurements. Aucune nouvelle contrainte UNIQUE sensor/timestamp sans
décision métier. Aucun développement B-MES-04 commencé pendant la consolidation.

Les mentions de recette B-MES-03/FIX-01 attendue dans les sections de livraison
ci-dessous sont historiques, remplacées par cette clôture sur le seul périmètre
validé. Les résultats de tests/build/publication antérieurs restent conservés.

## B-MES-03 — correctif UX des colonnes CSV, recette attendue

Retour humain du 29 décembre 2026 favorable sur les refus null/vides et sur
l'importation réelle de **#48**, valeur zéro, qualité Manquante. Ces validations
sont consignées au [bilan B-MES-03](b-mes-03-null-omission.md).
Le correctif UX reste à valider humainement ; aucune clôture anticipée.

Cause corrigée : la couche de session Angular supprimait le diagnostic CSV
déjà filtré par le transport. Elle conserve désormais uniquement sa projection
sûre dans le contexte courant. Le backend ajoute au code CSV_HEADERS_INVALID les
noms publics des colonnes obligatoires manquantes, sans refléter les en-têtes
inconnus ni les données du fichier. Message français singulier/pluriel pour les
cinq colonnes ; repli général si le diagnostic est inexploitable. Fichier conservé
et confirmation bloquée après refus, sans changement des règles ou permissions.

27 tests backend ciblés réussis (26 parseur et un HTTP PostgreSQL isolé), 107 tests
Angular dans quatre fichiers et build local-auth réussis. Republication DEV
vérifiée : **main-EZMLZW4E.js**, 95 modules JS HTTPS/SHA-256 et trois readiness/health
200. FastAPI seul redémarré ; neuf capteurs et 59 mesures, dont #48, inchangés par
empreintes, ADMIN, PostgreSQL et lanceur inchangés. Détails au bilan.
Aucun commit, merge ou push. ADMIN, PostgreSQL, les neuf capteurs et toutes les
mesures de recette, notamment #46/#47/#48, sont préservés. B-MES-04 et DEV-DATA-01
non commencés ; toutes les réserves historiques restent maintenues.

## B-MES-03 — null et omission développés, recette humaine attendue

Mission du 29 décembre 2026 sur `codex/b-mes-03`, base main `50bed42`.
Le contrat distingue les champs requis en création, le défaut légitime quality=good,
les champs PATCH facultatifs mais non nullable et les champs de lecture requis.
Null explicite refusé avant écriture ; omission PATCH conservée par exclude_unset.
Identifiants DTO entiers strictement positifs, erreurs françaises explicites et
aucun remplacement d'une valeur absente par zéro. Aucune migration ni modification
des transactions B-MES-04.

Contrats API/CSV existants conservés : colonnes/champs obligatoires, conversion CSV
légitime, event_id CSV généré si omis, qualité missing avec valeur numérique requise.
Angular distingue null/absence/zéro dans les réponses et précise les messages CSV,
sans perdre les fichiers après refus et sans nouvel écran.
[Bilan et recette CSV réelle de zéro avec qualité missing](b-mes-03-null-omission.md).

196 tests backend ciblés réussis (dont trois PostgreSQL isolés), 264 tests Angular
dans sept fichiers et build local-auth réussis. Publication DEV vérifiée :
**main-U6BXLXXM.js**, 96 modules JavaScript conformes HTTPS/SHA-256, trois
health/readiness HTTP 200. FastAPI seul redémarré, PostgreSQL et ses 58 mesures
inchangés (empreintes vérifiées), ADMIN et lanceur inchangés. Aucun import public
automatique ; un fichier BMES03 est proposé pour l'ingestion humaine volontaire.
Validation humaine B-MES-03 attendue avant tout commit, merge ou push.
B-MES-02 reste clos et
ses mesures #46/#47 conservées, ainsi que les neuf capteurs, toutes les mesures DEV,
ADMIN, les écritures Sensors validées et les protections multi-entreprises.
Les écritures directes Measurements restent interdites (READ_ONLY_WORKSPACE).

B-MES-04 et DEV-DATA-01 non commencés. Toutes les réserves historiques restent
maintenues : M12/restauration, sécurité opérationnelle, performance/pagination,
budgets CSS du build combiné en échec, ML, qualification industrielle et
opérationnelle, sans GO global. La mention B-MES-03 non commencée dans les sections
historiques ci-dessous est remplacée par cette livraison, sans clôture anticipée.

## B-MES-02 — clôture officielle du 29 décembre 2026

L'utilisateur déclare la recette humaine définitivement validée : les six valeurs
invalides sont refusées, l'importation invalide est bloquée et les deux mesures
valides **#46 et #47** sont réellement enregistrées et restituées avec leur
précision numérique et temporelle. B-MES-02 est officiellement clos sur ce
périmètre ; aucun scénario supplémentaire non déclaré n'est qualifié humainement.
[Bilan, preuves déclarées et réserves](b-mes-02-numeric-validation.md).

Consolidation limitée aux fichiers validés en trois commits : backend/tests,
frontend, documentation/clôture. Intégration main exclusivement par `--ff-only`,
publication GitHub sans force-push et branche `codex/b-mes-02` conservée.
Concordance main local/origin/main/GitHub contrôlée après publication.
Aucun test, build, audit, déploiement ou redémarrage relancé pour consolider.

DEV conserve **main-TEGJ4CHT.js**, ADMIN, PostgreSQL, les neuf capteurs et toutes
les mesures existantes, dont #46 et #47. Aucun nettoyage, modification de données
ou retour à l'état antérieur à la recette. Les écritures Sensors validées et les
protections multi-entreprises sont préservées ; les écritures directes Measurements
restent interdites. Les 157 tests backend et 269 tests Angular et le build réussis
restent des résultats antérieurs distincts de la validation humaine.

Toutes les réserves historiques restent maintenues : B-MES-03/04, DEV-DATA-01,
M12/restauration, sécurité opérationnelle, performance et pagination concurrente,
unité non historique, seed strict, accessibilité, échec des budgets CSS du build
combiné, Q-MVP-03/Phase 14, X01–X09 PARTIELLE, ML, qualifications industrielles et
opérationnelles. Aucun GO global production ou MVP commercial déduit de la clôture.

### Prochaine priorité confirmée — B-MES-03, non commencée

Distinguer omission et null, refuser null pour les champs SQL obligatoires et
préciser les identifiants positifs, selon le backlog Measurements existant.
Aucun développement B-MES-03 commencé pendant la consolidation.
Les mentions de recette B-MES-02 attendue ou de B-MES-02 non commencée dans les
sections antérieures ci-dessous sont historiques, remplacées par cette clôture
sur son seul périmètre validé.

## B-MES-02 — validation numérique livrée, recette humaine attendue

Mission du 29 décembre 2026 sur `codex/b-mes-02`, base main `f3341af`.
DTO Measurements stricts : nombres finis compatibles binary64, booléens et
coercitions implicites refusés, entiers sans perte uniquement ; précision des
flottants valides préservée. Réponses 422 sérialisables et lectures de valeurs
stockées invalides refusées explicitement en 503, sans réparation ni remplacement.
Contrats d'acquisition Event/API et conversions textuelles CSV conservés.
Angular : diagnostics français et contrôles numériques dans les véritables vues
de consultation et d'import CSV, saisies conservées après refus. Aucun nouvel écran.

157 tests backend ciblés réussis (dont quatre PostgreSQL isolés), 269 tests Angular
dans huit fichiers et build local-auth réussis. Publication DEV effectuée :
**main-TEGJ4CHT.js**, 96 modules JS vérifiés HTTPS/SHA-256, trois health/readiness
200. FastAPI seul redémarré ; PostgreSQL, données (neuf capteurs et 56 mesures),
DEV-SEN-TEMP-001, ADMIN et lanceur préservés et vérifiés. Aucune écriture publique
effectuée par Codex. [Bilan, limites et recette CSV réelle](b-mes-02-numeric-validation.md).

Validation humaine B-MES-02 attendue avant tout commit, merge ou push. La mention
B-MES-02 non commencée dans la clôture B-MES-01 ci-dessous est désormais historique.
B-MES-03/04 et DEV-DATA-01 restent hors périmètre. Les écritures Sensors habilitées
restent préservées ; les écritures directes Measurements restent interdites.
Toutes les réserves historiques, notamment M12, sécurité opérationnelle,
performance, budgets CSS du build combiné, ML et qualification industrielle,
restent maintenues. Aucun GO global ni clôture B-MES-02 anticipée.

## B-MES-01 — clôture officielle du 29 décembre 2026

L'utilisateur déclare la recette humaine de B-MES-01 validée le 29 décembre 2026.
Le lot est officiellement clos sur son périmètre livré : lectures temporelles
Measurements, contrat UTC et microsecondes, bornes [début, fin), ordre déterministe,
filtres et présentation Angular. Les résultats automatisés consignés au bilan
restent distincts de cette validation humaine ; aucune qualification globale ou
d'un scénario supplémentaire non déclaré n'est déduite de la clôture.

Consolidation limitée aux 19 fichiers validés en trois commits distincts :
backend/tests, frontend, documentation/clôture. Intégration main exclusivement
par --ff-only, publication GitHub sans force-push, branche codex/b-mes-01 conservée.
La concordance main local/origin/main/GitHub est vérifiée après publication.
Aucun test, build, audit, déploiement ou redémarrage relancé pour consolider.

DEV reste sur main-GCP7CEKT.js ; ADMIN, PostgreSQL, les neuf capteurs et les
56 mesures dans leur état courant sont conservés, ainsi que DEV-SEN-TEMP-001,
le lanceur, les habilitations et les écritures Sensors validées. Aucun nettoyage
ou retour à un état de données antérieur. Les écritures Measurements et les
opérations protégées restent refusées ; aucune garde multi-entreprises modifiée.

Toutes les réserves historiques restent maintenues : B-MES-02/03/04 et les autres
dettes Measurements, M12/restauration, sécurité opérationnelle et qualification
globale, performance et pagination sous ingestion concurrente, unité non historique,
seed strict, accessibilité, échec des budgets CSS du build combiné, Q-MVP-03/Phase 14,
X01–X09 PARTIELLE et réserves ML/industrielles/opérationnelles. Aucun GO global
production, pilote industriel ou MVP commercial déduit de cette clôture.

### Prochaine priorité confirmée — B-MES-02, non commencée

Fiabiliser le contrat numérique Measurements : refus des valeurs non finies,
arbitrage explicite des booléens/chaînes/coercitions et garantie des réponses
numériques. L'identifiant et la dette sont ceux du backlog Measurements existant.
Aucun développement, changement de règle ou activation d'écriture Measurements
commencé pendant cette consolidation. B-MES-03/04 restent des missions distinctes.

Les sections de livraison antérieures restent historiques. Leurs mentions de
validation humaine attendue ou de B-MES-01 non commencé sont remplacées par la
présente clôture, uniquement sur son périmètre validé. Les réserves restent ouvertes.

## B-MES-01 — lectures temporelles développées, validation humaine attendue

Mission du 29 décembre 2026 sur codex/b-mes-01, base main 2a4a5bf. Contrat commun
UTC avec fuseau explicite et microsecondes, début inclus/fin exclue, début
strictement antérieur à la fin ; tri timestamp DESC puis id DESC. Dates invalides
422 et périodes égales/inversées 400, erreurs françaises fixes. Runtime
professionnel scopé conservé ; routes spécialisées historiques non exposées en DEV.
Projection UTC des lectures uniquement, aucun changement d'écriture Measurements.

Filtres et vues Angular existants alignés, contrôles de plage UTC cohérents et
messages français explicites. 39 tests backend hors ligne, 3 régressions paginées
Measurements et 4 tests PostgreSQL ciblés réussis, dont une non-régression des
écritures Sensors ; 289 tests Angular dans six fichiers réussis. Schémas temporaires
nettoyés, aucune nouvelle infrastructure ni modification de données publiques.
[Bilan, contrat et recette sur mesures DEV existantes](b-mes-01-temporal-reads.md).

Build local-auth réussi ; backend et frontend publiés dans le DEV quotidien,
main-GCP7CEKT.js, 95 JS conformes HTTPS/SHA-256 et trois health/readiness 200.
FastAPI seul redémarré (PID 36948), PostgreSQL et lanceur inchangés.
Validation humaine attendue, aucun commit,
merge ou push autorisé à ce stade. La proposition B-MES-01 non commencée des
sections antérieures est historique. B-MES-02/03/04, écritures Measurements,
M12, sécurité opérationnelle, performance, ML, qualification industrielle et toutes
les réserves historiques restent maintenus. SEN-WRITE-01/FIX-01 restent clos sur
leur périmètre validé ; données de recette et DEV-SEN-TEMP-001 conservés.

## SEN-WRITE-01 et FIX-01 — clôture officielle du 29 décembre 2026

Validation humaine définitive déclarée par l'utilisateur le 29 décembre 2026 :
création avec persistance, modification réelle, refus du doublon, refus d'une
version périmée depuis deux onglets et conservation des saisies. SEN-WRITE-01 et
son correctif d'accès sont officiellement clos sur ce périmètre validé dans le
DEV quotidien. Les preuves automatisées restent distinctes de la recette humaine ;
aucune qualification exhaustive des autres profils, du réseau ou de la production
n'est déduite de cette clôture.

Le capteur de recette DEV-SEN-TEMP-001 et toutes les données légitimement créées
ou modifiées sont conservés dans leur état courant. Aucun nettoyage de recette,
retour à un ancien snapshot, changement de seed, migration, privilège, déploiement
ou redémarrage n'est effectué pour consolider. DEV reste sur main-O3ID4ECD.js ;
ADMIN, PostgreSQL, les habilitations et toutes les protections sont préservés.
Création/PATCH restent réservés aux habilitations explicites ; DELETE Sensors et
les autres écritures protégées restent fermés par READ_ONLY_WORKSPACE.

Consolidation autorisée de 35 fichiers en trois commits distincts : backend/tests
et outils SQL de ce périmètre, frontend/FIX-01, puis documentation. Main intégré
exclusivement par --ff-only, publication GitHub sans force-push et branche
codex/sen-write-01 conservée. Concordance main local/origin/main/GitHub vérifiée
après publication. Aucun test, build, audit ou redémarrage relancé.

Toutes les réserves historiques restent maintenues : M12/restauration avant pilote
persistant, sécurité opérationnelle et ACL globales des autres tables, performance,
accessibilité, budgets CSS du build combiné, qualification industrielle/ML,
Q-MVP-03/Phase 14 et X01–X09 PARTIELLE. Les cas ciblés de concurrence sont validés
sans garantie globale de charge, d'exactly-once, de reprise réseau ou de
suppression/cascade. Aucun GO production, industriel ou commercial global.

### Prochaine priorité métier proposée — B-MES-01, non commencée

Harmoniser les fuseaux, bornes temporelles, tris et erreurs des lectures
spécialisées Measurements avec le contrat paginé, pour fiabiliser la consultation
et l'analyse chronologique des mesures. Cette réserve reste ouverte dans le
backlog Measurements ; elle précède B-MES-02/03/04. Elle peut être traitée sans
partenaire industriel, avec les composants FastAPI/Angular existants, sans activer
les écritures manuelles Measurements. Périmètre à confirmer lors de la mission ;
aucun développement commencé pendant la consolidation.

Les sections précédant la décision de clôture sont des états historiques de
livraison ; leurs mentions de recette attendue, de non-publication Git ou de
prochaine activation Sensors sont remplacées par la présente décision, uniquement
dans le périmètre humainement validé. Les réserves restent applicables.

## SEN-WRITE-01-FIX-01 — accès réel depuis les anciennes adresses de recette

Blocage du 29 décembre 2026 expliqué par preview=1 dans l'URL fournie, et non par
un défaut d'habilitation d'admin@entreprise2.com. Compte actif, administrateur de
l'entreprise 2 ; droits Sensors et session persistée contrôlés sans secret ni
écriture. Bascule frontend explicite vers Enregistrer, réservée aux capacités
serveur positives, sans perte de saisie ni envoi métier automatique. Création et
modification couvertes ; aucune modification de droits, SQL, backend ou ADMIN.
34 tests Angular ciblés réussis ; build local-auth réussi, main-O3ID4ECD.js publié
et ses 95 JS vérifiés en HTTPS, trois health/readiness 200. PID 18676 inchangé,
aucun redémarrage. Les refus 401 et 403 READ_ONLY_WORKSPACE attendus sont maintenus.
Recette humaine des écritures réelles en attente ; toutes les réserves historiques
restent maintenues. [Résultats du correctif](sen-write-01-sensor-writes.md).

## SEN-WRITE-01 — actif techniquement en DEV, validation humaine en attente

Livraison du 28 décembre 2026 sur codex/sen-write-01, base ebcf06f, sans commit,
merge ou push. Création/PATCH Sensors persistés par des commandes professionnelles
scopées ; validations B-SEN-02 et commit/rollback B-SEN-03 réutilisés. Habilitation
explicite du seul administrateur existant de l'entreprise 2, permissions de lecture
et appartenance actives requises, recontrôles avant commit, audit atomique. PATCH
exige la version chargée et refuse une modification périmée sans écrasement.
Enregistrement Angular réel après capacité serveur confirmée ; validation locale
conservée sans habilitation ou avec preview=1, saisies conservées en cas de refus.
[Bilan complet et parcours de recette humaine](sen-write-01-sensor-writes.md).

80 tests backend ciblés réussis, dont 23 PostgreSQL avec sessions/HTTP/rôle ui47_app
et schémas temporaires nettoyés ; 207 Angular réussis puis 28 tests navigation/
transport revérifiés sur sources finales, sans addition des relances. Build
local-auth final réussi. Migration additive vérifiée, privilèges Sensors réduits,
aucune nouvelle base ou infrastructure. FastAPI seul redémarré (PID 18676),
PostgreSQL maintenu en fonctionnement. Frontend publié main-N5EZ25DX.js ; 95 JS
conformes en HTTPS/SHA-256, health et deux readiness 200. Sans session : écritures
et capacités Sensors 401. DELETE Sensors et autres écritures métier contrôlées :
403 READ_ONLY_WORKSPACE. Aucun capteur public créé/modifié par les contrôles.

Recette humaine d'écritures réelles encore attendue. Les données de test sont
autorisées pour cette recette ; aucune qualification humaine n'est déduite des
tests isolés. Pas de retry après commit incertain, ni garantie exactly-once ou
reprise réseau qualifiée. Suppressions/cascades, ACL globales des autres tables,
budgets CSS du build combiné, M12/restauration et toutes les réserves historiques
MVP/ML/industrielles/opérationnelles restent maintenus. B-SEN-02/03 restent clos
sur leurs périmètres antérieurs ; SEN-WRITE-01 n'est pas clôturé humainement.

## B-SEN-03 — clôture officielle sur le périmètre validé

Le 28 décembre 2026, l'utilisateur valide la recette humaine sur le périmètre
accessible en DEV. B-SEN-03 est officiellement clos dans cette portée. Les preuves
automatisées isolées restent distinctes de cette recette ; les écritures réelles
Sensors en DEV demeurent interdites et non qualifiées humainement, avec
403 READ_ONLY_WORKSPACE inchangé.
[Bilan de clôture, preuves et réserves](b-sen-03-sensor-transactions.md).

Consolidation limitée aux 17 fichiers validés : commits distincts backend/tests,
frontend et documentation ; intégration main exclusivement `--ff-only`, publication
GitHub sans force-push et conservation de codex/b-sen-03. La concordance des hashes
main local/origin/main/GitHub est contrôlée après publication. Aucun test, build,
audit ou redémarrage relancé ; bundle DEV main-HJV4K75I.js préservé avec ADMIN,
PostgreSQL et les données existantes.

Réserves maintenues : concurrence HTTP authentifiée avec rôles effectifs non
qualifiée ; absence de version optimiste et de garantie exactly-once ; après
perte d'acquittement du commit, un 503 peut correspondre à une écriture durable,
sans reprise automatique. Les écritures réelles DEV et DELETE/cascades avec
dépendances réelles restent non qualifiés. L'échec des budgets CSS du build
combiné et toutes les réserves historiques restent ouverts.

### Prochaine priorité proposée — non commencée

Activation sécurisée des écritures réelles Sensors dans l'environnement DEV
existant, selon les conditions détaillées au bilan B-SEN-03 : commandes
professionnelles autorisées et cloisonnées par entreprise, transactions et
contrôles d'accès qualifiés, gestion du résultat incertain puis recette humaine
avec sauvegardes réelles. Aucune activation pendant cette consolidation.
L'utilisateur autorise désormais la création et la modification volontaires de
données de test dans PostgreSQL DEV lors des prochaines recettes explicitement
autorisées ; cela ne lève pas la protection actuelle et n'autorise aucune écriture
pendant la présente consolidation.

Les sections de livraison ci-dessous décrivent les états antérieurs ; les mentions
de validation attendue ou de B-SEN-03 ouvert sont remplacées par cette clôture,
uniquement sur son périmètre validé. Les réserves demeurent applicables.

## B-SEN-03 — développement livré techniquement, validation utilisateur attendue

Le 28 décembre 2026, branche codex/b-sen-03 depuis main b9d33c4. Doubles commits
repository/service supprimés ; transaction possédée par le service, réponse
rafraîchie avant commit, rollback et session réutilisable après échec. PATCH
verrouillé/rechargé ; conflits PostgreSQL d'unicité/FK, sérialisation/verrou et
résultat incertain traduits en codes publics sans détails SQL. Aucun retry automatique.
Messages Angular étendus uniquement aux codes de conflit connus, saisies conservées.
[Livraison et limites](b-sen-03-sensor-transactions.md).

86 tests backend ciblés, neuf cas PostgreSQL sur schémas temporaires nettoyés et
142 Angular réussis ; build local-auth réussi. Commits PostgreSQL réellement
effectués et verrou bloquant natif attesté, sans DML public. Perte d'acquittement
après commit simulée : un seul enregistrement complet et 503, pas une garantie
d'absence d'écriture après toute erreur. Tests restreints aux parcours Sensors.

Frontend publié statiquement : main-HJV4K75I.js, sept JS conformes HTTPS/SHA-256,
trois health/readiness 200. FastAPI PID 4740, PostgreSQL, huit lignes Sensors et
empreinte inchangés ; ADMIN propre au même HEAD, seed/lanceur/anciens assets
préservés. Aucun endpoint CRUD historique ajouté ni writer activé dans DEV.
READ_ONLY_WORKSPACE conservé : écritures réelles DEV interdites et non qualifiées
humainement. Aucun commit, merge ou push avant validation ; pas de Computer Use.

Réserves : pas de version optimiste ni garantie contre une intention utilisateur
périmée ; concurrence HTTP authentifiée avec rôles effectifs et DELETE/cascades
réelles à qualifier séparément avant exposition. Permissions/scopes/grants/audit
des futures commandes à définir et qualifier, restauration M12 toujours ouverte.
B-MES-01 à 04, échec des budgets CSS combinés et toutes les autres réserves
historiques maintenus ; aucune qualification globale MVP/industrielle/performance.
B-SEN-02 reste clos ; B-SEN-03 reste ouvert jusqu'à validation de sa livraison.

## B-SEN-02, FIX-01/02/03 et boutons — validés humainement et clos dans leur portée

Décision finale de l'utilisateur du 28 décembre 2026 : recette humaine de
B-SEN-02, FIX-01, FIX-02, FIX-03 et harmonisation des boutons validée. Clôture
officielle sur les scénarios vérifiés en Angular DEV, en validation locale
sans enregistrement, et sur le périmètre backend techniquement testé en isolation.
**Écritures réelles Sensors en DEV toujours interdites et non qualifiées
humainement ; 403 READ_ONLY_WORKSPACE conservé.** Les succès isolés/simulés ne
prouvent pas une sauvegarde réelle autorisée dans DEV.

27 fichiers du périmètre revus : cinq backend/tests, dix-neuf frontend, trois
documents. Commits backend f71c6c3 et frontend cc4272d ; commit documentaire de
clôture séparé. Main exclusivement par --ff-only, GitHub sans force-push, branche
codex/b-sen-02 conservée ; publication et hashes identiques à vérifier avant
effectivité de la consolidation. Aucune nouvelle exécution de tests/build/audit,
aucun redémarrage, déploiement, migration ou écriture métier pour consolider.
DEV main-JZB5YLIA.js et ses empreintes de référence, ADMIN, PostgreSQL et données
existantes préservés. [Bilan officiel et réserves](b-sen-02-sensor-validation.md).

Preuves techniques antérieures réutilisées sans addition des campagnes ni
qualification nouvelle. Échec du build combiné production,local-auth maintenu :
monitoring.scss 9,56 kB et ingestion.scss 9,80 kB dépassent le seuil de 8 kB,
budgets inchangés. B-SEN-03 reste ouvert, non commencé ; toutes les autres
réserves historiques sont conservées, dont B-MES, seed strict, ML/industrielles,
PostgreSQL/concurrence, sécurité opérationnelle, performance, accessibilité,
profils humains, Q-MVP-03, Phase 14, qualification globale X01–X09 PARTIELLE
et M12/restauration.
L'historique ci-dessous conserve ses preuves ; ses attentes de recette sont
remplacées par cette décision dans sa seule portée, sans GO global MVP/client/industriel.

## B-SEN-02 — harmonisation finale des boutons publiée, recette finale attendue

Validation humaine FIX-03 acquise, limitée au mode local sans enregistrement.
Le 28 décembre 2026, libellés finaux Nouveau capteur (+ habituel), Modifier,
Valider la saisie en DEV, Enregistrer dans le circuit de sauvegarde existant.
Navigation/validation locale et handlers de sauvegarde préservés, aucune nouvelle
autorisation ni ouverture d'écriture ; messages explicatifs et champs immuables
conservés. Boutons du formulaire alignés sur le mixin partagé et ses états.

230 cas Angular distincts dans six fichiers réussis, build local-auth réussi.
Limite JSDOM sur font:inherit/font-weight consignée, styles finaux à recetter
humainement. Publication statique main-JZB5YLIA.js, sept JS vérifiés HTTPS/SHA-256,
health et deux readiness 200. GET Sensors sans session 401 ; POST/PATCH 403 et
READ_ONLY_WORKSPACE exact maintenus. FastAPI PID 4740 et PostgreSQL inchangés,
huit lignes Sensors/empreinte identiques ; aucun backend, seed ou ADMIN modifié.
Branche codex/b-sen-02 sans commit/merge/push, validation humaine finale des
boutons attendue. Toutes les réserves historiques restent maintenues.
[Bilan, preuves et recette](b-sen-02-sensor-validation.md).

## B-SEN-02-FIX-03 — attente du rattachement sans erreur prématurée, publié en DEV

Recette humaine FIX-02 favorable dans sa portée, avec anomalie transitoire
pendant la vérification asynchrone. Correctif du 28 décembre 2026 : état
« vérification en cours » transmis aux formulaires création/modification,
chargement seul, diagnostics rouges suspendus et soumission bloquée jusqu'à
fin de vérification. Validateurs, droits, champs immuables et mode sans
enregistrement inchangés ; aucune modification backend ni travail de performance.

148 tests Angular dans quatre fichiers concernés réussis, build local-auth
réussi ; republication statique main-HYW7344F.js, sept JS conformes en HTTPS/
SHA-256, trois health/readiness 200. Refus 403 READ_ONLY_WORKSPACE exact maintenu.
Aucun redémarrage : FastAPI PID 4740 et PostgreSQL restés actifs ; huit lignes
Sensors/empreinte identiques, ADMIN et lanceur préservés. Aucun seed, donnée,
permission, commit, merge ou push modifié/créé. Branche codex/b-sen-02 conservée.
Recette visuelle/fonctionnelle de FIX-03 exclusivement utilisateur/mentor
attendue ; toutes les réserves historiques maintenues.
[Preuves et recette actualisées](b-sen-02-sensor-validation.md).

## B-SEN-02-FIX-02 — ajustements UI/UX publiés, validation finale attendue

Recette humaine favorable des formulaires de création/modification sur les
scénarios vérifiés, en mode local sans enregistrement ; aucune validation
d'écriture réelle ou qualification globale déduite de ce retour.
Le 28 décembre 2026, corrections limitées à la couleur danger Nebular des
bordures/messages d'erreur et au message de contexte, désormais calculé depuis
le rattachement vérifié plutôt que figé sur l'URL initiale.

144 tests Angular réussis dans quatre fichiers concernés, build local-auth
réussi ; aucun test backend/PostgreSQL supplémentaire. Republication statique :
main-SVAPG4AB.js, sept JS conformes en HTTPS/SHA-256, health et deux readiness
200. FastAPI PID 4740 inchangé ; PostgreSQL resté actif, huit lignes Sensors et
empreinte identiques. ADMIN/lanceur inchangés ; aucune modification backend,
seed, données, permissions ou garde. Mode sans enregistrement maintenu,
READ_ONLY_WORKSPACE exact vérifié en 403. Sources sur codex/b-sen-02, sans
commit, merge ou push. Validation visuelle humaine finale de FIX-02 attendue ;
toutes les réserves historiques conservées.
[Corrections, preuves et recette finale](b-sen-02-sensor-validation.md).

## B-SEN-02-FIX-01 — correctif de navigation publié, recette humaine attendue

Retour humain : Nouveau capteur visible mais clic sans effet. Cause directe :
projection data-write-action rendue inert par PageHeader en profil DEV ; second
obstacle identifié : guard professionnel refusant new et id/edit. Même limite
pour Modifier. PageHeader global inchangé ; parcours explicite de vérification
des vrais formulaires, protégé par session/runtime, entreprise et permissions
companies:read/assets:read, exactement un preview=1. Indication explicite si
droits insuffisants ; aucune attribution ni ouverture d'écriture.

Le mode DEV ne soumet aucun POST/PATCH et bloque aussi les handlers save.
Intercepteur et backend inchangés : 403 READ_ONLY_WORKSPACE exact conservé.
241 cas Angular distincts et quatre backend ciblés réussis, build local-auth
réussi ; aucune suite globale ni nouvelle campagne PostgreSQL/X01–X09.

Republication statique du 28 décembre 2026 : main-ZJFXRCVR.js, empreintes HTTPS
conformes pour sept ressources JS, trois health/readiness 200. PID FastAPI 4740
inchangé, aucun redémarrage de PostgreSQL ; huit lignes Sensors/empreinte
identiques. ADMIN propre au même HEAD et lanceur préservés. Aucun commit,
merge ou push ; branche codex/b-sen-02 conservée. Recette humaine exclusivement
utilisateur/mentor attendue ; toutes les réserves antérieures restent maintenues.
[Bilan, limites et parcours actualisé](b-sen-02-sensor-validation.md).

## Phase 17 — B-SEN-02 : livraison technique en DEV, validation humaine attendue

Développement réalisé le 27 décembre 2026 sur `codex/b-sen-02`, base main
`013f9e6d25878c42e0aa4bb8f203ea9912b37c47`. Longueurs et textes non blancs
contrôlés à l'écriture ; null PATCH interdit pour nom/code/type/unité/statut/
équipement, omission conservée et description nullable. Lectures historiques
préservées, messages français contextualisés et saisies conservées après refus.
[Bilan B-SEN-02, limites et recette attendue](b-sen-02-sensor-validation.md).

Preuves distinctes : 86 tests backend ciblés, 2 PostgreSQL isolés et 195 Angular
réussis. Huit anciens cas CRUD initialement bloqués à la préparation SQLite
passent après limitation de leur fixture à leurs tables ; les autres réserves
SQLite ne sont pas déclarées résolues. Régression intermédiaire d'extraction
d'une constante Angular corrigée, puis cinq fichiers ciblés réussis ensemble.
Build habituel `local-auth` réussi ; essai `production,local-auth` échoué sur
deux budgets CSS inchangés/hors périmètre, sans modification des seuils.

DEV publié : FastAPI PID 4740, health/readiness locale/plateforme 200,
`main-RCUN4I56.js` conforme par HTTPS et SHA-256, modules Sensors conformes.
PostgreSQL resté actif, huit lignes Sensors/empreinte identiques ; aucun seed,
schéma public, grant ou donnée métier existante modifié. ADMIN et lanceur préservés.
Sources non commitées ; aucun merge main ni publication GitHub avant validation humaine.

**POST/PATCH Sensors restent fermés en DEV par READ_ONLY_WORKSPACE (403).**
Les succès d'écriture sont démontrés en isolation, pas dans Angular DEV réel.
Aucun routeur CRUD historique non protégé ajouté. L'ouverture sécurisée des
écritures serait une mission distincte ; recette visuelle/fonctionnelle
exclusivement utilisateur/mentor. B-SEN-02 reste en attente de validation humaine.

B-SEN-03, B-MES-01 à 04, ING-01.3 et toutes les réserves historiques sont
conservés, dont ML/industrielles, performance, sécurité, PostgreSQL/concurrence,
accessibilité/responsive, Q-MVP-03, Phase 14, M12/restauration et qualification
X01–X09 PARTIELLE. Les mentions B-SEN-02 non corrigé plus bas restent l'historique
antérieur à cette livraison. Aucun nouveau GO global MVP/client/industriel.

## Qualification globale acquisition X01–X09 — campagne Phase 16 clôturée, qualification PARTIELLE

Base main `3d7d9f98e24d4c96372f0572d51036045068dc53`, worktree initial propre,
branche `codex/qualification-acquisition-x01-x09`. [Rapport et matrices initiale/finale](qualification-acquisition-x01-x09.md).
Réutilisation distincte des preuves API/CSV et validations humaines ; 35 cas
complémentaires réussis (15 sans base, 20 PostgreSQL isolés), aucune suite
historique ou build relancé. Historiques identiques/dupliqués, concurrence mixte,
commit incertain et récupération, deuxième tenant positif, session/droit retiré,
bornes/valeurs/dates CSV explicitement complétés. Aucune anomalie de production
constatée par ces compléments ; aucune correction de production nécessaire.

Conclusions techniques et documentaires validées par Matar NDIAYE : **X03, X05, X08 SATISFAITS ; X01, X02, X04,
X06, X07, X09 PARTIELS**. Cycle opérationnel, couverture humaine A/B/profils,
horloges/unités industrielles, capacité globale, trace durable des refus et sécurité
d'exploitation restent à qualifier. **Aucun GO global acquisition/MVP/client/
industriel/prédictif** ; campagne clôturée, sans clôture favorable de la qualification globale.

Modifications : deux tests et cinq documents uniquement. Aucune écriture dans
les objets métier DEV existants ; fixtures et séquences locales isolées nettoyées.
Bundle main-4NV7QXJT.js et autres ressources de référence conservés par empreintes,
code de production inchangé, ADMIN propre au HEAD d87acb28. Aucun redémarrage,
déploiement, migration ou action Docker ; aucun Computer Use ni recette humaine
par Codex. Consolidation finale autorisée en deux commits, intégration main
exclusivement `--ff-only`, publication sans force-push ; branche conservée.

Retour humain du **27 décembre 2026** : consultation réussie des **cinq sources
d'INDUSTRIE DEMO B**. Une seule entreprise disponible pour la recette DEV ;
recette complémentaire interrompue pour éviter la répétition des parcours API/CSV
validés, dont les preuves sont réutilisées. Lectures A/B, bascule de contexte et
refus de reçu interentreprises **non exécutables dans les préconditions actuelles**.
Preuves humaines des profils consultation sans gestion et sans lecture industrielle
encore manquantes ; disponibilité des comptes appropriés non établie. Aucun compte
ou grant créé. **X02, X09 et qualification globale restent PARTIELS** ; aucune
extrapolation de cette consultation à une validation des profils ou de l'isolation.

Prochaine étape proposée : cadrer un premier pilote borné et son plan de levée
des réserves MVP (source/site, interface, horloges/unités, capacité/reprise,
habilitations, trace des refus, restauration M12 et préconditions A/B/profils).
Livrable documentaire à autoriser, sans développer ING-01.3, toujours non commencé.
Aucun nouveau test, build ou déploiement pour ce retour ou la consolidation
autorisée ensuite par Matar NDIAYE. Cadrage du pilote et ING-01.3 non commencés. Voir le rapport pour les lacunes par critère.
Clôtures ING-01.1/01.2 et Q-MVP-04 documentaire préservées ; Q-MVP-03, Phase 14,
M12 et toutes les réserves historiques maintenus.

## ING-01.1, FIX-01 et FIX-02 — clôture sur le périmètre testé, 23 décembre 2026

**ING-01.1, FIX-01 et FIX-02 sont officiellement validés humainement le
23 décembre 2026 dans DEV, sur leur périmètre testé.**
[Bilan officiel et consolidation](ing-01-1-consolidation.md).

Les sept scénarios couvrent deux mesures, reçus/provenance, rejeu identique,
conflits, erreurs métier, capteurs non autorisés, doublons et deux profils CSV.
Les onze corrections FIX-01 sont validées dans cette portée. FIX-02 valide
visuellement l’espacement local de 8 px entre le sélecteur et Créer une source,
avec le token du design system, sans changement backend ou fonctionnel.
La source initialement absente n’était pas encore créée par l’utilisateur ;
aucun bug de création de source n’est confirmé.

Preuves techniques antérieures conservées : 67 backend, 25 PostgreSQL de socle
et 3 nouveaux tests PostgreSQL, 118 Angular ; 23 tests Acquisition revérifiés
sans cumul. Ces résultats ne sont pas de nouveaux tests de consolidation.
Bundle DEV conservé : main-4NV7QXJT.js, module chunk-GOYXKJ5L.js.
Aucun test, build, redémarrage, accès SQL ou Computer Use supplémentaire pour
consolider. ADMIN et les données DEV ne sont pas modifiés.

Trois commits cohérents : backend/migration/tests, frontend/correctifs/tests,
documentation/clôture ; intégration main exclusivement --ff-only, publication
GitHub sans force-push, branche codex/ing-01-1-csv conservée.
ING-01.2-A/B et ses correctifs restent clos dans leur périmètre antérieur ;
Q-MVP-04 reste clos documentairement uniquement. Aucune nouvelle fonctionnalité.

Q-MVP-03, Phase 14 et les états X01–X09 restent inchangés et ouverts dans
leur qualification globale. Réserves ML, industrielles, performance, sécurité
opérationnelle, accessibilité, responsive, concurrence et restauration/M12
maintenues. Les sections de livraison ci-dessous constituent l’historique.

## Historique — livraison initiale ING-01.1 CSV avant validation

Branche `codex/ing-01-1-csv`, base main `008055e2c8a72e561bb96e07c767cf9e0387dd6e`.
[Rapport, contrats et recette CSV](ing-01-1-secure-csv-import.md).
Adaptateur CSV vers le moteur ING-01.2, source/mapping immuable, deux profils
UTF-8 explicites, aperçu sans écriture et confirmation serveur liée au contexte,
admission atomique, idempotence, collisions historiques sans mutation, provenance
CSV et reçus/historique communs. Onglet **Import CSV** fonctionnel dans Acquisition
de données ; interface et SCSS intégrés, corrections ING-01.2 conservées.

64 tests backend ciblés, 25 PostgreSQL isolés et 93 Angular réussis ; campagnes
répétées non cumulées. Aucune migration nécessaire, aucune source/mesure de
recette DEV créée automatiquement. Le jeu de sept fichiers synthétiques est
fourni pour entreprise 2/capteur 5, admission uniquement à l'action humaine.
Build final et publication DEV réussis : API PID 20636, `main-W4DVMYZY.js`,
empreinte servie conforme ; health/local/plateforme 200, CSV sans session 401,
origine étrangère et écritures génériques 403. CSS global FIX-02 inchangé.
ADMIN préservé ; pas de nouvelle infrastructure. Recette visuelle/fonctionnelle
exclusivement Matar NDIAYE avec son mentor ChatGPT, aucun Computer Use.

ING-01.1 reste ouvert ; aucun commit, merge ou push avant validation humaine.
ING-01.2 et ses correctifs restent clos ; Q-MVP-04 clos seulement documentairement.
Q-MVP-03, Phase 14, X01–X09 et toutes les réserves ML, industrielles, sécurité,
performance, accessibilité et restauration/M12 restent ouverts. Pas de qualification
globale d'acquisition déduite du CSV ; aucun connecteur ING-01.3 commencé.

## ING-01.2 — clôture officielle sur le périmètre validé, 23 décembre 2026

**ING-01.2-A, ING-01.2-B, FIX-01 et FIX-02 sont clos sur leur périmètre de
recette**, validé par Matar NDIAYE avec son mentor ChatGPT les 22 et 23 décembre
2026. [Bilan officiel, preuves humaines et consolidation](ing-01-2-consolidation.md).
Mesures synthétiques 42 et 43 (capteur 5, entreprise 2), reçus, rejeux/conflit,
rotation/révocation et persistance validés ; gestion Angular, harmonisation,
jeton masqué/copie/révélation temporaire, confirmations et cases corrigées validés.
Source ING012 FIX FINAL créée puis révoquée sans nouvelle mesure ; état final
déclaré humainement : **3 sources, 0 active, 3 révoquées**, sans nouvelle lecture SQL.

Consolidation Git autorisée en cinq commits, intégration main exclusivement
`--ff-only`, publication sans force-push, branche `codex/ing-01-2` conservée.
Aucun nouveau développement, test, build, SQL, migration ou redémarrage DEV.
Bundle conservé : **main-YYGNFJ3Z.js** ; ADMIN et PostgreSQL préservés.

**Priorité suivante : ING-01.1 — Importation CSV sécurisée**, non commencée.
Q-MVP-04 reste clos uniquement documentairement. **Q-MVP-03, Phase 14 et X01–X09
restent ouverts** ; preuves ciblées disponibles, aucune qualification globale
d'acquisition ou industrielle acquise. Toutes les réserves ML, sécurité
opérationnelle, performance, profils non vérifiés et restauration/M12 restent
maintenues ; aucune qualification exhaustive d'accessibilité ou de responsive.
Les bilans d'attente de recette ci-dessous sont historiques et remplacés par
cette décision uniquement pour les périmètres effectivement validés.

## ING-01.2-FIX-02 — cases à cocher corrigées, recette finale attendue

Le retour humain du 23 décembre 2026 valide page principale/KPI, sources
révoquées, historique, reçu, provenance et navigation bidirectionnelle vers la
mesure 43. Ces parcours sont préservés. Le défaut des coches géantes provient
des styles Nebular Checkbox/Icon et de masquage natif absents du thème émis.
[Correction ciblée, preuves et recette FIX-02](ing-01-2-fix-02-checkbox-css.md).

Styles officiels émis uniquement sous `app-ingestion .form-section`, carré
1,25 rem, icône 50 %, SVG contenu. 21 tests Angular ciblés réussis et build réussi ;
CSS hors périmètre inchangé après comparaison. Publication DEV statique :
`main-YYGNFJ3Z.js`, `styles-VW5DPP54.css`, empreintes servies vérifiées par HTTPS,
health/local/plateforme 200. Aucun backend modifié/redémarré, SQL, migration,
action Docker ou donnée de recette. ADMIN préservé ; aucune consolidation Git.
Recette finale humaine attendue ; toutes les réserves et Q-MVP-03/Phase 14 restent
ouverts. Les bilans suivants sont historiques.

## ING-01.2-FIX-01 — harmonisation et provenance, recette humaine attendue

Le 22 décembre 2026, Matar NDIAYE déclare **ING-01.2-A et ING-01.2-B validés
humainement sur les parcours réalisés** : source ING012 TEST ANGULAR,
201/200/200/409, lot `9c88cbe5-5cf5-4501-bf68-9d077254acbf`, mesure 43
(entreprise 2, capteur 5, 42.125 °C suspect, synthetic_test/NOT_QUALIFIED),
navigation, révocation Angular puis 401/admitted=0, preuves conservées.
Ces acquis sont distincts de la recette du correctif suivant.

Les **27 améliorations FIX-01** sont implémentées : UI/SCSS locaux, KPI et
formulaires, limites exactes, permissions historiques des sources révoquées,
connexion API copiable sans secret, jeton masqué/révélation temporaire,
historique/reçus/confirmations harmonisés et provenance en lecture seule dans
le détail d'une mesure avec lien vers le reçu original. Nouvelle lecture serveur
contrôlée par entreprise, sans migration, grant ou écriture métier ajoutés.

Contrôles ciblés : **74 backend**, **19 PostgreSQL isolés**, **174 Angular**
réussis ; deux cas d'assemblage revérifiés sans cumul, build local-auth réussi.
[Bilan des 27 points, empreintes DEV et recette](ing-01-2-fix-01-ui-traceability.md).
DEV publié et vérifié : PID 26776, `main-LZPIZCZU.js`, health/local/plateforme
200, nouvelles routes protégées 401 sans session, écritures génériques 403.
Empreintes de l'entrée et des modules Acquisition/Provenance conformes par HTTPS,
96 ressources du candidat contrôlées ; aucune migration FIX-01.
Aucune nouvelle source ou mesure de recette créée automatiquement. ADMIN préservé.
Consolidation finale différée : recette FIX-01 exclusivement humaine, aucun
Computer Use, commit, merge ou push. Q-MVP-03, Phase 14, X01–X09 et toutes les
réserves ML, industrielles, performance et M12/restauration restent ouverts.
ING-01.1 et ING-01.3 non commencés ; Q-MVP-04 clos uniquement documentairement.
Les bilans ci-dessous conservent leur état historique avant cette validation.

## Bilan antérieur ING-01.2-B — gestion des sources API et historique Angular

Le backend ING-01.2 a été déclaré validé humainement par Matar NDIAYE ; ses
développements, preuves et validations sont préservés. La consolidation est
différée jusqu’à livraison/validation de cette extension sur `codex/ing-01-2`.

Livré : menu **Acquisition de données**, onglets **Sources API** et
**Historique des ingestions** fonctionnels ; **Import CSV — À venir** désactivé.
Noms d’entreprises/actifs, mapping immuable, secrets à affichage unique sans
stockage navigateur, confirmations, reçus/provenance/qualités et liens vers
les mesures. États et SCSS locaux fondés sur le design system existant.

Nouveaux endpoints professionnels sous `/api/v1/ingestion-management`, session,
permissions cumulées et entreprise vérifiées côté serveur. Writer SQL limité,
aucune connexion ou commande opérateur exposée ; aucun grant utilisateur ajouté.
Source/secret gérés par les règles ING-01.2 réutilisées, recontrôle avant commit,
précondition de version après verrouillage, indépendance du canal technique
et blocage générique préservés. Migration ing_0002_management additive.

Preuves : 74 tests backend ciblés, 17 PostgreSQL isolés (dont 11 acquis
revérifiés), 93 Angular réussis ; deux tests d’assemblage finaux revérifiés
sans cumul. Build local-auth réussi, initial 775,34 kB et module Acquisition
différé 50,50 kB ; aucun objectif de performance humaine déduit de ces tailles.
Répétition de migration avec rollback réussie avant application.

Publication finale DEV vérifiée : FastAPI PID 21608, health/local/plateforme 200,
entrée main-CPEG5JAQ.js et module Acquisition chunk-XIYGDHXO.js conformes par HTTPS.
Routes de gestion sans session 401, écriture générique 403, Google 503 attendu.
Migration appliquée, PostgreSQL et ADMIN préservés ; aucune nouvelle donnée de
recette créée automatiquement. Un premier retour applicatif après détection du
refus 503 au lieu de 401 est documenté ; défaut corrigé et reprise finale réussie.

[Fichiers, contrats, état DEV et procédure de recette](ing-01-2-b-source-management.md).
Pas de journal durable des refus, de purge, d’édition de mapping, de CSV ou
de connecteur ajouté. Aucun test visuel ou résultat humain de cette UI acquis.
ING-01.2-B, Q-MVP-03 et Phase 14 restent ouverts ; X01–X09 ne sont pas déclarés
globalement qualifiés. Réserves ML/industrielles, PostgreSQL historiques,
performance, multi-comptes/accessibilité et M12/restauration conservées.
ADMIN préservé ; aucun commit, merge ou push avant validation humaine.

## ING-01.2 — livraison technique, validation humaine attendue

Développement autorisé après Q-MVP-04. Branche `codex/ing-01-2`, base
`a28566a6c5a6e5918d9fab724737b288ce6cb54a`, sans commit/merge/push. Le diff
documentaire Q-MVP-04 est préservé, son état daté est conservé ci-dessous.

Verticale implémentée : source et identité technique → lot JSON → contrôles
stricts/entreprise/capteurs → transaction atomique → Measurement/provenance →
reçu → lecture métier existante. Provisionnement/rotation/révocation opérateur
sans SQL manuel, secret aléatoire conservé uniquement sous forme de condensat,
permissions techniques explicites, aucun grant automatique aux comptes humains.
Écritures génériques toujours fermées, aucune création implicite ou mutation
d’historique, aucun calcul ML déclenché. Aucune interface Angular ou CSV/connecteur.

**74 tests ciblés réussis** (contrats, HTTP, assemblage et régressions de routes),
**11 tests PostgreSQL réussis** en schéma jetable avec séquences locales :
isolation, révocation/rotation, idempotence/collisions, attente de verrou observée,
atomicité/rollback, provenance et lecture métier. Campagnes intermédiaires non
cumulées ; avertissements et erreurs initiales de harnais documentés sans effacement.
Migration DEV additive `ing_0001_admission`, registre indépendant, répétée avec
rollback et qualification avant application. Pas de migration AUTH/RBAC ou build Angular.

Le [rapport ING-01.2](ing-01-2-automated-ingestion.md) détaille contrats, fichiers,
résultats, état DEV, procédure opérateur et scénario humain. Limites explicites :
pas de journal durable des refus, mapping immuable par source, quota des lots
réussis uniquement, retain_until minimal sans purge automatique des preuves.
Les contrôles techniques ne valent pas recette humaine ou qualification industrielle.

DEV : canal dédié activé sur le lanceur existant, migration appliquée et qualifiée,
FastAPI PID 28176, health/local/plateforme 200 ; Google 503 attendu. Bundle
main-VU45WG75.js, PostgreSQL et ADMIN conservés. Une source synthetic_test limitée
au capteur 5/entreprise 2 est préparée, secret initial ni affiché ni conservé :
rotation privée avant recette. Aucune mesure DEV admise par les contrôles techniques.
Premier contrôle d’inventaire non normalisé : retour applicatif, puis reprise
avec comparaison normalisée réussie ; incident détaillé dans le rapport.

ING-01.2 attend la recette et validation de Matar NDIAYE avant consolidation.
X01–X09 restent ouverts malgré les preuves techniques ciblées ; leur campagne
globale d’acquisition reste distincte. Q-MVP-03 et Phase 14 restent ouverts.
Toutes les réserves ML/industrielles, PostgreSQL/concurrence historiques,
performance, accessibilité, multi-comptes et restauration sont préservées,
dont M12 obligatoire avant pilote persistant. ADMIN préservé.

## Q-MVP-04 — clôture documentaire validée le 22 décembre 2026

**Matar NDIAYE, avec son mentor ChatGPT**, a validé humainement le cadrage et
les arbitrages. Le [rapport Q-MVP-04](q-mvp-04-ingestion-framing.md) consigne
l’existant consulté, les décisions, contrats, risques, critères et la proposition
verticale ING-01.2. Référence : main, a28566a6c5a6e5918d9fab724737b288ce6cb54a.

Décisions : socle FastAPI/PostgreSQL ; sources, lots et lignes additifs ; référentiel
et Measurement réutilisés ; lots bornés atomiques ; validation stricte, isolation,
provenance, traçabilité, idempotence ; identités techniques révocables et permissions
explicites ; aucun écrasement ni création implicite ; fuseau obligatoire et UTC ;
qualités dégradées conservées ; pas de conservation permanente des fichiers bruts
par défaut ; volume, fréquence et conservation configurables.

Sans event_id CSV, référence déterministe source/capteur/instant UTC, indépendante
du fichier et de son ordre. Toute collision avec une mesure historique sans
provenance d’ingestion est refusée, même apparemment identique ; aucune attribution
ou modification rétroactive. Les garanties concurrentes restent à implémenter
et démontrer sur PostgreSQL isolé.

Ordre validé, identifiants conservés : **ING-01.2 — socle et API automatisée**,
puis **ING-01.1 — CSV**, qualification **X01–X09**, puis **ING-01.3 — SCADA,
OPC UA, MQTT, Modbus et IoT** selon le pilote. ING-01.2 est la prochaine priorité ;
sa mission de développement reste à valider. Tous les développements sont non commencés.

Clôture de Q-MVP-04 sur son **seul périmètre documentaire**, sans qualification
d’acquisition : X01–X09 restent NON EXÉCUTÉ. Aucun test, build, accès SQL,
migration, Computer Use, changement DEV/ADMIN, commit ou push dans cette mission.
Q-MVP-03 et Phase 14 restent ouverts ; aucun GO global MVP/client/industriel.
Réserves ML, industrielles, performance, PostgreSQL et restauration conservées,
dont M12 obligatoire avant pilote persistant. L’historique ci-dessous reste daté.

## Phase 14 — qualification transversale acceptée avec réserves

Les recettes humaines Q-MVP-03, FIX-01 T01 à T07 et FIX-02 P01 à P04 sont
acceptées sur les scénarios vérifiés, avec réserve de performance. Parcours
transversal en lecture sur G301, administrateur à neuf permissions et Lecteur
à zéro permission, période sans données, restauration après F5, accès direct,
noms réels, refus interentreprises avec session conservée et protection après
déconnexion sont validés. Cette consultation d’états historiques ne constitue
pas une exécution complète des commandes métier de bout en bout.

Avant FIX-02, délai estimé humainement à environ 40–45 secondes. Après FIX-02,
environ 5–6 secondes jusqu’aux données principales selon les vidéos humaines.
Ces estimations ne sont pas instrumentées. L’objectif de trois secondes est
NON SATISFAIT. Le chargement intégral du sélecteur PI n’est pas chronométré.
Aucune nouvelle optimisation n’est engagée par cette consolidation.

GO technique limité au socle testé. Campagnes distinctes conservées sans cumul —
Q-MVP-02 70 backend/16 Angular, FIX-01 73/212, FIX-02 77/155 réussis.
Les correctifs et leur publication DEV sont acceptés sur les parcours observés.
La Phase 14 n’est pas globalement terminée. Les statuts actuels figurent dans
la [matrice M01–M12 / X01–X09](q-mvp-acceptance-matrix.md) et le
[bilan consolidé](q-mvp-qualification-transversale.md).

Failure Risk — GO méthodologique / NO-GO opérationnel. Health Score — GO
descriptif uniquement. RUL — GO méthodologique / NO-GO prédictif et industriel.
Fraîcheur opérationnelle — NOT_QUALIFIED. Qualification industrielle différée.

Admission sécurisée des données industrielles externes ouverte, restauration
effective obligatoire avant pilote persistant, limites historiques PostgreSQL
et concurrence, couverture humaine multi-comptes et accessibilité non exhaustive,
et restauration Google non qualifiée restent conservées.

Suite actualisée le 22 décembre 2026 — cadrage Q-MVP-04 clôturé sur son seul
périmètre documentaire ; ING-01.2 est la prochaine priorité, mission à valider.
Aucun développement engagé. Les priorités et attentes des sections suivantes
restent leur historique daté. Aucun redémarrage DEV, test ou build pour cette
consolidation Git, prévue par commits distincts, ff-only et publication sans force.


## PI-01 — clôture officielle validée le 21 décembre 2026

PI-01, PI-BUG-01 et PI-01-FIX-01 sont validés humainement sur les parcours
vérifiés, avec les 17 améliorations UI/UX et le sélecteur complet par entreprise
et site indépendant de la pagination. Branche conservée
`codex/pi-01-predictive-insights`, base
`c9ef81180c9ca2bcb40025dc77a047a177ac03ca`.

Résultats acquis, sans nouvelle exécution pour consolidation — 19 tests backend,
1 PostgreSQL isolé, 127 Angular initiaux puis 16 Angular ciblés finaux.
Build final local-auth publié le 19 décembre, empreintes vérifiées. Le contrôle
sur disque du 21 décembre conserve main-H7CZ3HHW.js et chunk-VBLLHZYD.js.
PID 3680 et listener 4443 absents au contrôle, sans redémarrage.

Failure Risk reste **NO-GO opérationnel**, Health Score **GO descriptif uniquement**,
RUL **NO-GO prédictif et industriel**, fraîcheur **NOT_QUALIFIED**. Qualification
industrielle différée jusqu’à un pilote adapté. PostgreSQL isolé ne qualifie pas
les performances industrielles. ADMIN préservé à d87acb28.

Voir le [rapport PI-01](pi-01-predictive-insights.md). Prochaine étape — cadrage
Qualification MVP, sur instruction humaine distincte.

## PI-ML-08 — clôture, étapes A, B et C validées humainement

**GO méthodologique. NO-GO prédictif sur FD001. Intervalles prédictifs non
qualifiés. NO-GO opérationnel industriel.** Sur les 15 moteurs de validation,
les MAE en cycles sont de 51,47 pour la médiane constante, 35,03 pour la
médiane d'âge retenue comme baseline, 39,33 pour Ridge et 36,41 pour la forêt
retenue comme candidat.

Le rayon nominal calibré sur 20 moteurs est de **139,39 cycles**, pour une
largeur maximale autorisée de **120 cycles**. Le candidat s'est abstenu sur
les **115 décisions finales** (15 internes et 100 officielles). Les métriques
du candidat émis, le gain apparié et la couverture sont non estimables.
Aucun réajustement après ouverture des résultats finaux. FD001 est simulé,
avec un seul régime et des effectifs de calibration modestes. Le portail
NASA ne spécifie pas la licence de la ressource. Le corpus et les artefacts
restent hors Git.

**8 tests de qualification et 12 tests de campagne réussis** lors des étapes
B et C. La campagne de 12 comprend les huit tests de qualification, auxquels
s'ajoutent quatre nouveaux. Aucune relance lors de la consolidation. Voir la
[qualification FD001](pi-ml-08-b-cmapss-fd001.md) et le
[rapport final RUL](pi-ml-08-c-rul.md). La branche `codex/pi-ml-08-rul` est
conservée. Clôture effective après avance rapide de `main`, publication et
vérification de l'identité des références. DEV et ADMIN préservés.

**Prochaine fonctionnalité prioritaire : PI-01 — Predictive Insights.**
Failure Risk reste non qualifié opérationnellement. Health Score reste
descriptif, avec une fraîcheur `NOT_QUALIFIED`. RUL reste non qualifié,
sans durée ni intervalle opérationnel. La qualification PostgreSQL est
requise avant toute activation opérationnelle. La qualification industrielle
des trois composantes est différée à un pilote adapté. L’état actuel de
PI-01 figure en tête du document.

## PI-ML-07 — clôture, livraison PI-ML-07-A validée humainement

**GO pour la qualification descriptive de la condition observable. NO-GO pour
le Health Score numérique opérationnel.** Le détail EM-01 expose les dernières
observations, les preuves et leurs divergences, la couverture par capteur et
le contexte maintenance. La fraîcheur opérationnelle reste `NOT_QUALIFIED`.
Failure Risk, RUL et les anciens Health Scores restent exclus de la projection.

**52 tests ciblés réussis** lors de la livraison sur SQLite isolé et doubles
de session ASGI. Aucune qualification PostgreSQL ou industrielle. La
qualification PostgreSQL est à prévoir dans PI-01 avant activation
opérationnelle. L'état actuel de PI-ML-08 figure en tête du document.

[Contrat, preuves et réserves PI-ML-07-A](pi-ml-07-health-score.md). Branche
`codex/pi-ml-07-a` basée sur `d554c13a16f89e5cfad136b7137e27d861e1fe71`.
Clôture effective après avancement rapide de `main`, publication et vérification
de l'identité des trois références Git. Branche de développement conservée.
DEV et ADMIN préservés.

## PI-ML-06, FIX-01 et FIX-02 — clôturés, validation humaine du 18 décembre 2026

**GO de conformité méthodologique sur données réelles Backblaze ; NO-GO de
qualification opérationnelle du modèle et du seuil actuels.** Aucune qualification
industrielle client et aucune activation applicative. Améliorations Failure Risk
différées. Le protocole B et ses résultats positifs/négatifs sont conservés :
291/344/398/134 événements, logistique choisie sur validation, 3/134 détections,
AP 0,02156327, Brier calibré 0,0012007728 contre 0,0012020825 naïf sans gain établi.

FIX-02 clôturé en lecture seule : seuil maximum F1 très sélectif, redondances de
features, changements de distribution et calendrier du marqueur opérationnel
constituent des explications possibles, sans causalité unique établie. Le test
chronologique adapté après examen des événements n'est pas confirmatoire aveugle.
Tous les autres risques scientifiques et de provenance/licence restent ouverts.
[Rapport final PI-ML-06 incluant FIX-02](pi-ml-06-backblaze-failure-risk.md),
[arbitrage FIX-01 conservé](pi-ml-06-fix-01-temporal-protocol.md).

20 tests ciblés historiques + 12 nouveaux tests de phase B réussis antérieurement,
aucune nouvelle exécution lors de la consolidation. PI-ML-04 et ses 15 tests,
ses résultats synthétiques et ses réserves sont préservés. Données et artefacts
expérimentaux restent hors Git. Consolidation autorisée : commits code/tests puis
documentation, intégration `main --ff-only`, publication sans force et contrôle
des références ; branche expérimentale conservée. Achèvement Git effectif après
ces opérations. DEV/ADMIN, runtime et bases préservés, aucun déploiement.

La suite décidée lors de cette clôture était PI-ML-07 — Health Score. Son état
actuel figure en tête du document. Les sections suivantes sont historiques.

## PI-ML-06 — phase B exécutée sur B, validation des résultats attendue

Validation humaine de PI-ML-06/FIX-01 et du protocole B acquise le 17 décembre 2026.
Expérience réalisée hors runtime/base : 291/344/398/134 événements, mêmes fenêtres
et purges, prévalence naturelle sur les trois partitions d'évaluation. Logistique
sélectionnée sur AP validation, calibrée exclusivement en août–septembre ; seuil
gelé avant test. Un fit par classifieur, aucun ajustement après test.

Test : **3/134 événements détectés**, 131 manqués, précision 4,48 %, rappel 2,24 %,
AP 0,02156327. Brier calibré 0,0012007728 contre 0,0012020825 naïf ; le faible gain
n'est pas établi par les sensibilités bootstrap appariées. 16 fausses alertes
regroupées / 111360 jours-équipement = 0,14368 pour 1000. SMART 187 détecte 85
événements avec davantage de fausses alertes ; les trois détections du modèle
avaient déjà 187 positif. Aucun gain d'anticipation physique n'est démontré.

**GO de conformité méthodologique de l'expérience ; NO-GO de qualification du
modèle/seuil actuel comme Failure Risk fiable.** Test chronologique adaptatif,
non confirmatoire aveugle ; calibration et indépendance statistique non garanties.
12 nouveaux tests ciblés réussis ; 20 tests historiques conservés. Nouveaux
artefacts dans `D:/integration/industrial-predict/experiments/pi-ml-06/phase-b-run-02/`,
sans déploiement. [Rapport PI-ML-06 actualisé](pi-ml-06-backblaze-failure-risk.md).

Branche dédiée non consolidée ; aucun commit/merge/push avant validation humaine.
Sources et artefacts antérieurs préservés ; DEV/ADMIN et Angular/FastAPI inchangés.
Qualification client et activation applicative non autorisées. Aucune nouvelle
campagne ou mission Health Score/RUL/Predictive Insights n'est engagée.

Les états ci-dessous sont l'historique de qualification/arbitrage.

## PI-ML-06-FIX-01 — protocole B proposé, validation humaine attendue

Arbitrage descriptif du 17 décembre 2026 : les deux découpages demandés conservent
les minima 100/50/50/50 sans réduire les fenêtres ou mélanger les modèles.
**B recommandé : janvier–mai / juin–juillet / août–septembre / octobre–décembre**,
avec **291/344/398/134 événements distincts** sur ST3000DM001. Avis : GO complet
pour la faisabilité méthodologique expérimentale de B, **sans autorisation
d'entraîner avant validation humaine**. A reste possible : 203/196/504/266.

Les frontières sont adaptées après examen des événements : test chronologique
séparé des ajustements futurs, mais aucune indépendance confirmatoire aveugle
revendiquée. Dérive, retraits opérationnels, dépendance entre disques et réserves
de provenance restent ouverts. Aucun entraînement, calibration ou nouveau résultat
de tests logiciels ; les 20 tests PI-ML-06 sont préservés comme historiques.
[Rapport FIX-01](pi-ml-06-fix-01-temporal-protocol.md). Aucun commit/merge/push,
changement DEV/ADMIN ou modification des artefacts `run-01`. Le GO limité ci-dessous
reste le résultat historique exact du protocole nominal.

## PI-ML-06 — phase A Backblaze terminée, GO limité, validation humaine attendue

Étude locale du **17 décembre 2026** : 365 CSV, dont le 2 novembre vide ;
12 582 414 observations, 47 793 disques, 81 modèles, 2205 premiers marqueurs
opérationnels de défaillance. Ces marqueurs incluent des retraits préventifs SMART
et ne constituent pas une vérité indépendante de panne physique.

Périmètre homogène ST3000DM001, cible au prochain jour calendaire, suivi J+1
vérifié, censure, historique complet et purge : 399 / 504 / 237 / **29** événements
en apprentissage / validation / calibration / test. Le test conserve 61 578
observations ; les premières décisions éligibles commencent seulement le 10 novembre.
**GO limité : arrêt avant phase B**, budget exploratoire de test non atteint et
forte évolution du parc. Aucun entraînement, calibrateur, performance ML ou modèle
activable n'est produit. Cela ne constitue pas un NO-GO général de Backblaze.

20 tests ciblés du nouvel adaptateur réussis ; analyses Pandas progressives,
données/matrices/manifestes hors Git, aucun import en base. Les disques après
marqueur sont exclus, les disparitions sans suivi restent censurées. Les limites
de provenance/licence, de politique de retrait et de dépendance restent explicites.
[Rapport PI-ML-06](pi-ml-06-backblaze-failure-risk.md).

Branche `codex/pi-ml-06-backblaze-failure-risk`, base `674aca8` ; aucun commit,
merge ou push avant validation humaine. DEV/ADMIN et les acquis/réserves PI-ML-04
et PI-ML-05 sont préservés. Prochaine étape soumise à arbitrage : protocole Backblaze
révisé, sans entraînement automatiquement autorisé. Aucun début de Health Score,
RUL, Predictive Insights ou qualification industrielle client.

Les sections suivantes conservent les états historiques antérieurs.

## PI-ML-05 — étude de qualification clôturée, NO-GO SCADA-EDP

Décision humaine validée le **17 décembre 2026** : PI-ML-05 est clôturé comme
étude de qualification du corpus SCADA-EDP, **sans entraînement supervisé**.
La phase B n'a pas été engagée ; aucun modèle, score prédictif ou calibrateur EDP
n'a été produit. Ce NO-GO concerne les fichiers locaux étudiés et ne remet pas
en cause l'objectif de validation de Failure Risk sur données industrielles réelles.

Trois blocages scientifiques conservés :

1. Causalité du filtrage F95/F99 non démontrée : paramètres d'ajustement et périodes
   d'apprentissage non traçables, variantes de mêmes observations déjà sélectionnées.
2. Annotations et suivi insuffisants pour qualifier débuts, fins, remises en service
   et négatifs ; alarmes, défauts de capteur et réparations ne sont pas des pannes
   physiques indépendantes. Sept signalements T09 sont sans télémétrie locale.
3. Nombre insuffisant d'épisodes comparables pour apprentissage, validation,
   calibration et test indépendants : au plus sept séquences physiques candidates,
   avant les autres exclusions, aucun corpus supervisé final admissible.

Les réserves de provenance/licence, horodatages, doublons, lacunes et unités du
[rapport PI-ML-05](pi-ml-05-edp-failure-risk.md) restent ouvertes. Les acquis PI-ML-04
sur données synthétiques et ses 15 tests ciblés historiques sont préservés,
sans qualification industrielle client ni activation applicative ; aucune réserve
scientifique ou de provenance/licence PI-ML-04 n'est levée par cette clôture.

**Prochaine mission : PI-ML-06 — Backblaze Failure Risk.** Le corpus candidat
Backblaze Drive Stats 2014 est déclaré téléchargé par l'utilisateur dans
`D:/integration/industrial-predict/datasets/Backblaze-2014/`, mais **pas encore
techniquement qualifié**. Aucun inventaire, audit, test ou entraînement Backblaze
n'est effectué dans cette consolidation ; PI-ML-06 n'est pas commencé.

Consolidation documentaire autorisée : un commit portant uniquement sur le rapport,
ce statut et la roadmap ; intégration `main --ff-only`, publication sans force et
contrôle de l'identité `main` / `origin/main` / GitHub. L'achèvement Git est effectif
après réussite de ces opérations. Branche `codex/pi-ml-05-edp-failure-risk` conservée.
Aucun nouveau développement, test, build, téléchargement, accès PostgreSQL,
changement ou redémarrage DEV ; ADMIN contrôlé en lecture Git seulement et préservé.
Datasets et artefacts volumineux restent hors Git. La suite nécessite une nouvelle
mission humaine ; les sections suivantes conservent leurs états historiques datés.

## PI-ML-04 — validation méthodologique expérimentale, 16/12/2026

**Failure Risk : validation méthodologique expérimentale réussie sur données
synthétiques, sans qualification industrielle ni activation applicative.**
Validation humaine acquise le **16 décembre 2026**, sur les résultats du 15 décembre.
La consolidation Git est autorisée ; son achèvement est effectif après les commits,
l'intégration `main --ff-only`, la publication sans force et la vérification de
l'identité de `main`, `origin/main` et du hash GitHub. La branche
`codex/pi-ml-04-failure-risk` est conservée. Code expérimental : commit `89aff82`.

Les cinq CSV Azure PdM sont lus directement par Pandas, hors base : 100 machines,
876100 mesures horaires, 761 défaillances et 718 épisodes agrégés. Adaptateur
expérimental indépendant, réutilisation des features/classifieurs/évaluateur
existants sans modification des composants historiques. Horizon 24 h, données
strictement passées, censure/exclusions, quatre partitions chronologiques et purge.
Train/validation/calibration/test : 409018 / 145648 / 143296 / 143977 observations
éligibles ; 332 / 120 / 112 / 114 épisodes représentés.

Random Forest sélectionnée sur validation ; calibration indépendante sur
septembre-octobre. Test novembre-décembre : AP 0,9939705, F1 0,969697, Brier brut
0,0033021 puis calibré 0,0009420. Dénominateur événementiel distinct : **111 épisodes
entièrement évaluables**, trois partiels exclus de ce seul dénominateur ; 111
détectés, sept fausses alertes regroupées sur **143959 heures-machine**, anticipation
médiane 23 h. Aucune assimilation à une détection de 100 % des pannes industrielles.

**15 tests ciblés réussis lors de PI-ML-04**, campagne historique non relancée pour
la consolidation. Aucun entraînement, suite globale, build, accès PostgreSQL,
déploiement du modèle, modification ou redémarrage DEV dans cette consolidation.
ADMIN est uniquement contrôlé en lecture Git, sans modification. Aucun contrôle
de recette navigateur ni validation industrielle déduit des contrôles techniques.

Datasets et artefacts restent hors Git :
`D:/integration/industrial-predict/datasets/azure-pdm` et
`D:/integration/industrial-predict/experiments/pi-ml-04/run-01`.
Empreintes des CSV, du source entraîné et des artefacts vérifiées lors de la
consolidation ; conformes. Aucun binaire ML, résultat volumineux, temporaire ou
secret inclus dans les commits. [Rapport, protocole et réserves PI-ML-04](pi-ml-04-failure-risk.md).

Réserves explicites : corpus synthétique, machines connues seulement, observations
corrélées et une seule chronologie ; horaires arrondis/naïfs et disponibilité
historique non attestée ; convention de réparation, 18 défauts de concordance
défaillance/remplacement ; calibration imparfaite et coûts métier non validés.
L'origine des copies locales et leur identité à une version amont ne sont pas
authentifiées ; la licence MIT du dépôt Microsoft ne certifie pas la licence des
copies locales, dépourvues de manifeste d'acquisition et de licence locale.
Aucune redistribution des CSV. Toutes les réserves historiques ci-dessous restent
conservées ; cette validation ne vaut ni qualification client ni production.

Orientation actuelle : qualification ML préalable à Predictive Insights. Aucune
nouvelle mission PI-ML-05, Health Score, RUL ou Predictive Insights engagée.
Les priorités et états des sections suivantes sont leur historique daté.

## AN-01, FIX-01 et FIX-02 — clôture finale, 15/12/2026

Validation humaine finale déclarée par l’utilisateur le **15 décembre 2026**
pour AN-01, AN-01-FIX-01 et AN-01-FIX-02. Statut final du lot : **clôturé**,
effectif après réussite des quatre commits, de l’intégration `--ff-only` dans
`main` et de sa publication GitHub. Cette validation humaine ne remplace pas les
preuves techniques et ne constitue pas une qualification commerciale, industrielle
ou WCAG exhaustive.

Périmètre accepté : six dimensions descriptives (état/fiabilité des équipements,
évolution anomalies/alertes, performance des interventions, efficacité documentée
R102.5, coûts/arrêts documentés, qualité/couverture des données), périodes rapides
7/30/90 jours et personnalisée, UTC/offsets/microsecondes et maximum 365 jours,
filtres entreprise/site/équipement, KPI, distributions et histogrammes, navigation
vers Surveillance des équipements, Alertes, Maintenance et Recommandations.
AN-BUG-01 et AN-BUG-02 sont validés sur les parcours humains ; AN-UX-01 à AN-UX-18
sont acceptés. La cause initiale du scénario AN-BUG-02 avec site explicitement
sélectionné n’a pas été reproduite avant correction : cette réserve de diagnostic
reste ouverte, malgré le bon fonctionnement final confirmé par l’utilisateur.

Les commandes autonomes `start-dev.ps1`, `stop-dev.ps1`, `status-dev.ps1` et leur
helper sont livrés avec la procédure [DEV](dev-runtime.md). Elles réutilisent
conteneur/volume, TLS, lanceur HTTPS et dernier Angular publié ; aucun nouvel
environnement. Leurs scripts restent inchangés pendant cette consolidation.

### Preuves techniques existantes — campagnes distinctes

| Livraison | Campagne déjà réalisée | Résultat |
|---|---|---|
| AN-01 | Backend ciblé | 24 réussis |
| AN-01 | PostgreSQL isolé | 3 réussis |
| AN-01 | Angular ciblé | 131 réussis |
| FIX-01 | Angular ciblé | 153 réussis |
| FIX-02 | Angular ciblé | 63 réussis |
| FIX-02 | Distribution revérifiée après ajustement du contraste | 10 réussis, sans cumul |

Aucune addition des campagnes Angular successives comme tests uniques. Build
FIX-02 final réussi et 91 ressources HTTPS conformes à la dernière publication.
Les tests et lectures de qualification passés ne sont pas relancés pour consolider.

### État DEV contrôlé pour la consolidation

Le 15/12/2026 : FastAPI **PID 27660**, listener HTTPS `127.0.0.1:4443` et Docker
actifs. Health, readiness locale/plateforme et `/analytics?company_id=2` : HTTP 200.
Bundle réellement servi `main-SSPIJNYK.js`, SHA-256
`f30aaec2d4cb2422a5ac23551b3ee6f3dc5cdc2b7b1b56533f4e7b845bf4f787`.
Contrôle léger via processus Windows, Docker et HTTPS uniquement : **aucun SQL,
test, build, redémarrage, republication Angular ou modification métier**.
Les 91 ressources ont été qualifiées lors de FIX-02 ; la consolidation vérifie
leur préservation locale et l’empreinte du bundle servi sans refaire cette campagne.

### Réserves conservées

24 tests historiques Dashboard bloqués à la préparation SQLite sur des contraintes
PostgreSQL ; réserves historiques des fonctionnalités précédentes, Google readiness
désactivée/503 et incident Windows 10054. Données synthétiques et absence de
qualification industrielle/causalité réelle ; pas de devise commune qualifiée,
ni MTBF/MTTR/ROI/disponibilité industrielle déduits des données partielles. État
actuel distinct d’activité sur période, dénominateurs/couvertures et inconnus
conservés, évaluations insuffisantes distinctes des absences d’évaluation et pas
de taux global d’efficacité faute de comparabilité. Catégories absentes du DEV
qualifiées uniquement par tests ciblés ; aucune donnée créée pour les simuler.
Qualification multi-comptes/multi-entreprises, multipage, responsive/accessibilité
non exhaustive et aucune qualification exhaustive WCAG, même après acceptation
humaine des parcours. Démarrage avec Docker Desktop complètement arrêté et
redémarrage Windows complet non qualifiés par une nouvelle preuve.

**Prochaine fonctionnalité métier prioritaire : Predictive insights.** Aucun
cadrage ou développement engagé dans cette consolidation.
[Contrat AN-01](an-01-analytics.md), [FIX-01](an-01-fix-01.md),
[FIX-02](an-01-fix-02.md), [commandes DEV](dev-runtime.md).

## Historique avant consolidation

Les sections suivantes relatent les états et réserves au moment des livraisons.
Les mentions « recette attendue », « ouvert », anciens bundles/PID et absence de
commit concernent ces étapes historiques ; le statut ci-dessus fait référence.


## AN-01-FIX-02 — finitions publiées, validation humaine finale attendue

Livraison frontend du 14/12/2026 sur `feature/an-01-analytics`. L’utilisateur
confirme désormais AN-BUG-01 et AN-BUG-02 résolus sur ses parcours validés ;
les réserves de diagnostic FIX-01 ci-dessous décrivent leur état historique.
Périodes actives plus visibles, couleurs sémantiques Nebular compilées, histogrammes
adaptés au conteneur, boutons medium, espaces, responsive et accessibilité affinés.
Aucun changement backend, calcul/API, migration, donnée ou style global.

**63 tests ciblés réussis sur trois fichiers** ; après ajustement du token de
succès pour le contraste, **10 tests de distribution revérifiés**, non additionnés.
Un seul build final et une publication DEV, aucun redémarrage. Bundle servi
`main-SSPIJNYK.js`, SHA-256
`f30aaec2d4cb2422a5ac23551b3ee6f3dc5cdc2b7b1b56533f4e7b845bf4f787`.
PID 27660 ; 91 ressources HTTPS conformes, health/readiness locale et plateforme
HTTP 200. Données/acquittements, ADMIN, TLS, scripts DEV et leur documentation,
autres travaux et HEAD/main/index préservés. Aucun commit, merge ou push.

Les simulations de largeur et contrôles de tokens ne sont pas une recette visuelle
ou une qualification WCAG exhaustive. Validation humaine à 360/768/1024/1440 px,
clavier et rendu final attendus ; réserves historiques conservées. AN-01 reste ouvert.
[Rapport des sept points et parcours humain](an-01-fix-02.md).


## AN-01-FIX-01 — correctif publié, recette humaine finale attendue

Livraison corrective intégrée du 14/12/2026 sur `feature/an-01-analytics`.
Navigation interne réparée (ancres résolues contre la base `/`), transfert
Maintenance fondé sur le périmètre appliqué validé et site parent complété pour
un équipement sélectionné avec tous les sites ; contrôles de périmètre conservés.
Le scénario humain de perte avec site explicitement choisi n’a pas été reproduit
par le test initial du parcours réel : cause non établie, reconfirmation requise.
Treize améliorations de présentation livrées, options des graphiques activées
uniquement dans Analytics, aucun changement backend ou calcul métier.

Campagne finale : **153 Angular ciblés réussis sur six fichiers**, distincte des
campagnes AN-01 antérieures. Un seul build `local-auth` et une publication DEV,
sans redémarrage. Bundle servi `main-LC3UGE54.js`, SHA-256
`4fe65cfe683ce29987b2f0ab9ff646e9ba9958f133ed22135d103c410ad5d0ea`.
PID 27660 ; 91 ressources HTTPS conformes, health/readiness locale et plateforme
HTTP 200. Données/acquittements, TLS, ADMIN, travail AN-01 hors correctif,
scripts/documentation de gestion DEV, HEAD/main/index préservés.
Lectures métier aux bornes historiques identiques : références 7/30/90 inchangées.

La recette humaine initiale est acquise pour les indicateurs, périodes et liens
Equipment/Alertes/R102 sur le jeu observé. La recette finale de ce correctif,
le responsive et l’accessibilité rendus restent humains. Réserves historiques
conservées ; aucune clôture AN-01, aucun commit, merge ou push.
[Rapport des quinze points, preuves et parcours](an-01-fix-01.md).


## AN-01 — Analyses métier, développé et publié pour recette humaine

Cadrage et développement autorisés le 14/12/2026, branche
`feature/an-01-analytics` depuis `a798e0b029c77108df70e477757e91f1cdb7af0a`.
GET professionnel `/api/v1/analytics` en lecture seule, quatre permissions
cumulées, filtres entreprise/site/équipement et période UTC [début, fin), 365 jours
maximum. Six sections métier, déduplication AL-01 et dernières évaluations R102.5,
classement, couverture et provenance ; aucun nouveau moteur, workflow ou migration.
Page lazy `/analytics`, menu « Analyses métier », périodes 7/30/90 et 30 par défaut,
styles/composants partagés, routage et admission explicitement raccordés.

Campagnes distinctes : 24 backend isolés, 3 PostgreSQL en schéma jetable,
131 Angular ciblés réussis ; aucun cumul. Réserve : 24 tests historiques Dashboard
bloqués à la préparation SQLite sur des contraintes PostgreSQL antérieures ;
contrat Dashboard réutilisé qualifié sur PostgreSQL séparément.
Build local-auth réussi, `main-GJUSLXKM.js`, SHA-256
`2fa7d40c79c5fb47bed821bcc6e009a72978a694f6d7339c786c0db7bc4de471`.
Activation par le lanceur existant (aucun listener 4443 avant activation), PID 13908 ;
publication vérifiée : 91 assets HTTPS conformes, health/readiness locale et
plateforme HTTP 200, endpoints sans session refusés en 401. Empreintes métier,
acquittements, ADMIN, TLS/configuration et main préservés. Les contrôles autorisés
isolés et les lectures SQL app ne remplacent pas la recette HTTPS/Angular humaine.

Recette visuelle/fonctionnelle exclusivement humaine, aucune clôture AN-01,
aucun commit, merge ou push. Predictive insights reste futur, sans démarrage.
Les réserves historiques et la provenance synthétique restent conservées.
[Contrat, formules, qualification et parcours humain](an-01-analytics.md).
Les sections suivantes conservent l’historique des livraisons précédentes.


## AL-01 — clôture officielle, 13 décembre 2026

AL-01 livré et validé : projection des anomalies P101 enregistrées, trois GET
liste/indicateurs/détail et acquittement minimal séparé, migration additive,
permissions/isolation, routage professionnel corrigé et onze améliorations UI/UX.

Validation humaine acquise : première recette de 13 contrôles, puis
14/14 contrôles pour AL-UX-01 à AL-UX-10, puis confirmation du fonctionnement
final des filtres AL-UX-11 dans l’autorisation de consolidation. Recette visuelle
exclusivement réalisée par l’utilisateur avec son mentor ChatGPT ; les tests
automatisés isolés et les contrôles HTTPS constituent des preuves distinctes.

Candidat DEV final validé : `main-RUX4IK2Y.js`, SHA-256
`95cc37dafaf5cd099b8c2cebce5f27073ccaf0151bbe0692b3d08fe4de0f1c02`. Contrôle léger de consolidation : bundle réellement
servi en HTTPS conforme, health/readiness locale et plateforme HTTP 200,
FastAPI PID **18148** inchangé. Aucun test, build, republication Angular,
redémarrage, migration, SQL ou écriture de données pendant la consolidation.

Campagnes historiques réussies, séparées sans addition : 35 backend isolés,
2 PostgreSQL isolés, 119 Angular livraison initiale, 46 routage, 83 AL-UX-01 à 10,
27 AL-UX-11. Aucune campagne relancée pour cette consolidation.

Le statut de clôture est effectif après réussite de l’intégration `--ff-only`,
de la publication GitHub sans force-push et de la vérification de l’identité de
main local/distant en fin de mission. La branche `feature/al-01-alerts` et le
worktree ADMIN sont conservés. Aucun nouveau développement engagé.

**Prochaine fonctionnalité prévue : Analytics**, sans démarrage dans cette mission.
Réserves conservées : données synthétiques et absence de qualification
industrielle réelle ; pagination multipage ; qualification multi-comptes et
multi-entreprises non exhaustive ; responsive/accessibilité non exhaustifs,
dont retours à la ligne possibles des boutons Consulter aux très faibles largeurs ;
readiness Google désactivée HTTP 503 historique ; incident Windows 10054 ;
réserves antérieures documentées EM-01/R102/AUTH/ADMIN. La clôture AL-01 ne vaut
pas qualification commerciale ou de production complète.
[Dossier final AL-01](al-01-alerts.md). Les sections suivantes retracent les
livraisons antérieures ; leurs demandes de recette ou d’autorisation sont historiques.

## AL-01 — Corrections UI/UX regroupées, validation finale à réaliser

La première recette humaine de 13 contrôles est confirmée réussie par
l’utilisateur sur le candidat de routage `main-NTZDT3CL.js`. #40 est acquittée
par admin@entreprise2.com le 13/12/2026 à 13:18:14.251318 UTC ; #29 reste nouvelle,
R102 #4 ACTION_REQUIRED et Maintenance #8 completed (état communiqué, aucune
écriture métier pendant les corrections).

Dix corrections frontend : sélecteurs UTC exacts, dates métier à la seconde,
KPI critique indisponible « — », terminologie des preuves, volets compacts,
retrait des KPI globaux du détail et de leur requête, statistiques sources
sans agrégation de témoins divergents, précision métier et JSON conservé,
défilement/focus accessible vers la recommandation R102 après chargement.
83 tests ciblés réussis dans cinq fichiers, distincts des campagnes historiques.
Build local-auth réussi et publication vérifiée : `main-NM322LAN.js`, SHA-256
`a1b34e0319bf910c0db93bf3dc12e443eaba7b88e9ab378fcf1778fdaae48bf2`.
88 assets HTTPS conformes ; health/readiness locale et plateforme HTTP 200,
FastAPI PID 18148 inchangé. Backend, données, TLS, ADMIN et références Git
préservés, aucun SQL ni redémarrage. [Rapport détaillé](al-01-ux-corrections.md).
AL-01 non clôturé, validation humaine finale des corrections attendue.
Les sections de livraison ci-dessous sont historiques ; aucune réserve
antérieure n’est levée implicitement. Aucun commit, merge ou push.


## AL-01 — correctif de recette n°1, routage authentifié

Cause exacte de la 404 : `alerts` omis de la sélection des routes professionnelles
PREPARATION_ROUTES, malgré sa présence dans le menu et l’arbre général. Entrée
ajoutée sans changer guards, permissions ou wildcard. 46 tests Angular ciblés
réussis, dont sept nouveaux cas sur l’arbre authentifié réel ; build local-auth
réussi, candidat `main-NTZDT3CL.js`, SHA-256
`af592b85c12c58859ddc3d09e4e8110f7d8c5d0f13c99917d35457705c680b75`.
Republication Angular vérifiée : 88 assets HTTPS conformes, health/readiness/pages
HTTP 200, FastAPI PID 18148 maintenu sans redémarrage ; ADMIN et TLS préservés.
Aucun backend, SQL, migration, acquittement, commit, merge ou push dans ce correctif.
Recette visuelle exclusivement humaine, AL-01 non validé/non clôturé.
[Rapport](al-01-routing-fix-01.md).

## AL-01 — Alerts MVP, livraison pour recette humaine (13 décembre 2026)

Développement sur `feature/al-01-alerts` depuis `0dd5a5247f808b934904f049bde95db25d7e21d3`.
Centre d’alertes intégré Angular/FastAPI : projection des anomalies P101 persistées
et témoins R102, une alerte par observation, acquittement indépendant NEW/ACKNOWLEDGED
avec premier auteur/date serveur, unicité/concurrence/immutabilité. Consultation
avec les trois droits de lecture EM-01 ; acquittement avec maintenance:write en plus.
Migration additive `al_0001_acknowledgements`, aucun grant de membre ni modification
de P101/R102/Maintenance. Liste avec indicateurs/filtres/tri/pages, détail et preuves,
confirmation réelle, états/permissions, styles Nebular/tokens/composants existants.

Campagnes finales séparées : 35 backend isolés, 2 PostgreSQL dans un schéma jetable,
119 Angular ; aucun cumul. Un build local-auth réussi, `main-HBVMPD6B.js`, SHA-256
`9084168879b94cc676135188ba658785ded7d85dcdfffc0a10ec20635b58b5ba`.
Migration appliquée ; publication DEV réussie, 88 assets HTTPS conformes,
FastAPI **PID 18148**, health/readiness locale/plateforme HTTP 200, pages Alertes
HTTP 200 et API sans session refusées en 401. Données/permissions historiques,
PostgreSQL, TLS/configuration et ADMIN préservés ; aucun acquittement de recette créé.
Les tests authentifiés isolés et projections SQL restent distincts de la recette
humaine HTTP/UI à réaliser, [rapport AL-01](al-01-alerts.md).
Aucun Computer Use ou recette navigateur automatisée.
Validation humaine attendue ; AL-01 non clôturé, aucun commit/merge/push.
Les réserves historiques, la provenance synthétique et les limites de classification
critique/multipage/multi-comptes/responsive restent conservées.

## Livraison finale EM-01 et EM-01 FIX-01 — 12 décembre 2026

**Validation humaine fonctionnelle et UI/UX acquise**, explicitement confirmée
par l’utilisateur. La livraison comprend la surveillance des équipements et son
harmonisation UI/UX, sans nouveau changement fonctionnel pendant la consolidation.
Deux GET agrégés, session et entreprise autorisées, permissions cumulées
`assets:read`, `measurements:read`, `predictions:read`, isolation multi-entreprises
et réutilisation de P101/R102/Maintenance existants ; aucune migration ni nouveau
moteur IA. Liste avec KPI/filtres/pagination ; fiche en cinq onglets, graphiques
datés et gradués, témoins regroupés par observation sans assimiler leurs nombres
à des anomalies physiques distinctes, liens vers R102 et Maintenance.

DEV validé : `main-MN4HK6OE.js`, SHA-256
`f3a2c47318deab5a137851833dd0d39ec46513817ed076bb170475f1d3b058fd`,
FastAPI **PID 6488**. 83 assets vérifiés en HTTPS lors de la publication FIX-01.
Résultats historiques séparés : **41 backend ciblés EM-01**, **117 Angular EM-01**,
**130 Angular FIX-01** ; aucun cumul et aucune nouvelle campagne de consolidation.
Le parcours initial G301 → R102 #4 → Maintenance #8 a été techniquement observé
avant FIX-01 ; la reprise technique du correctif a atteint R102 #4, puis a été
interrompue avant Maintenance #8. La validation finale du nouveau rendu et des
fonctions est humaine ; elle ne transforme pas cette reprise en contrôle automatisé achevé.

Consolidation autorisée : commits backend/frontend/documentation, intégration
`main --ff-only`, publication GitHub sans force, branche EM-01 conservée. La
publication réussie et l’identité des hashes local/distant prononcent la clôture
officielle d’EM-01 et FIX-01 dans le bilan final. ADMIN est préservé.

Réserves conservées : multipage et comparaison entre plusieurs comptes non
qualifiées dans DEV ; responsive/accessibilité non exhaustifs ; boutons Consulter
susceptibles de passer sur plusieurs lignes à largeur fortement réduite ; données
de qualification synthétiques ; readiness Google désactivée (503) ; callbacks
Windows 10054. Les réserves antérieures à EM-01 restent ouvertes, notamment
restauration réelle non testée, efficacité physique non démontrée, refus d’écriture
par compte actif de lecture seule non qualifié dans DEV, Schannel, admission des
courses, fixtures immuables et anciennes attentes routage/SQLite. Les références
de bundle/PID et attentes de validation des sections suivantes sont historiques.

**Règle permanente :** Codex assure développement, tests automatisés ciblés, build,
publication autorisée et consolidation Git. La recette visuelle/fonctionnelle
dans le navigateur relève exclusivement de l’utilisateur avec son mentor ChatGPT.
Pas de Computer Use pour ces recettes sans demande explicite de l’utilisateur.

Dossiers : [EM-01](em-01-equipment-monitoring.md), [EM-01 FIX-01](em-01-fix-01-ui.md).

## Livraison finale R102.5 et FIX-01 — 9 décembre 2026

**Parcours principal validé humainement dans Angular DEV réel.** L’utilisateur
confirme : déclaré Résolu, observé Données insuffisantes, troisième évaluation
réelle sur #8, conservation des précédentes et persistance après actualisation ;
badges/boutons/sections harmonisés, timeline verticale et détail de l’évaluation
n°3 ; fenêtres, critères, limitations, sources/preuves, versions des règles et
de P101, acteur, identifiant technique, SHA-256, JSON et horodatages consultables.
FIX-01 est visible après rechargement du document Angular.

Le bundle publié reste `main-BG6VJKIY.js`, FastAPI PID **19804**, migration
`r102_0006_effectiveness`, PostgreSQL 17.10, ACL/RBAC et historique conservés.
Le hash/nom du bundle actif après ce dernier rechargement n’a pas été confirmé
de nouveau par la console ; la visibilité de FIX-01 est attestée humainement.
Consolidation Git autorisée, branche `codex/r102-5-effectiveness` conservée ;
clôture effective à publication réussie dans main et identité local/distant vérifiée
dans le compte rendu final. Aucun rebuild, redémarrage, SQL, migration ou
republication pour cette consolidation ; aucune suite qualifiée relancée.

Résultats historiques **séparés, sans addition** : 137 backend ciblés ; 163 Angular
initiaux ; 47 Angular FIX-01 avec recouvrements. Qualification PostgreSQL/HTTPS,
cascade CSS et publication documentées dans leurs rapports, sans total inter-suites.

Réserves maintenues : restauration effective non testée ; aucune preuve physique
d’efficacité avec les données synthétiques ; refus d’écriture par membre actif en
lecture seule non testé en DEV (tests isolés) ; consultation manuelle n°1/n°2,
fermeture du détail et restitution du focus non attestées ; responsive et clavier
non entièrement qualifiés manuellement ; pas de nouvelle recette humaine #9 ;
hash du bundle actif non relu après le dernier rechargement. Les réserves
antérieures (Schannel, admission des courses, fixtures immuables, 12 attentes de
routage et 13 intégrations SQLite anciennes) ne sont pas déclarées résolues.

Bilans : [R102.5](r102-5-effectiveness.md), [FIX-01](r102-5-fix-01-ui.md),
[publication](r102-5-fix-01-publication-check.md).
Les sections suivantes sont l’historique des étapes antérieures, dont les attentes
de validation sont remplacées uniquement dans les limites précisées ici.

## R102.5 FIX-01 — publié, validation visuelle finale attendue

Le retour humain sur #8 confirme Résolu / Données insuffisantes, création d’une
troisième évaluation, conservation des deux précédentes et tri antéchronologique.
FIX-01 corrige la sélection automatique peu perceptible : timeline verticale,
détail explicite sous chaque entrée, numéro/date, preuves associées, fermeture et
retour du focus. Le résumé du dernier résultat reste indépendant de l’historique
consulté. Badges et boutons alignés sur Maintenance, fenêtres/critères/limites
et sources réorganisés, nombre connu d’évaluations dérivé du contrat append-only.

47 tests Angular ciblés réussis (efficacité 19, badges 15, exécution 13), contrôle
de cascade Sass/DOM, un seul build local-auth et publication **main-BG6VJKIY.js**.
76 ressources HTTPS vérifiées, health/readiness 200, frontend précédent sauvegardé.
**FastAPI PID 19804 inchangé**, backend/configuration/TLS conformes aux empreintes.
Aucun accès direct PostgreSQL, migration, ACL/RBAC ou évaluation modifiée ; aucun
accès ADMIN, commit, merge ou push. La session authentifiée n’était pas disponible
dans le navigateur de contrôle : rendu privé et responsive graphique complet
restent à l’utilisateur. [Rapport et recette FIX-01](r102-5-fix-01-ui.md).

## R102.5 — activé en DEV, validation humaine attendue, 9 décembre 2026

Implémentation sur `codex/r102-5-effectiveness`, depuis main propre
`d98ec4032a3bd88721cdc51913c64af7ff1b6607`, égal à la référence locale origin/main
lors du contrôle initial (sans fetch). Worktree ADMIN conservé.
Trois routes Maintenance, agrégation de preuves P101 et fiche Angular intégrée ;
quatre états observés, déclaration de clôture distincte, historique versionné,
preuves et acteur, absence de faux succès pour les données insuffisantes.

Après autorisation explicite, sauvegarde vérifiée (33 tables, catalogue complet,
lecture intégrale), migration additive `r102_0006_effectiveness` appliquée et ACL
sur les nouveaux objets seulement. Aucun nouveau droit RBAC. PostgreSQL 17.10
conservé, FastAPI redémarré une fois avec le lanceur existant : PID 11040 → 19804.
Bundle `main-R4WRELS5.js` publié ; 76 ressources HTTPS vérifiées par empreinte/MIME.
Health et readiness locale/plateforme : 200. Configuration, TLS, droits, données
historiques et worktree ADMIN préservés. Aucun commit, merge ou push.
Qualification finale : **137 tests backend ciblés**, **163 tests Angular** sur
quatre fichiers exécutés séquentiellement ; résultats séparés, sans addition des
reprises. Ces suites n’ont pas été relancées pour l’activation ; aucun nouveau
build. Initial 730,56 ko, fiche Maintenance différée 69,36 ko, budgets inchangés.
La qualification détaillée et les limites figurent dans le
[rapport R102.5](r102-5-effectiveness.md). Qualification PostgreSQL/HTTPS ciblée :
évaluations #1/#2 sur intervention #8, #3 sur #9, toutes INSUFFICIENT_DATA ;
persistance, historique, empreintes, immutabilité, ACL et isolation vérifiés.
Admission par session technique éphémère sur le compte existant, supprimée après
les contrôles ; aucune connexion humaine par mot de passe revendiquée. Aucun
compte actif de lecture seule disponible pour qualifier ce refus en DEV ; les
tests isolés le couvrent, sans changement de RBAC. **La recette Angular réelle
humaine reste à l’utilisateur ; elle n’est pas déclarée validée.**

Limite métier déterminante : P101 exige dix références quotidiennes exactes et
une provenance vérifiée. La recette synthétique actuelle ne qualifie pas des
mesures physiques ; elle produit `INSUFFICIENT_DATA` pour R102.5. Une fenêtre de
72 h sélectionne les cibles, sans réduire l’historique exigé par P101.

## Livraison finale — R102.4-B, 9 décembre 2026

Cycle Maintenance planned → in_progress → completed intégré à la fiche existante,
affectation éligible et droits entreprise conservés, clôture explicite et audit
immuable. Migration r102_0005_execution déjà qualifiée et active ; concurrence SQL
réelle et HTTP avec gagnant commité, conflits de version et unicité d'événement.
Tri Maintenance corrigé avant pagination ; harmonisation UI et correctifs Actualiser/
dates métier terminés, sources ISO et précision des filtres conservées.

Recettes humaines #8/#9 réalisées le 08/12 : completed, version 2, RESOLVED,
responsable utilisateur 1, deux événements chacune, liens R102 intacts. Validation
visuelle du 09/12 : Actualiser lisible/contrasté, dates à la seconde UTC, badges,
tri décroissant, fiche #9, historique et provenance satisfaisants. Pas de validation
humaine spécifique de #8 après le dernier correctif ni de responsive complet.

Résultats conservés séparément : 62 backend et 168 Angular initiaux ; 69 cas backend
FIX-01 ; 13 groupes PostgreSQL et 5 groupes HTTP ; UI-01 backend 15, Angular par
fichier 58/69/12/26/11 ; UI-FIX-01 Angular 167. Ne pas additionner ces campagnes.
DEV : PID 11040, main-ZILWHRWJ.js, 76 ressources HTTPS précédemment vérifiées.
Aucun nouveau test, build, accès SQL, processus ou déploiement lors de consolidation.

**Clôture effective à la publication sur main du commit contenant ce bilan et à
l'identité vérifiée des hashes local/distant.** Voir le [rapport final](r102-4-b-execution.md).

Réserves maintenues : restauration non testée, Schannel, login mot de passe non
qualifié lors des courses HTTP, UNRESOLVED automatisé seulement, trois fixtures
immuables conservées, responsive non qualifié visuellement, #8 non revue après
UI-FIX-01, 12 attentes de routage en échec et 13 tests SQLite bloqués antérieurs.

## Historique de livraison avant consolidation


## R102.4-B-UI-01 — publié, validation visuelle finale attendue

Recettes humaines du 08/12/2026 : #8 et #9 completed, version 2, RESOLVED,
responsable utilisateur 1, deux événements chacune ; arrêts déclarés 60/120 min,
coûts 25000/50000 sans devise. Données et liens R102 contrôlés en lecture seule,
strictement conservés avant/après publication. UNRESOLVED couvert automatiquement,
pas réalisé humainement.

Harmonisation Maintenance : badges, liste/dates/filtres, fiche et détails sources,
formulaires/confirmations, validation précise et coût avec espaces de milliers,
notifications et timeline. Seul correctif backend : tri created_at DESC, id DESC
avant pagination, qualifié sur PostgreSQL READ ONLY. Tests ciblés Angular par
fichier : liste 58, fiche 69, exécution 12, présentation 26, badges 11 ; backend 15.
Résultats séparés, sans addition avec les suites antérieures.

Un build final publié main-IV5NHQKY.js, 76 ressources HTTPS vérifiées ; ancien
build sauvegardé. FastAPI PID 11040 après le seul redémarrage nécessaire au tri ;
health/readiness 200. Aucune écriture PostgreSQL, migration, permission ou TLS
modifié ; sources toujours non commitées. Nouvelle UI et responsive à valider
humainement. Voir [rapport](r102-4-b-execution.md).

### Historique FIX-01 et activation

## R102.4-B-FIX-01 — activé techniquement, recette humaine attendue

Le 8 décembre 2026, l'éligibilité reprend le mode de verrouillage du magasin de
sessions : SQL direct qualifié en postgresql, fonctions existantes en b2b, refus
sans fallback en cas d'erreur. 69 cas backend distincts ciblés réussis (dont un
rendu offline relancé seul avec son chemin d'import). 13 contrôles PostgreSQL
réels réussis ; démarrage et clôture concurrents avec attente constatée et gagnant
réellement commité. Deux courses HTTPS : un 200/un 409 par transition, événement
unique, admission par sessions synthétiques éphémères sur comptes existants.
Migration déjà appliquée r102_0005_execution non rejouée ; sauvegarde intacte,
restauration non testée. Backend PID 8688 ; candidat main-YOJZYQBW.js publié sans
rebuild ; 76 ressources HTTPS vérifiées. #8/#9 planned sans événement et liens
R102 préservés. Aucun changement de permission/configuration/TLS ni commit.
Trois fixtures commitées immuables de qualification conservées, fixture vide et
sessions nettoyées. Recette visuelle et transitions #8/#9 réservées à l'utilisateur.
Voir [rapport](r102-4-b-execution.md#r1024-b-fix-01--correction-et-reprise-réussie-8-décembre-2026).

### Historique de la première tentative d'activation

### R102.4-B — activation initialement arrêtée sur incompatibilité de verrouillage

Le 8 décembre 2026, sauvegarde vérifiée puis migration `r102_0005_execution`
appliquée. La qualification a rencontré l'appel inconditionnel à b2b_lock alors
que le DEV utilise le mode postgresql sans ce schéma. Aucun correctif de code,
redémarrage ni publication. Les fixtures créées ont été nettoyées de façon ciblée ;
0 suivi/événement, #8/#9 toujours planned, empreintes métier initiales conservées.
La concurrence PostgreSQL/HTTP n'est pas qualifiée. Le backend et le bundle restent
R102.4-A (PID 1132, main-AYCJCB5C.js). Reprise après correction ciblée, sans rejouer
la migration. Voir [compte rendu](r102-4-b-execution.md#qualification-et-activation-dev--arrêt-contrôlé-du-8-décembre-2026).

### R102.4-B — état initial avant activation

Sur `codex/r102-4-b`, base main `78ac4c026030663bde134f8abc8df54442cf16bc` :
cycle Maintenance planned → in_progress → completed intégré dans la fiche existante,
affectation éligible, dates/acteurs serveur, compte rendu/résultat, version et audit.
Au stade de développement, migration `r102_0005_execution` préparée, non appliquée ; aucun changement DEV,
permissions, #8/#9 ou worktree ADMIN. Backend : 62 tests ciblés, puis 4 cas de
contention complémentaires, 1 contrat HTTP et 2 contrôles UTC/persistance
(relevant en partie de tests déjà exécutés) ; Angular : 168 tests ciblés ; résultats séparés et
sans addition. Un candidat local-auth construit une seule fois, non publié.
La qualification PostgreSQL réelle et la recette humaine restent à autoriser ;
R102.4-A demeure le DEV actif. Aucun commit, merge ou push pour ce lot.
Voir [rapport R102.4-B](r102-4-b-execution.md).

## État consolidé — R102.4-A, 8 décembre 2026

R102.4-A permet la création explicite d'une intervention réelle `planned` depuis
une recommandation `ACTION_REQUIRED`, dans Angular/FastAPI DEV existant. Le lien
et la trace de création sont immuables ; entreprise, droits, version et doublon
sont contrôlés. `MaintenanceRecord` est réutilisé ; la décision et l'instantané
R102 restent conservés. La migration séparée `r102_0004_intervention` est appliquée,
à la suite de `r102_0003_decisions`, sans réapplication AUTH/RBAC ou ADMIN.

Validation humaine : formulaire et confirmation, persistance, historique, carte
Intervention, fiche Maintenance et navigation bidirectionnelle validés. L'intervention
**#8 est liée à #4** ; l'intervention synthétique **#9 a été créée manuellement le
08/12/2026 depuis #1900004102**. #1 reste REJECTED. Les principales améliorations
UI/UX sont validées visuellement ; les quatre corrections ergonomiques finales
sont couvertes par des contrôles automatisés, sans revendiquer une recette visuelle
humaine supplémentaire non effectuée.

| Phase | Résultats acquis, à ne pas additionner |
| --- | --- |
| Métier Angular R102.4-A | 99 tests ciblés réussis |
| Qualification PostgreSQL | 15 contrôles réussis ; deux créations concurrentes, gagnant réellement commité, second refusé, une seule intervention et un seul lien |
| UI/UX Angular | 342 tests distincts ciblés réussis |
| Adaptation backend UI | 16 tests ciblés réussis ; origine R102 en lecture seule, bornée par entreprise et permissions |
| Corrections ergonomiques finales | 39 tests Angular ciblés réussis |
| Publication finale | 76 ressources HTTPS vérifiées par empreinte ; health/readiness 200 et refus des API protégées sans session |

Ces ensembles peuvent se chevaucher. Les autres passages backend métier/routage
sont détaillés dans le [rapport R102.4-A](r102-4-a-intervention.md), sans total
artificiel inter-suites. Aucun test/build n'est relancé pour cette consolidation.

Les preuves P101 et la provenance sont désormais structurées, avec JSON source
intégral dans des volets fermés par défaut, valeurs absentes explicites et aucun
recalcul statistique. Les références longues et boutons de l'historique restent
non sécables dans une région défilante accessible. La note de suivi indique que
les décisions ne créent pas automatiquement d'intervention.

DEV à préserver : **PID 1132**, bundle **main-AYCJCB5C.js**, HTTPS
`https://127.0.0.1:4443`, révision R102 **r102_0004_intervention** ; AUTH/RBAC
**rbac_042_permissions**, ADMIN **admin_0001**. La consolidation ne redémarre ni ne
republie les services, et ne modifie aucune donnée, permission, configuration ou
TLS. Les données synthétiques et les branches/worktrees sont conservés.

Limitations maintenues : sauvegarde PostgreSQL vérifiée (catalogue et lecture
intégrale), **restauration effective non testée** ; harnais SQL avec sessions de
qualification, sans concurrence HTTP authentifiée ; droits DML Maintenance
historiques constatés et inchangés ; révocation stricte Schannel non satisfaite ;
**12 anciennes attentes de routage toujours en échec**, comparées à l'identique
sur 97de87b et l'état R102.3-B/identités, sans les déclarer réussies ni les
requalifier ici ; **13 anciens tests d'intégration SQLite bloqués et hors
périmètre**. Un seul manifeste P101 est actif, l'ancienne cible #29 n'est pas
réanalysable dans ce manifeste. Démarrage/arrêt DEV simplifié reporté. Les contrôles
DOM/styles finaux ne remplacent pas une inspection réelle de tous les viewports.
R102.4-B est désormais implémenté en branche, sans activation DEV (voir ci-dessus).

## Historique consolidé — R102.3-B et USER-IDENTITY-01


R102.3-B, son affichage des identités et USER-IDENTITY-01 sont développés, activés
et validés humainement dans Angular/FastAPI DEV. #1 est REJECTED, version 2,
responsable 1, deux événements ; #4 est ACTION_REQUIRED, version 1, responsable 1,
un événement et candidate à R102.4 lors de cette consolidation historique ;
R102.4-A est désormais livré comme décrit ci-dessus.

Les résultats restent séparés par mission, avec recouvrements possibles :

| Mission | Backend | Angular | Autres validations |
| --- | ---: | ---: | --- |
| R102.3-B | 113 cas distincts | 113 cas distincts | 16 contrôles PostgreSQL, quatre concurrences avec gagnant commité ; rejet #1 et confirmation #4 réels, styling validé. |
| R102.3-B-IDENTITY | 83 cas distincts | 123 tests | E-mails autorisés validés ; incident d'ancien onglet résolu par actualisation, sans correction de code supplémentaire. |
| USER-IDENTITY-01 | 205 cas distincts | 234 tests ciblés | Recette humaine 9/9 : utilisateurs, accès, éditeur RBAC, Mes accès, connexion, plateforme, #1, #4 et console Chrome sans nouvelle erreur. |

Ces nombres ne doivent pas être additionnés en un total de cas uniques entre missions.
Les rapports détaillent les tests exécutés et les limites :
[décisions](r102-3-b-decisions.md), [second cas synthétique](r102-3-b-second-case.md),
[identités globales](user-identity-01.md). Les étapes R102.3-A/UI restent historiques
et disponibles dans leurs rapports.

DEV à préserver : PID 22492, bundle main-LHQFLWZG.js, 75 ressources HTTPS vérifiées,
santé/readiness HTTP 200 ; révision R102 r102_0003_decisions, révisions AUTH/RBAC et
ADMIN inchangées, manifeste du second cas actif. La consolidation n'introduit aucun
changement de code, style, donnée, permission, manifeste, TLS, service ou build.
Les branches et worktrees existants sont conservés.

### Règle d'identité pour les développements futurs

Privilégier le nom complet disponible, sinon l'e-mail dont la consultation est
autorisée, et seulement en dernier recours l'identifiant technique. Réutiliser
`backend/app/services/user_identity.py` et
`frontend/src/app/shared/identity/user-identity.ts` / `UserIdentityPipe`.
Vérifier l'autorisation et la confidentialité propres au contexte avant résolution,
borner et grouper les requêtes ; ne pas créer un résolveur spécifique inutile ou
un annuaire global. Les libellés sont actuels, les IDs historiques restent stables.
Le modèle actuel ne stocke pas de nom ; aucun nom n'est inventé.

### Limitations conservées

Restauration effective des sauvegardes non testée ; admission simulée des harnais
PostgreSQL et concurrence HTTP authentifiée non qualifiée ; limitation Schannel ;
13 anciens tests SQLite hors périmètre ; un seul manifeste P101 actif, ancienne
cible #29 non réanalysable dans le manifeste courant ; simplification du
démarrage/arrêt DEV reportée. La présentation des preuves et de la provenance
a depuis été livrée avec R102.4-A-UI-FINAL. La qualification
comparative des 12 attentes de routage est consignée dans le rapport d'identités.
Elle reproduit exactement les douze échecs sur la référence 97de87b et l'état
actuel, mêmes assertions/routes et emplacements (seuls les attributs de style
Angular générés diffèrent). Ces attentes anciennes restent ouvertes, sans
nouvelle régression constatée sur ce périmètre et sans correction opportuniste.
Aucun nouveau chantier n'est ouvert pour ces réserves. Les entrées suivantes
conservent les étapes historiques et ne remplacent pas ce statut.

Les périmètres fonctionnels sont consolidés séparément :
`12ade37015683c5e40eb2071b63a73915d4d6c2c` pour les décisions et identités R102,
`12fafbac1e1990c6cdb46cfc013b8027afad2765` pour l'harmonisation globale,
puis le commit de ces rapports et de la recette synthétique de revue. L'avance
rapide de main et sa publication GitHub sont autorisées ; leurs hashes finaux
et la propreté des worktrees sont vérifiés dans le compte rendu de livraison.

P101-UI-01 : page Prédictions raccordée au shell professionnel dans les sources,
avec permissions distinctes de lecture et d'analyse, capteur thermique, mesure
cible, cutoff UTC et panneau des résultats non persistés. AUTH-MVP monte uniquement
l'historique et le POST P101 avec son runtime existant. Sans provenance qualifiée,
l'analyse reste fermée avec 503 ; aucun résultat industriel DEV n'est annoncé.
Les tests Angular utilisent des réponses simulées et les tests backend des doubles
SQL/session. Aucune publication, modification PostgreSQL, attribution de droit,
activation ou redémarrage DEV. Voir [rapport et recette](p101-ui-01.md).

AUTH-B2B-RUNTIME-1 : authentification Google/session et autorisation des routes
prioritaires implémentées, non validées avec un fournisseur réel. Fournisseur SQL
CurrentCaller frais, périmètre limité aux entreprises autorisées et recontrôle
avant commit des recommandations. Sans assemblage explicite : 401 sans session,
503 avec secret syntaxiquement valide. Aucune activation DEV ni qualification des
tables/rôles B2B. P101 demeure fermé sans preuve de provenance. Voir
[procédure exacte](../backend/app/b2b_runtime.md). Angular n'est pas modifié.
L'environnement local `backend/.venv` contient PyJWT 2.15.1 et cryptography 50.0.2.
Ces installations ne constituent ni une activation DEV du runtime B2B, ni une
authentification Google réelle validée.

GIT-CONSOLIDATION-2 : les tests historiques HTTP des recommandations suivent
désormais le contrat protégé, avec sessions synthétiques et SQLite en mémoire.
64 tests HTTP et 63 tests ciblés B2B/P101 réussis, sans changement du backend de
production. Les refus 401/403/503 et l'absence d'écriture avant autorisation sont
vérifiés ; aucune qualification PostgreSQL, Google réelle ou activation DEV.

P101-INTEGRATION-1 : adaptateur HTTP/backend d'analyse v1 non persistée ajouté,
route montée sous garde. Depuis AUTH-B2B-RUNTIME-1, les routes predictions,
recommendations et p101-analysis renvoient 401 sans session valide, 403 pour une
session authentifiée sans permission/périmètre, et 503 en cas de runtime/autorité
indisponible. Le POST recommandations exige predictions:read et maintenance:write
dans la même entreprise. Les POST health-score/rul restent fermés avec 503.
Même authentifiée et autorisée, l'analyse P101 réelle reste bloquée sans provenance
qualifiée ; aucun calcul réel n'est activé. L'historique Angular
peut afficher une erreur de chargement; la simulation demeure disponible.
Validation exclusivement hors ligne; aucune analyse HTTP/PostgreSQL réelle.
Voir [détail technique](../backend/app/services/p101_analysis.md).

## P101-MÉTIER-1

Un point d'entrée backend privé réutilise le loader SQL et l'évaluateur P101 pour
diagnostiquer les mesures existantes dans une transaction READ ONLY REPEATABLE READ.
Résultats et compteurs sont couverts par des tests hors ligne uniquement. Aucun
accès PostgreSQL DEV n'a été effectué; le lancement réel attend une autorisation
opérateur distincte. Ce diagnostic privé n'est pas exposé par HTTP ; l'adaptateur
HTTP P101 distinct reste sous garde et l'intégration Angular réelle est indisponible.

## P101-REAL-UI-1 — préparation Angular

La page `/predictions` conserve la simulation P101 validée. Un encart « Analyse
réelle » explique l’indisponibilité de l’API sécurisée et conserve son action
désactivée. Les contrats TypeScript distinguent résultat simulé/réel et préparent
les états futurs, sans produire de résultat ni persistance réels. Aucun backend
n’est activé ; la validation visuelle humaine sur Angular DEV reste à effectuer.

Validation UI : 60 tests ciblés réussis ; build frontend réussi avec avertissements
de budget (initial 606,56 kB, style Prédictions 5,40 kB). Aucun serveur DEV démarré,
aucun appel d’analyse réelle ou accès Docker/PostgreSQL.

## État général

Projet en développement actif.

## Branche actuelle

Contrôle local du 9 novembre 2026 : `feature/auth-b2b-identity-access`, HEAD
`f2620aa022a4aa8d215208018b2b2886b1bcd217` (EXEC-2), dépôt et index propres avant
REAL-1. Le contexte utilisateur indique EXEC-1/EXEC-2 publiés ; aucun accès distant
dans ce lot. REAL-1 est développé hors ligne, sans commit ni publication.

### Référence historique UI 9.7 - 25 octobre 2026

`feature/frontend-predictions`, HEAD `edb7b6c5e1bc1e8f17ba6f5ed4668c0fe2a6e3f2`,
contrôlé le 25 octobre 2026, dépôt propre avant UI 9.7.
main et origin/main locaux : `05545a88dcd45940f00c1c029d9e567a9c5a4cee`.
Aucun fetch ; pas de vérification directe du serveur distant. Cinq commits
d'avance, aucun retard sur les deux références ; 47 fichiers dans le diff
commité. UI 9.1 déjà dans main, non recomptée. UI 9.7 prépare sept documents
(six synchronisés, un rapport nouveau), sans commit ni fusion.

À mettre à jour à chaque changement de branche.

## P101 - première exécution sous garde REAL-1

Le même noyau et backend préparent une entrée execute_approved. Extension RW du
protocole INFRA-3 : certificat du même canal SQL, SCRAM signé, paramètres Parse/Bind,
résultats JSON et erreurs transactionnelles. FIX1 garde l'entrée réelle fermée :
le collecteur Docker ne produit pas de provenance authentifiée distincte de la
readiness signée, et une déclaration signée ne prouve pas l'état observé. Le rôle
d'écriture P101 est séparé du runtime B2B. Le parcours SQL préparé prévoit verrous,
vérification RLS et du rôle non-superuser/non-BYPASSRLS avant vacuité, paire atomique
et relecture indépendante ; ces contrôles ne sont pas encore qualifiés sur PostgreSQL.

Le profil P101 de runner exige un second volume neuf, uniquement pour le registre
anti-rejeu : le profil B2B sans mount est conservé. run_live historique et writer
métier restent fermés. FIX1 ajoute le contrôle des drapeaux et politiques RLS,
et refuse tout rôle SUPERUSER/BYPASSRLS avant de compter les lignes. Aucun
Docker/PostgreSQL, build, provisionnement ou migration réelle dans ce lot. La
provenance Docker authentifiée, ressources/artefacts, route approuvée, baseline
RLS/catalogue, TLS de campagne et consentements restent à fournir.
[REAL-1](../tests/p101_postgres_qualification/REAL-1.md) donne les commandes
proposées, formats et limites ; aucune qualification PostgreSQL réelle n'est annoncée.

Validation REAL-1 : 138 tests ciblés réussis en 196,80 s, puis 3 tests CLI réussis
en 6,41 s après refus explicite du repli getpass avec écho ; contrôle final
artefacts/CLI : 5 tests réussis en 5,61 s, après lecture/hachage/analyse d'une
unique capture du manifeste. Réseau, processus et
serveurs réels interdits dans les tests ; les résultats ne qualifient pas PostgreSQL.
Validation FIX1 : 105 tests ciblés regroupés réussis en 76,11 s sur les régressions
REAL-1 et backend SQL ; uniquement hors ligne, sans Docker/PostgreSQL réel.

### Référence historique EXEC-2

EXEC-2 raccorde au noyau EXEC-1 un backend de commandes DB-API et un observateur :
transactions explicites SERIALIZABLE RW / REPEATABLE READ RO, migrations compilées
exclusivement, paramètres liés, relecture complète des 15 fixtures puis de la
paire, contrôle des identifiants persistés et COMMIT unique. Les SQL sont exercés
sur des doubles à réponses fixes uniquement. Les PID/socket/handle distincts sont
contrôlés, sans présenter des UUID comme preuve d'indépendance réelle.

Le DER du canal SQL d'écriture n'est pas accessible par l'API psycopg 3.3.4
retenue. Le connecteur réel et run_live restent fermés ; INFRA-3 RO est inchangé.
La clé d'opération est conservée dans le rapport pour réconciliation future,
sans rejeu après acquittement perdu. Baseline catalogue et privilèges, transport
réel, stockage anti-rejeu administré, autorité humaine et artefacts reproductibles
restent bloquants. Voir [EXEC-2](../tests/p101_postgres_qualification/EXEC-2.md).
Aucune ressource ni connexion réelle, migration, build, writer, API ou Angular.

Validation EXEC-2 : une seule campagne, **99 tests réussis en 132,62 s**,
test_sql_backend.py et régression test_execution.py ; uniquement hors ligne.
Ce résultat ne qualifie ni PostgreSQL, ni TLS, ni la durabilité réelle.

### Référence de validation EXEC-1

EXEC-1 a été implémenté et testé **hors ligne uniquement**, puis commité `542ba38`.
Références locales : INFRA-3 `bd5d82a`, RUNNER-1 `d3b9c58`.
Le nouveau noyau compile les 14 révisions épinglées sans importer leurs modules
Python ; les opérations inconnues sont refusées. Ed25519 lie campagne,
destination, ressources, sources, SQL et état initial attendu. Réservation locale
exclusive anti-rejeu, transactions et relecture sont disponibles sur le seul
backend simulé. L'acquittement perdu reste incertain, sans retry automatique.

Validation initiale : **48 tests ciblés réussis en 34,70 s**, avec réseau,
PostgreSQL et Docker interdits. La revue a identifié un défaut P2 de rendu
`%%ROWTYPE` issu de l'échappement DB-API ; le dialecte de rendu est corrigé pour
préserver le SQL natif `%ROWTYPE`, sans modifier les migrations. Les vérifications
ciblées de cette correction sont consignées dans le [rapport EXEC-1](../tests/p101_postgres_qualification/EXEC-1.md).
Ces résultats ne démontrent ni acceptation des DDL, ni contraintes, concurrence
ou persistance sur PostgreSQL réel.

**Exécution réelle interdite :** `run_live` et le CLI RUNNER-1 restent fermés,
runner non qualifié sur PostgreSQL réel, writer métier désactivé. Aucun changement
DEV, P101 historique ou OIDC, ni Angular/API. Le backend simulé enregistre le DDL
et fabrique ses lignes attendues ; il ne remplace pas un moteur SQL.

Blocages avant campagne : base et wheels/lock du runner approuvés par hashes,
autorité humaine et racines de confiance réellement administrées, stockage local
anti-rejeu avec ACL et reprise qualifiées, inventaire réel frais, backend TLS/SCRAM
RW, collecte complète de catalogue/ACL avec référence indépendante, verrouillage
et relecture des sources, observateur PostgreSQL réellement indépendant.
L'objectif métier reste une prédiction P101 persistée puis consultable dans
Angular DEV, après qualification isolée et autorisation distincte d'intégration.

## Backend

FastAPI + PostgreSQL opérationnels.

CRUD terminés pour :

- Company
- Site
- Equipment
- Sensor
- Measurement
- MaintenanceRecord

## Dashboard

Étape 1.4.16 terminée.

Fonctionnalités principales :

- inventaire des actifs
- statut des équipements
- criticité
- couverture capteurs
- qualité des mesures
- activité des mesures
- maintenance
- downtime
- coûts
- filtres company/site/equipment/date

Tests Dashboard :

- 50 tests passés
- 0 échec
- 1 test PostgreSQL ignoré selon l'environnement

## Machine Learning

### 2.4 - Anomaly Detection

Statut : terminée et testée.

Fonctionnalités principales :

- détection statistique des anomalies
- Z-score classique et robuste
- Isolation Forest
- score d'anomalie unifié
- orchestration par capteur et équipement
- explication des anomalies

### 2.5 - Failure Risk Model

Statut : terminée et testée.

Fonctionnalités principales :

- génération des labels de panne
- préparation du dataset supervisé
- baseline classifier
- Random Forest
- évaluation du modèle
- score de risque
- niveaux de risque
- explication des prédictions

### 2.6 - Health Score

Statut : terminée et testée.

Fonctionnalités principales :

- Failure Health
- Anomaly Health
- Data Quality Health
- Maintenance Health
- agrégation pondérée
- classification du niveau de santé
- API Health Score par équipement

### 2.7 - Predictions Persistence

Statut : terminée et testée.

Fonctionnalités principales :

- enum PredictionType
- modèle SQLAlchemy PredictionRecord
- migration Alembic prediction_records
- schémas Pydantic
- PredictionRepository
- PredictionService
- persistance des anomalies
- persistance du Failure Risk
- persistance du Health Score
- historique des prédictions par équipement
- filtres par type, niveau, alerte et période
- pagination des prédictions

API :

- GET /api/v1/equipments/{equipment_id}/predictions

Tests Predictions Persistence :

- 44 tests passés
- 0 échec
- 1 test PostgreSQL ignoré selon l'environnement

Suite backend complète :

- 538 tests passés
- 0 échec
- 4 tests ignorés
- compileall app : OK

### 2.8 - Remaining Useful Life (RUL)

Statut : terminée et testée.

La fonctionnalité Remaining Useful Life est terminée.

### Fonctionnalités implémentées

- Définition métier du RUL :
  - nombre d'heures jusqu'à la prochaine maintenance corrective connue ;
  - calcul par équipement ;
  - les observations sans panne future connue sont considérées comme censurées et exclues de l'entraînement.

- Pipeline de données :
  - `RULLabeler`
  - `RULDatasetBuilder`
  - `RULPreparer`
  - split temporel réutilisant `TemporalDatasetSplitter`

- Modèles ML :
  - baseline `DummyRegressor` avec stratégie médiane ;
  - modèle principal `RandomForestRegressor` ;
  - sauvegarde et chargement des modèles avec `joblib`.

- Évaluation :
  - MAE ;
  - RMSE ;
  - R².

- Classification RUL :
  - critical : <= 24 h
  - warning : <= 72 h
  - watch : <= 168 h
  - healthy : > 168 h

- Explicabilité :
  - classement des feature importances ;
  - résumé des variables les plus influentes.

- API :
  - `POST /api/v1/equipments/{equipment_id}/rul`
  - validation des features attendues ;
  - gestion des équipements inexistants ;
  - gestion d'un modèle RUL indisponible.

- Persistance :
  - nouveau type de prédiction `rul` ;
  - enregistrement automatique dans `prediction_records` ;
  - `score` = RUL en heures ;
  - `level` = niveau RUL ;
  - `details.rul_hours` = valeur RUL.

### Validation

Tests RUL :

- 118 passed
- 0 failed
- 0 skipped

Suite backend complète :

- 656 passed
- 0 failed
- 4 skipped

Les tests ignorés nécessitent PostgreSQL.

### 2.9 - Predictive Maintenance Recommendations

Statut : terminée et testée.

Fonctionnalités principales :

- moteur de recommandations basé sur :
  - Anomaly Detection
  - Failure Risk
  - Health Score
  - Remaining Useful Life (RUL)

- priorités :
  - critical
  - high
  - medium
  - low

- types de recommandations :
  - urgent_maintenance
  - inspection
  - planned_maintenance
  - monitoring
  - no_action

- résolution de priorité centralisée
- génération d'explications métier
- combinaison de plusieurs signaux
- récupération automatique des dernières prédictions persistées
- persistance des recommandations dans `maintenance_recommendations`
- historique paginé
- filtres par :
  - priority
  - recommendation_type
  - start_time
  - end_time

API :

- POST /api/v1/equipments/{equipment_id}/recommendations
- GET /api/v1/equipments/{equipment_id}/recommendations

Tests Predictive Maintenance Recommendations :

- 216 tests passés
- 0 échec
- 0 skipped

Suite backend complète :

- 872 tests passés
- 0 échec
- 4 tests ignorés

Les tests ignorés nécessitent PostgreSQL.

## Historique de transition backend

Étape 2.9 - Predictive Maintenance Recommendations terminée et validée.

### Action prévue à l'issue de l'étape 2.9 (historique)

Merger la branche `feature/2.9-predictive-maintenance-recommendations` vers `main`, puis démarrer l'étape suivante du projet.

## Frontend - socle UI 1.1 à UI 1.8 terminé

La fondation UI 1.1 à UI 1.6 est terminée et fusionnée dans `main`.
Historique : `82fc073` a fusionné `feature/frontend-ui-foundation`, incluant
le commit final `8c7bd9f`. UI 1.7 est livrée dans `e3a2a2c`
(`feat(frontend): add reusable shared UI components`). UI 1.8 est terminée
et commitée dans `12a18c3` (`feat(frontend): finalize responsive shell and accessibility`).
Le HEAD de référence au début d'UI 2.1.1 est `acd872b`, fusion de
`feature/frontend-shared-components` dans `main` ; le socle UI 1.1 à UI 1.8
est fusionné. L'état Git initial de la branche Dashboard est propre.

| Étape | État et périmètre livré |
| --- | --- |
| UI 1.1 | Audit et architecture de la fondation frontend terminés |
| UI 1.2 | Initialisation Angular standalone, routing, SCSS et mode strict terminée |
| UI 1.3 | Thème clair personnalisé, tokens et Shell terminés ; compatibilité CDK corrigée |
| UI 1.4 | Sidebar, navigation centralisée et icônes terminées ; correction Sass reproductible |
| UI 1.5 | Header global, titre dynamique et commande Sidebar terminés ; finitions visuelles validées |
| UI 1.6 | Routing consolidé, 404 lazy, titres, lien d'évitement et gestion du focus terminés |
| UI 1.7.0 | Synchronisation documentaire validée et commitée |
| UI 1.7.1 | Conception et contrats des quatre composants partagés validés |
| UI 1.7.2 | PageHeader standalone implémenté et validé |
| UI 1.7.3 | LoadingState standalone implémenté et validé |
| UI 1.7.4 | EmptyState standalone implémenté et validé |
| UI 1.7.5 | ErrorState standalone implémenté et validé |
| UI 1.7.6 | Validation globale et visuelle terminée ; démonstration temporaire retirée |
| UI 1.8.1 | Audit responsive validé |
| UI 1.8.2 | Corrections responsive validées ; sept fichiers modifiés et un test ajouté, livrés dans le commit UI 1.8 |
| UI 1.8.3 | Validation approfondie validée, complétée par le zoom réel contrôlé par l'utilisateur |
| UI 1.8.4 | Documentation et validation finale terminées ; commit `12a18c3`, fusion `acd872b` |
| UI 2.1 | Audit du contrat Dashboard et architecture frontend validés |
| UI 2.1.1 | Synchronisation documentaire validée et commitée dans `e819393` |
| UI 2.2 | DTO, HttpClient, DashboardApiService et proxy développement livrés |
| UI 2.3 | Références paginées et filtres UTC/cascade livrés |
| UI 2.4 | Page Dashboard lazy, façade locale et cinq états UI livrés (`4f4f77f`) |
| UI 2.4.1 | Diagnostic du bundle validé ; lazy loading conservé, coût Forms partagé identifié |
| UI 2.5 | KPI, équipements et capteurs livrés (`b666d7d`) |
| UI 2.6 | Mesures et maintenance livrées (`2a6116d`) |
| UI 2.7 | Validation intégrée terminée ; observations réelles et cas simulés distingués |
| UI 2.7.1 | Formulation neutre de couverture corrigée et commitée (`956a0b4`) |
| UI 2.8 | Documentation et validation finale terminées (`9ce0cac`) ; Dashboard fusionné dans `main` (`f3f6f2c`) et publié sur GitHub |
| UI 3.1 | Conception Companies validée (`d6d31ec`) |
| UI 3.2 | DTO et service API Companies livrés (`07d2bc3`) |
| UI 3.3 | Liste, recherche serveur et pagination (`84f7f18`) |
| UI 3.4 | Détail entreprise (`a1e332e`) |
| UI 3.5 | Création et formulaire partagé (`d8e6c48`) |
| UI 3.6 / UI 3.6.1 | Modification et notifications CRUD Nebular (`ab99551`) |
| UI 3.7 | Validation intégrée terminée ; lectures réelles et écritures simulées distinguées |
| UI 3.7.1 | Diagnostic de stabilité validé et commité (`ac2dc3a`), sans correctif spéculatif |
| UI 3.8 | Documentation finale terminée (`a495f90`) ; Companies fusionné dans `main` (`537822c`) et publié |
| UI 4.1 à UI 4.7.5 | Sites MVP implémenté et validation intégrée documentée ; dernier commit `b3d0352`, réserve sur le dialogue natif d'abandon conservée |
| UI 4.8 | Documentation Sites commitée dans `667fe5b` ; Sites intégré dans `main` |
| UI 5.1 | Conception Équipements et EQ-01 à EQ-07 approuvés (`f797c54`) |
| UI 5.2 | Modèles et intégration API (`ff3fed3`) |
| UI 5.3 / UI 5.3.1 | Liste, filtres et finitions UX (`c8af423`) |
| UI 5.4 / UI 5.4.1 | Détail, libellés et navigation Site (`37992ff`) |
| UI 5.5 | Création et formulaire réutilisable (`a874b4e`) |
| Boutons | Harmonisation transversale (`70d2a0f`) |
| UI 5.6 / UI 5.6.1 | Modification différentielle et suivi avant actions (`b4ffa06`) |
| UI 5.7 | Intégration PostgreSQL réelle documentée (`39e2f0d`) |
| UI 5.8 | Documentation Équipements commitée et intégrée dans main (`a76e49c`) |
| UI 6.1 / B-SEN-01 | SEN-01 à SEN-10 validées, recherche exacte globale du code rétablie (`4defbe9`) |
| UI 6.2 à UI 6.6 | Modèles/API, liste, détail, création et édition Sensors livrés sur la branche |
| UI 6.7 / UI 6.7.2 | Intégration DEV et navigation Equipment <-> Sensors validées (`a317e22`) |
| UI 6.8 | Documentation Sensors enregistrée et intégrée dans main (`20293a4`) |
| UI 7.1 | Conception Measurements lecture seule, MES-01 à MES-12 validées (`19b64e2`) |
| UI 7.2 | Modèles stricts et accès GET (`4b34f67`) |
| UI 7.3 / UI 7.3.1 | Historique paginé et contrôles UTC précis (`bbd18d6`) |
| UI 7.4 | Fiche détail et retours contextuels (`7b1265a`) |
| UI 7.5 / UI 7.5.1 / UI 7.5.2 | Recette DEV, navigation Sensor et finition des actions (`43d12fa`) |
| UI 7.6 | Documentation Measurements intégrée dans main local (`15c956b`) |
| UI 8.1 | Conception MAIN-01 à MAIN-16 intégrée dans main local (`74a24e4`) |
| UI 8.2 | Modèles et deux GET Maintenance (`740a947`) |
| UI 8.3 / UI 8.3.1 / UI 8.3.2 | Liste, filtres, UTC et optimisation SCSS (`d74a3e6`) |
| Finition Measurements | Actions de période alignées (`161bf88`), sans changement métier |
| UI 8.4 / UI 8.4.1 | Détail et navigation par titre (`c66e7f3`) |
| UI 8.5 | Navigation Equipment et actions harmonisées (`b51d20e`) |
| UI 8.6 | Recette DEV de consultation (`d71774c`) |
| UI 8.7 | Documentation de livraison préparée, validation attendue |

Dashboard V1, Companies, Sites, Équipements et Sensors MVP sont intégrés dans `main`.
Measurements et Maintenance MVP sont également intégrés dans main local.
Prédictions est implémenté sur sa branche, livraison UI 9.7 préparée ;
Recommandations reste un placeholder. Les tableaux des étapes précédentes
conservent leur état historique à la rédaction de leurs rapports.
Rapports et Administration restent « À venir » et sans route dédiée. L'authentification
frontend n'est pas implémentée ; le Dashboard n'est pas déclaré prêt pour une
production SaaS multi-tenant faute d'autorisation multi-entreprises démontrée.

Versions vérifiées dans les manifests, le lockfile et les paquets installés :
Angular 21.2.25, CLI/build 21.2.26, Nebular 17.0.0, CDK 21.0.6,
TypeScript 5.9.3, RxJS 7.8.2, Zone.js 0.16.3 et Dart Sass 1.97.3.
Environnement constaté : Node.js 24.21.0 et npm 11.19.0.

Les résultats backend ci-dessus constituent l'historique de leurs validations
respectives ; aucune suite backend n'est relancée dans UI 2.1.1.

### Responsive livré et validations

- Desktop : largeur CSS **>= 1024 px**, Sidebar latérale ; 1024 px reste desktop.
- Mobile/tablette : largeur CSS **< 1024 px**, panneau superposé fermé initialement,
  sans compression du contenu, avec fond de fermeture, Échap et bouton de fermeture.
- Fermeture après navigation réussie, confinement du focus CDK, arrière-plan inert,
  restauration du focus et transitions de modes ; skip link et routing conservés.
- Validation navigateur UI 1.8.3 : 1440, 1024, 1023, 768, 390 et 320 px, hauteur
  900 px ; Dashboard, détail équipement et 404, menu ouvert/fermé ; six cycles
  répétés autour de 1024 px, sans état bloqué ni débordement horizontal observé.
- Build de production réussi ; **116 tests Angular** et **5 tests du correctif
  Sass** réussis. Contrôles des quatre expressions Sass, huit breakpoints et
  thème unique réussis ; aucune nouvelle dépréciation Sass.
- Bundle initial : **504,68 ko** contre budget d'avertissement **500 ko**,
  dépassement de **4,68 ko**. Seuil d'erreur 1 Mo et budgets inchangés.
- Zoom navigateur réel **100 %, 200 % et 400 % validé manuellement par
  l'utilisateur**, qui confirme les cinq vérifications OK dans la demande
  UI 1.8.4. Cette confirmation complète la limite du navigateur intégré
  rencontrée lors des tests de l'assistant ; ce n'est pas un test automatisé.
- **Aucun test de lecteur d'écran réel réalisé** : les contrôles clavier,
  de focus et d'attributs ARIA ne constituent pas une validation vocale complète.

Ces résultats sont l'historique de validation UI 1.8, pas une nouvelle exécution
en UI 2.1.1. Cette étape documentaire contrôle le contrat dans le code et les
tests existants, la cohérence des documents et le diff Git.

## Sites MVP - livraison préparée UI 4.8

Livraison documentaire enregistrée dans `667fe5b`, intégrée dans `main`.
Les résultats ci-dessous conservent leur périmètre historique Sites.

Liste avec sélection explicite d'entreprise, recherche serveur nom/code,
pagination et contexte URL ; consultation du détail avec parent réel et dates ;
création et modification de nom/code/description avec formulaire partagé.
Le PATCH est différentiel : aucun envoi sans différence, aucun company_id,
identifiant ou horodatage. L'entreprise reste non transférable dans le MVP.
Le code est unique globalement ; aucun DELETE frontend, en raison de la cascade.

Les retours liste/détail/formulaire préservent les paramètres validés. Un succès
produit un toast après navigation réussie et une confirmation accessible sur la
fiche. Les erreurs conservent la saisie ; les doubles soumissions et sorties
pendant saving sont bloquées. CanDeactivate/beforeunload protègent les changements ;
une écriture réseau/5xx exige une vérification avant nouvelle soumission explicite.
Voir l'[architecture Sites](frontend-architecture.md#sites-mvp---architecture-implémentée-ui-4).

### Résultats de référence Sites - UI 4.7.4 / UI 4.7.5

Ces résultats sont historiques, enregistrés dans `b3d0352` et détaillés dans les
rapports [UI 4.7.4](ui-4.7.4-real-sites-crud.md) et
[UI 4.7.5](ui-4.7.5-sites-closure.md). Aucune suite ni requête n'est relancée en UI 4.8.

- Angular **4201 -> FastAPI 8001 -> PostgreSQL 5434 / industrial_predict_dev** :
  identités concordantes, lanceurs et proxy DEV sans repli sur 8000.
- **POST 201 et PATCH 200** depuis Angular ; corps HTTP comparés à SQL,
  rechargements et persistance confirmés. PATCH limité à name/description dans
  l'essai réel, sans code ni transfert.
- **Deux entreprises et quatre sites vérifiés dans Angular** : trois sites pour A,
  un pour B, pagination et recherche réelles. Les **36 lignes seed sont inchangées** ;
  seul le site dédié id=4 est ajouté et conservé.
- **409 réel dans le formulaire** avec saisie conservée. **422 réel via le proxy**
  par appel contrôlé séparé ; affichage frontend confirmé par les tests Angular,
  sans prétendre avoir affiché ce 422 réel dans le navigateur.
- **583 tests Angular réussis dans 42 fichiers**, avec deux workers, sans changer
  délais/assertions ; premier passage à 582/583 pour un timeout shell responsive.
- **Build production réussi** ; 31 fichiers JS/CSS identiques au build UI 4.7.4.

### Réserves et dettes Sites

- Dialogue natif d'abandon : parcours navigateur complet encore non validé ;
  refus/acceptation et beforeunload couverts par tests, essai isolé partiel documenté.
- Bundle initial **601,51 ko pour un budget de 500 ko**, dépassement 101,51 ko,
  aucun seuil relevé. Stabilité du test shell sous concurrence à suivre.
- Secrets historiques suivis dans `backend/alembic.ini` et `docker-compose.yml` :
  externalisation et rotation coordonnées nécessaires, sans recopier les valeurs
  ni modifier l'historique ici. Aucun nouveau secret ajouté par la branche Sites ;
  voir le [constat de sécurité](pre-ui-4.7.4-commits.md#secrets-et-artefacts).
- **Absence actuelle d'authentification et d'autorisation multi-tenant** :
  filtrage d'entreprise et existence du parent ne contrôlent pas les droits.
  L'absence de DELETE/transfert frontend ne sécurise pas les endpoints backend.
  Aucune préparation à une production SaaS multi-tenant n'est revendiquée.
- Les liens croisés Companies/Sites prévus dans la conception UI 4.1 ne sont
  pas présents dans les templates livrés. La navigation utilise l'entrée Sites
  et la sélection d'entreprise ; cet écart reste à arbitrer, sans ajout fonctionnel ici.
- Lecteur d'écran réel, zoom Sites 200/400 %, charge et concurrence d'écritures
  non validés. Aucun verrou de version ou idempotence serveur promis.

## Équipements MVP - livraison préparée UI 5.8

La [conception UI 5.1](etape-ui-5.1-equipments.md), EQ-01 à EQ-07 approuvés,
est implémentée : liste paginée, recherche explicite nom/code/type, entreprise
puis site sans sélection arbitraire, filtres statut/criticité et contexte URL.
Le détail résout Equipment -> Site -> Company indépendamment du contexte de
retour. Liens Site vers Équipements et Équipement vers son Site livrés.

Création avec défauts operational/medium et type libre ; modification des six
champs autorisés avec PATCH différentiel, sans requête si valeurs restaurées.
Description omise, vide et null distinguées. Aucun company_id dans les écritures,
aucun site_id en PATCH, aucun transfert ni DELETE frontend. Formulaire partagé,
notifications après navigation, confirmation accessible, protections de saisie,
focus et boutons harmonisés sont livrés. Architecture et limites de validation
accessibilité dans l'[architecture frontend](frontend-architecture.md#équipements-mvp---architecture-implémentée-ui-5).

### Résultats de référence Équipements

- [UI 5.6.1](ui-5.6-equipment-edit.md#ui-561---organisation-du-formulaire-dédition) :
  **864 tests Angular réussis / 49 fichiers**, build production réussi ;
  bundle initial **604,81 ko**, budget d'avertissement de 500 ko inchangé.
- [UI 5.7](ui-5.7-equipments-integration.md) : Angular 4201 -> FastAPI 8001 ->
  PostgreSQL 5434 / industrial_predict_dev, identité et compte non superutilisateur
  vérifiés ; un POST **201** et un PATCH description seule **200** réels depuis Angular.
  Persistance confirmée par rechargement, GET et SQL.
- Équipement existant UI5-EQ-TEST-001 conservé ; équipement fictif dédié
  UI57-EQ-20261020-01 ajouté puis modifié. **36 lignes seed et 38 lignes
  préexistantes inchangées**, aucun orphelin ; équipements de 5 à 6 uniquement.
- Erreurs d'écriture **409/422**, doubles soumissions et courses couvertes par
  **HTTP simulé** ; GET 404 et refus GET 422 réels distincts dans UI 5.7.

Aucun test, build, appel API ou contrôle PostgreSQL relancé en UI 5.8.
Les rapports historiques sont conservés avec leurs résultats datés.

### Limites et dettes Équipements

- Dialogue natif d'abandon non validé complètement ; garde/confirm/beforeunload
  couverts par simulation. Pas d'audit exhaustif lecteur d'écran ou zoom 200/400 %.
- Bundle initial au-dessus du budget de **104,81 ko**, sans modification des seuils.
- Secrets historiques suivis dans backend/alembic.ini et docker-compose.yml à
  externaliser et renouveler, sans exposer leurs valeurs ni les modifier ici.
- Authentification et autorisation multi-tenant absentes ; sélection de parents
  et absence de transfert/DELETE dans l'UI ne sécurisent pas les endpoints backend.
- Pas de verrou optimiste ou idempotence serveur promis ; résultat d'écriture
  incertain à vérifier avant nouvelle soumission manuelle, sans retry automatique.
- Gestion Sensors livrée sur sa branche dédiée, avec lien Equipment -> Sensors
  ajouté en UI 6.7.2. Mesures, maintenance, prédictions, Health Score et RUL
  restent des écrans futurs. Le Dashboard fournit déjà des agrégats ; les fonctions ML backend
  existantes ne sont pas intégrées à la fiche Équipement et aucun calcul ML n'y est lancé.

Checklist et audit Git dans le [bilan UI 5.8](ui-5.8-equipments-delivery.md).

## Sensors MVP - livraison préparée UI 6.8

La [conception UI 6.1](etape-ui-6.1-sensors.md), SEN-01 à SEN-10 validées,
est intégrée dans main à 20293a4. B-SEN-01 est corrigé
dans 4defbe9 ; les états de blocage décrits dans le rapport UI 6.1 restent
l'historique de l'audit, pas le statut actuel.

Liste avec sélection explicite Entreprise -> Site -> Équipement, catalogues
paginés, recherche nom/code/type/unité, statut active/inactive et pagination
serveur. Aucun GET Sensors avant vérification des parents ; company_id/site_id
restent dans le contexte URL et ne partent jamais vers l'API Sensors. Détail
avec chaîne Sensor -> Equipment -> Site -> Company réelle, erreur parent
distincte et données Sensor conservées ; navigation Equipment <-> Sensors livrée.

Création et édition réutilisent SensorForm. Code globalement unique, type et
unité libres en création, statut initial active. En édition, entreprise, site,
équipement, type et unité en lecture seule ; PATCH différentiel limité à
name/code/status/description, sans requête si aucune différence effective.
Description omise, vide et null explicite distinguées. Suivi administratif en
lecture seule, garde de sortie, double soumission bloquée, valeurs conservées
après erreur et récupération après navigation échouée. Aucun DELETE/transfert
frontend, mesure ou prédiction fictive. La consultation Measurements est décrite
séparément ci-dessous ; l’action Voir les mesures est livrée en UI 7.5.1.

### Références de validation Sensors

- [UI 6.7, sections 9 et 10](ui-6.7-sensors-integration.md) : **1 179 tests
  Angular réussis dans 58 fichiers**, dont 393 ciblés ; build production réussi.
  Initial **605 239 octets, soit 605,24 kB** ; dépassement du warning de 500 kB
  de **105,24 kB**. Seuil d'erreur 1 MB et budgets composants 4/8 kB inchangés.
- POST **201** et PATCH **200** réels depuis Angular 4201 -> FastAPI 8001 ->
  PostgreSQL industrial_predict_dev sur 5434 ; Sensor 7, code UI67-SEN-20261020-01.
  PATCH exactement name/status/description, persistance confirmée par reload/GET/SQL.
- **40 lignes métier finales, 39 lignes préexistantes préservées**. Intégrité
  des huit tables vérifiée, aucun doublon de code ni orphelin ; les 40 lignes
  restent inchangées pendant le correctif SEN-08, contrôlé en lecture seule.
- 409/422, réseau, doubles soumissions, abandon et navigation échouée restent
  des preuves simulées. B-SEN-01 couvre aussi les routes en SQLite isolée ;
  les tests PostgreSQL spécifiques ne sont pas intégralement exécutés.

Aucune relance de tests/build, requête API ou opération PostgreSQL en UI 6.8.
Les rapports UI 6.1 à UI 6.7 sont préservés, avec leurs résultats datés.

### Réserves Sensors ouvertes

- **B-SEN-02 non corrigé** : blancs, longueurs et null divergent entre Pydantic
  et SQL ; les validations Angular ne réparent pas le contrat backend.
- **B-SEN-03 non corrigé** : conflits IntegrityError/concurrence, FK/unicité et
  transactions repository/service. Pas de version, verrou optimiste ou garantie
  d'idempotence ; vérifier toute écriture incertaine avant reprise manuelle.
- **Seed check strict non conforme**, SeedConflict conservé : Sensor 1 conserve
  description `Capteur fictif` et updated_at `2026-10-20 22:11:55.315993`,
  au lieu de `Capteur fictif.` et `2026-10-16 12:00:00`. Exception acceptée
  pour cette recette seulement, sans modifier le seed ni son contrôle.
- Dialogue natif d'abandon/beforeunload **non vérifié manuellement** ; couverture
  simulée seulement. Responsive 390 px mesuré à 389 et 391 px ; lecteur d'écran,
  charge et concurrence PostgreSQL non exhaustivement validés.
- Authentification et isolation multi-tenant absentes ; filtres et immutabilité
  UI ne sécurisent pas les endpoints backend plus permissifs.
- Budget Angular dépassé, sans relèvement. Secrets historiques suivis déjà
  signalés dans le bilan Équipements, à externaliser et renouveler séparément.

Le [rapport UI 6.8](ui-6.8-sensors-delivery.md) porte la checklist de fusion.
Cette préparation ne vaut ni fusion effectuée ni validation de production SaaS.

## Measurements MVP - livraison préparée UI 7.6

La [conception UI 7.1](etape-ui-7.1-measurements.md), MES-01 à MES-12 validées,
est implémentée de 19b64e2 à 43d12fa, documentation intégrée dans main local
à 15c956b. Le dossier UI 7.6 reste un rapport historique.
Liste/historique et détail sont strictement en lecture seule. Les rapports datés
UI 7.1 à UI 7.5 sont préservés, y compris UI 7.3.1 et UI 7.5.1/7.5.2.

Sélection explicite Entreprise -> Site -> Équipement -> Capteur, sans premier
choix automatique. Catalogues paginés avec suite, chaque id/FK vérifié contre
Sensor -> Equipment -> Site -> Company avant GET liste Measurements. Un contexte
contradictoire bloque sans lecture globale. Capteurs inactifs consultables.

La liste utilise exclusivement GET /api/v1/measurements paginé, sensor_id
obligatoire côté Angular, quality/start_time/end_time/page/page_size whitelistés.
Cinq qualités déclarées : good, suspect, bad, missing, estimated. Pagination
serveur, tailles 20/50/100 et tailles d'URL valides 1..100 ; tri backend fixe
timestamp DESC puis id DESC. Aucun search, tri local ou filtre parent transmis.

Calendrier natif, heure UTC avec secondes et fractions jusqu'à six chiffres,
application explicite des bornes [début, fin), sans requête à chaque saisie.
Chaînes ISO, microsecondes et offsets conservés au transport et dans l'URL ;
affichage UTC précis et ISO source en détail, sans aller-retour JavaScript Date.
Une période invalide bloque sans élargissement silencieux. Les nombres reçus
restent fidèles, sans arrondi métier ou conversion de missing/non-fini en zéro.

Fiche GET détail affichant les cinq champs réels id/sensor_id/timestamp/value/
quality. Références réelles résolues séparément ; une erreur parent conserve
la mesure. Unité actuelle issue du Sensor, sans snapshot historique garanti.
Navigation Sensor -> Measurements avec quatre ids réels et page=1/page_size=20,
sans filtres Sensors. Retour liste conservant filtres, bornes, page, contexte et
fragment. Retour Sensor distinct et borné ; aucun returnUrl externe suivi.
Actions Equipment/Sensor/Measurement harmonisées via les styles existants.
Aucun POST, PATCH ou DELETE Measurements, saisie manuelle, transfert, polling,
graphique, indicateur, prédiction ou mesure temps réel inventés.

### Références historiques Measurements

- [UI 7.5.2, section 11](ui-7.5-measurements-integration.md#11-ui-752---harmonisation-des-actions-de-détail) :
  **1 482 tests Angular réussis dans 66 fichiers**, dont 256 ciblés dans six fichiers,
  build production réussi. Bundle initial **605 652 octets, soit 605,65 kB**,
  dépassement du warning de 500 kB de **105,65 kB** ; budgets inchangés.
- [UI 7.5 et UI 7.5.1](ui-7.5-measurements-integration.md) : GET réels Angular 4201 ->
  FastAPI 8001 -> industrial_predict_dev sur 5434, corroboration HTTP 200 et
  comparaison SQL/DOM des cinq champs, périodes d'une microseconde et pagination.
  L'inventaire XHR est dédupliqué, sans promesse de HAR exhaustif.
- **40 lignes métier préservées**, dont 18 mesures ; compteurs, SHA-256 des huit
  tables et empreintes individuelles inchangés avant/après. Aucune écriture métier.
  Les 39 lignes antérieures et le capteur fictif UI 6.7 restent intacts.
- good/suspect/bad/estimated présents en DEV ; missing testé en filtre vide,
  affichage d'une ligne missing simulé. Offsets non nuls conservés dans les tests
  simulés, réponses réelles consultées en Z. Pas de charge ou concurrence réelles.
- Responsive contrôlé aux cinq largeurs exactes 1440/1024/1023/768/320 et à
  389/391 pour encadrer 390. Captures desktop/mobile examinées ; limites de
  capture, hover/active maintenus et audit lecteur d'écran non exhaustif conservés.

Ces validations sont historiques, non relancées en UI 7.6. Aucune requête API,
opération PostgreSQL/Docker ou nouvelle recette navigateur dans cette étape.

### Réserves et dettes Measurements ouvertes

- B-MES-01 : bornes, fuseaux, tris et erreurs incohérents des endpoints temporels
  spécialisés, non interchangeables avec le paginé et non utilisés dans le MVP.
- B-MES-02/03/04 : nombres non finis et coercitions, validations Pydantic/SQL,
  null/omission, IntegrityError, doublons et concurrence non corrigés. Les contrôles
  Angular ne réparent pas l'API ; aucune écriture manuelle autorisée au MVP.
- B-MES-05 : authentification et isolation multi-tenant absentes. La cohérence des
  rattachements est une protection UX, pas une autorisation de ressource.
- B-MES-06/07 : coût COUNT/offset et pages mouvantes, absence d'unité historique
  garantie ; mutations directes du Sensor hors UI toujours possibles.
- B-SEN-02/03 demeurent ouverts. F-MES-01 est traité par les utilitaires de temps
  Measurements, sans changement du contrat Dashboard ou des dates administratives.
- Seed check strict non conforme sur Sensor 1 : description `Capteur fictif`,
  updated_at `2026-10-20 22:11:55.315993`, contre `Capteur fictif.` et
  `2026-10-16T12:00:00` attendus. Donnée conservée, seed/check inchangés et
  aucun succès du check strict revendiqué.
- Dialogue natif d'abandon des modules d'écriture concernés non vérifié
  manuellement ; Measurements ne porte aucun formulaire métier d'écriture.
- Budget Angular initial dépassé ; couverture PostgreSQL spécifique incomplète,
  malgré la recette DEV favorable. Les fixtures synthétiques ne prouvent ni charge,
  concurrence, cas non finis ni comportement de toutes les contraintes SQL.
- Secrets historiques suivis déjà signalés côté projet : à externaliser et
  renouveler séparément. Aucun secret ajouté par cette branche ou UI 7.6.

Le [dossier UI 7.6](ui-7.6-measurements-delivery.md) décrit la comparaison à main,
le périmètre de fusion et la checklist. Préparation de livraison ne signifie ni
fusion réalisée ni préparation à une production SaaS multi-tenant.

## Maintenance MVP - livraison préparée UI 8.7

MAIN-01 à MAIN-16 validées pour la consultation uniquement. Routes lazy
`/maintenance` et `/maintenance/:maintenanceId`, sélection explicite Entreprise ->
Site -> Équipement, références réelles vérifiées avant GET liste. Filtres type,
statut, priorité, recherche explicite et période de création sur created_at
[début, fin), pagination serveur et tri created_at DESC puis id DESC.
Brouillons distincts des filtres appliqués ; offsets et microsecondes conservés.
Navigation par titre, détail des 18 champs réels, coût sans devise supposée,
indisponibilité déclarée distincte d'une durée calculée. Dates administratives
naïves conservées sans ajout de Z ni hypothèse UTC. Navigation Equipment <->
Maintenance, actions harmonisées et retour liste contextuel. Aucun POST, PATCH,
DELETE, formulaire ou transition de statut ; predictive est un type déclaré,
pas une preuve de prédiction IA.

Références historiques UI 8.5 : **741 tests ciblés**, **1 899 tests Angular**,
**build production réussi**, initial **606,00 kB**, budget historique dépassé ;
validation manuelle utilisateur **9/9**. UI 8.6 distingue **36 GET HTTP indépendants**,
dont **27 listes comparées à SQL**, **30 états Angular**, trois interventions et
leurs 18 champs, **40 lignes préservées** et empreintes des huit tables et par
ligne identiques. Aucune nouvelle exécution en UI 8.7.

B-MAIN-01 à B-MAIN-09 restent ouverts : PATCH sans revalidation du dossier
fusionné, divergences Pydantic/SQL, valeurs numériques, transactions/concurrence,
workflow, dates administratives, sécurité, volumes et coût/devise/audit.
Authentification, autorisation par ressource et isolation multi-tenant absentes.
Trace XHR brute absente, pagination multiligne non représentée, fractions stockées
non nulles absentes des cas Maintenance disponibles. Seed strict non conforme sur
Sensor ID 1, budget initial dépassé et cible responsive 390 px vérifiée à 389/391 px.
Dialogue natif d'abandon des modules concernés non revalidé ; couverture PostgreSQL
spécifique incomplète. Livraison de consultation en DEV, aucune aptitude déclarée
à la production SaaS multi-entreprise.

La [conception](etape-ui-8.1-maintenance.md) et les rapports
[UI 8.2](ui-8.2-maintenance-data-access.md), [UI 8.3](ui-8.3-maintenance-list.md),
[UI 8.4](ui-8.4-maintenance-detail.md), [UI 8.5](ui-8.5-maintenance-navigation.md)
et [UI 8.6](ui-8.6-maintenance-integration.md) restent inchangés.
Le [dossier UI 8.7](ui-8.7-maintenance-delivery.md) inventorie commits, fichiers
et conditions de fusion. Les cinq GET UI 8.5 ne sont pas des captures XHR ;
la validation utilisateur 9/9 est distincte de la recette SQL UI 8.6.

## Livraison UI 3 - Companies MVP et finition des dates

UI 3.1 à UI 3.8 sont terminées. Le rapport de stabilité
[UI 3.7.1](ui-3.7.1-test-stability.md) est commité dans `ac2dc3a`, puis la
documentation UI 3.8 dans `a495f90`. Companies MVP est fusionné dans `main`
via `537822c` et publié. La finition des dates est livrée dans `9c183e0`,
documentée dans `3e83b0b`, puis fusionnée et publiée via `2c49c4f`.
Cette publication du code ne constitue pas un déploiement de production.

Le [formatage Dashboard et Companies](frontend-datetime-display.md) est livré :
dates administratives à la minute, résultats Dashboard à la seconde, fractions
masquées uniquement à l'affichage et dates Companies sans fuseau conservées
sans conversion locale. Les [filtres Dashboard](dashboard-date-precision.md)
offrent un mode simple à la minute et une précision avancée à la milliseconde.
Le mode précis est automatique pour les valeurs précises existantes ; le retour
à la minute exige une confirmation en cas de perte de précision. UTC, intervalle
initial de 168 heures, début inclus et fin exclusive sont conservés.

Validation finale de livraison : **386 tests Angular réussis dans 32 fichiers**,
build production réussi et `npm audit` sans vulnérabilité signalée. Ces résultats
de livraison sont consignés à partir des rapports et du bilan communiqué par
l'utilisateur ; aucun test, build ou audit npm n'est relancé pour cette mise à
jour documentaire. Le bundle initial reste à **600,89 ko pour 500 ko** de budget.

Le MVP comprend liste, recherche serveur sur nom/code, pagination, détail,
création et modification. La liste conserve `page`, `page_size` et `search` dans
l'URL et les liens internes ; la modification part du détail. Le formulaire
partagé applique les validations locales nom/code, conserve Unicode et la casse,
ne soumet aucun PATCH inchangé et transmet seulement les champs modifiés.
Les confirmations de succès associent un toast Nebular et un texte persistant
sur le détail. Aucun DELETE dans l'UI ou le service Angular.
Voir [frontend-architecture.md](frontend-architecture.md#companies-mvp---architecture-implémentée-ui-3)
et [ui-design.md](ui-design.md#companies-mvp---présentation-et-parcours-livrés).

### Companies MVP - validation historique UI 3.7

Les résultats ci-dessous proviennent du rapport de validation intégrée UI 3.7
du 16 octobre 2026, sur `ab99551`, consulté dans le chat « Auditer le frontend
Angular » (identifiant `01a135fd-814d-7e51-89e3-249e2f655afb`). Le code et les tests
sont réexaminés en UI 3.8 ; ces observations ne sont pas de nouvelles exécutions.

| Périmètre | Nature et résultat de la validation UI 3.7 |
| --- | --- |
| Liste et détail | Navigateur et FastAPI réels, PETROSEN, champs et horodatages conformes ; aucune conversion UTC implicite. |
| Recherche | Backend réel : `petro`, recherche Unicode sans résultat, contexte conservé au retour. |
| Pagination | Réel sur une page ; pages 2/3 et 45 entreprises par simulation. Aucun grand volume réel démontré. |
| Création | POST simulé : accents, emoji, caractères japonais ; description intacte omise, description vide volontaire nullable. Aucune création PostgreSQL réelle. |
| Modification | PATCH simulé : code seul modifié, effacement `description: null`, aucun PATCH sans changement. Aucune modification PostgreSQL réelle. |
| Erreurs | 404 réelle sur le détail ; 422 réelle par GET direct invalide. 409/422/500 d'écriture et réseau validés par simulations, sans toast de succès. |
| Concurrence et soumissions | Réponses obsolètes écartées ; doubles clics POST/PATCH sans doublon dans les simulations et tests automatisés. |
| Notifications | Toast unique après succès simulé POST/PATCH, conservé après navigation puis fermeture automatique ; confirmation persistante indépendante. |
| Abandon | Guard local et refus/acceptation couverts par les tests ; dialogue natif non validé manuellement en navigateur. |
| Non-régression | Dashboard réel avec ses cinq sections, placeholder Sites, 404 globale, Shell et sélection Sidebar contrôlés. |

Responsive historique : quatre parcours (liste, détail, création, modification)
à 1440/1024/1023/768/390/320 px CSS, hauteur 900 px, soit 24 contrôles au zoom
nominal 100 %. Aucun débordement horizontal global observé, un h1 par page,
tableau avec caption/en-têtes, clavier/focus, skip link et menu mobile contrôlés.
Les zooms Companies réels 200 % et 400 % n'ont pas pu être validés ; les preuves
de zoom du socle/Dashboard ne s'étendent pas à Companies. Lecteur d'écran réel
non testé. Aucun test de charge à grande échelle ni certification d'accessibilité.

UI 3.7 : dernière suite complète 348 tests réussis dans 31 fichiers, build
production réussi, cinq tests du correctif Sass réussis, contrôles Sass conformes,
`npm ls --all` code 0 et `npm audit` sans vulnérabilité à cette date. Ces résultats
ne sont pas attribués à UI 3.8 et ne valent pas audit actuel des dépendances.

### Stabilité - bilan UI 3.7.1 validé

Sur `ab99551`, trois suites complètes sans build concurrent réussissent chacune
à 348/348. Les six tests 404 passent dans neuf lancements exploitables (54/54).
Le défaut initial « neuf liens attendus, zéro reçu » rapporté en UI 3.7 n'est pas
reproduit ; aucune cause de synchronisation Angular n'est établie et aucun test,
helper ou composant n'est corrigé. Les neuf liens attendus sont conservés.

Les scénarios concurrents produisent respectivement 346/348 puis 347/348 avec
timeouts de 5 secondes dans Sidebar et Shell responsive, tandis que les six tests
404 passent. L'essai 404 seul avec build passe également. Le troisième scénario
fait réellement chevaucher l'exécution Vitest et le build. La contention explique
les timeouts observés et reste une piste pour le défaut initial, sans prouver sa
cause. Recommandation validée : tests et build séquentiels, sans délai, retry
automatique ni assouplissement des assertions. Détails et limites dans le
[rapport UI 3.7.1](ui-3.7.1-test-stability.md), conservé comme historique de séance.

UI 3.7.1 a aussi validé le build production, les cinq tests Sass, les quatre
expressions corrigées, huit breakpoints et thème unique. Les 26 artefacts des
builds de référence/final sont identiques par SHA-256 ; aucune hausse liée au
diagnostic. Les limites EPERM du bac à sable sont documentées dans ce rapport.

### Bundle et limites de livraison Companies

| Élément, mesure historique UI 3.7 / UI 3.7.1 | Taille brute |
| --- | ---: |
| Initial | 600,89 ko |
| Budget initial d'avertissement | 500 ko |
| Dépassement | 100,89 ko |
| Surcoût après intégration NbToastrService | +32,48 ko |
| Liste Companies différée | 12,57 ko |
| Détail différé | 7,77 ko |
| Formulaire création/modification différé | 15,97 ko |
| Dashboard différé | 45,38 ko |

Le surcoût Toastr est inclus dans les 600,89 ko ; il ne s'ajoute pas à ce total.
Budgets et dépendances restent inchangés. Le chargement différé des pages reste
effectif ; aucun travail de réduction du bundle n'est réalisé dans UI 3.8.

DELETE est exclu du MVP à cause de la suppression définitive en cascade. L'API
backend existante conserve cette capacité ; masquer l'action ne la sécurise pas.
L'autorisation multi-entreprises n'est pas démontrée, ni sur Companies ni sur le
Dashboard ; aucun périmètre utilisateur/RBAC n'est prouvé. Les écritures réelles
POST/PATCH ne sont pas validées de bout en bout, les horodatages Company restent
sans garantie de fuseau et aucun verrou de version serveur n'est fourni.
**Le module n'est pas prêt pour une production SaaS multi-tenant.**

### Contrôles documentaires UI 3.8 - historique

Relecture du code et des tests, cohérence des documents, liens internes, tirets
simples, périmètre documentaire, `git diff --check` et état Git. Aucune suite
Angular/backend, aucun build, contrôle Sass, audit npm ou requête FastAPI relancé.
Si les validations applicatives sont relancées ultérieurement, les exécuter
séquentiellement et consigner séparément leur date, leur HEAD et leurs résultats.
Les résultats UI 3.7 / UI 3.7.1 ci-dessus restent historiques.

Contrôles documentaires UI 3.8 réussis : 39 liens internes, dont huit liens
avec ancre, `git diff --check`, absence de tiret cadratin dans les huit documents
modifiés et absence de changement hors documentation. Le contenu D001 à D014
est conservé intégralement ; le rapport UI 3.7.1 reste inchangé. Branche et HEAD
inchangés à l'issue des contrôles, avant le commit documentaire `a495f90`.

## Livraison Dashboard V1 - historique

Synchronisation documentaire après livraison, au 15 octobre 2026 : branche
`main`, HEAD `23e28e5`, identique à `origin/main`, répertoire de travail propre
avant intervention. UI 2.1 à UI 2.8 sont terminées ; Dashboard V1 est fusionné
dans `main` via `f3f6f2c` et son code est publié sur GitHub. Cela ne constitue
pas un déploiement de production. Le backend local sur **127.0.0.1:8000**
est consommé via le proxy Angular `/api/v1` de développement.

Le périmètre livré couvre synthèse, équipements, capteurs, mesures et maintenance,
uniquement à partir des agrégats de `GET /api/v1/dashboard`. Health Score,
RUL et prédictions de panne sont exclus de V1 ; l'affichage monétaire est différé.
Voir `frontend-architecture.md` pour le contrat, les états UI et les risques,
`ui-design.md` pour la présentation et `roadmap.md` pour l'état des étapes UI 2.

### Validation Dashboard V1 - UI 2.7 / UI 2.7.1

- 217 tests Angular en UI 2.7, puis **220 tests** après UI 2.7.1 ; build production
  réussi, **5 tests de correctif Sass**, contrôles Sass conformes, `npm ls --all`
  valide et `npm audit` sans vulnérabilité. UI 2.8 a relancé ces contrôles.
- Données existantes PETROSEN, sans écriture PostgreSQL : 2 équipements,
  2 capteurs actifs, couverture 50 %, aucune mesure sur les sept jours testés,
  aucune maintenance ouverte ni retard. Le compresseur sans capteurs reste en
  `success`, avec zéros et ratios non calculables distincts.
- Fin exclusive vérifiée dans FastAPI et l'interface : 3 mesures pour
  `[2026-09-01T10:00:00Z, 2026-09-01T10:03:00Z)`, 4 mesures en déplaçant
  la fin à `10:03:00.001Z`. Dernier relevé du 1er septembre visible hors période
  d'octobre ; capteur sans relevé et unité déclarée conservés.
- Réel navigateur : idle/success, cascade, options facultatives, 168 heures UTC,
  dates invalides bloquées, actualisation des filtres appliqués, clavier/focus,
  menu mobile, huit tableaux avec captions, un h1 et console sans erreur/warning.
- Simulé : empty (aucun périmètre réel sans actifs), loading Dashboard (réponse
  locale trop rapide pour une observation durable), UI error/retry réseau/500 et
  400/404/422, annulation des requêtes obsolètes, pagination multipage et couverture
  partielle. Les statuts backend 400/404/422 sont aussi reproduits par GET directs,
  sans les confondre avec un état erreur observé dans la page.
- Les références réelles tiennent sur une page ; les tests multipages sont simulés.
  L'absence de requêtes Dashboard automatiques/supplémentaires est vérifiée par
  les tests HTTP et le code, sans capture réseau navigateur exhaustive.
- Responsive : 1440/1024/1023/768/390/320 px CSS, hauteur 900 px, sans débordement
  horizontal détecté ; desktop à 1024, mobile à 1023. La confirmation historique
  utilisateur du zoom réel 100/200/400 % concerne UI 1.8. En UI 2.7, les raccourcis
  de zoom du navigateur intégré restent sans effet : le zoom réel Dashboard
  200/400 % n'est pas validé par l'assistant. En réponse à la clarification UI 2.8,
  **l'utilisateur confirme avoir effectué et validé les trois niveaux de zoom réel
  100 %, 200 % et 400 % sur le Dashboard V1**. Cette validation manuelle complète
  les essais automatisés ; elle n'est pas attribuée au navigateur de l'assistant.
- **Lecteur d'écran réel non testé**, malgré les contrôles clavier/DOM/ARIA.
- Dette bundle : initial **565,38 ko**, budget warning **500 ko** (écart 65,38 ko),
  seuil d'erreur 1 Mo inchangé. Angular Forms est partagé avec Nebular et émis
  dans un chunk initial commun ; la page Dashboard reste lazy. Référence différée
  UI 2.6 : **52,00 ko** ; après la formulation UI 2.7.1 : **51,98 ko**.

La validation intégrée est terminée avec ces limites explicites ; aucune validation
de charge à grande échelle ni garantie de sécurité multi-tenant n'est revendiquée.

### Contrôles finaux UI 2.8

Contrôles relancés sur HEAD `956a0b4` sans changement applicatif :
build production réussi ; **220 tests Angular** (23 fichiers) et **5 tests de
correctif Sass** réussis ; quatre expressions, huit breakpoints et thème unique
conformes ; `npm ls --all` code 0 ; `npm audit` : **0 vulnérabilité**.
Aucune nouvelle dépréciation Sass. Bundle final **565,38 ko initial**,
**51,98 ko Dashboard différé** (référence historique 52,00 ko en UI 2.6).
Warning de 65,38 ko conservé, aucun budget relevé.
Les modifications UI 2.8 concernaient uniquement les sept documents de contexte,
statut, roadmap, architectures, design et décisions ; historique backend conservé.

### Livraison et nettoyage typographique

La documentation UI 2.8 est commitée dans `9ce0cac`, puis fusionnée dans
`main` via `f3f6f2c`. Le commit publié `23e28e5` remplace exactement
**90 tirets cadratins dans 24 fichiers** par des tirets simples, sans changement
fonctionnel. Les 220 tests Angular et le build production ont réussi après ce
nettoyage ; le bundle initial reste à 565,38 ko. Ces validations sont historiques :
la présente synchronisation documentaire ne relance pas les tests applicatifs.

Les limites restent ouvertes : budget initial de 500 ko dépassé, lecteur d’écran
réel non testé et autorisation multi-entreprises à renforcer avant production.

## UI 9 - Prédictions MVP de consultation, livraison préparée

PRE-01 à PRE-16 validées. Route lazy `/predictions` depuis la Sidebar, sélection
Entreprise -> Site -> Équipement et rattachements réels vérifiés, historique GET
paginé, filtres type/niveau/alerte/période. `predicted_at` utilise [début, fin],
deux bornes inclusives et égalité permise ; offsets, instants et microsecondes
conservés sans normalisation silencieuse. Quatre types anomaly, failure_risk,
health_score et rul ; scores selon le contrat et la provenance du producteur,
jamais selon la seule plage numérique. Métadonnées et JSON dépliables sûrs.
Equipment <-> Predictions, retour `pre_` avec filtres appliqués et pagination ;
Voir les prédictions et Retour aux prédictions sont exclusifs.
Aucun POST/PATCH/DELETE, polling, calcul ML ou production automatique.

Références historiques UI 9.5 : **642 tests ciblés**, **2 376 tests Angular dans
84 fichiers**, build production réussi, initial **606 501 octets** ; **163 tests
ciblés** de finition, validation visuelle utilisateur **8/8**, puis finition
contextuelle approuvée. Suite complète/build antérieurs à cette finition.
UI 9.6 : DEV permanent confirmé, **8 tables / 40 lignes** et empreintes globales/
par ligne identiques, **0 PredictionRecord**, **33 contrôles HTTP indépendants**
conformes dont **26 réponses 200 comparées au SQL**, navigation Angular et état
vide observés, aucune écriture métier. Aucune capture XHR brute : ces preuves
HTTP ne sont pas le trafic capturé du navigateur.

Les scores/niveaux/JSON réels, le filtrage sélectif et la pagination multiligne
ne sont pas démontrés sur des prédictions DEV ; fixtures isolées distinctes.
B-PRE-01 à B-PRE-11 restent ouverts, sécurité multi-tenant absente, seed strict
Sensor 1 historiquement non conforme, budget initial 500 kB dépassé, lecteur
d'écran/zoom réel 200/400 % et couverture multi-navigateurs non certifiés.
Le MVP de consultation n'est pas validé pour la production SaaS.
Voir le [dossier UI 9.7](ui-9.7-predictions-delivery.md).
Aucune validation applicative relancée pour cette documentation.

## Prochaine action

Valider la revue et l'actualisation documentaire
[EXEC-1](../tests/p101_postgres_qualification/EXEC-1.md), puis autoriser séparément
leur commit. Lever ensuite les prérequis de qualification isolée de la
[roadmap](roadmap.md), sans activer le writer ni écrire dans DEV. Aucun commit,
push, merge ou rebase dans cette revue. Les actions UI 9.7 et autres rapports
historiques ci-dessus restent des références datées, sans nouvelle recette.
