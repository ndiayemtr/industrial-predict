# CLEANUP-02 — Résultats du nettoyage autorisé

Date : **22 novembre 2026, UTC**. Référence relue avant toute action : `docs/cleanup-01-inventory.md` et autorisation humaine CLEANUP-02 jointe.

## 1. Résultat

- **Lot A : effectué et validé.** Suppression du fichier vide, de `.pytest_cache`, de `frontend/.angular` et des **42 seuls dossiers `__pycache__`** reconstitués à l'identique, hors environnements virtuels et dépendances.
- **Lot B : effectué et validé.** Suppression sans force et sans suppression de volume du seul conteneur OIDC approuvé, puis de son réseau dédié après contrôle d'absence de consommateur.
- Aucun source, test, migration, script, profil ou document préexistant supprimé/modifié.
- Aucun ancien build Angular supprimé. Les **331 fichiers des six builds**, dont les 65 du build local-auth actif, restent identiques octet pour octet.
- Aucune intervention SQL modificative, permission B2B, session ou utilisateur ; aucun redémarrage de service, changement Docker autre que les deux suppressions ciblées, commit ou push.
- Le seul fichier créé est **ce rapport**. Aucun script de nettoyage ou manifeste temporaire n'a été écrit dans le dépôt.
- **Arrêt après CLEANUP-02.** Aucun CLEANUP-03, nettoyage PostgreSQL ou chantier de consolidation Git lancé.

## 2. Préconditions et exécution du lot A

Branche et HEAD vérifiés avant exécution :

- `feature/auth-b2b-identity-access`
- `e90eb0aa242de52292e4bf1fa6bc78d07972e21a`

Le fichier `-Recurse` était ordinaire, non suivi, de 0 octet ; SHA-256 :
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

Les 42 chemins ont été reconstitués avec les critères de CLEANUP-01 et comparés à leur liste exacte. Tous les chemins ont été résolus en absolu sous `D:\projets\industrial-predict`, sans lien/jonction ni reparse point, hors `.venv`, `venv`, `env`, `node_modules`, `.git` et `dist`. Aucune cible n'était la racine du dépôt. Aucun fichier suivi ou non suivi fonctionnel n'était inclus dans les caches.

Le contenu a été contrôlé : bytecode `.pyc`/`.pyo` avec en-tête Python attendu ; fichiers standard de pytest ; fichiers sous le seul sous-arbre `frontend/.angular/cache`. Les nombres de fichiers et tailles ont été revérifiés immédiatement avant suppression.

Aucun processus pytest, Vitest, compilation Angular, TypeScript ou watch de test utilisant ces caches n'a été identifié. Le serveur Angular sur 4200 appartient à un autre projet et est resté intact. Les noyaux Jupyter n'ont pas été arrêtés. Le serveur 4443 est resté le **PID 33552**, parent **28324**, lancé avec `-B` et `--companies-update` ; il sert le répertoire `frontend/dist/industrial-predict-ui-local-auth/browser`, distinct des caches supprimés.

Les suppressions ont été effectuées avec les cmdlets natives PowerShell et `-LiteralPath`, uniquement sur le manifeste validé. Aucun effacement récursif global du dépôt ni passage à un autre shell pour supprimer.

### Liste exacte des chemins supprimés

Les nombres comprennent les contenus générés recensés sous chaque cible, sans double comptage entre cibles.

| Chemin relatif au dépôt | Type | Fichiers | Octets logiques | Suppression |
| --- | --- | ---: | ---: | --- |
| `-Recurse` | Fichier vide | 1 | 0 | Confirmée |
| `.pytest_cache` | Cache généré | 5 | 219792 | Confirmée |
| `frontend/.angular` | Cache généré | 55 | 11769927 | Confirmée |
| `backend/app/__pycache__` | Cache bytecode | 11 | 189634 | Confirmée |
| `backend/app/anomaly_detection/__pycache__` | Cache bytecode | 12 | 51019 | Confirmée |
| `backend/app/api/__pycache__` | Cache bytecode | 2 | 3794 | Confirmée |
| `backend/app/api/routes/__pycache__` | Cache bytecode | 14 | 87865 | Confirmée |
| `backend/app/core/__pycache__` | Cache bytecode | 18 | 125006 | Confirmée |
| `backend/app/data_pipeline/__pycache__` | Cache bytecode | 28 | 64956 | Confirmée |
| `backend/app/ml/__pycache__` | Cache bytecode | 16 | 32442 | Confirmée |
| `backend/app/ml/health_score/__pycache__` | Cache bytecode | 10 | 13492 | Confirmée |
| `backend/app/models/__pycache__` | Cache bytecode | 14 | 40666 | Confirmée |
| `backend/app/p101_dev/__pycache__` | Cache bytecode | 6 | 40314 | Confirmée |
| `backend/app/p101_persistence/__pycache__` | Cache bytecode | 3 | 19204 | Confirmée |
| `backend/app/repositories/__pycache__` | Cache bytecode | 10 | 77839 | Confirmée |
| `backend/app/schemas/__pycache__` | Cache bytecode | 16 | 36955 | Confirmée |
| `backend/app/services/__pycache__` | Cache bytecode | 21 | 150348 | Confirmée |
| `backend/auth_mvp_migrations/__pycache__` | Cache bytecode | 1 | 2592 | Confirmée |
| `backend/auth_mvp_migrations/versions/__pycache__` | Cache bytecode | 2 | 3923 | Confirmée |
| `backend/general_migrations/versions/__pycache__` | Cache bytecode | 5 | 28606 | Confirmée |
| `backend/migrations/__pycache__` | Cache bytecode | 1 | 2257 | Confirmée |
| `backend/migrations/versions/__pycache__` | Cache bytecode | 9 | 31340 | Confirmée |
| `infra/development/__pycache__` | Cache bytecode | 11 | 338259 | Confirmée |
| `tests/anomaly_detection/__pycache__` | Cache bytecode | 18 | 109298 | Confirmée |
| `tests/b2b_runtime/__pycache__` | Cache bytecode | 1 | 75239 | Confirmée |
| `tests/business_validation/__pycache__` | Cache bytecode | 3 | 48522 | Confirmée |
| `tests/core/__pycache__` | Cache bytecode | 14 | 648834 | Confirmée |
| `tests/dashboard/__pycache__` | Cache bytecode | 8 | 106557 | Confirmée |
| `tests/data_cleaning/__pycache__` | Cache bytecode | 3 | 70855 | Confirmée |
| `tests/data_pipeline/__pycache__` | Cache bytecode | 8 | 88015 | Confirmée |
| `tests/failure_risk/__pycache__` | Cache bytecode | 20 | 138804 | Confirmée |
| `tests/feature_engineering/__pycache__` | Cache bytecode | 18 | 92485 | Confirmée |
| `tests/health_score/__pycache__` | Cache bytecode | 16 | 85254 | Confirmée |
| `tests/p101_anomaly/__pycache__` | Cache bytecode | 1 | 81787 | Confirmée |
| `tests/p101_dev/__pycache__` | Cache bytecode | 2 | 159644 | Confirmée |
| `tests/p101_dev_orchestration/__pycache__` | Cache bytecode | 1 | 77468 | Confirmée |
| `tests/p101_dev_sql/__pycache__` | Cache bytecode | 1 | 102149 | Confirmée |
| `tests/p101_dev_writer/__pycache__` | Cache bytecode | 2 | 94710 | Confirmée |
| `tests/p101_integration/__pycache__` | Cache bytecode | 1 | 43311 | Confirmée |
| `tests/p101_operator_diagnostic/__pycache__` | Cache bytecode | 1 | 60697 | Confirmée |
| `tests/p101_v2_prototype/__pycache__` | Cache bytecode | 6 | 86555 | Confirmée |
| `tests/pagination_filters/__pycache__` | Cache bytecode | 3 | 42356 | Confirmée |
| `tests/predictions/__pycache__` | Cache bytecode | 12 | 99449 | Confirmée |
| `tests/recommendations/__pycache__` | Cache bytecode | 11 | 173646 | Confirmée |
| `tests/rul/__pycache__` | Cache bytecode | 13 | 154612 | Confirmée |

Total : **45 chemins racines de suppression** (44 répertoires et un fichier), **434 fichiers**, **15 970 477 octets logiques**, soit environ **15.23 Mio**. Ce total n'est pas une mesure de l'allocation physique libérée.

### Contrôles après lot A, avant autorisation de poursuivre vers B

- Les 45 chemins étaient absents.
- Les **1 050 fichiers fonctionnels préexistants suivis/non suivis**, hors fichier vide autorisé, avaient exactement les mêmes SHA-256.
- Tous les fichiers des six builds et le modèle `backend/artifacts/rul/rul_model.joblib` avaient les mêmes empreintes.
- Le statut Git correspondait exactement à l'état d'entrée, moins la seule ligne non suivie `-Recurse`.
- Les cinq fichiers ACT-5 étaient inchangés.
- `/health`, `/api/v1/auth/local/readiness` et `/connexion` répondaient HTTP 200, avec vérification TLS et sans connexion utilisateur.
- La page `/connexion` était exactement l'index local-auth attendu ; même PID 33552.

Ces contrôles ont tous réussi avant le début du lot B.

## 3. Lot B — identités vérifiées et ressources supprimées

Contexte local vérifié : **desktop-linux**, endpoint **npipe:////./pipe/dockerDesktopLinuxEngine**, serveur **docker-desktop**, Linux / Docker Desktop.

| Ressource supprimée | Nom exact | ID complet vérifié |
| --- | --- | --- |
| Conteneur | `oidc-tx-a62b2d3d2b104a008c01202610290001-postgres` | `00dc9dd7a2b2204a5017662cadfdc9c8ee9ec48b70fe75c56ef92362c641c03e` |
| Réseau | `oidc-tx-a62b2d3d2b104a008c01202610290001-net` | `bad3825904081e17d0c9dcf14ac7a88b3560cedaf60d8cb6c9912710b858b85e` |

Préconditions confirmées juste avant suppression :
- Conteneur à l'état **Created**, `StartedAt=0001-01-01T00:00:00Z`, jamais démarré.
- Un seul montage : tmpfs sur `/var/lib/postgresql/data`, sans source ni volume persistant.
- Image partagée attendue, aucun lien/volumes-from.
- Réseau approuvé sans endpoint actif ; aucune autre référence de conteneur à ce réseau.
- DEV UI47 distinct, actif et healthy, avec son seul réseau et volume protégés.
- Inventaire intégral identique au relevé avant lot A : identités, états, démarrages, montages, réseaux, volumes et image/tags.

Ordre exécuté :
1. `docker container rm` avec l'ID complet du seul conteneur approuvé, sans force et sans option de volume.
2. Inspection indépendante : conteneur absent et tous les autres éléments identiques ; réseau toujours vide et sans référence restante.
3. `docker network rm` avec l'ID complet du seul réseau approuvé.
4. Inspection finale : seule différence autorisée, disparition de ce conteneur et de ce réseau.

Aucun prune, arrêt, démarrage, retrait d'image, suppression de volume ou suppression de réseau supplémentaire.

### Conteneurs protégés après le lot B

| Conteneur | ID complet | État conservé | Comparaison avant/après |
| --- | --- | --- | --- |
| `industrial-predict-b2b-deploy-qual-4h3-20261114` | `3b9b223b8b9458345774f75663c822bf9ce74ca348d601ab4c3806c4f41a1cd4` | running | Identique |
| `industrial-predict-postgres` | `a9dbaf5f7b0995d095518fead7fa0adab62e68ffbf60f7e33b993ab1bc2cec22` | running / healthy | Identique |
| `industrial-predict-postgres-ui47` | `c7e41e0ec949e5a09ebee6126ddaa2710a441a927a97420d6a338b77e0536eda` | running / healthy | Identique |
| `industrial-predict-p101-local-demo-postgres` | `eec9a675f7fc11a6e53a7277b0f0d5ea4df52b97c92ed6fae2e46ce78497df5e` | exited | Identique |

Les quatre volumes sont conservés, avec les mêmes métadonnées :
- `industrial-predict-postgres-ui47-data`
- `industrial-predict_postgres_data`
- `industrial-predict-b2b-deploy-qual-4h3-20261114-data`
- `industrial-predict-p101-local-demo-data`

Image et tags conservés :
- `sha256:7958605b474b3d264a969cb3a123d6aa00ad1e1fe9da8a69984dabb704d93317`
- `postgres:17`
- `postgres:17.10`

Tous les réseaux autres que le réseau OIDC supprimé sont conservés, notamment `industrial-predict-ui47_default`, `industrial-predict_default`, `industrial-predict-p101-local-demo-net` et les réseaux système `bridge`, `host`, `none`.

## 4. Application, ressources et fichiers protégés

Contrôles anonymes après chaque lot, avec le certificat existant, vérification du nom/IP et sans désactivation TLS :

| Contrôle | Après A | Après B |
| --- | --- | --- |
| `/health` | 200 / professional-local | 200 / professional-local |
| `/api/v1/auth/local/readiness` | 200 / local-auth ready | 200 / local-auth ready |
| `/connexion` | 200 / index attendu | 200 / index attendu |
| Propriétaire de 4443 | PID 33552 | PID 33552 |

SHA-256 de l'index servi, identique avant/après :
`b474d297a36ca7a026533eeed55b1ed501d5001904234f0e93176ef42784f150`.

Aucun bearer, login administrateur ou recette d'écriture utilisé. Aucun test/build lancé pour éviter de recréer les caches. La validation repose sur les empreintes, les identités et les contrôles de santé en lecture seule.

Les écoutes de PostgreSQL DEV 5434, du PostgreSQL historique 5433 et du service Windows PostgreSQL 5432 sont restées présentes. Le PostgreSQL Windows conserve son processus serveur observé PID 8384 ; le serveur Angular hors projet sur 4200 conserve PID 5108. Aucun de ces processus/services n'a été arrêté ou redémarré. Aucun accès SQL direct n'a été effectué par ce nettoyage ; la readiness utilise les gardes professionnelles existantes.

Les bases DEV, de restauration et historiques, permissions, utilisateurs, données, configurations, certificats, secrets et montages protégés ne font partie d'aucune commande modificative exécutée.

### ACT-5 inchangés

Empreintes avant/après identiques, vérifiées aussi par le contrôle des fichiers fonctionnels :
- `infra/development/B2B_QUALIFICATION.md` : `80ae9cd012bc34982391148041ad11b5793df94359458797cc0cb70898b6cc8a`
- `infra/development/b2b_deployment.py` : `a39b43b2846e5fbce5bb15f3f76323da021d3ef648a90aec2d0d927106a57ef6`
- `infra/development/b2b_qualification.py` : `8422bda7d7e1d84090a2fb3724769fb5151d7c410c260556b6f8006e9960936d`
- `infra/development/test_b2b_qualification.py` : `f4f0a8a0a1ba1adc7fa0f2c048dd2ceea84b7b7e1058eeebfc74d548ca2df9d3`
- `infra/development/test_qualification_cycles.py` : `9c8801223c4f4e36be33c3ac220178eb78125bfff3b31dc38633332ccfeeb69a`

## 5. Git : comparaison attendue et état final

La branche et HEAD sont inchangés :
- `feature/auth-b2b-identity-access`
- `e90eb0aa242de52292e4bf1fa6bc78d07972e21a`

L'inventaire CLEANUP-01 comptait 53 fichiers suivis modifiés et 57 non suivis avant son propre rapport. À l'entrée de CLEANUP-02 : **53 modifiés et 58 non suivis**, le rapport CLEANUP-01 étant présent.

Les seules différences autorisées de statut final sont :
- Disparition de la ligne `?? -Recurse`.
- Apparition de `?? docs/cleanup-02-results.md`.

Les caches ignorés ne créent pas de suppressions de fichiers suivis. Le total final attendu reste donc **53 fichiers suivis modifiés et 58 non suivis**, sans changement indexé, commit ou push. Tous les autres fichiers existants doivent avoir leurs empreintes initiales, ainsi que les 331 fichiers de builds. Le contrôle final de ce rapport confirme cette comparaison ; aucune consolidation Git n'est engagée.

## 6. Incidents de contrôle et écarts

Trois incidents d'outillage ont été rencontrés **avant toute suppression**, sans changement d'identité ou de dépendance :
1. Un format d'inspection Docker supposait la présence du champ Health sur tous les conteneurs. Les conteneurs sans healthcheck ont été inspectés avec une représentation null explicite.
2. Une comparaison attendait le nom dans HostConfig.NetworkMode ; Docker y renvoyait l'ID complet du même réseau autorisé. La lecture du nom, de l'ID et des consommateurs a confirmé qu'il ne s'agissait pas d'un changement de réseau.
3. La dernière vérification CIM lancée dans le bac à sable a été refusée par l'environnement avant toute suppression. Le contrôle a été refait séparément en lecture seule avec l'accès système déjà utilisé pour l'inventaire ; les 45 chemins ont été intégralement revalidés avant l'exécution effective.

Ces erreurs de contrôle ne sont pas masquées. Aucune suppression partielle n'avait eu lieu à ces points. Les suppressions effectives ont ensuite toutes réussi ; aucune ressource non autorisée n'a été retirée et aucune erreur de suppression n'a été réessayée.

**Résultat final : lots A et B effectués, contrôles réussis, application accessible et fichiers fonctionnels préservés. Arrêt après CLEANUP-02.**
