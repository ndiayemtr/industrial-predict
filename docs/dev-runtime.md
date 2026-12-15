# Démarrer, arrêter et vérifier DEV depuis PowerShell

## Consolidation et état actuel — 15/12/2026

Les trois scripts et leur helper sont livrés dans le lot AN-01 validé humainement,
sans modification de leur code lors de la consolidation. La clôture officielle
AN-01/FIX-01/FIX-02 prend effet après intégration par avance rapide et publication
GitHub réussies. Les commandes ci-dessous restent celles à utiliser ; elles servent
le dernier bundle publié, sans nom de bundle codé en dur.

État contrôlé le 15/12/2026, sans SQL ni appel à `status-dev.ps1` (qui contrôle aussi
l’identité PostgreSQL) : Docker actif, FastAPI HTTPS **PID 27660**, health et
readiness locale/plateforme HTTP 200. Bundle effectivement servi
`main-SSPIJNYK.js`, SHA-256
`f30aaec2d4cb2422a5ac23551b3ee6f3dc5cdc2b7b1b56533f4e7b845bf4f787`.
Aucun redémarrage, build, republication Angular, migration, test ou changement
métier effectué pour consolider. Les vérifications de cycle arrêt/reprise plus
bas sont **historiques** : elles ne sont pas répétées ici.

**Réserve conservée :** Docker Desktop complètement arrêté et redémarrage Windows
complet n’ont pas été qualifiés par une preuve supplémentaire. Le cycle du
conteneur existant et l’idempotence ont été vérifiés lors de la livraison initiale.
Les anciens bundles/HEAD et mentions d’absence de commit en fin de document
concernent cette qualification initiale, pas l’état après consolidation.
[Clôture, campagnes et réserves globales](project-status.md).


Ces commandes pilotent **l’environnement DEV existant**. Elles ne créent ni
conteneur, volume ou environnement, ne construisent/publient pas Angular et ne
lancent aucune migration, recette navigateur ou modification de données.

## Commandes quotidiennes

Depuis PowerShell, avec votre compte Windows habituel :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict'

.\start-dev.ps1
.\status-dev.ps1
.\stop-dev.ps1
```

- **start-dev.ps1** : vérifie Docker, lance Docker Desktop s’il est arrêté,
  attend le moteur, valide l’identité du conteneur/volume, démarre seulement
  PostgreSQL DEV s’il est arrêté, attend healthy et valide la connexion SQL/TLS,
  puis lance le runtime HTTPS existant en arrière-plan. Un DEV déjà prêt n’est
  pas redémarré et aucun second serveur n’est ajouté.
- **status-dev.ps1** : contrôle uniquement, sans démarrer ou arrêter de service.
  Affiche Docker, PostgreSQL, PID FastAPI, health/readiness, bundle servi et SHA-256.
- **stop-dev.ps1** : arrête seulement le lanceur et le processus FastAPI DEV
  identifiés, puis le seul conteneur PostgreSQL DEV. Le volume et les données
  sont conservés ; Docker Desktop et les autres conteneurs/processus restent actifs.

Pour arrêter seulement FastAPI et laisser PostgreSQL actif :

```powershell
.\stop-dev.ps1 -KeepDatabase
```

Pour un statut JSON exploitable par un outil :

```powershell
.\status-dev.ps1 -Json
```

Si votre politique PowerShell refuse les scripts locaux, utilisez ces commandes
limitées au processus lancé ; aucune politique permanente n’est modifiée :

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'D:\projets\industrial-predict\start-dev.ps1'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'D:\projets\industrial-predict\status-dev.ps1'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'D:\projets\industrial-predict\stop-dev.ps1'
```

Les scripts utilisent leur propre emplacement : on peut également les appeler
par leur chemin absolu depuis un autre répertoire.

## Accès et contrôle de disponibilité

- Connexion : **https://127.0.0.1:4443/connexion**
- Recette AN-01 : **https://127.0.0.1:4443/analytics?company_id=2**
- Health : `/health`
- Readiness locale : `/api/v1/auth/local/readiness`
- Readiness plateforme : `/api/v1/platform/readiness`

DEV est prêt si Docker est joignable, le bon PostgreSQL est healthy et sa
destination/TLS validée, le listener FastAPI appartient au lanceur attendu,
les trois contrôles HTTPS répondent 200 et l’index/bundle servis correspondent
aux fichiers effectivement publiés. La CA existante est vérifiée par empreinte,
la chaîne et le nom/IP par Python TLS : aucun `-k`, contournement de certificat
ou changement de magasin/configuration TLS.

Le statut lit **l’index publié**, pas le dernier build trouvé sur disque : le
prochain bundle publié sera pris en compte automatiquement. Aucun nom ou PID
historique n’est imposé. Après démarrage, se reconnecter à l’application si
nécessaire ; le statut technique ne remplace pas la recette humaine authentifiée.

Codes retour : 0 = opération réussie / DEV entièrement prêt pour status ;
1 = DEV indisponible ou partiellement prêt pour status ; 2 = refus/erreur.
Un arrêt/démarrage simultané est refusé par un verrou local, libéré à la sortie.

## Procédure exacte réutilisée

Les trois petits scripts PowerShell appellent le support commun versionnable
`infra/development/dev_runtime.py`. Celui-ci réutilise :

- `manage.load_config`, `verify_container` et `verify_volume` : cible, projet
  Docker, binding et identité du volume déjà approuvés ;
- `auth_mvp.engine` et `auth_mvp.identity` : rôle applicatif existant,
  transaction READ ONLY, cluster/base/instance/révision et TLS verify-full ;
- le lanceur utilisé pour AN-01, inchangé :
  `D:\integration\industrial-predict\development\p101-second-case-20261207T132717Z\serve-second-case.py`.

Lancement applicatif effectif :

```text
D:\projets\industrial-predict\backend\.venv\Scripts\python.exe -B D:\integration\industrial-predict\development\p101-second-case-20261207T132717Z\serve-second-case.py
```

Ce lanceur appelle `auth_mvp.prepare_app` avec les modules déjà activés :
authentification locale, mises à jour entreprise, invitations, permissions,
administration plateforme et recette P101 existante. Il sert FastAPI et Angular
dans le **même processus HTTPS**, sur `127.0.0.1:4443`, avec les certificats existants.
Il n’y a ni `ng serve` à lancer ni serveur Angular supplémentaire.

| Ressource conservée | Référence |
|---|---|
| Configuration privée | `D:\integration\industrial-predict\development\config.json` et `local-auth.json` |
| Conteneur | `industrial-predict-postgres-ui47` |
| Volume | `industrial-predict-postgres-ui47-data` |
| PostgreSQL | `127.0.0.1:5434`, base `industrial_predict_dev` |
| Angular publié | `frontend/dist/industrial-predict-ui-local-auth/browser/index.html` |
| Journaux de ces commandes | `frontend/dist/dev-runtime/backend.stdout.log` et `backend.stderr.log` |

Les commandes `db-start`/`db-stop` existent dans `manage.py`. Le parcours
`db-start` historique termine par des contrôles d’un ancien profil ; le nouvel
outil reprend ses vérifications de conteneur/volume et le contrôle d’identité
actuel du runtime. Il utilise seulement `docker start`/`docker stop` sur la
ressource validée, jamais `compose up`, création, pull, down ou suppression.
Les scripts de publication ponctuels sous `frontend/dist/an-01-activation/`
ne sont pas requis pour l’usage quotidien : leur lancement forçait un
redémarrage et ne gérait pas Docker/PostgreSQL.

## En cas de problème

- Docker reste indisponible après l’attente : ouvrir Docker Desktop, terminer
  son démarrage puis relancer `start-dev.ps1`. Aucun autre moteur/contexte n’est créé.
- Conteneur ou volume absent/différent : arrêt de la commande, sans recréation.
- Port 4443 utilisé par un autre processus : refus d’intervention, aucun arrêt
  d’un processus étranger, notamment ADMIN.
- Runtime existant mais non prêt : aucun redémarrage forcé ; consulter les logs,
  puis utiliser `stop-dev.ps1 -KeepDatabase` et `start-dev.ps1` si approprié.
- Lanceur, fichiers privés ou index Angular absents : aucune reconstruction,
  migration ou reconfiguration automatique. Ces fichiers existants doivent être
  conservés ; les scripts ne stockent ni n’affichent de mot de passe.

Lecture des derniers messages :

```powershell
Get-Content -LiteralPath 'D:\projets\industrial-predict\frontend\dist\dev-runtime\backend.stderr.log' -Tail 40
```

Google readiness 503 désactivée, révocation Schannel et incidents Windows 10054
historiques ne sont pas corrigés par ce lot. La readiness Google ne fait pas
partie des trois contrôles requis pour le runtime local. Aucune nouvelle
qualification industrielle, fonctionnelle ou visuelle d’AN-01 n’est revendiquée.

## Vérification de livraison

Vérifications ciblées réalisées :

- Syntaxe Python et des trois scripts PowerShell valide.
- Statut JSON en lecture seule ; démarrage d’un DEV déjà prêt sans changement de PID.
- `stop-dev.ps1 -KeepDatabase` : FastAPI arrêté, PostgreSQL toujours healthy ;
  statut partiel avec code retour 1, sans relance automatique.
- `stop-dev.ps1` : FastAPI et conteneur PostgreSQL arrêtés ; volume conservé,
  Docker Desktop et autres services non arrêtés.
- `start-dev.ps1` depuis cet arrêt complet : réutilisation du conteneur/volume,
  PostgreSQL healthy et identité/TLS validées, FastAPI HTTPS démarré.
- Nouvel appel start : même PID, aucun doublon. Statut indépendant après la fin
  de la commande : DEV prêt, code retour 0.
- Refus d’un démarrage concurrent sous verrou local et d’un listener étranger
  simulé, sans action sur un service.

État final vérifié : **PID FastAPI 27660**, health/readiness locale/plateforme
HTTP 200. Bundle `main-GJUSLXKM.js`, SHA-256
`2fa7d40c79c5fb47bed821bcc6e009a72978a694f6d7339c786c0db7bc4de471`,
index et tous les assets publiés inchangés. Empreintes des tables métier et
révisions comparées avant/après : identiques ; seule la date de démarrage du
serveur PostgreSQL change normalement lors du cycle d’arrêt/reprise.
TLS/configuration, worktree ADMIN et travail AN-01 existant inchangés.

Les ajustements de qualification portent uniquement sur l’outillage :
lancement Windows masqué sans capture de pipe héritée, délai HTTPS de 25 s
(readiness plateforme mesurée à environ 6,7 s), absence de double contrôle
au démarrage et initialisation du verrou compatible Windows.
Le démarrage de Docker Desktop entièrement arrêté et un redémarrage Windows
complet n’ont pas été forcés pour qualifier ce lot ; le moteur était déjà actif.
La relance du conteneur PostgreSQL arrêté a, elle, été vérifiée réellement.

Aucun test global, rebuild Angular, migration, changement métier ou publication.
Branche `feature/an-01-analytics`, HEAD/main
`a798e0b029c77108df70e477757e91f1cdb7af0a`, aucun commit, merge ou push.
Ce contrôle technique ne clôture pas AN-01 et ne remplace pas sa recette humaine.
