# CLEANUP-04 — Résultats de la suppression contrôlée des builds Angular

Date : **22 novembre 2026, UTC**. Dépôt : `D:\projets\industrial-predict`.

## 1. Résultat

**Les cinq builds explicitement autorisés ont été supprimés, et eux seuls.** Total : **266 fichiers**, cinq sous-répertoires `browser` et leurs cinq répertoires de build ; **5 499 763 octets de contenu logique retirés**, soit environ **5,25 Mio**. L'allocation physique effectivement libérée par le système de fichiers n'a pas été mesurée.

Le seul fichier créé est ce rapport. Aucun source, ancien profil, test, configuration, migration, preuve ou fichier ACT-5 supprimé/modifié. Aucun nouveau build, redémarrage, staging, commit ou push. Aucune commande Docker, connexion SQL, modification de permissions, utilisateur ou session.

Références relues avant exécution : `docs/cleanup-01-inventory.md`, `docs/cleanup-02-results.md`, `docs/cleanup-03-code-review.md`. L'autorisation humaine CLEANUP-04 couvre les cinq chemins ci-dessous, sous réserve des vérifications effectuées.

## 2. Vérifications préalables

- Chemins absolus résolus sous `D:\projets\industrial-predict\frontend\dist`, chacun enfant direct de ce répertoire. Vérification des ancêtres depuis `D:\`, de chaque racine de build et de tous ses descendants : **aucun lien symbolique, jonction ou point de réanalyse**.
- Pour chaque build : présence d'un seul sous-répertoire `browser`, comptage des fichiers, somme des tailles et SHA-256 du contenu ordonné identiques au manifeste CLEANUP-03. Aucune modification manuelle ou fichier supplémentaire détecté. Aucun fichier suivi par Git dans les cibles.
- Les 1 052 fichiers préexistants suivis/non suivis ont été relevés par SHA-256 avant suppression ; les 331 fichiers des six builds ont été relevés séparément avec leur chemin et empreinte.
- Profils `production`, `b2b-dashboard`, `dev-users`, `google-identity-test`, `oidc-isolated` et `local-auth` présents. Entrées TypeScript, styles, assets, remplacements de fichiers et tsconfig présents ; `package.json`, lockfile et sources conservés. Aucun build lancé.
- GET anonymes de santé, readiness locale et connexion : **200 avant suppression**, certificat/nom-IP vérifiés avec la CA DEV existante. Aucun login ni cookie de session utilisé.
- Chaque suppression a été précédée d'une nouvelle vérification du processus 4443, des consommateurs potentiels, de l'absence de connexion SMB entrante, du chemin exact et de l'empreinte du build ciblé. L'intégrité du build actif a été contrôlée immédiatement avant et après.

## 3. Consommateurs et dépendances

### Application active protégée

Le port `127.0.0.1:4443` appartient au **PID 33552**, parent **28324**, démarrés le **2026-11-22 à 13:02:03 UTC**. Leur identité et heure de démarrage sont inchangées après nettoyage.

Commande identifiée : Python du venv puis Python 3.12, `-B D:\projets\industrial-predict\infra\development\auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json --companies-update`.

Le lanceur conservé `infra/development/auth_mvp.py:159` transmet explicitement `frontend/dist/industrial-predict-ui-local-auth/browser` à l'assemblage local. Aucun des cinq chemins supprimés n'intervient dans cette sélection.

### Exclusion des consommateurs actifs

- Les commandes Python/Node et exécutables web potentiels étaient lisibles : aucun processus de service d'un ancien build, dev-users, Google Identity Test ou lanceur OIDC isolé identifié.
- Les écoutes des processus examinés correspondent à AUTH-MVP, au serveur Angular d'un autre projet sur 4200, aux noyaux Jupyter et aux ponts ESLint SonarLint de VS Code. Les processus auxiliaires ont été identifiés ; aucun n'a été arrêté.
- Aucun service Windows correspondant au projet ou aux serveurs nginx/httpd/caddy recherchés. **192 tâches planifiées lues**, aucune action correspondant au projet, aux anciens profils ou aux serveurs web recherchés.
- Recherche des références dans les lanceurs/configurations du dépôt et les scripts/configurations web des deux racines externes connues : `D:\integration\industrial-predict\development` et `D:\IndustrialPredict-OIDC-Isolated`. Les correspondances externes observées sont des copies historiques sous `evidence`, pas des processus ou tâches actifs.
- Le seul partage ancêtre identifié est le partage administratif `D$` ; aucune connexion SMB entrante établie sur 139/445 lors des contrôles, y compris immédiatement avant chaque suppression.

Ces vérifications ont été jugées suffisantes pour exclure un consommateur actif des cinq chemins locaux dans le périmètre observable. Elles ne certifient pas l'absence d'un futur lancement manuel, d'une copie sur une autre machine ou d'une configuration externe inconnue. Les lanceurs optionnels restent présents et demanderont une reconstruction avant réutilisation.

| Build | Référence conservée | Qualification de la dépendance |
| --- | --- | --- |
| standard | `angular.json`, documents UI de budgets/build | Sortie reproductible de production, pas servie par AUTH-MVP ; aucun consommateur actif identifié. |
| b2b-dashboard | Profil Angular et `docs/auth-b2b-01.md:128` | Chemin documenté de qualification optionnelle, pas une instance active observée. |
| dev-users | `backend/app/dev_users.py:22`, entrée `main.dev-users.ts`, tests et docs DEV | Lanceur opt-in absent des processus ; sources et marqueur de reconstruction conservés. |
| google-identity-test | `backend/app/google_identity_test.py:42`, profil et tests Google | Intégration indépendante non active ; code et preuves conservés. |
| oidc-isolated | `infra/oidc-isolated/nginx.conf.example:19`, README, lanceur et contrats isolés | Configuration d'exemple, aucun nginx/lanceur actif ni tâche correspondante identifié. |

## 4. Identités vérifiées et suppressions exécutées

Tous les chemins du tableau sont absolus. La suppression a été réalisée **répertoire par répertoire**, avec PowerShell natif `Remove-Item -LiteralPath <chemin exact> -Recurse -Force -ErrorAction Stop`, uniquement après les contrôles du chemin et de son contenu. Aucun effacement global de `dist`, aucun `git clean`, aucune énumération transmise à un autre shell.

| Répertoire supprimé | Fichiers | Octets logiques | SHA-256 CLEANUP-03 revérifié | Résultat |
| --- | ---: | ---: | --- | --- |
| `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui` | 64 | 1263163 | `1f8fca7b58af1a9b1c4542fe93e0ce8aa9134a79150fdb1ff252474283638c31` | Absent après suppression ; local-auth intact. |
| `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-b2b-dashboard` | 67 | 1279032 | `d5c49fc9c06594abf8620cef458dc42baf7510da39b5006e43bec1cdb0bc21b9` | Absent après suppression ; local-auth intact. |
| `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-dev-users` | 7 | 423371 | `dc9ec673e58e60c150843a34227d249a4b9448288fe83d054d052f3a96ec3e7e` | Absent après suppression ; local-auth intact. |
| `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-google-identity-test` | 64 | 1269282 | `012fd53dfc4f585146447a0331c6330a57a7522b09cef151aecce603884e3851` | Absent après suppression ; local-auth intact. |
| `D:\projets\industrial-predict\frontend\dist\industrial-predict-ui-oidc-isolated` | 64 | 1264915 | `45795ad906201633489d44da68278ba3ae86db4ad4af449811175b708252f99d` | Absent après suppression ; local-auth intact. |

Les empreintes sont calculées comme dans CLEANUP-03 : SHA-256 sur la concaténation triée, par répertoire, de `chemin relatif UTF-8 + NUL + contenu brut + NUL`.

**Aucun des cinq anciens builds n'a été conservé : leurs préconditions ont toutes été satisfaites.** Le répertoire conservé sous `frontend/dist` est exclusivement `industrial-predict-ui-local-auth`, protégé et actif.

## 5. Contrôles postérieurs

| Contrôle | Résultat |
| --- | --- |
| Cinq chemins autorisés | Absents, vérifiés individuellement après leur suppression. |
| Build local-auth complet | **65 fichiers, 1 291 350 octets**, chemins, sous-répertoires et empreintes identiques avant/après. |
| Empreinte ordonnée local-auth | `5d9f13aac0f1911bad3630426438c3e089e4075e6382f5d49d22cb9bbac693bc`, identique après chacune des cinq suppressions. |
| Serveur 4443 | Même PID 33552 et parent 28324, mêmes heures de démarrage ; aucun redémarrage. |
| `/health` | 200 avant/après, corps identique. |
| `/api/v1/auth/local/readiness` | 200 avant/après, corps identique. |
| `/connexion` | 200 avant/après ; corps identique à l'index local-auth sur disque. |
| TLS | Validation de la CA et du nom/IP conservée ; aucune désactivation de vérification. |
| Sources Angular/FastAPI, AUTH-MVP/AUTH-PERM, migrations, tests, configurations et docs préexistants | **1 052 empreintes préexistantes inchangées**, aucun fichier manquant ni nouvel ajout avant création de ce rapport. |
| Docker/PostgreSQL | Aucune commande Docker ni connexion/commande SQL exécutée par le nettoyage ; aucune action modificative sur ces ressources. Les endpoints de santé restent ceux de l'application existante. |

SHA-256 de l'index servi : `b474d297a36ca7a026533eeed55b1ed501d5001904234f0e93176ef42784f150`, identique avant/après.

Ces GET anonymes valident la disponibilité observée, sans nouvelle recette du formulaire de modification ni connexion administrateur.

### ACT-5

Les cinq fichiers sont inclus dans le contrôle de préservation, avec les mêmes empreintes avant/après :

| Fichier sous `infra/development/` | SHA-256 inchangé |
| --- | --- |
| `B2B_QUALIFICATION.md` | `80ae9cd012bc34982391148041ad11b5793df94359458797cc0cb70898b6cc8a` |
| `b2b_deployment.py` | `a39b43b2846e5fbce5bb15f3f76323da021d3ef648a90aec2d0d927106a57ef6` |
| `b2b_qualification.py` | `8422bda7d7e1d84090a2fb3724769fb5151d7c410c260556b6f8006e9960936d` |
| `test_b2b_qualification.py` | `f4f0a8a0a1ba1adc7fa0f2c048dd2ceea84b7b7e1058eeebfc74d548ca2df9d3` |
| `test_qualification_cycles.py` | `9c8801223c4f4e36be33c3ac220178eb78125bfff3b31dc38633332ccfeeb69a` |

### Git avant/après

- Branche : `feature/auth-b2b-identity-access`, inchangée.
- HEAD : `e90eb0aa242de52292e4bf1fa6bc78d07972e21a`, inchangé.
- Avant nettoyage : **53 fichiers suivis modifiés, 59 fichiers non suivis**, index vide.
- Après les suppressions, avant ce rapport : **statut Git intégral identique** ; les builds étaient ignorés, aucun fichier suivi supprimé.
- Après création du rapport : seule ligne supplémentaire attendue `?? docs/cleanup-04-results.md`, soit **60 fichiers non suivis** ; tous les statuts préexistants sont préservés. Aucun staging, commit ou push.

## 6. Incidents de contrôle et limites

Aucune erreur ni suppression partielle pendant les cinq suppressions ; aucun nouvel essai d'une suppression échouée.

Avant toute suppression, une commande PowerShell d'inventaire présentait une erreur de syntaxe de pipeline ; elle a été corrigée puis exécutée en lecture seule. La capture du premier relevé de fichiers a aussi été reprise en lecture seule après une sortie asynchrone non récupérée. Aucune écriture n'avait eu lieu.

La lecture Windows des fichiers SMB ouverts a été refusée par les droits du compte. Aucun contournement ni changement de privilège : les connexions TCP entrantes SMB ont été contrôlées séparément et étaient absentes. Le contrôle HTTP initial a été interdit par le bac à sable réseau, puis exécuté avec l'accès réseau explicitement contrôlé, en conservant la validation TLS. Il ne s'agit pas d'un refus d'approbation automatique de suppression.

Les profils optionnels sont conservés mais leurs sorties n'existent plus : tout prochain usage nécessitera la reconstruction du seul profil concerné depuis les sources et configurations conservées. Aucun nouveau build ni chantier de correction de leurs tests n'est engagé.

## 7. Liste exacte des fichiers supprimés

Les chemins ci-dessous sont relatifs à chacune des cinq racines absolues du tableau de la section 4. Ils constituent l'intégralité des 266 fichiers retirés ; aucun autre fichier n'a été supprimé.

### industrial-predict-ui

```text
3rdpartylicenses.txt
browser/chunk-2AFNQXJG.js
browser/chunk-2SCXORQO.js
browser/chunk-3KTKJ4CI.js
browser/chunk-4CLCTAJ7.js
browser/chunk-4DOTRMBA.js
browser/chunk-4QRM63BO.js
browser/chunk-4W5AG6O6.js
browser/chunk-4ZVACFTR.js
browser/chunk-5AUD2BES.js
browser/chunk-5TK2ZIC5.js
browser/chunk-62O2SXZM.js
browser/chunk-63DGTUTF.js
browser/chunk-ATXM2DEV.js
browser/chunk-BAX76JQG.js
browser/chunk-BIVK5GNB.js
browser/chunk-CHKTIJE7.js
browser/chunk-ERFAKAR7.js
browser/chunk-FW5EO7US.js
browser/chunk-G2JICV6P.js
browser/chunk-GWOLDBSR.js
browser/chunk-H7X5TP2W.js
browser/chunk-HJTUDTAZ.js
browser/chunk-KYHG6DBC.js
browser/chunk-L6RX5RMN.js
browser/chunk-N43UP3ZR.js
browser/chunk-N44BDFUU.js
browser/chunk-NALYT2PY.js
browser/chunk-NB4OMMFN.js
browser/chunk-NIOFZTK6.js
browser/chunk-OZHL54US.js
browser/chunk-PE4V32G4.js
browser/chunk-PJM6EFVR.js
browser/chunk-PKLEFOOZ.js
browser/chunk-PWULMGWO.js
browser/chunk-RBZ4EOR3.js
browser/chunk-RKF5A7MT.js
browser/chunk-RVMY4QDJ.js
browser/chunk-S5RTEJW7.js
browser/chunk-SJWHMKQ2.js
browser/chunk-SU64UIGJ.js
browser/chunk-U2DTCZXG.js
browser/chunk-VWEFIO2B.js
browser/chunk-W7CDOANX.js
browser/chunk-WAA4GX4K.js
browser/chunk-WNFBWN3N.js
browser/chunk-WO42WBPJ.js
browser/chunk-X2HOW6QA.js
browser/chunk-X6KJGF73.js
browser/chunk-XX6NIB7O.js
browser/chunk-XXM6P6H3.js
browser/chunk-YZM5GFLN.js
browser/chunk-ZBQGNDEN.js
browser/chunk-ZD3DNPO5.js
browser/chunk-ZQJT5K53.js
browser/chunk-ZRWLCGEV.js
browser/chunk-ZT6GUPYY.js
browser/chunk-ZWG4ZW5L.js
browser/favicon.ico
browser/index.html
browser/main-3HJOBEU3.js
browser/polyfills-LVNOU2XZ.js
browser/styles-SV2OJJ45.css
prerendered-routes.json
```

### industrial-predict-ui-b2b-dashboard

```text
3rdpartylicenses.txt
browser/chunk-2SCXORQO.js
browser/chunk-2TIUWCUS.js
browser/chunk-3KVYQY3L.js
browser/chunk-3MQ56VOU.js
browser/chunk-4CLCTAJ7.js
browser/chunk-4RNO4BDB.js
browser/chunk-4ZVACFTR.js
browser/chunk-5AUD2BES.js
browser/chunk-5ROOLDY2.js
browser/chunk-6LSPT574.js
browser/chunk-77CBHZKI.js
browser/chunk-AHYNFU7R.js
browser/chunk-AJB3YWXI.js
browser/chunk-AXVS3ZEN.js
browser/chunk-BIOMH5IM.js
browser/chunk-BIVK5GNB.js
browser/chunk-BNGTRBJS.js
browser/chunk-CHKTIJE7.js
browser/chunk-D6M2XECC.js
browser/chunk-EJOPASCE.js
browser/chunk-ERFAKAR7.js
browser/chunk-F4ZE3SUA.js
browser/chunk-FGLP2L7N.js
browser/chunk-G7IBV4Z6.js
browser/chunk-GYF6DP4G.js
browser/chunk-IEBGN7KT.js
browser/chunk-JCXSUNGB.js
browser/chunk-JLEZQW5V.js
browser/chunk-KYHG6DBC.js
browser/chunk-LSLZWAM5.js
browser/chunk-M225IRCN.js
browser/chunk-MH2DXXUW.js
browser/chunk-N43UP3ZR.js
browser/chunk-NLYV7WPB.js
browser/chunk-P6BZ5IF7.js
browser/chunk-PE4V32G4.js
browser/chunk-PXUWQH5N.js
browser/chunk-PZR563NP.js
browser/chunk-RVMXQXW4.js
browser/chunk-SJWHMKQ2.js
browser/chunk-SMAGNPP7.js
browser/chunk-SU64UIGJ.js
browser/chunk-TQBCBLHI.js
browser/chunk-TYK6I3DG.js
browser/chunk-UCUC4OTV.js
browser/chunk-VWEFIO2B.js
browser/chunk-VYWMLLGQ.js
browser/chunk-WO42WBPJ.js
browser/chunk-X2HOW6QA.js
browser/chunk-XMDMBEFD.js
browser/chunk-XX6NIB7O.js
browser/chunk-Y5ER2DGK.js
browser/chunk-YO5PV3HA.js
browser/chunk-YU6K3GAY.js
browser/chunk-YWJZ74FV.js
browser/chunk-ZBQGNDEN.js
browser/chunk-ZD3DNPO5.js
browser/chunk-ZDKDEZYO.js
browser/chunk-ZLHTO54L.js
browser/chunk-ZWG4ZW5L.js
browser/favicon.ico
browser/index.html
browser/main-47ERZ5JE.js
browser/polyfills-LVNOU2XZ.js
browser/styles-SV2OJJ45.css
prerendered-routes.json
```

### industrial-predict-ui-dev-users

```text
3rdpartylicenses.txt
browser/dev-users-profile.json
browser/index.html
browser/main-CHOTKLMW.js
browser/polyfills-LVNOU2XZ.js
browser/styles-SV2OJJ45.css
prerendered-routes.json
```

### industrial-predict-ui-google-identity-test

```text
3rdpartylicenses.txt
browser/chunk-2AFNQXJG.js
browser/chunk-2SCXORQO.js
browser/chunk-3KTKJ4CI.js
browser/chunk-4CLCTAJ7.js
browser/chunk-4DOTRMBA.js
browser/chunk-4QRM63BO.js
browser/chunk-4W5AG6O6.js
browser/chunk-4ZVACFTR.js
browser/chunk-5AUD2BES.js
browser/chunk-5TK2ZIC5.js
browser/chunk-62O2SXZM.js
browser/chunk-63DGTUTF.js
browser/chunk-ATXM2DEV.js
browser/chunk-BAX76JQG.js
browser/chunk-BIVK5GNB.js
browser/chunk-CHKTIJE7.js
browser/chunk-D57DLVWM.js
browser/chunk-ERFAKAR7.js
browser/chunk-FW5EO7US.js
browser/chunk-G2JICV6P.js
browser/chunk-GWOLDBSR.js
browser/chunk-H7X5TP2W.js
browser/chunk-HJTUDTAZ.js
browser/chunk-KYHG6DBC.js
browser/chunk-L6RX5RMN.js
browser/chunk-N43UP3ZR.js
browser/chunk-N44BDFUU.js
browser/chunk-NALYT2PY.js
browser/chunk-NB4OMMFN.js
browser/chunk-NIOFZTK6.js
browser/chunk-OZHL54US.js
browser/chunk-PE4V32G4.js
browser/chunk-PJM6EFVR.js
browser/chunk-PKLEFOOZ.js
browser/chunk-PMHBTMPD.js
browser/chunk-PWULMGWO.js
browser/chunk-RBZ4EOR3.js
browser/chunk-RKF5A7MT.js
browser/chunk-S5RTEJW7.js
browser/chunk-SJWHMKQ2.js
browser/chunk-SU64UIGJ.js
browser/chunk-U2DTCZXG.js
browser/chunk-VWEFIO2B.js
browser/chunk-W7CDOANX.js
browser/chunk-WAA4GX4K.js
browser/chunk-WNFBWN3N.js
browser/chunk-WO42WBPJ.js
browser/chunk-X2HOW6QA.js
browser/chunk-X6KJGF73.js
browser/chunk-XX6NIB7O.js
browser/chunk-XXM6P6H3.js
browser/chunk-ZBQGNDEN.js
browser/chunk-ZD3DNPO5.js
browser/chunk-ZQJT5K53.js
browser/chunk-ZRWLCGEV.js
browser/chunk-ZT6GUPYY.js
browser/chunk-ZWG4ZW5L.js
browser/favicon.ico
browser/index.html
browser/main-DF4ZYHFQ.js
browser/polyfills-LVNOU2XZ.js
browser/styles-SV2OJJ45.css
prerendered-routes.json
```

### industrial-predict-ui-oidc-isolated

```text
3rdpartylicenses.txt
browser/chunk-2AFNQXJG.js
browser/chunk-2SCXORQO.js
browser/chunk-3KTKJ4CI.js
browser/chunk-3LFUU5HQ.js
browser/chunk-4CLCTAJ7.js
browser/chunk-4DOTRMBA.js
browser/chunk-4QRM63BO.js
browser/chunk-4W5AG6O6.js
browser/chunk-4ZVACFTR.js
browser/chunk-5AUD2BES.js
browser/chunk-5TK2ZIC5.js
browser/chunk-62O2SXZM.js
browser/chunk-63DGTUTF.js
browser/chunk-ATXM2DEV.js
browser/chunk-BAX76JQG.js
browser/chunk-BIVK5GNB.js
browser/chunk-CHKTIJE7.js
browser/chunk-ERFAKAR7.js
browser/chunk-FW5EO7US.js
browser/chunk-G2JICV6P.js
browser/chunk-GWOLDBSR.js
browser/chunk-H7X5TP2W.js
browser/chunk-HJTUDTAZ.js
browser/chunk-KYHG6DBC.js
browser/chunk-L6RX5RMN.js
browser/chunk-N43UP3ZR.js
browser/chunk-N44BDFUU.js
browser/chunk-NALYT2PY.js
browser/chunk-NB4OMMFN.js
browser/chunk-NIOFZTK6.js
browser/chunk-OZHL54US.js
browser/chunk-PE4V32G4.js
browser/chunk-PJM6EFVR.js
browser/chunk-PKLEFOOZ.js
browser/chunk-PWULMGWO.js
browser/chunk-RBZ4EOR3.js
browser/chunk-RKF5A7MT.js
browser/chunk-S5RTEJW7.js
browser/chunk-SJWHMKQ2.js
browser/chunk-SU64UIGJ.js
browser/chunk-U2DTCZXG.js
browser/chunk-VDTFBQKH.js
browser/chunk-VWEFIO2B.js
browser/chunk-W7CDOANX.js
browser/chunk-WAA4GX4K.js
browser/chunk-WNFBWN3N.js
browser/chunk-WO42WBPJ.js
browser/chunk-X2HOW6QA.js
browser/chunk-X6KJGF73.js
browser/chunk-XX6NIB7O.js
browser/chunk-XXM6P6H3.js
browser/chunk-ZBQGNDEN.js
browser/chunk-ZD3DNPO5.js
browser/chunk-ZQJT5K53.js
browser/chunk-ZRWLCGEV.js
browser/chunk-ZT6GUPYY.js
browser/chunk-ZWG4ZW5L.js
browser/favicon.ico
browser/index.html
browser/main-KQP32VEK.js
browser/polyfills-LVNOU2XZ.js
browser/styles-SV2OJJ45.css
prerendered-routes.json
```

## 8. Point d'arrêt

**CLEANUP-04 terminé.** Cinq anciens builds supprimés, application authentifiée disponible, sources et protections inchangées. Aucune consolidation Git, implémentation de rôle ou autre mission commencée.
