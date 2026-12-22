# Q-MVP-FIX-02 — performance du rechargement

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


## Référence et réserves

Branche codex/q-mvp-02-transverse, main/HEAD à
51e7647dd9da69a4c5fdc277c3ac78bb25822d9e. FIX-01 et le test transverse sont
préservés. FIX-01 est validé humainement sur T01 à T07. La présente livraison
attend sa recette humaine. Q-MVP-03 et la Phase 14 restent ouverts.

## Causes établies

Le middleware enforce_target de manage._runtime_app effectuait une qualification
SQL complète de destination/TLS/schéma/ACL sur chaque ressource publique du SPA.
Sur le DEV avant correction, un HTML ou JS public coûtait environ 0,6 seconde.
Les guards profile.check/login.check et dashboard_guard rappelaient ensuite
la même qualification dans la requête auth déjà contrôlée par le middleware.
La readiness locale mesurée prenait environ 2 secondes.

La restauration calculait également browser_profile, puis le jetait. Angular
appelait ensuite /me pour recalculer ce profil et les noms des entreprises.
Cette lecture et sa qualification réseau étaient redondantes.

Le démarrage Angular attendait ces étapes avant d’ouvrir la route, avec un
simple texte initial. Les 40/45 secondes sont des observations humaines reçues.
La contribution exacte de chaque étape à ces durées globales n’a pas été capturée
avant correction dans un navigateur authentifié. Les mesures techniques
ci-dessous identifient les coûts établis sans prétendre reconstruire cette trace.

## Corrections ciblées

Les GET/HEAD publics du SPA local déjà installé ne font plus de lecture SQL.
Ils restent publics, sans donnée tenant, avec les vérifications d’origine et de
binding du middleware local_surface, le même répertoire statique et la même CSP.
Les chemins API, auth, diagnostics et health conservent leur qualification SQL.
Les profils non locaux gardent le comportement précédent.

La preuve complète de qualification est partagée uniquement à l’intérieur d’une
requête HTTP, via un contexte isolé réinitialisé en sortie. Aucune durée de cache
ni preuve réutilisée entre requêtes. Les sessions, appartenances, verrous et
permissions continuent d’être vérifiés par les services habituels. Un échec de
qualification bloque l’API, y compris après une requête précédente réussie.

La réponse du POST local/session inclut le profil serveur déjà vérifié. Angular
valide ce profil avec le parseur existant et n’appelle plus /me au rechargement.
Le login interactif et les actualisations explicites du profil gardent /me.
Les attributs du cookie et la révocation restent ceux de FIX-01. Aucune durée
serveur ni permission modifiée.

L’écran initial reprend le monogramme IP, les couleurs et espacements du design
system, et le motif de l’indicateur LoadingState. Il est centré, respecte la
préférence de réduction du mouvement et propose un lien de reprise même si les
scripts ne chargent pas. Un échec de bootstrap affiche un message explicite.
Le flux de restauration est borné à 15 secondes au total, avec sortie sur un
état d’authentification indisponible et refus des routes protégées.

## Méthode et mesures avant

HTTPS avec CA existante, httpx trust_env=False, connexion réutilisée, aucune
session humaine, aucune exécution navigateur. Deux passages par endpoint.
Les mesures de restauration/profil ci-dessous sont des refus sans session et
ne mesurent pas une authentification valide.

| Lecture | Passage 1 ms | Passage 2 ms |
| --- | ---: | ---: |
| /connexion | 679,60 | 587,92 |
| main-YJZ5ZOOZ.js | 609,36 | 593,64 |
| readiness locale | 1906,99 | 2062,97 |
| readiness Google, 503 attendu | 1899,02 | 2100,91 |
| restauration sans cookie, 401 | 2258,74 | 2618,70 |
| /me sans bearer, 401 | 659,92 | 671,39 |

Le graphe statique initial est construit depuis les ressources de l’index et
leurs imports JS statiques. Téléchargement avec six connexions, sans imports
paresseux de route ni exécution Angular. Avant — 14 fichiers, 766609 octets,
3413,57 ms. Le script de mesure et ses résultats locaux sont conservés sous
frontend/dist/q-mvp-fix-02-activation, hors Git.

## Instrumentation pour la recette humaine

Les en-têtes Server-Timing exposent les durées sql_qualification et application,
plus profile et session_read sur une restauration réussie. Aucune identité,
aucun jeton ni URL privée n’est enregistré par cette instrumentation.

Les entrées Performance locales ip:angular:initialization,
ip:angular:bootstrap, ip:auth:readiness-local, ip:auth:readiness-google,
ip:auth:restore, ip:auth:profile et ip:navigation permettent de distinguer les
phases. ip:auth:profile concerne les appels /me encore nécessaires hors
restauration. La récupération du profil au rechargement est incluse dans la
restauration et détaillée côté serveur. Les mesures imbriquées ne s’additionnent
pas. Les ResourceTiming du navigateur décrivent chargement, attente et transfert.

Sans session humaine et sans navigateur, le coût réel d’analyse/exécution JS,
le rendu final et la restauration authentifiée ne sont pas mesurés dans cette
mission. La cible d’affichage sous 3 secondes devra être confirmée humainement.

## Tests exécutés

77 backend réussis. Les quatre tests de performance du runtime vérifient
ressource publique sans SQL, API bloquée si qualification invalide, preuve fraîche
à chaque requête et isolation concurrente. Les 73 tests d’authentification,
routage et cohérence antérieurs sont conservés dans cette campagne ciblée.

```powershell
backend/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider -o 'pythonpath=backend tests infra/development' infra/development/test_local_auth_launcher.py::RequestQualificationPerformanceTests tests/core/test_local_auth.py tests/b2b_runtime/test_browser_auth.py tests/b2b_runtime/test_predictive_insights_routes.py tests/core/test_mvp_transverse.py
```

155 tests Angular ciblés réussis. Régression vérifiant restauration avec profil,
sans second /me, profil invalide refusé, délai global borné, entreprise étrangère,
lecteur sans permission, noms et contrôles existants.

```powershell
npm test -- --watch=false --include=src/app/features/auth/local-auth.spec.ts --include=src/app/features/auth/fastapi-auth-readiness.service.spec.ts --include=src/app/features/auth/fastapi-professional-auth.service.spec.ts --include=src/app/features/predictive-insights/insights.spec.ts
npm run build -- --configuration local-auth --output-path dist/q-mvp-fix-02-candidate
```

Un seul build de livraison et une seule publication sont prévus pour ce candidat.
Aucun test navigateur, Computer Use, campagne ML, entraînement, nouvelle
infrastructure, donnée ou permission DEV. Les réserves ML et industrielles,
la fraîcheur NOT_QUALIFIED et la readiness Google 503 restent maintenues.

## Recette humaine ciblée

1. Avec la session locale valide de FIX-01, ouvrir PI puis faire F5. Chronométrer
   jusqu’à la liste utilisable. Vérifier route, entreprise et nom conservés.
2. Refaire sur un détail autorisé et une entreprise étrangère. Vérifier le refus.
3. Vérifier l’écran d’attente, le clavier et la reprise si le service est indisponible.
4. Se déconnecter, vérifier le refus, puis reconnecter le Lecteur sans permission.
5. Si un délai dépasse 3 secondes, relever les durées ip: et Server-Timing dans
   DevTools sans partager les en-têtes Authorization, Cookie ou le corps du POST
   de restauration. Celui-ci contient un jeton de session et le profil.

## Publication et mesures après

Build et publication uniques réussis. FastAPI rechargé de 30736 à
28516, PostgreSQL conservé en fonctionnement. Identité/démarrage/volume
PostgreSQL et ADMIN préservés. Entrée `main-VU45WG75.js`, SHA-256
`b4fc3687a2ed41844194d79d11fc58cd23462ec3fd5b6f36f273f5daff1f26c8`. Module PI `chunk-PZZ7BYJM.js`, empreinte HTTPS conforme.
Les trois health/readiness locales sont à 200, Google à 503 attendu, API PI
sans session et restauration sans cookie à 401. Routes PI et bundles à 200.

Après — graphe de 14 fichiers, 768628 octets,
96.97 ms, contre 3413.57 ms avant. Gain de
97.16 % sur cette mesure de transport statique.
Même méthode et six connexions, code JS non exécuté. Deux passages par endpoint
après publication, avec les mêmes précautions que les mesures avant.

| Lecture | Après passage 1 ms | Après passage 2 ms |
| --- | ---: | ---: |
| /connexion | 11.04 | 3.53 |
| /main-VU45WG75.js | 4.26 | 3.99 |
| /api/v1/auth/local/readiness | 718.77 | 585.26 |
| /api/v1/auth/readiness | 574.14 | 748.78 |
| /api/v1/auth/local/session | 672.08 | 573.79 |
| /api/v1/auth/me | 657.95 | 640.65 |

La lecture /me sans bearer reste vers 0,65 seconde : son refus précédait déjà
les qualifications auth internes. Ce contrôle témoin confirme que les mesures
ne représentent pas une accélération uniforme ou une suppression des gardes API.
Les Server-Timing montrent environ 0,57–0,74 seconde de qualification SQL complète
par requête API après correction. Ce coût et les lectures métier subsistent.

L’objectif inférieur à trois secondes est démontré pour le téléchargement du
graphe statique mesuré, mais pas pour l’affichage authentifié complet. Le rendu,
l’exécution JavaScript et les données de la session humaine ne sont pas mesurés
par le client HTTP. La recette doit confirmer ou chiffrer l’écart résiduel.

Pour relever uniquement les mesures locales sans exporter de secret, l’utilisateur
peut consulter les entrées ip: dans DevTools après F5 avec cette expression.

```javascript
performance.getEntriesByType('measure')
  .filter(entry => entry.name.startsWith('ip:'))
  .map(entry => ({ phase: entry.name, ms: Math.round(entry.duration) }))
```

## Fichiers concernés par FIX-02

- infra/development/manage.py
- infra/development/test_local_auth_launcher.py
- backend/app/api/routes/local_auth.py
- tests/core/test_local_auth.py
- frontend/src/app/features/auth/auth-startup-timing.ts
- frontend/src/app/features/auth/fastapi-auth-readiness.service.ts
- frontend/src/app/features/auth/fastapi-professional-auth.service.ts
- frontend/src/app/features/auth/professional-auth.service.ts
- frontend/src/app/features/auth/local-auth.spec.ts
- frontend/src/main.ts
- frontend/src/index.html
- frontend/src/styles.scss
- docs/q-mvp-fix-02.md

Les autres changements FIX-01 sont conservés. Le test transverse garde son
empreinte 4f7d9aa63f534655ae5f9f068251387ad6a18102d8914fa3266f4addaca33383.
HEAD/main restent à 51e7647dd9da69a4c5fdc277c3ac78bb25822d9e, branche
codex/q-mvp-02-transverse. Aucun commit, merge ou push. Q-MVP-03 et Phase 14
restent ouverts. Aucun affichage navigateur réel ni résultat humain déclaré acquis.
