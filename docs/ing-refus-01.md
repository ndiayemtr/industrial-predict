# ING-REFUS-01 — Traçabilité des refus d’acquisition API et CSV

## Clôture officielle — ING-REFUS-01 et FIX-01

Matar NDIAYE valide définitivement ING-REFUS-01 et les treize corrections FIX-01
**sur les périmètres humainement testés**. Cette clôture remplace les attentes de
validation des sections de livraison ci-dessous dans cette seule portée.
La consolidation Git et la publication GitHub sont expressément autorisées.

Preuves humaines déclarées, sans nouvelle recette par Codex :

- Tableau, motifs courts et organisation des filtres validés ; réinitialisation fonctionnelle.
- Diagnostic détaillé structuré et libellés français validés.
- Persistance des refus après rechargement ; historique A/B isolé, **A = 1 refus, B = 2 refus**.
- **Import CSV par défaut pour l’administrateur B habilité**.
- **Import CSV entièrement masqué pour Lecture seule B**, Refus d’acquisition accessible à ce profil.
- Masquage de l’onglet interdit conservé après F5 ; menu Acquisition masqué pour Sans accès métier.

Le refus CSV pour `quality` manquante et la concordance de la référence de diagnostic
restent des preuves humaines initiales acquises. Ne sont **pas humainement vérifiés** :
refus API, refus de confirmation CSV, accès directs interentreprises, contenu du
sélecteur Source interentreprises et contenu déplié des informations techniques.
Aucune couverture humaine supplémentaire n’est déduite de la validation globale
ou des résultats automatisés, notamment pour les parcours clavier ou d’autres profils.

Preuves automatisées de livraison, conservées séparément et **non relancées** :

| Livraison | Résultats historiques |
| --- | --- |
| ING-REFUS-01 | **87 tests Python et 96 tests Angular** réussis |
| FIX-01 | **78 tests Angular ciblés** réussis |

Ces nombres ne sont pas additionnés en un total de tests distincts entre missions.
Les builds et contrôles techniques historiques ne sont pas des recettes humaines.

Consolidation en trois commits cohérents : backend/migration/tests/outillage,
frontend/FIX-01/tests, puis documentation/clôture. Intégration main exclusivement
`--ff-only`, publication sans force-push, branche `codex/ing-refus-01` conservée
localement et sur GitHub ; comparaison main local/origin/main/références GitHub.
Base de développement : `daa79c0b48d96d9be32e5bedcd995a1526093760`.

Commits de code consolidés :

- Backend, migration, outillage et tests : `05a6883a461b3d8c2d330763c23842d1ce0eb263`.
- Frontend, FIX-01 et tests : `a5aa0079f972dd97bb3a5d07a65d45ba94759024`.
- Documentation et clôture : le commit portant la présente section, tête finale
  de la branche ; le hash définitif et sa concordance distante sont communiqués
  dans le bilan de publication après intégration main et push réussis.


**DEV conservé** : bundle `main-A6TMULCF.js`, SHA-256
`d4e56f91bd9b859aded427475dd548a5906a29a84f62be9c82849b7824af10bd` ;
index `ac9b21c92e49ef2114821ed7f6b0078874bf0729cb72be2ac1717a663fbe0e28`.
Contrôle local des empreintes seulement pendant la consolidation : aucun nouveau
test, build, audit, redémarrage, déploiement ou appel PostgreSQL, même en lecture.
Les trois refus, huit comptes, 17 capteurs, 153 mesures, données métier et ADMIN
ne font l’objet d’aucune intervention ; les preuves de préservation des livraisons
restent conservées. Aucun nouveau contrôle SQL ou état de disponibilité n’est
revendiqué pour cette consolidation. Les écritures directes Measurements restent
interdites ; aucun nouveau droit, aucune purge automatique.

Toutes les réserves historiques restent intégralement maintenues : **X01–X09
PARTIELLE**, qualifications ML, politique de conservation des refus à valider,
limite de journalisation en cas de panne du stockage, M12/restauration,
qualifications industrielles et opérationnelles, Q-MVP-03/Phase 14,
sécurité/performance, pagination concurrente, accessibilité et budgets CSS.
Aucun GO global MVP, industriel ou commercial ne découle de cette clôture.

Prochaine mission prioritaire **proposée, à autoriser séparément** selon la roadmap :
**cadrage documentaire du premier pilote borné et plan de levée des réserves MVP**.
Inclure conservation des refus, restauration M12, interface/source réelle,
horloges/unités, volumes/reprise, responsabilités/habilitations et preuves attendues.
ING-01.3 reste conditionné aux besoins réels du pilote. Aucun cadrage ni développement
de cette prochaine mission n’est commencé pendant la consolidation.


## Recette humaine initiale et livraison du correctif — historique

Matar NDIAYE confirme le refus CSV de quality manquante, sa journalisation durable
avec référence concordante, F5, les filtres source/canal/motif/période, la lecture
seule, le masquage Sans accès métier et l’isolation de l’historique A/B (un refus
pour A, deux pour B). Aucune validation humaine ajoutée pour les accès directs,
les refus API, les refus de confirmation CSV ou le contenu du sélecteur Source
interentreprises. Les mentions de recette attendue ci-dessous sont historiques
sur les seuls scénarios confirmés. Le [correctif ING-REFUS-01-FIX-01](ing-refus-01-fix-01.md)
est publié en DEV (bundle `main-A6TMULCF.js`, sans redémarrage backend) et attend
sa validation définitive. Toutes les réserves sont conservées ; aucune
consolidation Git autorisée.


Livraison technique du 1er janvier 2027, soumise à la recette fonctionnelle et
visuelle de Matar NDIAYE avec son mentor ChatGPT. Développement autorisé sur
`codex/ing-refus-01`, référence main `daa79c0b48d96d9be32e5bedcd995a1526093760`.
Aucun commit, merge ou push. Aucun Computer Use, serveur de prévisualisation,
connecteur industriel, changement de compte ou octroi de permission métier.

## Développement

Le journal PostgreSQL `ingestion_refusals`, indépendant des lots admis, contient
une référence de corrélation, l’entreprise, la source vérifiée si disponible,
le canal (`REST_JSON`, `CSV_PREVIEW`, `CSV_CONFIRM`), la date serveur, le statut,
le motif et une projection bornée des diagnostics. Une tentative refusée est un
événement distinct ; son rejeu produit une nouvelle trace, sans transformer
l’idempotence des admissions. Les réussites et les rejeux réussis ne sont pas
ajoutés au journal des refus. Aucune reconstitution des refus historiques.

L’écriture du journal intervient dans une transaction indépendante, **après** la
sortie de la transaction d’acquisition et son rollback éventuel. Le moteur
ING-01.2 et l’adaptateur ING-01.1 restent inchangés. Mesures, reçus, lots et lignes
admis conservent leur atomicité et leur idempotence. Une erreur 5xx conserve la
qualification de résultat non confirmé ; l’interface invite à consulter les
reçus et n’affirme pas qu’aucune mesure a été admise dans ce cas.

Les aperçus CSV comportant des erreurs et renvoyés avec HTTP 200 sont enregistrés
comme refus métier 422. Leur réponse précise `refusal_recorded` et `refusal_id`
(sans prétendre à une persistance si l’écriture échoue). Les refus HTTP d’aperçu
et de confirmation sont également tracés dans le contexte autorisé. Les erreurs
de contrat API conservent uniquement les noms publics des champs et positions.
Les en-têtes manquants CSV sont limités aux cinq colonnes publiques du contrat.

GET `/api/v1/ingestion-management/refusals` fournit une pagination serveur
`page`/`page_size` (20 par défaut, maximum 100), tri date décroissante puis UUID.
Filtres : `source_id`, `start_time` inclus, `end_time` exclu, `channel`, `code`.
Dates avec fuseau obligatoires ; début strictement antérieur à la fin.
GET `/api/v1/ingestion-management/refusals/{id}` restitue le détail.
Aucun endpoint de suppression, de modification, d’export ou de purge.

L’onglet **Refus d’acquisition** est intégré à Acquisition, avec les filtres,
la pagination, le détail et les diagnostics métier français réutilisés du CSV.
Les filtres appliqués sont conservés pendant la pagination et l’actualisation ;
le changement d’entreprise efface le contexte et annule les réponses obsolètes.
Les sources supplémentaires se chargent par la pagination existante du sélecteur.
Les composants et tokens du design system existant sont réutilisés.

## Sécurité et conservation

- Lecture : permissions effectives existantes `companies:read`, `assets:read`,
  `measurements:read`, session valide et entreprise autorisée. Aucun droit déduit
  du seul rôle ; lecteurs autorisés sans actions d’écriture. Les guards Angular,
  le transport privé et les contrôles FastAPI restent actifs.
- Chaque requête SQL de consultation limite explicitement l’entreprise. Un UUID
  de refus ou de source appartenant à une autre entreprise donne 404 dans le
  contexte courant ; un contexte entreprise non autorisé donne 403.
- API : attribution uniquement après vérification du secret technique courant,
  même pour le diagnostic d’une source révoquée. Un UUID de source et un secret
  incorrect ne peuvent pas produire une trace attribuée à cette entreprise.
- CSV : session et permissions de gestion existantes revérifiées pour le journal.
  Une source étrangère n’est jamais conservée : source non identifiée dans le
  contexte autorisé. Les tentatives sans identité/contexte vérifié ne sont pas
  rattachées à une entreprise. Les contrôles purement locaux ne sont pas tracés.
- Aucun jeton, digest de session, mot de passe, nom/contenu/empreinte de fichier,
  payload JSON, valeur de mesure, en-tête arbitraire ou exception SQL brute dans
  le journal. Liste de codes/champs autorisés, 20 diagnostics maximum ; noms de
  champs et positions uniquement pour les erreurs de validation API.
- Migration additive `ing_0004_refusals`, FK composites entreprise/source et
  `RESTRICT`, contraintes et index. Application : SELECT/INSERT seulement sur
  la nouvelle table ; aucun droit RBAC de compte ajouté. Triggers refusant
  UPDATE/DELETE/TRUNCATE, y compris pour le propriétaire tant qu’ils sont actifs.
  Qualification des types PostgreSQL, clés, contraintes, index, propriétaire,
  droits et triggers avant livraison.
- `ING_REFUSAL_RETENTION_DAYS` : 90 jours par défaut, de 1 à 3650 ; configuration
  invalide refusée à la qualification. `retain_until` est une échéance indicative.
  **Aucune purge destructive automatique**, même après cette date. Toute politique
  de purge et son mécanisme demanderont une validation distincte ; aucun job créé.

Si le stockage ou l’autorité courante ne permet plus d’écrire le journal, aucun
succès d’admission n’est inventé et aucun retry n’est déclenché. Un avertissement
fixe `ING_REFUSAL_RECORD_UNAVAILABLE`, sans exception ni secret, est émis. Une
indisponibilité PostgreSQL peut empêcher la conservation du refus lui-même :
le journal applicatif ne constitue pas une garantie d’audit externe infaillible.
Les anciennes réponses HTTP d’erreur et leurs corrélations restent compatibles.

## Vérifications automatisées et publication

**Livraison technique publiée dans le DEV quotidien, recette humaine attendue.**
Ces contrôles techniques ne constituent aucune recette humaine.

| Contrôle ciblé | Résultat |
| --- | --- |
| Contrats API/CSV et transport existants | 73 tests Python réussis |
| Projection sûre, conservation, migration et panne du journal | 4 tests Python réussis |
| Parcours refus PostgreSQL isolés | 3 tests réussis |
| Régressions PostgreSQL nécessaires : reçus/rejeux, commit API, aperçu/admission/rejeu CSV, conflit tardif CSV | 5 tests réussis |
| Assemblage runtime local, activation explicite et refus des écritures | 2 tests Python réussis |
| Angular Acquisition, transport, CSV, diagnostics, journal et frontières de réponse | 96 tests réussis, 7 fichiers |
| Build final `local-auth` | Réussi, initial 817,47 ko, Acquisition différée 103,93 ko |
| Migration simulée annulée puis migration réelle | Qualifiées, révision `ing_0004_refusals` |
| Empreintes avant/après | 29 tables existantes strictement identiques |
| HTTPS réel, huit comptes existants | Connexion/restauration, permissions, isolation et refus Measurements conformes |
| Refus réels sans import métier | Deux aperçus CSV refusés, un par entreprise, persistés et relus |
| Ressources statiques publiées | 96 fichiers JavaScript/CSS contrôlés par HTTPS et SHA-256 |
| Disponibilité | Health, readiness locale et plateforme HTTP 200 |

**87 tests Python distincts** et **96 tests Angular** réussis sur les passages
ciblés. Les réexécutions ne sont pas additionnées comme de nouveaux tests.
Aucune campagne historique complète, aucun audit de dépendances ni qualification
ML relancé. Les avertissements de dépréciation Starlette/httpx et datetime UTC
restent présents. Syntaxe Python et `git diff --check` conformes.

Le premier contrôle HTTPS a détecté le blocage 404 du nouvel endpoint par la liste
de routes autorisées du runtime local. Cette intégration a été corrigée et les
deux tests d’assemblage couvrent désormais liste/détail, refus sans session,
permissions insuffisantes, activation explicite et interdiction POST. Le contrôle
HTTPS complet a ensuite réussi. Une correction de comparaison des types SQL
avec compilation PostgreSQL et une correction d’encodage d’édition ont également
été validées avant publication finale ; aucune réserve fonctionnelle n’est
considérée levée par ces corrections techniques.

DEV : `https://127.0.0.1:4443/connexion`, FastAPI **PID 20204**,
PostgreSQL resté actif/healthy. Deux redémarrages du seul backend pendant la
publication (initial puis correctif d’assemblage), aucune recréation de ressource.
Bundle **main-XXD6AT3H.js**, SHA-256
`c915d7f663bef6826438a4e693dc4dfc49bf925fe3f9031ec65dfe1c35b475f3`.
Anciens fichiers de bundle conservés ; aucun nettoyage destructif.

**17 capteurs et 153 mesures** préservés par empreintes, ainsi que les données
métier existantes, les huit comptes, leurs habilitations, les entreprises A/B et
les identités plateforme. Aucun changement du lanceur privé. Le worktree ADMIN
reste propre sur `d87acb28b7f3df7e790213236fdd9033e3584f2a`.
Les connexions techniques de vérification ont naturellement créé puis révoqué
leurs propres sessions ; aucune permission ni donnée métier n’a été modifiée.
Seules les deux nouvelles traces de refus sont ajoutées dans la nouvelle table.

Preuves locales hors Git, sans mot de passe ni jeton :
[rapport technique HTTPS](../frontend/dist/ing-refus-01/verification.json) et
[empreintes initiales](../frontend/dist/ing-refus-01/baseline.json).
Build temporaire de publication dans `frontend/dist/ing-refus-01-build`, sans
serveur ou prévisualisation indépendante. Index précédent sauvegardé hors Git.
Le profil de build `local-auth` ne certifie pas les budgets CSS du build combiné ;
leurs réserves historiques restent intégralement maintenues.

## Procédure de recette initiale — référence historique, sans nouvelle exécution

1. Se connecter au DEV quotidien à `https://127.0.0.1:4443/connexion` avec
   l’administrateur habilité A, ouvrir **Acquisition → Refus d’acquisition**.
   Vérifier la liste et le détail d’un refus CSV de contrôle déjà enregistré.
2. Dans **Import CSV**, sélectionner une source A et analyser un fichier UTF-8
   mal formé ou présentant une valeur non numérique. Constater le refus, puis
   retrouver son diagnostic et son canal **Aperçu CSV** dans le nouvel onglet.
   Aucun import ni nouvelle mesure n’est attendu pour cette tentative.
3. Filtrer par source, période UTC, canal et motif. Ouvrir le détail français ;
   vérifier ligne/champ, référence, date et échéance indicative. Si plusieurs
   pages existent, vérifier suivante/précédente et conservation des filtres.
4. Pour une confirmation expirée, analyser un fichier valide sans l’importer,
   attendre l’expiration indiquée, puis tenter la confirmation si l’interface
   la transmet effectivement au serveur. Contrôler **Confirmation CSV** dans le
   journal. Un blocage exclusivement local ne doit pas créer de trace serveur.
5. Avec un compte lecteur habilité, consulter liste et détail sans action
   d’écriture. Avec le compte sans accès, vérifier Acquisition entièrement masqué.
   Se connecter à B et vérifier que les refus A ne sont jamais visibles.
6. Recharger la page et vérifier la persistance des traces, la lisibilité et les
   parcours clavier. Signaler séparément les parcours réellement testés et les
   éventuelles limites visuelles ; ne pas déduire une recette des tests automatisés.

## Réserves maintenues

Toutes les réserves historiques restent ouvertes hors leur périmètre déjà clos :
**X01–X09 PARTIELLE**, acquisition globale PARTIELLE, Q-MVP-03/Phase 14,
qualifications ML/industrielles/opérationnelles, M12/restauration, sécurité et
performance opérationnelles, pagination concurrente à grande échelle,
accessibilité/lecteur d’écran/zooms non qualifiés, dettes Measurements et budgets
CSS du build combiné. Les écritures directes Measurements restent interdites
(`READ_ONLY_WORKSPACE`). Données DEV synthétiques, sans preuve d’acquisition
physique. Aucun GO global MVP commercial ou production.

La recette humaine initialement attendue est remplacée, sur les seuls scénarios
confirmés, par la clôture ci-dessus. Les scénarios non confirmés restent sans
preuve humaine. Aucune nouvelle qualification ML ni campagne historique complète
n’est déduite des vérifications ciblées.

## Fichiers modifiés ou ajoutés

- [backend/app/api/routes/ingestion.py](../backend/app/api/routes/ingestion.py)
- [backend/app/api/routes/ingestion_csv.py](../backend/app/api/routes/ingestion_csv.py)
- [backend/app/api/routes/ingestion_management.py](../backend/app/api/routes/ingestion_management.py)
- [backend/app/ingestion_activation.py](../backend/app/ingestion_activation.py)
- [backend/app/local_auth_runtime.py](../backend/app/local_auth_runtime.py)
- [backend/app/models/ingestion.py](../backend/app/models/ingestion.py)
- [backend/app/services/ingestion_management.py](../backend/app/services/ingestion_management.py)
- [backend/app/services/ingestion_refusals.py](../backend/app/services/ingestion_refusals.py)
- [backend/ingestion_migrations/versions/ing_0004_refusals.py](../backend/ingestion_migrations/versions/ing_0004_refusals.py)
- [docs/ing-refus-01.md](../docs/ing-refus-01.md)
- [docs/project-status.md](../docs/project-status.md)
- [docs/roadmap.md](../docs/roadmap.md)
- [frontend/src/app/features/auth/fastapi-professional-auth.service.ts](../frontend/src/app/features/auth/fastapi-professional-auth.service.ts)
- [frontend/src/app/features/ingestion/ingestion-api.service.ts](../frontend/src/app/features/ingestion/ingestion-api.service.ts)
- [frontend/src/app/features/ingestion/ingestion-diagnostics.ts](../frontend/src/app/features/ingestion/ingestion-diagnostics.ts)
- [frontend/src/app/features/ingestion/ingestion-refusals-api.spec.ts](../frontend/src/app/features/ingestion/ingestion-refusals-api.spec.ts)
- [frontend/src/app/features/ingestion/ingestion-refusals.component.ts](../frontend/src/app/features/ingestion/ingestion-refusals.component.ts)
- [frontend/src/app/features/ingestion/ingestion-refusals.scss](../frontend/src/app/features/ingestion/ingestion-refusals.scss)
- [frontend/src/app/features/ingestion/ingestion-refusals.spec.ts](../frontend/src/app/features/ingestion/ingestion-refusals.spec.ts)
- [frontend/src/app/features/ingestion/ingestion-transport.spec.ts](../frontend/src/app/features/ingestion/ingestion-transport.spec.ts)
- [frontend/src/app/features/ingestion/ingestion.component.html](../frontend/src/app/features/ingestion/ingestion.component.html)
- [frontend/src/app/features/ingestion/ingestion.component.ts](../frontend/src/app/features/ingestion/ingestion.component.ts)
- [frontend/src/app/features/ingestion/ingestion.spec.ts](../frontend/src/app/features/ingestion/ingestion.spec.ts)
- [infra/development/ingestion_migrate.py](../infra/development/ingestion_migrate.py)
- [infra/development/ingestion_refusal_delivery.py](../infra/development/ingestion_refusal_delivery.py)
- [tests/b2b_runtime/test_ingestion_assembly.py](../tests/b2b_runtime/test_ingestion_assembly.py)
- [tests/ingestion/test_refusals.py](../tests/ingestion/test_refusals.py)
- [tests/ingestion/test_refusals_postgres.py](../tests/ingestion/test_refusals_postgres.py)
