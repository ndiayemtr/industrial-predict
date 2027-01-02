# Industrial Predict AI - Roadmap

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

## SEN-WRITE-01-FIX-01 — ancienne URL preview et accès au mode enregistrement

Le 29 décembre 2026, l'adresse signalée par l'utilisateur contient preview=1 :
validation locale explicitement imposée, avec un compte admin@entreprise2.com
pourtant habilité. Compte/session/capacités serveur vérifiés en lecture seule.
Correctif frontend : bascule explicite autorisée vers l'enregistrement pour les
anciennes adresses, brouillon conservé, sans sauvegarde automatique ni changement
des droits. Le menu courant utilise une URL sans preview. 34 tests Angular ciblés
réussis, build local-auth et publication main-O3ID4ECD.js réussis ; 95 JS conformes
en HTTPS, trois contrôles health/readiness 200, aucun redémarrage. Recette humaine du
correctif et des sauvegardes réelles toujours attendue ; réserves maintenues.
[Bilan et résultats techniques](sen-write-01-sensor-writes.md).

## SEN-WRITE-01 — écritures Sensors activées techniquement en DEV, recette attendue

Le 28 décembre 2026, branche codex/sen-write-01 depuis main ebcf06f. Création et
PATCH professionnels réels, strictement opt-in dans le DEV quotidien existant.
Session et entreprise vérifiées, habilitations Sensors explicites par appartenance,
rattachement verrouillé/recontrôlé avant commit, audit transactionnel et refus des
modifications périmées par write_version/If-Match. Un seul membre habilité au
déploiement : administrateur existant de l'entreprise 2. Aucun rôle seul ne donne
de droit d'écriture ; les autres permissions restent inchangées.

Extension SQL non destructive : habilitations et audit, restriction des anciens
privilèges DML Sensors aux colonnes nécessaires. Pas de DELETE, de changement
des champs immuables, d'ouverture globale READ_ONLY_WORKSPACE ou de réinitialisation.
80 tests backend ciblés réussis, dont 23 PostgreSQL isolés ; 207 Angular, puis
28 tests navigation/transport revérifiés sur sources finales. Build local-auth
réussi ; backend et frontend publiés en DEV, main-N5EZ25DX.js, 95 JS conformes
HTTPS/SHA-256 et trois readiness/health 200. Aucun commit/merge/push.
[Bilan, limites et recette réelle](sen-write-01-sensor-writes.md).

La proposition d'activation figurant à la clôture B-SEN-03 est désormais cette
mission développée ; elle n'est pas clôturée humainement. Prochaine étape :
recette humaine des créations/modifications persistées et après rechargement.
Les données de test volontaires sont autorisées ; les données existantes, ADMIN,
PostgreSQL et le seed restent préservés. Concurrence qualifiée seulement sur les
cas HTTP/PG isolés ciblés ; acquittement réseau réel, reprise manuelle/idempotence,
DELETE/cascades, M12 et toutes les réserves historiques restent maintenus, dont
l'échec des budgets CSS combinés et les NO-GO ML/industriels/opérationnels.
Les mentions historiques d'interdiction totale Sensors décrivent les livraisons
antérieures ; seuls les deux nouveaux canaux explicitement autorisés sont ouverts.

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

## B-SEN-03 — transactions/conflits développés, validation attendue

Mission du 28 décembre 2026 sur codex/b-sen-03, base b9d33c4. Propriétaire de
transaction unique dans SensorService, flush sans commit dans le repository,
refresh avant commit, rollback des échecs et erreurs métier sans SQL interne.
PATCH verrouille/recharge la ligne ; unicité/FK arbitrées par PostgreSQL.
Résultat incertain après acquittement perdu : 503 sans retry automatique.
Frontend complète les messages B-SEN-02 pour les codes de conflit reconnus.
[Bilan, preuves et conditions avant écriture réelle](b-sen-03-sensor-transactions.md).

86 tests backend, neuf PostgreSQL isolés et 142 Angular ciblés réussis ; build
local-auth réussi, publication statique main-HJV4K75I.js, sept JS conformes HTTPS/
SHA-256 et trois health/readiness 200. PostgreSQL, seed, données DEV et ADMIN
préservés ; aucun redémarrage. READ_ONLY_WORKSPACE reste actif, aucune écriture
réelle DEV activée ou qualifiée humainement. Aucun commit/merge/push avant validation.

Pas de version optimiste/ETag ni qualification HTTP authentifiée des futures
commandes d'écriture. DELETE/cascades restent hors qualification industrielle ;
deux contrôles unitaires couvrent seulement leur ownership transactionnel commun.
B-MES-01 à 04, réserves CSS du build combiné et toutes les autres réserves
historiques maintenues ; aucune qualification globale/performance nouvelle.
B-SEN-02 reste clos dans sa portée. Les mentions antérieures « B-SEN-03 non
commencé » décrivent l'état précédant cette mission ; B-SEN-03 n'est pas clos.

## B-SEN-02 et correctifs — clôture officielle sur le périmètre validé

Le 28 décembre 2026, validation humaine finale déclarée pour B-SEN-02, FIX-01,
FIX-02, FIX-03 et l'harmonisation des boutons. Lots officiellement clos dans
leur portée : contrat backend testé en isolation et parcours Angular DEV de
validation locale sans enregistrement recettés. **Les écritures réelles Sensors
restent interdites en DEV et non qualifiées humainement** ; 403 READ_ONLY_WORKSPACE
conservé. Aucun GO global MVP, industriel ou production déduit de cette clôture.
[Décision, preuves, consolidation et réserves](b-sen-02-sensor-validation.md).

Consolidation autorisée de 27 fichiers en trois commits distincts backend/tests,
frontend/correctifs et documentation ; main exclusivement `--ff-only`, publication
GitHub sans force-push, branche codex/b-sen-02 conservée. Effectivité Git après
publication réussie et identité main local/origin/main/GitHub vérifiée. Aucun
test, build, redémarrage ou déploiement relancé pour consolider ; DEV
main-JZB5YLIA.js, ADMIN, PostgreSQL et données existantes préservés.

Échec des budgets CSS du build combiné production,local-auth maintenu
(monitoring 9,56 kB et ingestion 9,80 kB pour un seuil de 8 kB), budgets inchangés.
B-SEN-03 ouvert et non commencé ; B-MES-01 à 04, ING-01.3, seed strict,
qualification globale X01–X09 PARTIELLE, Q-MVP-03, Phase 14, M12/restauration et toutes les réserves
ML/industrielles/performance/sécurité/PostgreSQL/accessibilité restent maintenus.
Les sections suivantes sont l'historique des livraisons ; leurs attentes de
validation sont remplacées uniquement dans le périmètre de cette clôture.

## B-SEN-02 — boutons harmonisés en DEV, validation humaine finale attendue

FIX-03 validé humainement sur la recette locale sans enregistrement. Le 28 décembre
2026 : Nouveau capteur avec + habituel, Modifier, Valider la saisie en DEV et
Enregistrer dans le circuit de sauvegarde existant. Actions/modes/droits/messages
explicatifs conservés ; aucune écriture activée en DEV. Mixin partagé appliqué
aux boutons du formulaire, états hover/focus/disabled/loading harmonisés.
230 cas Angular distincts dans six fichiers et build local-auth réussis ;
main-JZB5YLIA.js publié, sept JS conformes HTTPS/SHA-256, trois health/readiness
200, READ_ONLY_WORKSPACE exact conservé. Aucun redémarrage ni modification
backend, seed, donnée PostgreSQL ou ADMIN ; aucun commit, merge ou push.
Branche codex/b-sen-02 conservée et réserves historiques maintenues.
[Bilan et dernière recette des boutons](b-sen-02-sensor-validation.md).

## B-SEN-02-FIX-03 — vérification du rattachement publiée, recette humaine attendue

Retour humain FIX-02 favorable, avec erreurs rouges prématurées pendant les
lectures de rattachement. Le 28 décembre 2026, état d'attente explicitement
transmis au formulaire : chargement seul, diagnostics suspendus, soumission
désactivée/bloquée sans nouveau champ touché. Erreurs réelles affichées après
vérification selon les règles existantes ; aucune règle métier modifiée.
148 tests Angular ciblés et build local-auth réussis ; main-HYW7344F.js publié,
sept JS vérifiés en HTTPS/SHA-256, health et deux readiness 200.
READ_ONLY_WORKSPACE maintenu ; aucun travail de performance ni changement
backend, autorisation, seed, donnée DEV, ADMIN ou PostgreSQL. Aucun redémarrage,
commit, merge ou push ; branche codex/b-sen-02 conservée, réserves maintenues.
[Bilan et recette FIX-03](b-sen-02-sensor-validation.md).

## B-SEN-02-FIX-02 — deux corrections UI/UX publiées, recette finale attendue

Retour humain favorable pour création/modification sur les scénarios vérifiés,
en validation locale sans enregistrement. Le 28 décembre 2026, deux ajustements
uniquement : bordures invalides/messages en couleurs danger Nebular existantes,
et indication de contexte réactive au rattachement réellement vérifié.
144 tests Angular ciblés et build local-auth réussis ; main-SVAPG4AB.js publié,
sept JS vérifiés par HTTPS/SHA-256 et trois health/readiness 200.
Mode sans enregistrement, champs immuables, droits et READ_ONLY_WORKSPACE
préservés. Aucun changement backend, seed, données PostgreSQL ou ADMIN,
aucun redémarrage, commit, merge ou push. Branche codex/b-sen-02 conservée ;
validation humaine finale des deux ajustements attendue, réserves maintenues.
[Bilan et recette FIX-02](b-sen-02-sensor-validation.md).

## B-SEN-02-FIX-01 — navigation de recette publiée en DEV, validation humaine attendue

Le 28 décembre 2026 : lien Nouveau capteur auparavant inerte en profil DEV,
plus guard refusant les chemins de création/modification. Parcours explicite
de vérification du vrai formulaire désormais disponible depuis liste/fiche,
sous session, entreprise autorisée, permissions companies:read/assets:read et
`preview=1`. Sans droits, indication explicite ; aucune ouverture des écritures.
Validation locale uniquement, aucun POST/PATCH émis par ce mode ; protections
backend et intercepteur conservés, 403 READ_ONLY_WORKSPACE vérifié.

241 cas Angular distincts et quatre backend ciblés réussis ; build habituel
local-auth réussi. Republication statique DEV, `main-ZJFXRCVR.js`, sept ressources
JS contrôlées par HTTPS/SHA-256, trois health/readiness 200. Aucun redémarrage,
migration, changement des données DEV, d'ADMIN ou de PostgreSQL ; aucun commit,
merge ou push. Branche codex/b-sen-02, recette exclusivement utilisateur/mentor
attendue. [Cause exacte, preuves et nouvelle recette](b-sen-02-sensor-validation.md).
La recette initiale attendue en 403 est remplacée par cette vérification sans
enregistrement. Toutes les réserves historiques restent maintenues.

## Phase 17 — B-SEN-02 développé, publié en DEV ; recette humaine attendue

Le 27 décembre 2026, sur `codex/b-sen-02`, base main `013f9e6d` : validations
d'écriture Sensors alignées sur les longueurs SQL 150/100/100/30 et les règles
non blanc déjà présentes dans Angular ; null PATCH refusé pour les champs SQL
obligatoires, omission et description nullable conservées. Messages serveur
connus traduits en français ; aucun schéma SQL, seed, droit ou donnée DEV modifié.
[Contrat, preuves, publication, limites et recette](b-sen-02-sensor-validation.md).

86 tests backend ciblés, 2 PostgreSQL isolés et 195 Angular réussis ; build DEV
`local-auth` réussi. Essai combiné `production,local-auth` échoué sur deux budgets
CSS hors périmètre, réserve conservée sans relèvement des seuils. DEV prêt,
`main-RCUN4I56.js` et modules Sensors vérifiés par HTTPS/SHA-256 ; ADMIN et
PostgreSQL préservés. Aucun merge main ni publication GitHub avant validation.

**Limite fonctionnelle maintenue : POST/PATCH Sensors restent fermés en DEV
(403 READ_ONLY_WORKSPACE).** Les succès de création/modification sont vérifiés
sur données isolées, pas par un parcours d'écriture DEV. Recette navigateur
exclusivement utilisateur/mentor ; B-SEN-02 n'est pas déclaré clos humainement.
B-SEN-03, B-MES-01 à 04, ING-01.3, X01–X09 PARTIELS, Q-MVP-03, Phase 14,
M12/restauration et toutes les réserves historiques restent maintenus. Le cadrage
du pilote proposé ci-dessous n'est pas commencé ; les anciennes mentions
B-SEN-02 non corrigé décrivent l'état antérieur à cette livraison technique.

## Qualification X01–X09 — campagne Phase 16 clôturée, qualification PARTIELLE

La mission globale réutilise les preuves ING-01.1/01.2 clôturées et complète
seulement les lacunes identifiées : **35 nouveaux cas réussis**, sans relance de
suite complète ni build, sans évolution de production ou modification de données
DEV existantes. [Rapport et décision par critère](qualification-acquisition-x01-x09.md).
**X03, X05, X08 : SATISFAIT techniquement ; X01, X02, X04, X06, X07, X09 : PARTIEL.**
Campagne clôturée après validation du bilan technique et documentaire par Matar
NDIAYE ; qualification globale PARTIELLE, sans clôture favorable ni GO global.

Preuves et réserves du bilan validées par Matar NDIAYE. Le **27 décembre
2026**, consultation humaine réussie des **cinq sources d'INDUSTRIE DEMO B**.
Recette complémentaire interrompue : une seule entreprise disponible, donc
parcours interentreprises non exécutables. Preuves API/CSV acquises réutilisées,
sans répétition ; profils consultation sans gestion et sans lecture industrielle
non attestés humainement, disponibilité des comptes non établie. Aucun nouveau
compte ni grant. **X02, X09 et qualification globale restent PARTIELS**.

Priorité proposée, à autoriser : **cadrage documentaire du premier pilote borné
et plan de levée des réserves MVP**. Préciser site/source/interface, horloges/unités,
volumes/reprise, responsabilités/habilitations, conservation des refus, préconditions
A/B/profils et restauration M12 avant pilote persistant ; associer preuves attendues
et responsables aux lacunes, sans qualification acquise ni nouvelle infrastructure.
Les compléments réalisés ne sont pas à rejouer. ING-01.3 reste non commencé,
conditionné par les interfaces/besoins réels du pilote ; aucune commande d'actionneur.
Q-MVP-03, Phase 14, M12/restauration et toutes les réserves ML/industrielles/
performance/sécurité sont maintenus. ING-01.1/01.2 et leurs correctifs restent clos,
Q-MVP-04 reste clos uniquement documentairement. Consolidation Git et publication
autorisées : deux commits distincts, main par `--ff-only`, aucun force-push,
branche conservée. Aucun nouveau test, build ou déploiement. Ni le cadrage du
pilote ni ING-01.3 ne sont commencés par cette consolidation.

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

## Historique — développement initial ING-01.1 CSV avant validation

Priorité ING-01.1 engagée depuis main `008055e2`, sur `codex/ing-01-1-csv`.
Backend/adaptateur commun, aperçu et confirmation contrôlée, onglet Angular et
styles livrés ensemble. 64 tests backend, 25 PostgreSQL isolés et 93 Angular
réussis. [Fonctionnalités, limites, DEV et recette](ing-01-1-secure-csv-import.md).
Build final publié en DEV : main-W4DVMYZY.js, empreintes HTTPS conformes et
contrôles d'accès CSV vérifiés ; rendu et parcours positifs à recetter humainement.
Pas de nouvelle table/migration ou infrastructure ; pas d'admission automatique
de données DEV. Attendre la recette humaine avant clôture/consolidation Git.

ING-01.2-A/B, FIX-01/FIX-02 restent clos sur leur périmètre ; Q-MVP-04 clos
documentairement. Après recette ING-01.1 : qualification globale d'acquisition
X01–X09 toujours ouverte, puis ING-01.3 selon les besoins du pilote, non commencé.
Q-MVP-03, Phase 14 et toutes les réserves ML, industrielles, sécurité opérationnelle,
performance et restauration restent ouverts. Les bilans ci-dessous sont historiques.

## ING-01.2 — clos ; priorité suivante ING-01.1

Les volets A/backend, B/Angular, FIX-01 et FIX-02 sont validés par Matar NDIAYE
avec son mentor ChatGPT les 22 et 23 décembre 2026 et clos sur leur périmètre
de recette. [Décision, preuves et consolidation](ing-01-2-consolidation.md).
État humain final : 3 sources, 0 active, 3 révoquées ; mesures 42/43 et preuves
conservées. Consolidation autorisée par commits distincts et `--ff-only`, sans
nouvelle exécution de tests/build/SQL ni modification du runtime DEV.

1. **ING-01.1 — Importation CSV sécurisée : priorité suivante**, à autoriser,
   aucun développement commencé. Réutiliser le socle ING-01.2 et les décisions
   Q-MVP-04, dont identité stable CSV et collisions sans écrasement d'historique.
2. **Qualification d'acquisition X01–X09 : toujours ouverte**, preuves ciblées
   ING-01.2 acquises dans leur portée ; campagne globale à qualifier séparément.
3. **ING-01.3 — SCADA, OPC UA, MQTT, Modbus et IoT : différé au pilote**,
   selon ses besoins validés, aucun connecteur commencé.

Q-MVP-04 demeure clos uniquement documentairement. Q-MVP-03, Phase 14 et toutes
les réserves ML, industrielles, sécurité opérationnelle, performance et de
restauration restent ouverts. Pas de qualification exhaustive accessibilité,
responsive ou profils non vérifiés. Les bilans antérieurs ci-dessous conservent
leur valeur historique et ne constituent plus le statut courant d'ING-01.2.

## ING-01.2-FIX-02 — correctif des cases à cocher publié en DEV

Retour humain du 23 décembre : parcours principaux, KPI, sources révoquées,
historique/reçu, provenance et navigation vers la mesure 43 validés. Défaut des
coches corrigé par SCSS Nebular ciblé ; 21 tests Angular et build réussis,
publication statique vérifiée, sans backend/migration/nouvelle donnée.
[Bilan et recette finale FIX-02](ing-01-2-fix-02-checkbox-css.md).
Attendre la recette humaine finale avant toute consolidation Git. Suite ING-01.1,
qualification X01–X09, ING-01.3 inchangée ; Q-MVP-03, Phase 14 et toutes les réserves
conservés. Les bilans précédents ci-dessous restent historiques.

## ING-01.2-FIX-01 — 27 améliorations livrées, validation finale attendue

ING-01.2-A/B validés humainement le 22 décembre 2026 sur les parcours déclarés
par Matar NDIAYE. [Preuves, bilan FIX-01 et recette](ing-01-2-fix-01-ui-traceability.md).
Harmonisation Angular/Nebular/SCSS, jeton masqué par défaut, distinction des
permissions historiques après révocation, historique/reçus/confirmations et
provenance des mesures vers le reçu original implémentés ensemble. Extension
serveur strictement GET, isolation et droits inchangés, aucune migration FIX-01.

74 tests backend ciblés, 19 PostgreSQL isolés, 174 Angular réussis et build
local-auth réussi ; preuves techniques distinctes de la recette FIX-01 attendue.
DEV publié : `main-LZPIZCZU.js`, empreintes entrée/Acquisition/Provenance vérifiées
par HTTPS, health/local/plateforme 200 ; PostgreSQL et ADMIN préservés.
Ni nouvelles données de recette DEV ni consolidation Git automatique.
Prochaine étape : recette visuelle/fonctionnelle FIX-01 par Matar NDIAYE, puis
consolidation uniquement après autorisation humaine.

Suite inchangée : **ING-01.1** import CSV sécurisé ; qualification d'acquisition
**X01–X09** ; **ING-01.3** SCADA/OPC UA/MQTT/Modbus/IoT selon le pilote.
ING-01.1/ING-01.3 non commencés ; aucune qualification globale d'acquisition
acquise. Q-MVP-03 et Phase 14 restent ouverts ; toutes les réserves ML,
industrielles, performance et restauration/M12 sont conservées. Les bilans
antérieurs ci-dessous restent historiques ; Q-MVP-04 demeure clos documentairement.

## Bilan antérieur ING-01.2-B — gestion Angular livrée pour recette humaine

Backend ING-01.2 validé humainement selon l’instruction de Matar NDIAYE ; acquis
préservés, consolidation différée. [Rapport et recette ING-01.2-B](ing-01-2-b-source-management.md).
Menu **Acquisition de données** près de **Mesures** ; sources API réelles,
création/mapping par noms d’actifs, jeton à affichage unique, rotation/révocation
confirmées, historique des lots et reçus contextualisés. CSV indisponible pour
ING-01.1 ; aucun connecteur. Harmonisation Nebular/SCSS locale implémentée,
rendu et accessibilité à recetter humainement.

74 tests backend ciblés, 17 PostgreSQL isolés et 93 Angular réussis ; les deux
tests d’assemblage finaux sont une revérification, sans cumul. Build local-auth
réussi, migration additive ing_0002_management avec writer borné, aucun grant
humain automatique. L’activation de gestion est distincte du canal technique.

Publication finale DEV vérifiée : main-CPEG5JAQ.js et module Acquisition conformes
par HTTPS, health/local/plateforme 200 ; PostgreSQL et ADMIN préservés. Aucun
nouveau jeton ou donnée de recette créé automatiquement. Incident de première
bascule, retour applicatif et correction 401 documentés dans le rapport.

Recette visuelle/fonctionnelle exclusivement Matar NDIAYE ; aucun Computer Use,
commit, merge ou push. ING-01.2-B reste ouvert jusqu’à validation humaine.
ING-01.1, qualification X01–X09 puis ING-01.3 restent la suite prévue.
Q-MVP-03, Phase 14 et toutes les réserves ML, industrielles et de restauration
restent ouverts. Les bilans datés ci-dessous sont conservés.

## ING-01.2 — verticale développée, recette humaine attendue

Mission autorisée après Q-MVP-04, sur `codex/ing-01-2`, base a28566a6.
Socle FastAPI/PostgreSQL, sources/lots/lignes, identité technique révocable,
permissions explicites, mapping borné, JSON strict, admission atomique,
idempotence, collisions historiques sans modification et reçus implémentés.
Commande opérateur sécurisée sans SQL manuel ; aucun grant utilisateur ajouté.

**74 tests ciblés et 11 tests PostgreSQL isolés réussis**, campagnes distinctes
non additionnées aux campagnes intermédiaires. Migration additive indépendante
répétée avec rollback avant application DEV ; aucun build Angular requis.
Contrats, limites, état DEV et scénario humain : [livraison ING-01.2](ing-01-2-automated-ingestion.md).
Canal dédié activé en DEV, migration qualifiée et source synthétique limitée
préparée ; disponibilité technique vérifiée, aucune mesure admise avant recette.

ING-01.2 reste ouvert jusqu’à recette et validation de Matar NDIAYE, puis
consolidation Git séparément autorisée ; aucun commit, merge ou push à ce stade.
Suite conservée : ING-01.1 CSV, qualification de l’acquisition X01–X09,
ING-01.3 selon besoins du pilote. Aucun CSV/connecteur commencé. X01–X09 restent
ouverts : preuves techniques ciblées disponibles, qualification globale non acquise.
Q-MVP-03, Phase 14 et toutes les réserves ML, industrielles et M12/restauration
restent ouverts. Le cadrage Q-MVP-04 ci-dessous est conservé intégralement.

## Q-MVP-04 — cadrage validé, clôture documentaire le 22 décembre 2026

Validation humaine par **Matar NDIAYE, avec son mentor ChatGPT**. Le
[rapport Q-MVP-04](q-mvp-04-ingestion-framing.md) formalise les décisions :
socle FastAPI/PostgreSQL, sources/lots/lignes additifs, réutilisation du référentiel
et de Measurement, lots bornés atomiques, validation stricte, isolation,
provenance, traçabilité et idempotence. Identités techniques révocables et droits
explicitement attribués ; aucun écrasement ni création implicite d’actif.
Fuseau obligatoire et UTC, qualités dégradées conservées, limites configurables,
pas de conservation permanente des fichiers bruts par défaut.

| Ordre validé | Fonctionnalité ou étape | État |
| --- | --- | --- |
| 1 | ING-01.2 — Socle commun et API d’ingestion automatisée | Prochaine fonctionnalité prioritaire ; développement non commencé, proposition verticale à valider |
| 2 | ING-01.1 — Importation CSV sécurisée | Non commencé ; réutilisation du socle |
| 3 | Qualification de l’acquisition X01–X09 | NON EXÉCUTÉ ; aucune qualification acquise |
| 4 | ING-01.3 — Intégration industrielle SCADA, OPC UA, MQTT, Modbus et IoT | Non commencé ; selon besoins confirmés du pilote |

Identifiants conservés malgré l’ordre. Le rapport précise l’identité stable CSV
sans event_id et le refus des collisions historiques, sans modification rétroactive.
Il contient la proposition de mission verticale ING-01.2, soumise à validation.

Q-MVP-04 est clôturé **uniquement comme cadrage documentaire**. Aucun canal livré,
développement, test, build, accès SQL, migration, publication ou activation engagé
par cette clôture. Aucun commit/push à ce stade ; DEV et ADMIN préservés.
Q-MVP-03 et Phase 14 restent ouverts. Réserves ML, industrielles, PostgreSQL,
performance et restauration intégralement conservées ; M12 obligatoire avant
pilote persistant. Les sections suivantes conservent leur historique daté.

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

[Predictive Insights](pi-01-predictive-insights.md), PI-BUG-01 et PI-01-FIX-01
sont validés humainement, avec les 17 améliorations UI/UX et le sélecteur complet.
Les campagnes techniques et le build final sont acquis. Consolidation en trois
commits cohérents, intégration ff-only et publication sans force autorisées.

Prochaine étape prioritaire — **Qualification MVP**, à cadrer sur une mission
humaine distincte. Aucun nouveau développement engagé par cette clôture.
Failure Risk reste NO-GO opérationnel, Health Score GO descriptif uniquement,
RUL NO-GO prédictif et industriel, fraîcheur NOT_QUALIFIED. Qualification
industrielle différée jusqu’à un pilote adapté. Gardes HTTP 503 conservées.

## PI-ML-08 — clôture, PI-01 prochaine priorité

Étapes A, B et C validées humainement. **GO méthodologique, NO-GO prédictif
sur FD001, intervalles prédictifs non qualifiés et NO-GO opérationnel
industriel.** Le rayon de 139,39 cycles dépasse la largeur maximale
autorisée de 120 cycles. Les 115 décisions finales sont des abstentions.
Les métriques finales du candidat émis sont non estimables. Aucun
réajustement n'a suivi l'ouverture des résultats finaux.
[Rapport final RUL et réserves](pi-ml-08-c-rul.md).

**PI-01 — Predictive Insights** a été désigné comme la prochaine
fonctionnalité prioritaire lors de cette clôture. Failure Risk reste non qualifié
opérationnellement, Health Score reste descriptif avec fraîcheur
`NOT_QUALIFIED`, et RUL reste non qualifié, sans durée ni intervalle
opérationnel. Qualification PostgreSQL avant toute activation
opérationnelle. Qualification industrielle des trois composantes différée
à un pilote adapté.

## PI-ML-07 — clôture, livraison PI-ML-07-A validée humainement

**GO pour la qualification descriptive de la condition observable. NO-GO pour
le Health Score numérique opérationnel.** Les **52 tests ciblés réussis** sur
SQLite isolé et doubles de session ASGI ne couvrent pas la qualification
PostgreSQL ou industrielle. La fraîcheur opérationnelle reste `NOT_QUALIFIED`.
Failure Risk, RUL et les anciens Health Scores sont exclus. La qualification
PostgreSQL est à prévoir dans PI-01 avant activation opérationnelle.
Voir le [bilan PI-ML-07-A](pi-ml-07-health-score.md).

## PI-ML-06/FIX-01/FIX-02 clôturés

Décision humaine du **18 décembre 2026** : résultats Backblaze validés pour la
conformité méthodologique réelle, modèle/seuil actuels non qualifiés
opérationnellement. Aucune qualification client ni activation applicative.
**Améliorations Failure Risk différées.** Le protocole B, le diagnostic FIX-02,
les résultats positifs/négatifs et toutes les réserves sont conservés dans le
[rapport final](pi-ml-06-backblaze-failure-risk.md). Test temporel adaptatif,
non confirmatoire entièrement aveugle ; aucune optimisation future sur ce test.

| Ordre | Mission | État |
|---|---|---|
| 1 | PI-ML-07 — Health Score | Livraison descriptive validée, clôture effective après publication vérifiée |
| 2 | PI-ML-08 — RUL | Clôture après publication vérifiée |
| 3 | PI-01 — Predictive Insights | Clôturé, recette finale validée le 21 décembre 2026 |
| 4 | Qualification MVP | En cours — socle et parcours vérifiés acceptés, acquisition et restauration ouvertes |
| 5 | Préparation commerciale | À engager |

Clôture scientifique acquise ; consolidation Git autorisée par commits cohérents,
avance rapide exclusive, publication sans force et vérification finale des hashes
et worktrees. Branche PI-ML-06 conservée. 20 tests historiques et 12 nouveaux
tests réussis préservés sans nouvelle exécution ; acquis PI-ML-04 et réserves
PI-ML-04/05 maintenus. Aucun nouvel entraînement, recalibrage, seuil, audit,
téléchargement, test/build, changement DEV/ADMIN ou déploiement. Les états
ci-dessous sont historiques et ne constituent pas une autorisation de mission.

## PI-ML-06 — expérience B terminée, modèle non qualifié, validation attendue

17 décembre 2026 : protocole B humainement validé et exécuté. Logistique retenue
sur validation, calibration séparée, aucun ajustement après test. Résultat au seuil
gelé : **3 événements détectés sur 134**, 16 faux épisodes / 111360 jours-équipement.
Calibration très améliorée par rapport au brut mais avantage Brier sur la constante
naïve non établi ; aucune détection lorsque SMART 187 est nul.

**GO méthodologique d'exécution ; NO-GO pour qualifier le modèle/seuil actuel comme
Failure Risk fiable.** Le choix adaptatif des frontières, la politique de retrait
et les autres réserves scientifiques sont conservés. Résultats soumis à validation
humaine avant consolidation Git. 12 tests nouveaux réussis, 20 historiques préservés.
[Rapport complet et reproductibilité](pi-ml-06-backblaze-failure-risk.md).

La prochaine action est l'arbitrage humain de ces résultats et de la suite de la
qualification Failure Risk. Aucune optimisation sur le test actuel, nouvelle
campagne, extension de corpus, activation ou qualification client n'est engagée.
PI-ML-07 Health Score, PI-ML-08 RUL, PI-01 Predictive Insights, qualification MVP
et préparation commerciale restent les étapes ultérieures non commencées.

Les sections suivantes conservent l'historique des décisions précédentes.

## PI-ML-06-FIX-01 — validation humaine du protocole B avant expérimentation

17 décembre 2026 : **GO complet de faisabilité expérimentale proposé pour B**,
janvier–mai / juin–juillet / août–septembre / octobre–décembre, même modèle et
même garde-fou. Événements distincts : 291/344/398/134. Ce protocole adaptatif
reste à valider humainement avant tout entraînement ou calibration ; aucun
résultat ML n'est disponible. Le test ne peut être présenté comme confirmatoire
aveugle après examen des événements de 2014.
[Comparaison A/B, motifs et réserves](pi-ml-06-fix-01-temporal-protocol.md).
Une extension 2015 ou une fusion de modèles n'est pas nécessaire pour cette
faisabilité et n'est pas engagée. Les étapes suivantes restent inchangées :
PI-ML-07 Health Score, PI-ML-08 RUL, PI-01 Predictive Insights, qualification MVP,
préparation commerciale ; aucune de ces missions n'est commencée. Le statut
nominal PI-ML-06 et les réserves historiques ci-dessous sont conservés.

## PI-ML-06 — qualification Backblaze réalisée, arbitrage préalable à la suite

17 décembre 2026 : **GO limité** pour le protocole homogène ST3000DM001.
399 / 504 / 237 / 29 événements éligibles ; effectif du test sous le garde-fou
préétabli, début novembre non évaluable après le trou de collecte. La phase B
n'est pas engagée : aucun entraînement ou calibrateur. 20 tests ciblés réussis,
sources et artefacts hors Git ; aucun changement applicatif ou DEV.
[Rapport et options d'arbitrage](pi-ml-06-backblaze-failure-risk.md).

| Ordre | Mission restante | État courant |
|---|---|---|
| 1 | PI-ML-06 — Backblaze Failure Risk | Phase A terminée ; validation humaine du bilan et arbitrage d'un protocole révisé ; phase B arrêtée |
| 2 | PI-ML-07 — Health Score | Non commencé |
| 3 | PI-ML-08 — RUL | Non commencé |
| 4 | PI-01 — Predictive Insights | Non commencé ; qualification ML préalable toujours requise |
| 5 | Qualification MVP | À engager |
| 6 | Préparation commerciale | À engager |

L'évaluation exploratoire sur 29 événements, un regroupement de modèles ou une
extension du suivi requièrent un protocole explicitement arbitré avant entraînement.
Aucune frontière n'est déplacée pour obtenir un GO. Validation industrielle client,
activation applicative et consolidation Git de cette mission restent non autorisées.
Les réserves PI-ML-04 et les trois blocages PI-ML-05 sont conservés. Les sections
suivantes sont historiques et ne remplacent pas cet état courant.

## PI-ML-05 clôturé — prochaine mission : PI-ML-06 Backblaze Failure Risk

Décisions humaines validées le **17 décembre 2026** : NO-GO SCADA-EDP pour
l'entraînement supervisé ; clôture de PI-ML-05 comme étude de qualification,
sans phase B ni entraînement. L'objectif Failure Risk sur données industrielles
réelles est maintenu. PI-ML-04 reste validé méthodologiquement sur données
synthétiques, avec ses acquis, 15 tests historiques et toutes ses réserves ;
aucune qualification industrielle ou activation du modèle n'en découle.

Blocages EDP conservés : filtrage F95/F99 sans causalité démontrée ; annotations,
suivi et négatifs insuffisamment qualifiés ; trop peu d'épisodes comparables pour
quatre partitions et une calibration indépendante. Provenance/licence et autres
limites détaillées dans le [rapport PI-ML-05](pi-ml-05-edp-failure-risk.md).

Backblaze Drive Stats 2014 est retenu comme prochain corpus candidat. L'utilisateur
confirme son acquisition dans
`D:/integration/industrial-predict/datasets/Backblaze-2014/` ; le corpus est
**téléchargé mais pas encore techniquement qualifié**. Aucun audit du corpus ou
début de PI-ML-06 n'est autorisé par cette consolidation documentaire.

| Ordre | Mission restante | État |
|---|---|---|
| 1 | PI-ML-06 — Backblaze Failure Risk | Prochaine mission, à engager ; qualification technique du corpus à réaliser |
| 2 | PI-ML-07 — Health Score | À engager |
| 3 | PI-ML-08 — RUL | À engager |
| 4 | PI-01 — Predictive Insights | À engager après qualification ML préalable |
| 5 | Qualification MVP | À engager |
| 6 | Préparation commerciale | À engager |

Clôture scientifique PI-ML-05 acquise. Consolidation Git autorisée : un commit
documentaire, avance rapide exclusive vers `main`, publication GitHub sans force,
identité des trois références et propreté des deux worktrees à vérifier ; branche
PI-ML-05 conservée. Achèvement Git effectif après ces contrôles. Aucun développement,
entraînement, téléchargement, test, build, base ou activation ; DEV/ADMIN préservés.
Toutes les réserves historiques restent ouvertes. Les sections suivantes sont
l'historique des états et priorités, sans autorisation de commencer une mission.

## PI-ML-04 — validé expérimentalement, 16/12/2026

**Failure Risk : validation méthodologique expérimentale réussie sur données
synthétiques, sans qualification industrielle ni activation applicative.**
Validation humaine acquise le 16 décembre 2026. L'orientation retenue est la
qualification ML préalable à Predictive Insights, Failure Risk en premier.

- [x] PI-01-AUDIT et PI-ML-01 : audits préalables terminés.
- [x] PI-ML-02 : qualification MetroPT-3 terminée, NO-GO supervisé dans le périmètre demandé.
- [x] PI-ML-04 : expérience Azure PdM indépendante acceptée ; horizon 24 h,
  quatre partitions/purge, comparaison naïve/logistique/forêt, calibration séparée.
- [x] 15 tests ciblés historiques réussis ; protocole, métriques et artefacts
  externes conservés, sans nouvelle exécution pendant la consolidation.
- [ ] Qualification industrielle client et activation applicative : non acquises.
- [ ] PI-ML-05, Health Score, RUL et Predictive Insights : aucune nouvelle mission engagée.

Consolidation autorisée : commits code/documentation, intégration `main --ff-only`,
publication GitHub sans force et contrôle des trois hashes ; branche de travail
conservée, ADMIN/DEV préservés. Achèvement effectif après réussite de ces contrôles.
Aucune nouvelle campagne ML, suite globale, build, base ou publication applicative.

Résultats acceptés sur ce benchmark : AP test forêt 0,9939705 ; Brier 0,0033021
brut / 0,0009420 calibré ; 111/111 épisodes entièrement évaluables détectés,
trois épisodes partiels distincts, sept fausses alertes sur 143959 heures-machine.
Ces résultats ne sont pas des performances industrielles client.

Données brutes : `D:/integration/industrial-predict/datasets/azure-pdm` ; artefacts :
`D:/integration/industrial-predict/experiments/pi-ml-04/run-01`, tous hors Git.
Réserves conservées : simulation, machines connues, dépendance des observations,
horodatages/disponibilité, convention de réparation et 18 non-concordances,
calibration résiduelle, coûts métier ; provenance locale et licence des copies
non authentifiées malgré la licence MIT du dépôt documentaire Microsoft.
Les réserves historiques des fonctionnalités précédentes ne sont pas levées.
[Rapport PI-ML-04](pi-ml-04-failure-risk.md), [statut actuel](project-status.md).

Les priorités et mentions d'autorisation des sections suivantes sont historiques ;
elles ne constituent aucune autorisation de commencer une nouvelle fonctionnalité.

## AN-01, FIX-01 et FIX-02 — clôturés ; priorité suivante : Predictive insights

Validation humaine finale déclarée par l’utilisateur le **15 décembre 2026**
pour AN-01, AN-01-FIX-01 et AN-01-FIX-02. Statut final du lot : **clôturé**,
effectif après réussite des quatre commits, de l’intégration `--ff-only` dans
`main` et de sa publication GitHub. Cette validation humaine ne remplace pas les
preuves techniques et ne constitue pas une qualification commerciale, industrielle
ou WCAG exhaustive.

- [x] Analytics AN-01 : six dimensions descriptives, périodes, filtres, indicateurs,
  histogrammes/distributions et navigations contextuelles acceptés.
- [x] FIX-01 : AN-BUG-01/02 et AN-UX-01 à 13 acceptés sur les parcours humains.
- [x] FIX-02 : finitions 08/12 et AN-UX-14 à 18 acceptées ; validation complète
  AN-UX-01 à 18 acquise pour le périmètre livré.
- [x] Scripts autonomes DEV et documentation intégrés, sans changement des scripts.
- [ ] **Predictive insights : prochaine fonctionnalité métier prioritaire**,
  développement non commencé, aucune implémentation autorisée par ce lot.

Campagnes distinctes : AN-01 24 backend, 3 PostgreSQL, 131 Angular ; FIX-01
153 Angular ; FIX-02 63 Angular puis 10 de distribution revérifiés sans cumul.
Build FIX-02 réussi, 91 ressources HTTPS qualifiées lors de sa publication.
Consolidation sans nouvelle campagne, SQL, build, activation ou redémarrage.
DEV contrôlé le 15/12 : PID 27660, health/readiness HTTP 200, bundle validé
`main-SSPIJNYK.js` et empreinte conforme.

Toutes les réserves de [statut projet](project-status.md) et des rapports AN-01
restent conservées : diagnostic initial AN-BUG-02 non reproduit, 24 Dashboard
bloqués en préparation SQLite, données synthétiques, limites des indicateurs,
devise commune absente, WCAG non exhaustif, catégories absentes qualifiées
uniquement par tests ; qualification Docker Desktop arrêté/redémarrage Windows
complet non démontrée. La clôture n’est pas une qualification production complète.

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


## AL-01 clôturé — prochaine fonctionnalité : Analytics

- [x] Alerts MVP AL-01 : backend/migration, Angular, routage et AL-UX-01 à 11,
  validés fonctionnellement et visuellement par l’utilisateur.
- [ ] Analytics : prochaine fonctionnalité prévue ; développement non commencé.
- [ ] Predictive insights : demeure une fonctionnalité future.

Le statut de clôture est effectif après réussite de l’intégration `--ff-only`,
de la publication GitHub sans force-push et de la vérification de l’identité de
main local/distant en fin de mission. La branche `feature/al-01-alerts` et le
worktree ADMIN sont conservés. Aucun nouveau développement engagé.

Candidat DEV final validé : `main-RUX4IK2Y.js`, SHA-256
`95cc37dafaf5cd099b8c2cebce5f27073ccaf0151bbe0692b3d08fe4de0f1c02`. Contrôle léger de consolidation : bundle réellement
servi en HTTPS conforme, health/readiness locale et plateforme HTTP 200,
FastAPI PID **18148** inchangé. Aucun test, build, republication Angular,
redémarrage, migration, SQL ou écriture de données pendant la consolidation.

Campagnes distinctes : 35 backend, 2 PostgreSQL, 119 Angular initiale, 46 routage,
83 corrections AL-UX-01 à 10, 27 AL-UX-11. Aucune addition ni nouvelle exécution.
Réserves conservées : données synthétiques et absence de qualification
industrielle réelle ; pagination multipage ; qualification multi-comptes et
multi-entreprises non exhaustive ; responsive/accessibilité non exhaustifs,
dont retours à la ligne possibles des boutons Consulter aux très faibles largeurs ;
readiness Google désactivée HTTP 503 historique ; incident Windows 10054 ;
réserves antérieures documentées EM-01/R102/AUTH/ADMIN. La clôture AL-01 ne vaut
pas qualification commerciale ou de production complète.
[Validation et périmètre livrés](al-01-alerts.md). Les jalons plus bas conservent
l’historique ; la présente section définit l’état et la priorité actuels.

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


## AL-01 — correction de la 404 professionnelle

Le correctif de recette n°1 raccorde `/alerts` à PREPARATION_ROUTES sans contourner
le guard/RBAC. 46 tests Angular ciblés réussis, build du correctif réussi ; nouveau
candidat `main-NTZDT3CL.js`, republication vérifiée (88 assets conformes, health/
readiness HTTP 200), sans redémarrage FastAPI (PID 18148) ni migration.
Recette humaine à reprendre, aucune clôture ni consolidation.
[Dossier du correctif](al-01-routing-fix-01.md).

## AL-01 — Alerts MVP implémenté, recette humaine attendue

Projection P101 historique dédupliquée, liste/détail/indicateurs filtrés et
acquittement minimal séparé avec auteur/date serveur, idempotence et concurrence.
Réutilisation des permissions et modules existants, styles harmonisés sans refonte.
Migration additive `al_0001_acknowledgements` appliquée ; 35 tests backend isolés,
2 PostgreSQL isolés et 119 Angular réussis, campagnes séparées ; build local-auth
réussi. Publication DEV vérifiée : 88 assets conformes, `main-HBVMPD6B.js`,
PID 18148, health/readiness HTTP 200 ; données et ADMIN préservés.
[Dossier AL-01](al-01-alerts.md).
Recette visuelle/fonctionnelle exclusivement humaine ; aucune clôture ni intégration
main/GitHub avant validation et autorisation de consolidation. Analytics et
Predictive insights restent futurs, sans démarrage. Réserves historiques conservées.

## Livraison EM-01 et EM-01 FIX-01 — validation humaine finale acquise

- [x] Deux GET de surveillance agrégée, entreprise/permissions/isolation vérifiées,
  sans migration ni modification de P101/R102.
- [x] Liste française intégrée : contexte entreprise, KPI, filtres, pagination,
  mesures et signaux datés ; liens vers les modules existants.
- [x] Fiche en cinq onglets métier ; graphiques gradués et datés, infobulles,
  témoins regroupés par observation, preuves complètes, tableaux R102/Maintenance.
- [x] Tests historiques distincts : 41 backend EM-01, 117 Angular EM-01,
  130 Angular FIX-01 ; aucun cumul ni nouvelle exécution de consolidation.
- [x] Publication DEV FIX-01 autorisée et vérifiée : `main-MN4HK6OE.js`, SHA-256
  `f3a2c47318deab5a137851833dd0d39ec46513817ed076bb170475f1d3b058fd`, PID 6488.
- [x] Validation humaine fonctionnelle et UI/UX explicitement acquise le 12/12/2026.

Consolidation et publication GitHub autorisées, main par avance rapide sans force,
branche EM-01 et ADMIN conservés ; clôture officielle après identité local/distant
vérifiée. Aucun nouveau chantier ouvert. Equipment monitoring est désormais livré ;
Alerts, Analytics et Predictive insights restent des chantiers futurs, sans ordre
supplémentaire inventé. Les indications de non-livraison plus bas sont historiques.

Réserves ouvertes : pagination multipage, comparaison entre comptes DEV,
responsive/accessibilité exhaustifs, coupure de Consulter en largeur très réduite,
readiness Google 503, callbacks Windows 10054 et provenance synthétique. Toutes les
réserves antérieures à EM-01 restent conservées dans leurs rapports.
[EM-01](em-01-equipment-monitoring.md) · [FIX-01](em-01-fix-01-ui.md).

Règle permanente : Codex développe, teste de façon ciblée, construit, publie après
autorisation et consolide Git. L’utilisateur avec son mentor ChatGPT réalise
exclusivement la recette visuelle/fonctionnelle navigateur ; Computer Use seulement
sur demande explicite.

## Livraison finale R102.5 et FIX-01 — parcours principal validé

- [x] Évaluation explicite d’une intervention clôturée, preuves P101 conservées,
  quatre états observés et historique immuable ; aucun détecteur indépendant.
- [x] Activation DEV autorisée : migration `r102_0006_effectiveness`, ACL limitées
  aux nouveaux objets, preuves de sauvegarde et qualification ciblée conservées.
- [x] Recette humaine #8 : déclaré Résolu / observé Données insuffisantes,
  troisième évaluation, conservation et persistance des précédentes, timeline,
  badges/actions/sections, détail n°3 et consultation complète des preuves.
- [x] FIX-01 visible après rechargement ; bundle publié `main-BG6VJKIY.js`, PID
  FastAPI 19804 conservés. Hash du bundle actif après ce rechargement non relu
  en console, sans remettre en cause la visibilité fonctionnelle attestée.

Consolidation et publication GitHub autorisées sans force-push, main par avance
rapide, branche R102.5 et worktree ADMIN conservés. Clôture effective après
publication et vérification de l’identité des hashes local/distant. Aucun nouveau
build, test global, accès SQL ou changement DEV pendant cette consolidation.

Réserves : restauration non testée ; pas d’efficacité physique démontrée avec
les données synthétiques ; refus par compte actif de lecture seule non testé en
DEV (isolé couvert) ; consultation n°1/n°2, fermeture/focus, responsive/clavier
complets non attestés manuellement ; pas de nouvelle recette humaine #9 ; autres
réserves historiques conservées. [Bilan final](r102-5-effectiveness.md).

### Suite métier déjà inscrite, sans démarrage

Dans « Écrans métier restant à implémenter », **Equipment monitoring** est le
premier écran encore non livré, avant Alerts, Analytics et Predictive insights.
La roadmap ne définit pas de R102.6 ni d’ordre prioritaire formel supplémentaire.
La disponibilité/provenance/qualité des mesures et la qualification industrielle
P101 restent des prérequis transversaux. Aucun chantier suivant n’est ouvert
par la clôture R102.5. Les sections ci-dessous conservent l’historique.

## R102.5 FIX-01 — frontend publié, recette humaine attendue

Consultation explicite par entrée de timeline, détail ouvrable/refermable avec
preuves et focus, badges Maintenance harmonisés et actions primaire/secondaire.
47 tests Angular ciblés réussis, un seul build publié `main-BG6VJKIY.js`, 76 assets
HTTPS vérifiés. Backend PID 19804 conservé, aucun accès direct à PostgreSQL,
migration, permission ou évaluation modifiée. Validation initiale humaine #8
acquise (déclaré/observé, troisième évaluation, conservation/tri) ; nouveau rendu
FIX-01 et responsive graphique à valider. Aucun commit, merge ou push.
[Dossier FIX-01 et recette](r102-5-fix-01-ui.md).

## R102.5 activé en DEV — recette humaine attendue, 9 décembre 2026

Évaluation explicite de l’efficacité depuis la fiche Maintenance clôturée,
réutilisant P101 sans changer ses règles. Branche `codex/r102-5-effectiveness`,
base propre `d98ec4032a3bd88721cdc51913c64af7ff1b6607` ; aucun autre chantier ouvert.
Historique append-only, preuves figées, comparaison déclaré/observé et fenêtres
configurables activés après autorisation explicite. Sauvegarde PostgreSQL vérifiée,
migration `r102_0006_effectiveness` appliquée ; ACL uniquement sur les nouveaux
objets. FastAPI PID 19804, bundle `main-R4WRELS5.js`, 76 ressources HTTPS conformes.
Trois évaluations `INSUFFICIENT_DATA` conservées sur #8/#9 ; données historiques,
permissions et worktree ADMIN préservés. Aucun commit, merge ou push.
**Recette fonctionnelle et visuelle humaine en attente du retour utilisateur.**
Le fournisseur DEV synthétique ne peut établir une efficacité physique :
abstention explicite tant que les preuves physiques sont indisponibles.
Voir [architecture, qualification et opérations proposées](r102-5-effectiveness.md).

## Livraison finale — R102.4-B, 9 décembre 2026

Cycle d'exécution/clôture, affectation éligible, audit immuable et concurrence
qualifiés ; recettes humaines #8/#9 completed. Harmonisation Maintenance terminée,
Actualiser/dates/badges/tri/fiche #9/historique/provenance validés humainement le
09/12. #8 après le dernier fix et responsive complet restent non qualifiés
visuellement. Clôture à publication main et hashes local/distant identiques ;
[rapport final et réserves](r102-4-b-execution.md). Aucun nouveau chantier ouvert.

### Historique R102.4-A et préparation R102.4-B


## Livraison actuelle — R102.4-A

- [x] Création explicite d'une intervention `planned` depuis `ACTION_REQUIRED`.
- [x] Réutilisation MaintenanceRecord, lien/audit immuables, isolation entreprise,
  contrôle des droits/version, déduplication et concurrence PostgreSQL réelle.
- [x] Migration `r102_0004_intervention` qualifiée et active dans DEV existant.
- [x] Parcours Angular/Nebular, formulaire et confirmation, origine Maintenance en
  lecture seule et navigation bidirectionnelle.
- [x] Recette humaine : #8 liée à #4 et #9 créée depuis #1900004102 le 08/12/2026 ;
  principales améliorations UI/UX validées visuellement.
- [x] Preuves et provenance structurées, JSON technique conservé, historique
  responsive et message de suivi corrigé, couverts par les contrôles finaux automatisés.

La consolidation et la publication main sont autorisées. Les résultats 99/342/39
Angular, 16 backend ciblés et 15 contrôles PostgreSQL restent séparés, sans addition
inter-suites. Les 76 ressources du build final sont vérifiées en HTTPS.
La dernière inspection visuelle des corrections finales n'est pas déclarée faite.
Voir [statut actuel](project-status.md) et [rapport détaillé](r102-4-a-intervention.md).

**R102.4-B est activé techniquement sur codex/r102-4-b, sans commit** :
migration r102_0005_execution, correctif d'éligibilité postgresql/b2b, qualification
SQL et HTTP concurrente, backend désormais PID 11040 et bundle UI final main-IV5NHQKY.js publié après
un build unique. Recettes humaines #8/#9 completed/RESOLVED, deux événements
chacune ; nouvelle harmonisation Maintenance publiée, validation visuelle finale
attendue. Tri serveur corrigé avant pagination ; aucun changement de données. Voir [rapport](r102-4-b-execution.md). Aucune ouverture de chantier pour
les limites : restauration réelle non testée, admission synthétique du harnais,
fixtures de qualification immuables conservées, 12 attentes de routage préexistantes,
13 tests SQLite bloqués, révocation Schannel, simplification du démarrage/arrêt DEV.
Les sections ci-dessous retracent les livraisons historiques et leurs réserves.

AUTH-B2B-RUNTIME-1 : les raccordements backend OIDC/session et les dépendances
d'autorisation des routes prioritaires sont implémentés. Prochaine validation,
distinctement autorisée : schéma/rôle/destination B2B, client Google et callback
HTTPS enregistrés, liens et grants explicites, puis session réelle et refus
interentreprises. Ne pas activer P101 sans provenance source vérifiée ni lancer le
POST recommandations pour simplement vérifier l'authentification. Aucun changement
Angular, migration ou privilège automatique dans ce lot.
Les dépendances PyJWT 2.15.1 et cryptography 50.0.2 sont présentes dans
`backend/.venv` ; le runtime reste codé mais non activé en DEV et aucune
authentification Google réelle n'est validée.

P101-INTEGRATION-1 : raccordement v1 sans persistance codé, route HTTP montée
sous garde, sans analyse réelle activée. Prochaine étape obligatoire : qualifier les fournisseurs
serveur de session et de provenance, puis le périmètre sur le runtime existant.
Les routes predictions/recommendations/p101-analysis exigent une session : 401
sans session valide, 403 pour une session authentifiée sans permission/périmètre,
503 si runtime ou autorité indisponible. Le POST recommandations exige les deux
permissions predictions:read et maintenance:write dans la même entreprise.
health-score/rul restent fermés avec 503. L'analyse P101 réelle demeure bloquée
par la provenance manquante, même après authentification/autorisation. Raccorder
Angular et les recommandations seulement après ces contrôles; ne pas réutiliser
les fixtures UI47 comme mesures physiques. Aucun writer ou droit SQL activé.

## P101-MÉTIER-1

Implémenté hors ligne : diagnostic opérateur privé sur mesures existantes via le
loader P101 et `evaluate_snapshot`, avec transaction READ ONLY REPEATABLE READ.
La validation PostgreSQL DEV réelle reste à autoriser; l'intégration Angular et
la persistance ne sont pas disponibles.

## P101-REAL-UI-1 — parcours Prédictions

Préparé : distinction simulation/résultat réel dans les contrats TypeScript,
états futurs chargement/succès/données insuffisantes/autorisation/erreur, encart
visible d’analyse réelle indisponible avec action désactivée. Simulation existante
conservée ; aucune nouvelle simulation ni écriture. Restent l’API sécurisée,
la qualification PostgreSQL et une intégration séparément autorisée avant toute
activation. Recette visuelle humaine sur `/predictions` attendue.

## P101 REAL-1 - première campagne sous approbation explicite

Préparé hors ligne : extension RW du canal TLS INFRA-3, paramètres liés et JSON,
entrée gardée au noyau existant, rôle P101 séparé et registre dédié. FIX1 laisse
l'exécution réelle fermée faute de provenance Docker authentifiée distincte de la
readiness signée. Le contrôle de vacuité refuse maintenant toute RLS/politique,
vérifie le catalogue sous verrou et exige un rôle sans SUPERUSER/BYPASSRLS.
Ces changements sont testés hors ligne seulement ; aucune preuve PostgreSQL réelle.

Restent à fournir et qualifier : collecteur Docker authentifié avec provenance liée
à la campagne/ressources/observations, image/lock/wheels Linux reproductibles, RepoDigest
PG et version effective, ressources neuves, non-chevauchement des routes (sous-réseau
candidat non approuvé), registre durable, baseline catalogue, certificats et clés
administrés, signatures humaines. Aucune opération réelle dans ce lot ; la
visibilité Angular DEV reste ultérieure. [REAL-1](../tests/p101_postgres_qualification/REAL-1.md).

### P101 EXEC-2 — livraison historique

Implémenté hors ligne : backend SQL réutilisant le noyau EXEC-1, transactions
explicites, SQL figé des 14 révisions, insertion/relecture de fixtures et paire
P101, contrôle d'indépendance physique/PID et absence de retry après COMMIT incertain.
Les résultats des doubles ne constituent aucune qualification PostgreSQL.

Restent bloquants : certificat DER obtenu depuis le canal writer lui-même
(API psycopg 3.3.4 insuffisante), baseline catalogue/privilèges indépendante,
registre anti-rejeu qualifié, inventaire isolé frais et autorisation humaine,
artefacts de runner reproductibles. run_live reste interdit. La première opération
réelle et sa visibilité Angular DEV restent des étapes ultérieures séparément
autorisées. Détails : [EXEC-2](../tests/p101_postgres_qualification/EXEC-2.md).

## Phase 1 - Core Platform

[x] Database
[x] Company
[x] Site
[x] Equipment
[x] Sensor
[x] Measurement
[x] MaintenanceRecord
[x] Dashboard

## Phase 2 - Predictive Intelligence

[x] Anomaly Detection
[x] Failure Risk Model
[x] Health Score
[x] Predictions Persistence
[x] Remaining Useful Life
[x] Predictive Maintenance Recommendations

## Phase 3 - Frontend

### Fondation terminée et fusionnée dans main

- [x] UI 1.1 - Audit et architecture frontend
- [x] UI 1.2 - Initialisation Angular standalone
- [x] UI 1.3 - Thème global et Shell
- [x] UI 1.4 - Sidebar et navigation centralisée
- [x] UI 1.5 - Header global et finitions visuelles
- [x] UI 1.6 - Routing, 404, accessibilité et consolidation des tests

### UI 1.7 - Composants partagés terminés et commités

- [x] UI 1.7.0 - Synchronisation documentaire validée
- [x] UI 1.7.1 - Conception et contrats validés
- [x] UI 1.7.2 - PageHeader
- [x] UI 1.7.3 - LoadingState
- [x] UI 1.7.4 - EmptyState
- [x] UI 1.7.5 - ErrorState
- [x] UI 1.7.6 - Validation globale et visuelle ; démonstration retirée

Les quatre composants sont implémentés sous `shared/components/` et commités
dans `e3a2a2c`. Ils restent autonomes et sont désormais intégrés au Dashboard V1 ;
Companies, Sites, Équipements, Sensors, Measurements et Maintenance les réutilisent
également ; Prédictions les réutilise désormais, Recommandations reste un placeholder.

### UI 1.8 - Responsive et accessibilité terminés et fusionnés

- [x] UI 1.8.1 - Audit responsive global
- [x] UI 1.8.2 - Corrections responsive ciblées, validées et livrées dans `12a18c3`
- [x] UI 1.8.3 - Validation approfondie, avec zoom réel 100/200/400 % confirmé par l'utilisateur
- [x] UI 1.8.4 - Documentation et validation finale terminées ; commit `12a18c3`, fusion `acd872b`

La validation historique du socle comprend 116 tests Angular, 5 tests du correctif Sass
et un build production réussi. Le lecteur d'écran réel reste non testé.
L'avertissement de bundle (504,68 ko pour un budget de 500 ko) reste explicite,
sans relèvement de seuil.

### UI 2 - Dashboard frontend V1 et intégration API clôturés

- [x] UI 2.1 - Audit du contrat réel et conception frontend validés
- [x] UI 2.1.1 - Synchronisation documentaire Dashboard V1 validée et commitée
- [x] UI 2.2 - DTO TypeScript, accès HTTP Dashboard et proxy développement
- [x] UI 2.3 - Références paginées et filtres accessibles
- [x] UI 2.4 - Façade locale, page lazy et états UI
- [x] UI 2.4.1 - Diagnostic de croissance du bundle ; lazy loading confirmé
- [x] UI 2.5 - Synthèse, équipements et capteurs (`b666d7d`)
- [x] UI 2.6 - Mesures et maintenance (`2a6116d`)
- [x] UI 2.7 - Validation intégrée terminée, avec limites réelles/simulées explicites
- [x] UI 2.7.1 - Formulation neutre de couverture (`956a0b4`), 220 tests Angular
- [x] UI 2.8 - Documentation et validation finale terminées (`9ce0cac`)
- [x] Fusion de `feature/frontend-dashboard` dans `main` (`f3f6f2c`)
- [x] Publication sur GitHub du code sur `main`, référence `23e28e5`
- [x] Nettoyage typographique : 90 tirets cadratins remplacés dans 24 fichiers (`23e28e5`)

La conception D014/DASH-01 à DASH-06 est implémentée. Les cinq sections livrées
sont synthèse, équipements, capteurs, mesures et maintenance ; les prédictions
ML et l'affichage monétaire sont exclus de V1. Le backend local sur le port
8000 est consommé via le proxy Angular de développement ; le reverse proxy
de production reste à configurer. UI 2.8 a uniquement modifié la documentation ;
la publication sur GitHub ne constitue pas un déploiement de production.

#### Découpage validé et critères de livraison

Les chemins ci-dessous sont relatifs à `frontend/`. UI 2.2 à UI 2.6 sont
implémentées ; UI 2.7 a validé ces critères avec la distinction réel/simulé
décrite dans project-status.md. UI 2.8 a finalisé les documents et relancé les contrôles.

| Étape | Fichiers / périmètre | Critères validés ou contrôle final |
| --- | --- | --- |
| UI 2.2 | `src/app/features/dashboard/models/`, `data-access/dashboard-api.service.ts`, `src/app/core/http/api-config.ts`, `src/app/app.config.ts`, `proxy.conf.json` et angular.json | DTO conformes aux schémas et nullabilité ; GET sur `/api/v1/dashboard` ; paramètres obligatoires exacts, facultatifs omis ; `equipment_id` seul conservé ; dates avec fuseau ; erreurs HTTP 400/404/422/500 testées avec le contrôleur HTTP Angular ; proxy développement vers `127.0.0.1:8000` sans modification backend. Aucun KPI recalculé. |
| UI 2.3 | `src/app/core/api/reference-data-api.service.ts`, modèles de pagination/références, `features/dashboard/components/dashboard-filters/` | Pagination multipage simulée et paramètre search du service testé (aucun champ de recherche UI) ; cascade des sélecteurs, changement d'entreprise efface site/équipement, changement de site efface équipement ; sept jours glissants UTC à horloge contrôlée, bornes fixes après application ; dates invalides, fin exclusive et requête interdite tant que les filtres obligatoires manquent ; labels et clavier. |
| UI 2.4 | `features/dashboard/dashboard.facade.ts`, `pages/dashboard/`, adaptation de `src/app/app.routes.ts` | Une requête par application/actualisation, annulation des réponses obsolètes, invitation initiale, loading/empty/error/success, relance manuelle ; page lazy, titre Router conservé, un seul h1 et PageHeader ; skip link/focus du Shell préservés. |
| UI 2.5 | `features/dashboard/components/dashboard-kpi-card/`, `equipment-summary/`, `sensor-summary/` | Rendu des effectifs et ratios renvoyés, zéro distinct de null, catégories inconnues conservées ; libellés « État actuel » et « Sur la période » justes ; aucune santé ou prédiction inventée ; rendu responsive. |
| UI 2.6 | `features/dashboard/components/measurement-summary/`, `maintenance-summary/` | Bornes UTC, jours partiels et zéros quotidiens ; dernières mesures hors période ou absentes ; maintenance ouverte/current et terminée/période distinctes ; couvertures partielles, zéro/null, dates manquantes ; aucun coût monétaire affiché faute de devise. |
| UI 2.7 | Audit et suites existantes, validation navigateur ; UI 2.7.1 a corrigé uniquement la formulation de couverture | PETROSEN et GET backend réels ; erreurs UI/réseau/serveur et absence de doublons HTTP simulées ; six largeurs CSS, clavier, menu mobile, focus, console et bundle contrôlés. Zoom réel Dashboard 100/200/400 % validé manuellement par l'utilisateur, confirmé en UI 2.8. Aucune mesure de charge à grande échelle ; lecteur d'écran réel non testé. |
| UI 2.8 | Documents de statut, architecture, UI et décisions si nécessaire | Documentation conforme au code livré et au contrat inchangé ; bilan des tests, tailles, avertissements et limites validé et commité dans `9ce0cac`, puis fusionné dans `main`. |

À chaque étape d'implémentation : `npm run build`, `npm test -- --watch=false`,
`npm ls --all`, `npm audit` et contrôles Sass pertinents. Préserver les tests
existants sans duplication, les budgets, les dépendances et le backend.
Le bundle historique du socle est 504,68 ko. À la clôture UI 2.8, Dashboard était à
565,38 ko initial pour un budget warning de 500 ko ; référence différée UI 2.6
52,00 ko, 51,98 ko après UI 2.7.1. Angular Forms partagé avec Nebular explique
l'essentiel de la hausse UI 2.4 ; aucun seuil relevé. Mesurer initial et différé
séparément, sans dépendre des noms hashés. 220 tests Angular et 5 tests du
correctif Sass réussis ; bilan final UI 2.8 dans project-status.md.

UI 2.7 a confronté PETROSEN réel à FastAPI et vérifié la fin exclusive,
les relevés hors période, le clavier et six largeurs CSS. Les états UI error/retry,
empty, courses de requêtes, pagination multipage et couvertures partielles sont
simulés. Zoom réel du socle 100/200/400 % confirmé historiquement par l'utilisateur ;
zoom réel Dashboard **100/200/400 % validé manuellement par l'utilisateur**,
confirmation reçue en UI 2.8, distincte des essais du navigateur intégré.
Lecteur d'écran réel non testé. Autorisation multi-entreprises non démontrée :
pas de déclaration de préparation à la production SaaS multi-tenant.

### UI 3 - Companies MVP terminé, fusionné et publié

- [x] UI 3.1 - Conception fonctionnelle et technique validée (`d6d31ec`)
- [x] UI 3.2 - DTO et service HTTP Companies (`07d2bc3`)
- [x] UI 3.3 - Liste, recherche serveur et pagination (`84f7f18`)
- [x] UI 3.4 - Détail entreprise (`a1e332e`)
- [x] UI 3.5 - Création avec formulaire partagé (`d8e6c48`)
- [x] UI 3.6 - Modification par PATCH différentiel (`ab99551`)
- [x] UI 3.6.1 - Notifications Nebular après création/modification (incluses dans `ab99551`)
- [x] UI 3.7 - Validation intégrée, lectures FastAPI réelles et écritures simulées
- [x] UI 3.7.1 - Diagnostic de stabilité validé, rapport commité (`ac2dc3a`)
- [x] UI 3.8 - Documentation finale terminée (`a495f90`)
- [x] Fusion de `feature/frontend-companies` dans `main` (`537822c`), code publié
- [x] Formatage des dates Dashboard et Companies, filtres simples et précision avancée (`9c183e0`)
- [x] Publication de la finition des dates dans `main`, référence `2c49c4f`

État contrôlé le 16 octobre 2026 : branche `main`, HEAD publié `2c49c4f`,
synchronisé avec `origin/main`, dépôt propre avant synchronisation documentaire.
La conception d'origine est conservée
dans [etape-ui-3.1-companies.md](etape-ui-3.1-companies.md), avec renvoi vers
l'implémentation actuelle. Le [bilan Companies](project-status.md#companies-mvp---validation-historique-ui-37)
distingue les observations réelles des simulations : liste/détail/recherche
FastAPI réels ; POST/PATCH, erreurs d'écriture et pagination multipage simulés.
Le responsive des quatre parcours a été contrôlé aux six largeurs CSS prévues ;
zoom Companies 200/400 % non validé, lecteur d'écran réel non testé.

[UI 3.7.1](ui-3.7.1-test-stability.md) : trois suites complètes séquentielles
à 348/348, 31 fichiers, et six tests 404 réussis dans neuf lancements. Le défaut
initial « neuf liens attendus, zéro reçu » reste non reproduit. Des timeouts
Sidebar/Shell sous concurrence sont observés ; aucun correctif de synchronisation
spéculatif n'est appliqué. Exécuter les validations de livraison séquentiellement.
Build production, cinq tests Sass et contrôles des breakpoints/thème réussis
historiquement ; aucune suite applicative relancée dans UI 3.8 documentaire.

Validation finale après finition des dates : **386 tests Angular réussis**,
build production réussi et `npm audit` sans vulnérabilité signalée. Ces résultats
de livraison ne sont pas de nouvelles exécutions documentaires. Voir les rapports
[dates Dashboard et Companies](frontend-datetime-display.md) et
[précision des filtres](dashboard-date-precision.md). Le mode simple saisit les
minutes ; le mode avancé conserve secondes et millisecondes, avec confirmation
explicite en cas de conversion vers la minute. Les bornes UTC sont préservées.

Dette historique Companies : 601,51 ko initial pour un budget de 500 ko, dont +32,48 ko après
intégration de NbToastrService ; dépassement 101,51 ko, seuils inchangés.
Liste/détail/formulaire Companies restent différés. DELETE est exclu du MVP à
cause de la cascade. L'autorisation multi-entreprises reste non démontrée ;
le module n'est pas prêt pour une production SaaS multi-tenant. Les écritures
réelles POST/PATCH restent non testées de bout en bout.

### UI 4 - Sites industriels intégrés dans main

- [x] UI 4.1 - Analyse et conception fonctionnelle validées, [rapport](etape-ui-4.1-sites.md), commit `1630ebc`
- [x] UI 4.2 - DTO et intégration HTTP validés, [bilan](ui-4.2-sites-data-access.md), commit `cd2389d`
- [x] UI 4.3 / UI 4.3.1 - Liste, recherche, pagination et finitions UX livrées, [bilan](ui-4.3-sites-list.md), commit `43f72f8`
- [x] UI 4.4 et finitions UI 4.4.1 à UI 4.4.3 - Détail et libellés métier, [bilan](ui-4.4-site-detail.md), commit `491cb24`
- [x] UI 4.5 et finitions - Création Site commitée dans `e8702b0`, [bilan historique simulé](ui-4.5-site-create.md), complété par UI 4.7.4 réelle
- [x] UI 4.6 - Modification Site, commit `60619a1`, [bilan](ui-4.6-site-edit.md), sans transfert d'entreprise
- [x] UI 4.6.2 - Code métier et simulateur HTTP isolé, commit `9833d71`, [bilan](ui-4.6.2-site-code-simulation.md)
- [x] UI 4.7.2 - Environnement isolé validé, [bilan historique](ui-4.7.2-integration-environment.md)
- [x] UI 4.7.2.1 - Environnement permanent `industrial_predict_dev` validé, [bilan](ui-4.7.2.1-development-environment.md)
- [x] UI 4.7.3 - Jeu industriel fictif et seed idempotent validés, [bilan](ui-4.7.3-development-data.md)
- [x] UI 4.7.4 - POST/PATCH réels et persistance PostgreSQL, [preuves](ui-4.7.4-real-sites-crud.md), rapport enregistré dans `b3d0352`
- [x] UI 4.7.5 - Clôture documentée avec réserve navigateur, tests complétés, [bilan](ui-4.7.5-sites-closure.md), commit `b3d0352`
- [x] UI 4.8 - Documentation de [livraison Sites](ui-4.8-sites-delivery.md) commitée dans `667fe5b`
- [x] Fusion fast-forward locale de `feature/frontend-sites` vers `main` à `667fe5b`

Le [statut Sites](project-status.md#sites-mvp---livraison-préparée-ui-48) centralise
les fonctionnalités, les résultats de référence et les limites : 583 tests Angular,
build réussi, intégration DEV réelle, réserve d'abandon, budget dépassé et sécurité
à industrialiser. Aucun test ou build relancé pour UI 4.8 documentaire.

### UI 5 - Équipements industriels intégrés dans main

- [x] UI 5.1 - [Conception et EQ-01 à EQ-07 approuvés](etape-ui-5.1-equipments.md), `f797c54`
- [x] UI 5.2 - [Modèles et intégration API](ui-5.2-equipments-data-access.md), `ff3fed3`
- [x] UI 5.3 / UI 5.3.1 - [Liste, filtres et UX](ui-5.3-equipments-list.md), `c8af423`
- [x] UI 5.4 / UI 5.4.1 - [Détail et navigation Site](ui-5.4-equipment-detail.md), `37992ff`
- [x] UI 5.5 - [Création et formulaire partagé](ui-5.5-equipment-create.md), `a874b4e`
- [x] [Harmonisation des boutons](ui-buttons-harmonization.md), `70d2a0f`
- [x] UI 5.6 / UI 5.6.1 - [Modification différentielle et suivi](ui-5.6-equipment-edit.md), `b4ffa06`
- [x] UI 5.7 - [Intégration PostgreSQL réelle](ui-5.7-equipments-integration.md), `39e2f0d`
- [x] UI 5.8 - [Documentation de livraison](ui-5.8-equipments-delivery.md), `a76e49c`
- [x] Équipements intégré dans `main`, référence locale `a76e49c`

Référence historique conservée : 864 tests Angular / 49 fichiers, build réussi,
initial 604,81 ko pour 500 ko. POST 201/PATCH 200 et persistance réels en UI 5.7 ;
erreurs d'écriture 409/422 et double soumission simulées, dialogue natif réservé.
Le [statut Équipements](project-status.md#équipements-mvp---livraison-préparée-ui-58)
centralise le périmètre, les limites et les dettes. Aucun test/build relancé ici.
Ces résultats Équipements restent historiques. La gestion Sensors est désormais
implémentée ci-dessous ; les agrégats Dashboard et le ML backend ne constituent
pas les écrans Measurements en lecture seule décrits ci-dessous, ni les modules
de consultation Maintenance et Prédictions livrés ultérieurement.

### UI 6 - Sensors MVP intégré dans main

- [x] UI 6.1 - [Conception SEN-01 à SEN-10 validée](etape-ui-6.1-sensors.md) et B-SEN-01 corrigé, `4defbe9`
- [x] UI 6.2 - [Modèles et accès API](ui-6.2-sensors-data-access.md), `9efa8fa`
- [x] UI 6.3 - [Liste, sélection, recherche et filtres](ui-6.3-sensors-list.md), `b5d74e5`
- [x] UI 6.4 - [Détail et navigation](ui-6.4-sensor-detail.md), `e9cdf7f`
- [x] UI 6.5 - [Création et formulaire partagé](ui-6.5-sensor-create.md), `012cfd2`
- [x] UI 6.6 - [Édition différentielle](ui-6.6-sensor-edit.md), `576314d`
- [x] UI 6.7 / UI 6.7.2 - [Intégration réelle et navigation Equipment](ui-6.7-sensors-integration.md), `a317e22`
- [x] UI 6.8 - [Documentation et checklist Sensors](ui-6.8-sensors-delivery.md), `20293a4`
- [x] Sensors intégré dans la référence locale main `20293a4`

Références Sensors : 1 179 tests Angular, build production réussi, initial
605,24 kB ; POST 201/PATCH 200 et persistance SQL réels, 40 lignes finales et
39 lignes préexistantes préservées. Le [statut Sensors](project-status.md#sensors-mvp---livraison-préparée-ui-68)
centralise les limites : B-SEN-02/03, seed strict non conforme, sécurité, budget,
dialogue natif et couverture PostgreSQL incomplète. Aucun test/build relancé
en UI 6.8 documentaire ; ces rapports restent historiques.

### UI 7 - Measurements MVP lecture seule intégré dans main local

- [x] UI 7.1 - [Conception MES-01 à MES-12 validée](etape-ui-7.1-measurements.md), `19b64e2`
- [x] UI 7.2 - [Modèles stricts et API GET](ui-7.2-measurements-data-access.md), `4b34f67`
- [x] UI 7.3 / UI 7.3.1 - [Historique et contrôles UTC précis](ui-7.3-measurements-list.md), `bbd18d6`
- [x] UI 7.4 - [Fiche détail et retour contextuel](ui-7.4-measurement-detail.md), `7b1265a`
- [x] UI 7.5 / UI 7.5.1 / UI 7.5.2 - [Intégration DEV, navigation Sensor et actions harmonisées](ui-7.5-measurements-integration.md), `43d12fa`
- [x] UI 7.6 - [Documentation de livraison](ui-7.6-measurements-delivery.md), `15c956b`
- [x] Measurements et sa documentation intégrés dans main local à `15c956b`

Livré et intégré dans main local : quatre sélections explicites et
rattachements vérifiés, historique paginé, cinq qualités déclarées, calendrier/
heure/fraction UTC [début, fin), microsecondes et offsets conservés, détail et
unité actuelle non historique. Navigation Sensor -> Measurements et retours
contextuels, boutons Equipment/Sensor/Measurement harmonisés. Aucun POST,
PATCH ou DELETE frontend Measurements, graphique, polling ou donnée fictive.

Références historiques : 1 482 tests Angular, build production réussi,
initial 605,65 kB, GET réels et SQL concordants, 40 lignes préservées et
compteurs/empreintes des huit tables inchangés. Le [statut Measurements](project-status.md#measurements-mvp---livraison-préparée-ui-76)
centralise les réserves backend, seed, sécurité, dialogue natif, budget et
couverture PostgreSQL. Aucune validation relancée en UI 7.6 documentaire.

### UI 8 - Maintenance MVP de consultation, livraison préparée

- [x] UI 8.1 - [Conception MAIN-01 à MAIN-16](etape-ui-8.1-maintenance.md), `74a24e4`, déjà dans main local
- [x] UI 8.2 - [Modèles et GET](ui-8.2-maintenance-data-access.md), `740a947`
- [x] UI 8.3 / UI 8.3.1 / UI 8.3.2 - [Liste et filtres](ui-8.3-maintenance-list.md), `d74a3e6`
- [x] Finition UX Measurements - [Actions temporelles](ux-measurements-period-actions.md), `161bf88`
- [x] UI 8.4 / UI 8.4.1 - [Détail et titres cliquables](ui-8.4-maintenance-detail.md), `c66e7f3`
- [x] UI 8.5 - [Navigation Equipment et finitions](ui-8.5-maintenance-navigation.md), `b51d20e`
- [x] UI 8.6 - [Recette DEV en lecture seule](ui-8.6-maintenance-integration.md), `d71774c`
- [x] UI 8.7 - [Dossier de livraison](ui-8.7-maintenance-delivery.md), `2365259`
- [x] Maintenance intégré dans main, finition `024c740` incluse

Livré : trois choix explicites et références vérifiées, liste/historique paginé,
recherche, filtres et période created_at [début, fin), microsecondes/offsets,
détail des 18 champs, coût sans devise et dates naïves sans UTC supposé.
Equipment <-> Maintenance, titres cliquables, badges et retours harmonisés.
Aucun POST/PATCH/DELETE ni transition de statut frontend.
Références historiques : 741 tests ciblés, 1 899 tests Angular, build réussi,
606,00 kB, validation utilisateur 9/9. UI 8.6 : 36 GET indépendants dont 27 listes
SQL, 30 états Angular, trois dossiers, 40 lignes et empreintes huit tables/par
ligne préservées. Aucune validation relancée en UI 8.7.

Le [statut Maintenance](project-status.md#maintenance-mvp---livraison-préparée-ui-87)
centralise les limites. Écritures et transitions exigent un chantier distinct après
arbitrage métier et sécurisation backend. Aucune fonction IA n'est livrée par le
type predictive. Les références UI 8 ci-dessus restent historiques.

### UI 9 - Prédictions MVP de consultation, livraison préparée

- [x] UI 9.1 - [PRE-01 à PRE-16](etape-ui-9.1-predictions.md), `05545a8`, déjà dans main et origin/main locaux
- [x] UI 9.2 - [DTO et GET](ui-9.2-predictions-data-access.md), `f956c90`
- [x] UI 9.3 - [Liste et filtres](ui-9.3-predictions-list.md), `3600d8e`
- [x] UI 9.4 - [Scores et détails](ui-9.4-predictions-presentation.md), `da9f0e0`
- [x] UI 9.5 - [Routing et navigation Equipment](ui-9.5-predictions-navigation.md), `b92ab9e`
- [x] UI 9.6 - [Recette DEV partielle](ui-9.6-predictions-integration.md), `edb7b6c`
- [ ] UI 9.7 - [Livraison documentaire](ui-9.7-predictions-delivery.md) préparée, validation et commit attendus
- [ ] Fusion fast-forward et publication, sur autorisations distinctes

Consultation GET seule : sélection Entreprise -> Site -> Équipement vérifiée,
historique paginé, filtres type/niveau/alerte/période predicted_at inclusive
[début, fin], égalité, offsets et microsecondes préservés. Quatre types, scores
selon contrat/provenance, détails JSON locaux et retour pre_ avec pagination,
actions Voir/Retour exclusives. Aucun calcul ni alimentation automatique.
UI 9.5 : 642 ciblés, 2 376 tests/84 fichiers, build réussi, 606 501 octets,
8/8 visuels puis finition contextuelle approuvée (163 tests ciblés).
UI 9.6 : 33 HTTP indépendants conformes, 26 réponses 200 comparées au SQL,
navigation/état vide Angular, 8 tables/40 lignes et empreintes identiques,
0 prédiction et aucune écriture. Pas de capture XHR brute ; scores/JSON réels,
sélectivité et pagination multiligne non démontrés. B-PRE-01 à B-PRE-11,
sécurité absente, seed Sensor 1, budget 500 kB et réserves d'accessibilité/
navigateurs conservés. Pas de validation pour production SaaS.

### Intégration ML - préparation P101 hors ligne, exécution réelle à qualifier

Au 9 novembre 2026, INFRA-3 et RUNNER-1 servent de fondations à EXEC-1, implémenté
et testé hors ligne, en revue avant commit. La présence de services ML et d'une
page de consultation ne prouve toujours pas un pipeline opérationnel. L'objectif
est une prédiction P101 persistée dans PostgreSQL puis consultable dans Angular
DEV, sans date de livraison annoncée.

- [x] Transport de collecte TLS INFRA-3 préparé, sans qualification réseau réelle.
- [x] Plans RUNNER-1 et compilateur fermé EXEC-1 pour les 14 révisions reconnues.
- [x] Signatures Ed25519, anti-rejeu local et orchestration testés dans le périmètre simulé.
- [ ] Verrouillage des artefacts, base d'image et dépendances du runner.
- [ ] Autorité humaine opérationnelle, stockage anti-rejeu administré et inventaire frais.
- [ ] Backend TLS/SCRAM RW, catalogue/ACL complet et référence indépendante.
- [ ] Verrouillage des sources, insertion réelle atomique et relecture indépendante.
- [ ] Première campagne PostgreSQL isolée explicitement autorisée et qualifiée.
- [ ] Intégration métier/Angular DEV après autorisation distincte.

`run_live` reste interdit, le runner n'est pas qualifié sur PostgreSQL réel et
le writer métier reste désactivé. Aucun changement DEV, P101 historique, OIDC,
Angular ou API dans ce lot. Voir le [statut P101](project-status.md#p101---qualification-postgresql-isolée-exec-1)
et le [dossier EXEC-1](../tests/p101_postgres_qualification/EXEC-1.md).
Prérequis métier conservés avant une éventuelle intégration :

- Disponibilité des mesures industrielles.
- Provenance et qualité des datasets.
- Disponibilité des modèles et de leurs artefacts.
- Évaluation des performances.
- Orchestration et persistance des résultats.
- Traçabilité et version des modèles.
- Recette isolée et autorisée avant toute écriture.
- Sécurisation backend avant exposition à des clients.

### Écrans métier restant à implémenter

La présence de routes et de placeholders ne signifie pas que les fonctionnalités
ci-dessous sont livrées ou connectées aux APIs.

[x] Dashboard V1 livré, fusionné dans `main` et publié sur GitHub
[x] Equipment monitoring — EM-01 et FIX-01, validation humaine finale acquise le 12/12/2026 ; réserves conservées dans les rapports.
[x] Alerts — AL-01 livré, validé humainement et clôturé le 13/12/2026 ; réserves conservées.
[ ] Analytics
[ ] Predictive insights

## Phase 4 - Industrialisation

[ ] Authentication
[ ] RBAC
[ ] Multi-tenant security
[ ] Monitoring
[ ] Docker
[ ] CI/CD
[ ] Production deployment
