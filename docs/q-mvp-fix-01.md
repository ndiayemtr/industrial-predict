# Q-MVP-FIX-01 — corrections transversales

## Validation humaine et consolidation — 22 décembre 2026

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

Les scénarios FIX-01 T01–T07 et FIX-02 P01–P04 sont acceptés fonctionnellement.
Les mentions de recette attendue dans l’historique ci-dessous décrivent les
étapes antérieures à cette acceptation. Elles ne remplacent pas la décision
présente. Aucun nouveau test, build, redémarrage ou optimisation dans cette
consolidation. Les campagnes se recouvrent et ne sont pas additionnées.

Failure Risk — GO méthodologique / NO-GO opérationnel. Health Score — GO
descriptif uniquement. RUL — GO méthodologique / NO-GO prédictif et industriel.
Fraîcheur opérationnelle — NOT_QUALIFIED. Qualification industrielle différée.

Admission sécurisée des données industrielles externes ouverte, restauration
effective obligatoire avant pilote persistant, limites historiques PostgreSQL
et concurrence, couverture humaine multi-comptes et accessibilité non exhaustive,
et restauration Google non qualifiée restent conservées.

Voir le [bilan consolidé](q-mvp-qualification-transversale.md) et la
[matrice M/X](q-mvp-acceptance-matrix.md). Q-MVP-03 et Phase 14 restent ouverts.

## Historique technique avant validation finale


## Périmètre et diagnostic

Branche codex/q-mvp-02-transverse, base main
51e7647dd9da69a4c5fdc277c3ac78bb25822d9e. Le test transverse de Q-MVP-02
reste inchangé. Q-MVP-03 et la Phase 14 restent ouverts.

BUG-01 — le bearer était conservé uniquement en mémoire. initialize() déclarait
explicitement un état anonyme après rechargement, sans restauration serveur.
Les guards synchrones refusaient alors la route. Il ne s’agissait pas d’une
expiration serveur démontrée. Le transport métier appliquait le refus existant.

Le démarrage réel main.ts attend désormais la readiness puis la restauration
local-auth et la lecture du profil avant navigation initiale. Un message de
vérification est présent dans l’index pendant cette attente. Les appels sont
bornés, et une absence de session, une expiration ou une révocation restent
refusées. Les guards, le middleware READ_ONLY_WORKSPACE et les permissions
métier ne sont pas élargis. Les URL initiales et leur contexte sont conservés.

Le login local pose un cookie __Host-ip-local-session Secure, HttpOnly,
SameSite=Strict, Path=/, sans Domain. Le POST /api/v1/auth/local/session exige
l’origine exacte et refuse les requêtes cross-site, les en-têtes Authorization,
les paramètres de requête et les cookies ambigus. Il vérifie la session et les
appartenances via le runtime existant, puis restitue le bearer uniquement au
transport Angular en mémoire. Il ne prolonge pas la durée de session. Les API
métier continuent de réclamer leur bearer et leurs permissions. Le logout
révoque la session et efface le cookie. Aucun localStorage/sessionStorage ni
identifiant enregistré côté JavaScript. Les attributs cookie suivent les règles
[Set-Cookie documentées par MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie).

Une reconnexion locale après publication est nécessaire pour les anciennes
sessions qui n’ont jamais reçu ce cookie. Le profil Google reste désactivé avec
readiness 503 historique. Aucune qualification Google supplémentaire revendiquée.

BUG-02 — browser_profile remplissait displayName des entreprises avec null.
Le header utilisait activeCompany, qui est absent pour le lecteur sans droit
métier. Sa concaténation produisait Entreprise nºnull. Le profil local enrichit
maintenant uniquement les noms des appartenances actives, en une lecture en lot
sur Company. Le contrat existant displayName et les listes de droits restent
inchangés. Aucune permission de consultation industrielle n’est ajoutée.

Le header utilise le contexte autorisé sélectionné, avec repli sur l’unique
entreprise disponible. En l’absence de contexte il affiche Aucune entreprise
sélectionnée. Mes accès et le Dashboard professionnel utilisent également le nom.
Les sélecteurs existants reçoivent les noms via le même profil. Les identifiants
restent dans les URL, contrats et références d’audit nécessaires.

## Qualification technique

Passage final backend — 73 tests réussis, doubles de sessions/ASGI et SQLite
isolé, avec le test transverse Q-MVP-02. Aucune nouvelle qualification PostgreSQL.
23 avertissements datetime.utcnow historiques dans le test transverse.

Commande depuis la racine du dépôt

```powershell
backend/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider tests/core/test_local_auth.py tests/b2b_runtime/test_browser_auth.py tests/b2b_runtime/test_predictive_insights_routes.py tests/core/test_mvp_transverse.py
```

Passage final Angular — 212 tests réussis dans six fichiers, incluant attente
readiness, restauration valide, accès direct PI, contexte étranger, refus 401/403,
lecteur sans permission, contexte absent et sélection d’entreprise. Les guards,
le transport métier, Mes accès et PI-BUG-01 restent couverts.

```powershell
npm test -- --watch=false --include=src/app/features/auth/local-auth.spec.ts --include=src/app/features/auth/professional-auth.service.spec.ts --include=src/app/features/auth/fastapi-professional-auth.service.spec.ts --include=src/app/features/predictive-insights/insights.spec.ts --include=src/app/layout/header/header.component.spec.ts --include=src/app/features/auth/professional-access.spec.ts
```

Les premiers passages ont détecté des adaptations de doubles SQL et d’attentes
historiques, une inférence TypeScript trop étroite, l’interférence d’un initializer
partagé avec les harnais, ainsi que l’ordre de capture des exceptions de refus
401/403. Ces points ont été corrigés avant les passages finaux. Les campagnes
successives ne sont pas additionnées.

## Recette humaine ciblée proposée

1. Se reconnecter avec le compte administrateur autorisé après publication.
2. Ouvrir PI avec company_id=2, actualiser par F5, puis ouvrir directement le détail.
   Vérifier la conservation de la session, de la route et du contexte.
3. Vérifier le nom réel dans le header, Mes accès, les sélecteurs et les modules.
4. Se déconnecter et confirmer le refus des pages protégées.
5. Reconnecter le Lecteur sans permission, vérifier le nom dans le header et Mes
   accès, et le refus des espaces métier. Aucune attribution de droit demandée.
6. Si plusieurs appartenances existent, changer de contexte et vérifier le nom.
   Une URL d’entreprise étrangère doit rester refusée.

Aucune recette humaine ni clôture n’est déduite des tests. Failure Risk reste
GO méthodologique/NO-GO opérationnel, Health Score descriptif uniquement,
RUL GO méthodologique/NO-GO prédictif et industriel, fraîcheur NOT_QUALIFIED.
Qualification industrielle différée. Aucun entraînement, changement de données
ou de permissions DEV. ADMIN préservé. Aucun commit, merge ou push.

## Publication DEV vérifiée

Build local-auth unique réussi, candidat frontend/dist/q-mvp-fix-01-candidate.
Publication unique avec les mécanismes existants. FastAPI rechargé de PID
6748 vers 30736 par stop-dev.ps1 -KeepDatabase puis start-dev.ps1.
L’identité, le démarrage et le volume PostgreSQL restent identiques.

Entrée servie `main-YJZ5ZOOZ.js`, SHA-256 `805ccda06361c32323e73d3845e8325f243e1a0d008dbf15607f35672f68fe86`.
Module PI `chunk-WZEU7JBE.js`, empreinte servie conforme au candidat.
Health/readiness locale/plateforme et routes PI liste/détail à 200, readiness
Google à 503 attendu, API PI sans session et restauration sans cookie à 401.
Certificat vérifié avec la CA existante, sans désactivation TLS.

Les noms réels et la restauration F5 avec les comptes DEV nécessitent la
recette humaine. Aucun compte ni donnée DEV n’a été créé pour les vérifier.
La qualification de ces parcours dans un navigateur reste attendue.

## Fichiers de la mission

- `backend/app/api/routes/b2b_auth.py`
- `backend/app/api/routes/local_auth.py`
- `backend/app/api/routes/local_auth_paths.py`
- `backend/app/b2b_runtime.py`
- `frontend/src/app/features/auth/fastapi-professional-auth.service.spec.ts`
- `frontend/src/app/features/auth/fastapi-professional-auth.service.ts`
- `frontend/src/app/features/auth/local-auth.spec.ts`
- `frontend/src/app/features/auth/pages/my-access/my-access.component.html`
- `frontend/src/app/features/auth/professional-auth.model.ts`
- `frontend/src/app/features/auth/professional-auth.service.ts`
- `frontend/src/app/features/dashboard/pages/professional-dashboard.component.html`
- `frontend/src/app/layout/header/header.component.html`
- `frontend/src/index.html`
- `frontend/src/main.ts`
- `tests/core/test_local_auth.py`
- `docs/q-mvp-fix-01.md`

Le fichier préexistant tests/core/test_mvp_transverse.py est préservé,
SHA-256 `4f7d9aa63f534655ae5f9f068251387ad6a18102d8914fa3266f4addaca33383`. Main reste à 51e7647dd9da69a4c5fdc277c3ac78bb25822d9e.
Branche codex/q-mvp-02-transverse conservée, aucun commit/merge/push.
