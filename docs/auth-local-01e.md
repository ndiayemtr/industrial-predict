# AUTH-LOCAL-01E — Préparation ciblée de la recette

**Préparation terminée ; aucune sauvegarde, récupération, qualification PostgreSQL réelle, migration, attribution de droits ou création de compte exécutée. Aucune configuration privée ni confiance de certificat modifiée. Aucun commit/push.**

| Blocage | État après préparation |
|---|---|
| Sauvegarde fraîche | Plan opérationnel préparé pour la révision installée et les verrous B2B déjà accordés. Sauvegarde et preuve de récupération restent à exécuter après deux approbations distinctes. Le parcours local autorise explicitement les clients 17.10 **ou 17.12**, jamais 18 ; inventaire privé de récupération encore requis. |
| HTTPS | Runtime, build local et contrôles d’origine alignés strictement sur **https://127.0.0.1:4443**. Certificat existant compatible avec cette IP, clé et chaîne chargeables, usage serveur et dates compatibles. CA absente du magasin Windows ROOT inspecté : confiance Chrome encore à valider humainement. Aucun certificat créé. |
| SQL d’application | `backend/local_auth/install.apply.sql` généré, non exécuté. Identique octet pour octet au script de revue, sauf le contrôle final `COMMIT` à la place de `ROLLBACK`, mêmes fins de ligne. |

## Sauvegarde et récupération

Les anciens chemins ne doivent pas être relancés tels quels : `b2b-backup` exige l’ancienne révision `09ac8101e9fe` ; `b2b-locks-backup` exige l’état antérieur à l’installation des verrous. La base DEV a déjà la révision `b2b_0002_analyze` et les verrous/droits installés.

`infra/development/local_auth_backup.py` est une adaptation de préparation de l’outillage existant, sans modifier ACT-5. Elle réutilise les contrôles de destination/TLS/rôle/révision, les empreintes des contrats B2B, le snapshot des données métier/B2B et les ACL, l’export de snapshot cohérent, `pg_dump` custom, la lecture complète de l’archive, SHA-256 et les reçus existants. Aucun secret dans argv/stdout. Les fichiers de sauvegarde et de lecture intégrale doivent rester dans le répertoire privé de preuves sous ACL restreintes.

La récupération exige **la base isolée préexistante et vide** `industrial_predict_b2b_locks_restore`, avec un inventaire privé approuvé `b2b-locks-restore.json`. Elle ne crée, nettoie ou supprime aucune base et ne cible jamais `industrial_predict_dev`. Le rôle administratif déjà prévu est nécessaire pour restituer les propriétaires et ACL des fonctions `b2b_lock` déjà installées : aucune substitution `--no-owner`/`--no-privileges`, aucun droit ajouté. Une intention de restauration empêche les répétitions automatiques. Les snapshots/ACL récupérés et les contrats B2B sont comparés avant un reçu `verified=true`, avec empreinte et fraîcheur maximale de 24 h. Un refus laisse la procédure arrêtée, sans restauration de DEV.

**Prérequis à faire valider avant exécution :** clients `pg_dump`/`pg_restore` 17.10 ou 17.12 approuvés. Le serveur et la cible de récupération restent PostgreSQL 17.10 ; aucune version serveur n’est élargie. L’acceptation de 17.12 est réservée à `local_auth_backup.py` ; les autres workflows gardent leur contrôle client 17.10. Les versions 18, 17.11, 17.120 et les identités de programme incohérentes sont refusées avant la lecture des identifiants. Inventaire de la cible isolée, disponibilité de cette cible vide et identifiants administratifs existants restent nécessaires à la récupération, pas à la seule sauvegarde. Aucune installation de client, création de cible ou modification d’inventaire n’a été effectuée.

Commande de sauvegarde AUTH-LOCAL-01F préparée, **non exécutée**. Les exécutables sont résolus dans `C:\Program Files\PostgreSQL\17\bin` ; le PATH est changé uniquement pour la durée de la commande dans ce terminal, puis rétabli. Aucune configuration permanente n’est modifiée. La commande conserve la confirmation interactive, TLS verify-full, l’identité DEV, le refus d’écrasement, le snapshot exporté, la vérification complète de l’archive, SHA-256 et les reçus. Aucun mot de passe dans argv ou les sorties.

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict'
$pgBin = 'C:\Program Files\PostgreSQL\17\bin'
$bundle = 'D:\integration\industrial-predict\development\evidence\auth-local-01f-20261120'
if (Test-Path -LiteralPath $bundle) { throw 'Bundle déjà présent : aucun écrasement' }
foreach ($tool in 'pg_dump.exe','pg_restore.exe') {
    if (-not (Test-Path -LiteralPath (Join-Path $pgBin $tool) -PathType Leaf)) { throw "Client absent : $tool" }
}
$previousPath = $env:PATH
try {
    $env:PATH = $pgBin + ';' + $previousPath
    & backend/.venv/Scripts/python.exe -B infra/development/local_auth_backup.py backup --config 'D:\integration\industrial-predict\development\config.json' --bundle $bundle
    if ($LASTEXITCODE -ne 0) { throw 'Sauvegarde refusée ; arrêter' }
} finally {
    $env:PATH = $previousPath
}
```

Contrôle 17.12 : **20 tests ciblés de version réussis**, clients simulés uniquement ; aucune sauvegarde, restauration, connexion SQL, migration ou création de compte exécutée pour cette correction. Le contrôle partagé a reçu un paramètre explicite dont la valeur par défaut reste fermée à 17.12 ; seuls les appels du parcours local l’activent.

Commandes préparées, à la racine :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict'
$devConfig = 'D:\integration\industrial-predict\development\config.json'
$bundle = 'D:\integration\industrial-predict\development\evidence\auth-local-01e-20261120'

# Plan uniquement : aucune connexion, archive ou qualification opérationnelle.
& backend/.venv/Scripts/python.exe -B infra/development/local_auth_backup.py plan --config $devConfig --bundle $bundle

# APPROBATION 1 : sauvegarde cohérente de DEV vers un nouveau bundle privé.
& backend/.venv/Scripts/python.exe -B infra/development/local_auth_backup.py backup --config $devConfig --bundle $bundle
if ($LASTEXITCODE -ne 0) { throw 'Sauvegarde refusée ; arrêter' }

# APPROBATION 2 distincte : récupération dans la seule cible isolée approuvée.
& backend/.venv/Scripts/python.exe -B infra/development/local_auth_backup.py rehearse --config $devConfig --bundle $bundle
if ($LASTEXITCODE -ne 0) { throw 'Récupération refusée ; arrêter' }
```

Les deux actions opérationnelles demandent une phrase interactive liée au plan, au bundle et, pour la récupération, à l’archive et à la destination. Ne pas automatiser ces confirmations ni appeler les méthodes internes. Le mode `plan` seul a été exécuté pendant cette préparation ; il a validé les sources/pins hors ligne sans connexion ni création de bundle.

## Origine IP et certificat existant

- Certificat : `D:\integration\industrial-predict\development\tls\server.crt` ; clé correspondante : `server.key` dans le même répertoire, jamais affichée ou copiée.
- SAN IP : `127.0.0.1` ; échéance : **13 novembre 2027**. La chaîne correspond à `dev-ca.crt`. Le chargement de la paire par OpenSSL fonctionne sans démarrer de serveur.
- Runtime et Angular refusent toujours HTTP, un autre hôte/port ou une origine discordante. Les configurations Google restent strictement sur leur origine existante `https://localhost:4443` ; aucune route ou configuration Google modifiée.
- Le modèle `infra/development/local-auth.json.example` référence désormais l’origine IP et les deux fichiers existants. Le profil privé n’a pas été écrit. Le build local a été régénéré uniquement parce que l’origine est compilée et que son marqueur doit correspondre.

**APPROBATION 3 :** valider le certificat/la CA déjà approuvés et la configuration privée. La CA n’a pas été retrouvée dans le magasin ROOT inspecté. Si la confiance n’est pas déjà établie dans le contexte Chrome réel, une éventuelle importation de cette seule CA nécessite un accord distinct ; aucun contournement d’alerte ou désactivation TLS.

Empreinte SHA-256 du fichier CA exact :

```text
586b130493efed6a9bbdf8e1adb6020b4409bb0d1ea482076cb31b6b297c63cf
```

Commande d’importation **uniquement après approbation explicite de cette CA**, sans génération de certificat :

```powershell
certutil -user -addstore Root 'D:\integration\industrial-predict\development\tls\dev-ca.crt'
```

Préparation du profil privé après accord, sans écraser un fichier existant :

```powershell
$localProfile = 'D:\integration\industrial-predict\development\local-auth.json'
if (Test-Path -LiteralPath $localProfile) { throw 'Profil déjà présent : relire sans écraser' }
Copy-Item -LiteralPath 'infra/development/local-auth.json.example' -Destination $localProfile
```

Après approbation/application SQL et provisioning administratif, le démarrage reste :

```powershell
& backend/.venv/Scripts/python.exe -B infra/development/manage.py api --config $devConfig --runtime-profile professional-local --role ui47_app
```

Chrome : **https://127.0.0.1:4443/connexion**, puis pilote A → Dashboard A → déconnexion → pilote B → Dashboard B. Aucune connexion réelle validée dans Chrome pendant ce lot.

## Scripts SQL

| Script | SHA-256 |
|---|---|
| `install.review.sql` | `25d1ea867c09cad736b7b30860b370c0a5671aac036f4d2c8dee00a28537f4e5` |
| `install.apply.sql` | `353beea2b71f5066da7d6e084600b8ae92721774d95479e7d6bb448dd21f8385` |

Les vérifications de destination, version/révision, schéma et ACL restent identiques. Aucun SQL exécuté. Le COMMIT requiert une approbation ultérieure du fichier et de son empreinte, après preuve de sauvegarde/récupération conforme ; cette préparation ne vaut pas accord.

Reproduction de la génération, sans exécution SQL :

```powershell
& backend/.venv/Scripts/python.exe -B infra/development/local_auth_contract.py --output backend/local_auth/install.apply.sql --commit-plan
Get-FileHash -LiteralPath backend/local_auth/install.review.sql,backend/local_auth/install.apply.sql -Algorithm SHA256
```

## Validation limitée aux changements

27 tests des lanceurs local/Google réussis ; 8 tests de sauvegarde/outils avec connexions, archives et clients **simulés** réussis ; 29 tests Angular du profil local et de la configuration stricte réussis. Build local réussi, marqueur IP vérifié. Ces tests ne constituent ni une sauvegarde ni une récupération ni une qualification PostgreSQL réelle. Aucune répétition des suites générales.

Fichiers du lot : `infra/development/local_auth_backup.py`, `test_local_auth_backup.py`, adaptations ciblées de `manage.py` et `test_local_auth_launcher.py`, modèle `local-auth.json.example`, coordonnées du build local/validation d’origine/tests Angular/marqueur, `backend/local_auth/install.apply.sql`, et ce rapport. Les cinq fichiers ACT-5 sont identiques avant/après, SHA-256 vérifiés. Aucun Docker, Nginx, serveur PostgreSQL, donnée métier ou mécanisme Google OIDC modifié.
