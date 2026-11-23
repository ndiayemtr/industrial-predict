# AUTH-PERM-04 — Rechargement et recette préparés, sans redémarrage

## État constaté

- Écoute `127.0.0.1:4443` : **PID 18724**, enfant du **PID 23532**.
- Le parent utilise `D:\projets\industrial-predict\backend\.venv\Scripts\python.exe` ;
  le processus serveur utilise le Python 3.12 sous-jacent. Démarrage commun :
  **2026-11-21 17:55:01 UTC**.
- Commande actuellement active :
  `python.exe -B .\infra\development\auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json`.
- Cette commande ne comporte pas `--companies-update`. La relance doit ajouter
  cette option pour qualifier exactement `perm_0001_companies_update`.

Ces PID sont ceux de l'inventaire de cette mission ; les revérifier juste avant
un arrêt autorisé, car Windows peut réutiliser un PID.

## Contrôles avant rechargement : réussis

Le backend sur disque contient le PATCH professionnel, le contrôle de session,
appartenance et permission explicite, le contrôle avant commit et le schéma de
mise à jour limité aux champs de l'entreprise. Syntaxe des fichiers concernés valide.

Le build existant `frontend/dist/industrial-predict-ui-local-auth/browser` :

- porte le marqueur `local-auth` et l'origine `https://127.0.0.1:4443` ;
- contient les dix assets JS/CSS référencés par index.html ;
- contient dans les bundles compilés `companies:update`, `canUpdateCompany`,
  `updateCompany` et le parcours de confirmation « Entreprise modifiée ».

Bundle principal constaté : `main-FGPIE2PI.js`, SHA-256 :
`201aa7d3c4b1123e1ef427b47c1935fc422a3e49394d2cbdd533006be3ee6885`.
Le build servi n'a pas été remplacé ou reconstruit dans cette mission.

La qualification exacte du futur mode `--companies-update` a été exécutée sous
`ui47_app` dans une transaction **READ ONLY** : identité DEV, révision cible,
schéma, droits AUTH-MVP, contrainte et ACL companies conformes. Transaction terminée
par rollback. Aucun utilisateur ou session modifié.

La configuration professionnelle et les fichiers TLS existants sont utilisables :
origine attendue, chaîne et clé chargeables, SAN IP 127.0.0.1 présent, expiration
du certificat le 13 novembre 2027. Aucun certificat ou magasin de confiance modifié.

Tests ciblés exécutés sans PostgreSQL ni connexion réelle au compte :

```powershell
.\backend\.venv\Scripts\python.exe -u -m pytest tests/core/test_company_updates.py infra/development/test_auth_mvp_launcher.py -q
```

Résultat : **35 tests réussis**, 84 avertissements des modèles existants (`datetime.utcnow`).

Depuis `frontend` :

```powershell
npm test -- --watch=false --include=src/app/features/companies/pages/company-detail/company-detail.component.spec.ts --include=src/app/features/companies/pages/company-form/company-edit-page.component.spec.ts --include=src/app/features/auth/local-auth.spec.ts
```

Résultat : **78 tests réussis dans 3 fichiers**. Le build du test runner a réussi ;
il ne remplace pas le build local-auth actuellement servi.

## Procédure minimale — à exécuter seulement après approbation humaine

1. Revérifier que 4443 appartient toujours au même lancement AUTH-MVP. Ne pas
   arrêter PostgreSQL, Docker, les noyaux Jupyter ou des processus Python par nom.
2. Dans le terminal qui exécute ce serveur, effectuer **Ctrl+C** pour l'arrêter
   proprement. Le parent 23532 doit terminer avec son enfant 18724. Si le terminal
   n'est pas accessible, arrêter la procédure : faire approuver une méthode
   d'arrêt ciblée plutôt que tuer tous les Python.
3. Vérifier que le port 4443 est libéré :

```powershell
Get-NetTCPConnection -State Listen -LocalPort 4443 -ErrorAction SilentlyContinue
```

La commande ne doit retourner aucune écoute. Si un autre processus occupe le
port, ne pas le tuer et ne pas choisir un autre port.

4. Relancer depuis le même projet et avec la même configuration :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict'
& 'D:\projets\industrial-predict\backend\.venv\Scripts\python.exe' -B 'D:\projets\industrial-predict\infra\development\auth_mvp.py' serve --config 'D:\integration\industrial-predict\development\config.json' --companies-update
```

`serve --companies-update` ne lance aucune migration ni attribution de permission.
Il conserve TLS, le port, le build local-auth et les contrôles professionnels.
Ne pas retirer l'option pour contourner un refus : le mode ancien attend la
révision antérieure.

L'interruption concerne seulement l'API/application 4443 et les requêtes en cours.
Le redémarrage ne révoque pas de session PostgreSQL. Les neuf anciennes sessions
de l'administrateur restent révoquées ; sa nouvelle connexion sera manuelle.

## Contrôles après relance — sans connexion administrateur automatique

Effectuer uniquement des GET anonymes, via la confiance TLS existante, sans
désactiver la vérification du certificat :

| Contrôle | Résultat attendu |
|---|---|
| Écoute 127.0.0.1:4443 | Nouveau processus AUTH-MVP, commande avec `--companies-update` |
| `/health` | HTTP 200, runtime `professional-local` |
| `/__dev/identity` | HTTP 200, base DEV, rôle `ui47_app`, révision `perm_0001_companies_update` |
| `/api/v1/auth/local/readiness` | HTTP 200, `status=ready`, `profile=local-auth` |
| `/api/v1/auth/me`, sans bearer | HTTP 401 |
| `/connexion` et assets référencés | HTTP 200, formulaire de connexion existant |

Ces contrôles ne soumettent pas le formulaire de connexion et ne créent pas de
session. L'indisponibilité de la readiness Google peut rester attendue dans ce
profil local ; utiliser la readiness **local** pour cette recette.

Si le lancement produit `AUTH_MVP_REFUSED` ou si un contrôle échoue, arrêter la
validation. Conserver le diagnostic, sans migration, modification SQL, changement
de compte ni désactivation de garde. Ne pas lancer un frontend ou environnement
de remplacement.

## Recette Angular manuelle, après relance autorisée

1. Ouvrir https://127.0.0.1:4443/connexion. L'utilisateur saisit lui-même les
   identifiants de `admin@entreprise2.com`. Ne pas inscrire le mot de passe ou le
   bearer dans un rapport ou les commandes.
2. Vérifier l'entreprise active 2 et le profil serveur : cinq permissions, dont
   `companies:update`, limitées à l'appartenance concernée.
3. Entreprises → fiche de l'entreprise 2 : **Modifier actif**. « Nouvelle entreprise »
   reste indisponible. Ouvrir le formulaire existant, sans composant parallèle.
4. Pour la recette d'écriture autorisée, relever la description initiale, modifier
   seulement cette description puis enregistrer. Attendre PATCH
   `/api/v1/companies/2` avec `X-Company-ID: 2`, HTTP 200 ; retour à la fiche et
   rechargement GET de la nouvelle valeur. Restaurer la valeur initiale par le
   même formulaire si prévu par la recette. Aucune écriture de recette n'a lieu
   dans la présente préparation.
5. Vérifier que `/companies/1/edit` est refusé pour ce contexte et que la création
   reste inaccessible. Les tests ciblés couvrent déjà les refus backend inter-entreprises.

**Point d'arrêt actuel : avant Ctrl+C, arrêt de processus ou relance.**
Seul ce rapport est ajouté ; aucun code, compte, session, SQL, Docker ou fichier
ACT-5 modifié, aucun commit/push. Les modifications Git préexistantes sont conservées.
