# GIT-CONSOLIDATION-01 — Plan de consolidation fonctionnelle

Date : **23 novembre 2026, UTC**. Racine d'exécution future : `D:\projets\industrial-predict`.

## 1. État actuel et décision de découpage

| Contrôle | Résultat |
| --- | --- |
| Branche | `feature/auth-b2b-identity-access`, conforme à l'attendu |
| HEAD | `e90eb0aa242de52292e4bf1fa6bc78d07972e21a` |
| Fichiers suivis modifiés | **53** |
| Fichiers non suivis avant ce rapport | **60**, après expansion des répertoires |
| Index | **Vide** ; aucune modification indexée |
| `git diff --check` | **Réussi**, aucun défaut de whitespace signalé |
| Normalisation Git | Avertissements CRLF → LF sur plusieurs fichiers, sans conversion effectuée ici |
| Changements suivis | 838 insertions, 108 suppressions dans les fichiers texte ; `backend/requirements.txt` est détecté binaire car UTF-16 |
| Seul ajout de cette mission | `docs/git-consolidation-01-plan.md` |

**Recommandation : deux commits futurs, après validation humaine :**

1. **Commit fonctionnel unique A+B+C**, 90 chemins exacts. Le code courant entrelace AUTH-MVP et AUTH-PERM dans des fichiers et imports partagés. Les trois groupes ci-dessous constituent des lots de revue, à ajouter ensemble pour ce commit.
2. **Commit documentaire D**, 13 chemins, dont ce plan.

**Onze chemins restent hors de ces commits : les cinq ACT-5 et six fichiers de diagnostic/récupération à revoir.** Tous les 113 chemins actuellement modifiés/non suivis sont ainsi classés exactement une fois ; ce plan porte le total à 114. Aucun fichier fonctionnel n'est proposé à la suppression.

L'état opérationnel AUTH-MVP et la recette visuelle/persistance AUTH-PERM sont ceux déclarés validés par l'utilisateur et documentés dans les rapports précédents. Cette mission n'a pas interrogé PostgreSQL ni renouvelé une recette applicative.

## 2. Pourquoi A, B et C doivent être consolidés ensemble

| Dépendance réelle | Conséquence pour le découpage |
| --- | --- |
| `app.b2b_runtime` modifié appelle `Permission.COMPANIES_UPDATE` et importe les chemins locaux ; `local_auth_runtime` importe le routeur `professional_business` | A sans C laisse du code partagé incomplet ; les chemins locaux non suivis sont indispensables. |
| `infra/development/auth_mvp.py::prepare_app` importe `app.company_permission_plan`, puis l'assemblage local | Le lanceur A nécessite les fichiers C même si l'on voulait livrer uniquement le mode local. |
| `backend/auth_mvp_migrations/env.py` et les révisions partagent la politique et les gardes AUTH-MVP/AUTH-PERM | L'environnement Alembic et ses deux nouvelles révisions doivent voyager avec leurs politiques. |
| `professional-auth.service.ts`, modèle et backend Angular contiennent connexion locale, lecture métier et méthodes de mise à jour | Fichiers B déjà mixtes ; pas de séparation A/B/C fiable par ajout de fichiers entiers en trois commits. |
| Les templates entreprise C utilisent `canUpdateCompany` et les contrôles de soumission ; l'intercepteur B transporte les API professionnelles | B et C doivent être présents pour compiler et conserver le comportement validé. |
| `local-auth.spec.ts` et les tests du lanceur couvrent les deux fonctionnalités | Séparer sans déplacer des blocs de code/tests produirait des validations intermédiaires trompeuses. |
| `manage.py` regroupe admission locale, droits UPDATE par colonne et compatibilité pg_dump/pg_restore explicitement opt-in | Ajouter ce fichier entier en A implique ces ajouts et leurs tests ; ils sont inclus dans le commit fonctionnel commun. |

Un découpage en trois commits indépendants nécessiterait une préparation supplémentaire de blocs de modifications et une validation de chaque état intermédiaire. **Ce n'est pas le plan proposé**, et aucun patch partiel n'a été créé. Les commandes ci-dessous n'ajoutent jamais ACT-5.

Messages recommandés :

- Commit 1 : **`feat(auth): consolider la connexion locale et la modification autorisée des entreprises`**.
- Commit 2 : **`docs(auth): conserver les procédures DEV et les résultats des nettoyages`**.

## 3. Listes exactes et commandes d'ajout futures

**Commandes à lire et à exécuter uniquement dans une future mission autorisée. Aucune n'a été exécutée ici.** Les tableaux PowerShell servent aussi de manifeste exact, sans ajout de répertoire entier, joker ni fichier ignoré forcé. Exécuter depuis la racine indiquée en tête.

### Groupe A — AUTH-MVP backend et outillage local nécessaire (28 fichiers)

Contient l'admission e-mail/mot de passe, les verrous de session PostgreSQL optionnels, le lanceur actif, les contrats locaux et les tests associés. L'outillage de sauvegarde locale et son opt-in de client 17.12 sont inclus car présents dans `manage.py` et couverts par les tests associés ; leur présence dans Git ne vaut pas autorisation de sauvegarder/restaurer.

```powershell
$groupeA = @(
  'backend/app/application_session_store.py'
  'backend/app/b2b_runtime.py'
  'backend/requirements.txt'
  'infra/development/manage.py'
  'tests/b2b_runtime/test_browser_auth.py'
  'backend/app/api/routes/local_auth.py'
  'backend/app/api/routes/local_auth_paths.py'
  'backend/app/auth_mvp.py'
  'backend/app/local_auth.py'
  'backend/app/local_auth_runtime.py'
  'backend/app/models/local_credential.py'
  'backend/auth_mvp_migrations/env.py'
  'backend/auth_mvp_migrations/review.sql'
  'backend/auth_mvp_migrations/versions/mvp_0001_local_auth.py'
  'backend/local_auth/install.apply.sql'
  'backend/local_auth/install.review.sql'
  'backend/local_auth/schema.sql'
  'infra/development/auth_mvp.py'
  'infra/development/local-auth.json.example'
  'infra/development/local_auth_backup.py'
  'infra/development/local_auth_contract.py'
  'infra/development/test_auth_mvp_launcher.py'
  'infra/development/test_backup_client_compat.py'
  'infra/development/test_local_auth_backup.py'
  'infra/development/test_local_auth_launcher.py'
  'tests/core/test_auth_mvp.py'
  'tests/core/test_local_auth.py'
  'tests/core/test_professional_business.py'
)
```

### Groupe B — Angular AUTH-MVP et navigation professionnelle (38 fichiers)

Contient connexion, transport FastAPI, session en mémoire, guards, contexte entreprise, dashboard et actions de navigation. Les modifications des templates sites/équipements/capteurs et du composant partagé page-header ferment les actions d'écriture non disponibles dans le parcours professionnel ; elles ne constituent pas un chantier métier supplémentaire.

```powershell
$groupeB = @(
  'frontend/angular.json'
  'frontend/src/app/app.config.ts'
  'frontend/src/app/app.routes.ts'
  'frontend/src/app/features/auth/fastapi-auth-readiness.service.ts'
  'frontend/src/app/features/auth/fastapi-professional-auth.service.ts'
  'frontend/src/app/features/auth/isolated-auth-configuration.ts'
  'frontend/src/app/features/auth/pages/professional-login/professional-login.component.html'
  'frontend/src/app/features/auth/pages/professional-login/professional-login.component.scss'
  'frontend/src/app/features/auth/pages/professional-login/professional-login.component.ts'
  'frontend/src/app/features/auth/professional-auth.model.ts'
  'frontend/src/app/features/auth/professional-auth.service.ts'
  'frontend/src/app/features/auth/professional-dashboard.guard.ts'
  'frontend/src/app/features/companies/pages/companies-list/companies-list.component.html'
  'frontend/src/app/features/dashboard/pages/dashboard/dashboard.component.html'
  'frontend/src/app/features/dashboard/pages/dashboard/dashboard.component.ts'
  'frontend/src/app/features/dashboard/pages/professional-dashboard.component.html'
  'frontend/src/app/features/equipments/pages/equipment-detail/equipment-detail.component.html'
  'frontend/src/app/features/equipments/pages/equipments-list/equipments-list.component.html'
  'frontend/src/app/features/sensors/pages/sensor-detail/sensor-detail.component.html'
  'frontend/src/app/features/sensors/pages/sensors-list/sensors-list.component.html'
  'frontend/src/app/features/sites/pages/site-detail/site-detail.component.html'
  'frontend/src/app/features/sites/pages/sites-list/sites-list.component.html'
  'frontend/src/app/layout/header/header.component.html'
  'frontend/src/app/layout/header/header.component.scss'
  'frontend/src/app/layout/header/header.component.ts'
  'frontend/src/app/layout/shell/shell.component.ts'
  'frontend/src/app/layout/sidebar/sidebar.component.html'
  'frontend/src/app/layout/sidebar/sidebar.component.ts'
  'frontend/src/app/shared/components/page-header/page-header.component.html'
  'frontend/src/app/shared/components/page-header/page-header.component.spec.ts'
  'frontend/src/app/shared/components/page-header/page-header.component.ts'
  'frontend/src/app/shared/pages/not-found/not-found.component.html'
  'frontend/src/app/shared/pages/not-found/not-found.component.ts'
  'frontend/local-auth-public/local-auth-profile.json'
  'frontend/src/app/features/auth/auth-deployment.local.ts'
  'frontend/src/app/features/auth/local-auth.spec.ts'
  'frontend/src/app/features/auth/professional-business.interceptor.ts'
  'frontend/src/app/features/auth/professional-workspace.guard.ts'
)
```

### Groupe C — AUTH-PERM, formulaire entreprise et opérations administratives revues (24 fichiers)

Contient plafond de permissions, ORM, validation des champs, route professionnelle de lecture/mise à jour, formulaire existant et refus d'accès, migration AUTH-PERM, plan ACL séparé et plan d'octroi administratif séparé. `companies:create` est une permission explicitement réservée, sans plafond B2B autorisant sa délégation ; le rôle `company_admin` seul ne confère aucun octroi.

```powershell
$groupeC = @(
  'backend/app/core/authorization.py'
  'backend/app/models/professional_account.py'
  'backend/app/schemas/company.py'
  'frontend/src/app/features/companies/pages/company-detail/company-detail.component.html'
  'frontend/src/app/features/companies/pages/company-detail/company-detail.component.scss'
  'frontend/src/app/features/companies/pages/company-detail/company-detail.component.spec.ts'
  'frontend/src/app/features/companies/pages/company-detail/company-detail.component.ts'
  'frontend/src/app/features/companies/pages/company-form/company-edit-page.component.spec.ts'
  'frontend/src/app/features/companies/pages/company-form/company-form-page.component.html'
  'frontend/src/app/features/companies/pages/company-form/company-form-page.component.ts'
  'tests/core/test_analysis_permission_migration.py'
  'backend/app/api/routes/professional_business.py'
  'backend/app/company_permission_plan.py'
  'backend/auth_mvp_migrations/companies_acl_fix.review.sql'
  'backend/auth_mvp_migrations/companies_acl_fix.review.sql.sha256'
  'backend/auth_mvp_migrations/companies_update.review.sql'
  'backend/auth_mvp_migrations/companies_update.review.sql.sha256'
  'backend/auth_mvp_migrations/company_admin_grant.review.sql'
  'backend/auth_mvp_migrations/company_admin_grant.review.sql.sha256'
  'backend/auth_mvp_migrations/versions/perm_0001_companies_update.py'
  'infra/development/company_acl_fix.py'
  'infra/development/test_company_acl_fix.py'
  'tests/core/test_company_permission_migration.py'
  'tests/core/test_company_updates.py'
)
```

### Ajout ciblé pour le commit fonctionnel A+B+C

Après lecture des trois manifestes précédents, et uniquement après nouvelle autorisation :

```powershell
# Précondition : même branche/HEAD approuvés et index vide avant l'ajout.
if ((git branch --show-current) -ne 'feature/auth-b2b-identity-access') {
  throw 'Branche inattendue'
}
if ((git rev-parse HEAD) -ne 'e90eb0aa242de52292e4bf1fa6bc78d07972e21a') {
  throw 'HEAD a changé : revoir le plan'
}
if (@(git diff --cached --name-only).Count -ne 0) {
  throw 'Index non vide : arrêt sans le modifier'
}
$lotFonctionnel = @($groupeA + $groupeB + $groupeC)
if ($lotFonctionnel.Count -ne 90) { throw 'Manifeste incomplet' }
if (@($lotFonctionnel | Select-Object -Unique).Count -ne 90) {
  throw 'Doublon dans le manifeste'
}
git add -- $lotFonctionnel
git diff --cached --check
git diff --cached --name-only
git diff --cached --stat
```

Le dernier contrôle doit montrer **exactement les 90 chemins A+B+C**, aucun ACT-5, fichier privé ou fichier en attente. En cas de différence : arrêter et diagnostiquer, sans reset/restore/clean/stash automatique. Ce plan ne fournit aucune commande de commit ou push à exécuter pendant la présente mission.

### Groupe D — Documentation (13 fichiers)

Les documents AUTH-LOCAL et AUTH-PERM retracent des étapes successives : ils doivent être conservés comme procédures datées et preuves, pas interprétés tous comme modes opératoires actuels. Les rapports CLEANUP sont utiles pour expliquer les suppressions déjà réalisées et attester la conservation des sources/ACT-5.

```powershell
$groupeD = @(
  'docs/auth-local-01.md'
  'docs/auth-local-01b.md'
  'docs/auth-local-01e.md'
  'docs/auth-perm-01.md'
  'docs/auth-perm-02-acl-activate.md'
  'docs/auth-perm-02-acl-fix.md'
  'docs/auth-perm-02.md'
  'docs/auth-perm-04.md'
  'docs/cleanup-01-inventory.md'
  'docs/cleanup-02-results.md'
  'docs/cleanup-03-code-review.md'
  'docs/cleanup-04-results.md'
  'docs/git-consolidation-01-plan.md'
)
# À lancer après le commit fonctionnel validé, avec index redevenu vide.
if (@(git diff --cached --name-only).Count -ne 0) {
  throw 'Index non vide : arrêt sans le modifier'
}
git add -- $groupeD
git diff --cached --check
git diff --cached --name-only
```

Message : **`docs(auth): conserver les procédures DEV et les résultats des nettoyages`**.

Les commandes opérationnelles de documents préparatoires ne doivent pas être rejouées : les migrations, corrections ACL et octrois déclarés déjà appliqués ne sont pas des étapes de cette consolidation. Le chemin local-auth IP et le lancement AUTH-MVP `--companies-update` décrits dans AUTH-PERM-04 et CLEANUP-04 prévalent sur les anciens exemples localhost et profils préparatoires. La validation visuelle plus récente est fournie par le contexte utilisateur ; elle n'a pas été répétée ici.

## 4. Fichiers en attente — hors commandes d'ajout

Ces six fichiers sont conservés sur disque, sans ajout ni suppression :

| Chemin exact | Motif de mise en attente |
| --- | --- |
| `infra/development/b2b_install_diagnostic.py` | Diagnostic de sources épinglées ; dépend de b2b_deployment ACT-5 modifié et d’une empreinte historique de manage.py. |
| `infra/development/test_b2b_install_diagnostic.py` | Diagnostic de sources épinglées ; dépend de b2b_deployment ACT-5 modifié et d’une empreinte historique de manage.py. |
| `infra/development/b2b_install_recovery.py` | Reprise administrative historique, dépend du diagnostic épinglé et de local_auth_restore ; hors parcours AUTH-MVP courant. |
| `infra/development/test_b2b_install_recovery.py` | Reprise administrative historique, dépend du diagnostic épinglé et de local_auth_restore ; hors parcours AUTH-MVP courant. |
| `infra/development/local_auth_restore.py` | Adaptateur de restauration d’une preuve historique précise ; exige HISTORICAL_MANAGER, différent du manage.py actuel. |
| `infra/development/test_local_auth_restore.py` | Adaptateur de restauration d’une preuve historique précise ; exige HISTORICAL_MANAGER, différent du manage.py actuel. |

Empreinte `manage.py` attendue par ces outils historiques : `01758620ee5e502c2f05cf9d20f387f767340bf2335db18c82edea8503830480`.
Empreinte actuelle : `40f577797d52437fd77488ba93ec0be77224a112af164fe1409dcd21af428914`.

Le diagnostic exige aussi pour `b2b_deployment.py` l'empreinte de la copie ACT-5 modifiée du worktree (`a39b43b…106a57ef6`), différente de HEAD. Un clone du seul commit fonctionnel ne contiendrait pas cette modification interdite. Le test de diagnostic attend par ailleurs un identifiant de ligne précis. Il serait trompeur de consolider ces outils comme opérationnels avec ce jeu de sources.

Aucun import de ces six outils n'a été trouvé dans le parcours A+B+C examiné ; leur maintien hors commit ne retire pas le code de l'application validée. Les tests qui leur sont associés restent avec eux. Une décision future doit déterminer leur valeur historique et leur qualification, **sans modifier ni intégrer ACT-5**. Aucun ajout n'est proposé tant que cette revue n'est pas faite.

Message envisageable seulement après qualification distincte : `chore(dev): documenter les outils historiques de diagnostic et de récupération`. Aucune commande `git add` n'est fournie pour ce lot bloqué.

## 5. ACT-5 — exclusion absolue

| Chemin exact | Statut initial | SHA-256 à préserver |
| --- | --- | --- |
| `infra/development/B2B_QUALIFICATION.md` | Modifié, non indexé | `80ae9cd012bc34982391148041ad11b5793df94359458797cc0cb70898b6cc8a` |
| `infra/development/b2b_deployment.py` | Modifié, non indexé | `a39b43b2846e5fbce5bb15f3f76323da021d3ef648a90aec2d0d927106a57ef6` |
| `infra/development/b2b_qualification.py` | Modifié, non indexé | `8422bda7d7e1d84090a2fb3724769fb5151d7c410c260556b6f8006e9960936d` |
| `infra/development/test_b2b_qualification.py` | Modifié, non indexé | `f4f0a8a0a1ba1adc7fa0f2c048dd2ceea84b7b7e1058eeebfc74d548ca2df9d3` |
| `infra/development/test_qualification_cycles.py` | Non suivi | `9c8801223c4f4e36be33c3ac220178eb78125bfff3b31dc38633332ccfeeb69a` |

Aucune commande de ce plan n'ajoute un parent global comme `infra/development`, ni l'un de ces fichiers. Ne pas les restaurer, effacer, déplacer, réindexer ou intégrer dans un commit. Le fait qu'ils restent modifiés/non suivis après les futurs commits est **attendu**, et ne doit pas être « corrigé » par une commande de nettoyage Git.

Les changements de qualification par cycles et destination de restauration présents dans ACT-5 sont identifiés comme un travail distinct ; ils ne sont pas assimilés à AUTH-MVP/AUTH-PERM.

## 6. Migrations et dépendances de reconstruction

Inclure dans le commit fonctionnel :

- `backend/auth_mvp_migrations/env.py`, les révisions `mvp_0001_local_auth.py` puis `perm_0001_companies_update.py`, leurs politiques Python, plans SQL de revue et empreintes.
- `backend/local_auth/schema.sql`, `install.review.sql`, `install.apply.sql` et `local_auth_contract.py` : contrats historiques utilisés par l'outillage et les tests, pas des fichiers temporaires.
- Conserver les ancêtres déjà suivis : migrations générales OIDC → comptes → sessions → `b2b_0002_analyze`. Ne pas confondre l'autre branche `p101_0001_operations`, également enfant de `b2b_0002_analyze`, avec une révision à appliquer pour AUTH-MVP.

Le code du lanceur configure plusieurs emplacements de versions ; la chaîne AUTH-MVP ne se reconstruit pas en copiant uniquement les deux nouveaux fichiers de révision. Les gardes d'autorisation explicite et la connexion administrative contrôlée font partie de la livraison. **Aucune migration n'a été exécutée ni requise par cette mission Git.**

Empreintes des plans SQL vérifiées en lecture seule contre leurs fichiers `.sha256` :

| Plan | SHA-256 complet, conforme |
| --- | --- |
| `companies_acl_fix.review.sql` | `79888da6d2025a2bb4ede54fa6c36b7afa287799f2f9a3d885a25fae8d1278ba` |
| `companies_update.review.sql` | `3f7d3405fc477108e6cd74f6b648f96835b422db763c784c5337b0b78665049a` |
| `company_admin_grant.review.sql` | `a0367f4e86bd793c6dc3957e7b1f21a494b8c0a6f906be2c6c40bb37059f422f` |

Les plans DEV contiennent des identités de destination et des préconditions administratives, pas des mots de passe de compte. Leur versionnement n'autorise aucune nouvelle exécution ni attribution de permission.

## 7. Secrets, nouveaux fichiers et livrables ignorés

### Revue des candidats non suivis

Les 60 chemins non suivis ont tous été classés : code, tests, modèles/contrats SQL, JSON publics/exemple et documentation, plus les exclusions explicites. Les nouveaux fichiers Python ont été analysés syntaxiquement sans import ni exécution. Les JSON public/exemple sont valides et ne contiennent que coordonnées de profil et références de fichiers TLS, aucune clé privée.

Recherche de motifs de clé privée, identifiant AWS, jeton GitHub, URL avec identifiants et hash Argon2 dans les fichiers modifiés/non suivis, sans affichage des valeurs. Une seule alerte : URL synthétique de refus dans `tests/b2b_runtime/test_browser_auth.py:333`, déjà présente dans HEAD, domaine réservé de test. Aucun secret réel identifié par cette recherche ciblée. Elle ne constitue pas un audit exhaustif de toutes les données ignorées ; `.env`, clés et configurations privées n'ont pas été ouverts.

`backend/requirements.txt` est déjà UTF-16 dans HEAD et dans le worktree : ajout logique unique **`argon2-cffi==25.1.0`**, aucune dépendance retirée. Git le présente comme binaire ; ne pas le réencoder ni ajouter une conversion automatique pendant cette consolidation.

### Exclusions et ressources ignorées utiles

| Chemin/périmètre exact | Utilité et décision |
| --- | --- |
| `backend/.env`, tout `.env` réel, `.env.*` privé | **Exclure**, configuration privée ; aucun `git add -f`. |
| `D:\integration\industrial-predict\development\`, `D:\IndustrialPredict-OIDC-Isolated\` | **Hors dépôt**, profils, TLS et preuves privés ; ne pas copier dans Git. Le modèle public `infra/development/local-auth.json.example` est inclus, pas son instance privée. |
| `frontend/dist/industrial-predict-ui-local-auth/` | **Préserver, exclure des commits** : build actif ignoré, 65 fichiers ; versionner ses sources et son marqueur public suffit à la reconstruction du profil. |
| Cinq anciens builds supprimés CLEANUP-04 | Aucune suppression Git à indexer, ils étaient ignorés ; ne pas les reconstruire pour ce plan. |
| `backend/artifacts/rul/rul_model.joblib` | **Livrable utile ignoré**, modèle utilisé par la fonctionnalité RUL historique ; conserver sur disque. Non nécessaire à AUTH-MVP/AUTH-PERM, provenance/versionnement du binaire à traiter séparément, sans ajout forcé ici. |
| `frontend/tmp/` | **3 177 fichiers ignorés** de preuves UI, scripts de qualification, journaux et anciens builds ; pas de fichier au nom auth/permission/ACL identifié. Leur valeur historique interdit une suppression implicite, sans justifier leur ajout au commit fonctionnel. |
| `frontend/tmp/ui-commits/button-files.json`, `creation-files.json`, `list.html`, `list.scss`, `list.spec.ts`, `worktree-hashes.json` dans le même répertoire | Ancienne préparation UI et empreintes, potentiellement utiles comme preuves ; conserver, exclure du staging courant, revue historique distincte. Aucun de ces fichiers n'est une dépendance nouvelle identifiée du runtime AUTH. |
| `frontend/.vscode/extensions.json`, `launch.json`, `mcp.json`, `tasks.json` dans le même répertoire | Configuration locale IDE ignorée ; conserver sans ajout. Ne pas copier les paramètres de connecteurs ou de machine dans les commits. |
| `backend/.venv/`, `frontend/node_modules/`, `data/raw/`, `data/processed/`, `data/features/`, `ml/models/` | Dépendances/données ignorées ; hors manifeste. Aucun nettoyage ni ajout forcé. |

La recherche des fichiers ignorés a utilisé les règles Git existantes et des métadonnées ciblées, sans changement de `.gitignore`. Aucun livrable AUTH inédit indispensable n'a été identifié hors des manifestes A/B/C ; les preuves et le modèle RUL restent explicitement préservés.

## 8. Contrôles effectués et preuves réutilisées

Effectués dans cette mission, sans service ni SQL :

- Branche, HEAD, statut court puis expansion des non-suivis, diff suivi/statistiques, index, règles et chemins ignorés.
- `git diff --check` réussi ; inspection logique du requirements UTF-16.
- **43 fichiers Python modifiés/non suivis** analysés par `ast.parse`, sans import de l'application, bytecode ou fichier de test créé.
- Dépendances/imports des ensembles A/B/C et des exclusions, graphes des révisions, JSON des profils, trois empreintes SQL, recherche ciblée de secrets.
- Comparaison finale des 1 053 fichiers préexistants suivis/non suivis et des 65 fichiers du build actif contre leurs empreintes initiales ; seul ce rapport doit être ajouté.

Résultats existants réutilisés, **non réexécutés** :

| Référence | Résultat documenté et limites |
| --- | --- |
| `docs/auth-local-01.md:82` | 122 tests backend + 34 sous-tests ; 163 tests Angular ; build local-auth réussi à cette étape, environnement synthétique indiqué dans le rapport. |
| `docs/auth-perm-01.md:96` et `:121` | 63 tests backend + 108 sous-tests ; 78 tests Angular sur trois fichiers ; build local-auth réussi. |
| `docs/auth-perm-02.md:206` | 44 tests ciblés de migration/contrats/écriture/lanceur réussis. |
| `docs/auth-perm-02-acl-activate.md:198` | 54 tests ciblés ACL/migration/lanceur réussis. |
| `docs/auth-perm-04.md:49` et `:57` | 35 tests backend et 78 tests Angular, dernière préparation de chargement documentée. |
| `docs/cleanup-04-results.md` | Préservation du build actif et de tous les fichiers préexistants ; trois GET TLS 200 après retrait des anciens builds. |
| Contexte utilisateur | AUTH-PERM validée visuellement et modification d'entreprise persistée ; aucune nouvelle interrogation de la base pour cette mission. |

Ces nombres concernent des campagnes datées et des périmètres qui se recouvrent : ils ne doivent pas être additionnés. Aucun résultat global de tests du futur arbre commité n'est inventé.

## 9. Ordre, risques et point d'arrêt

1. Faire valider ce manifeste et la fusion logique A+B+C en un commit.
2. Dans une mission ultérieure autorisée : revalider branche/HEAD, absence d'évolution du diff et index vide ; relire les 90 fichiers et leurs exclusions.
3. Utiliser uniquement l'ajout ciblé A+B+C, contrôler l'index exact, puis autoriser le commit fonctionnel avec le message indiqué.
4. Après ce commit et index vide, ajouter uniquement les 13 documents D, vérifier les chemins, puis autoriser le commit documentaire.
5. Laisser les cinq ACT-5 et les six outils en attente dans leur état initial. Une copie du dépôt sur HEAD seul ne capture pas ce travail restant : conserver le workspace, sans reset/clean/stash.
6. Ne commencer ni suppression/refactorisation des sources ni nouveaux rôles utilisateurs à l'issue de cette mission.

Risques restant à contrôler lors des futurs commits : état intermédiaire incomplet si A/B/C sont séparés, normalisation CRLF qui change des empreintes brutes, procédures historiques obsolètes interprétées comme actuelles, scripts administratifs épinglés hors lot, ajout accidentel d'un dossier parent ou d'un secret ignoré. Les manifestes exacts réduisent ces risques sans modifier les sources.

**État final : plan prêt pour revue humaine, aucun staging ni commit effectué.** Le lot historique de diagnostic/récupération demeure bloqué pour qualification distincte ; il ne bloque pas le plan du runtime fonctionnel. Ce rapport est le seul fichier créé, tous les fichiers préexistants, ACT-5 et l'index sont préservés.
