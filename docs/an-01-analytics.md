# AN-01 — Analyses métier, livraison clôturée

## Clôture finale AN-01, FIX-01 et FIX-02 — 15/12/2026

Validation humaine finale déclarée par l’utilisateur le **15 décembre 2026**
pour AN-01, AN-01-FIX-01 et AN-01-FIX-02. Statut final du lot : **clôturé**,
effectif après réussite des quatre commits, de l’intégration `--ff-only` dans
`main` et de sa publication GitHub. Cette validation humaine ne remplace pas les
preuves techniques et ne constitue pas une qualification commerciale, industrielle
ou WCAG exhaustive.

Les six dimensions, périodes rapides/personnalisées, filtres, indicateurs,
distributions/histogrammes et navigations contextuelles sont acceptés. Les deux
anomalies et **AN-UX-01 à AN-UX-18** sont validés humainement sur le périmètre
livré. La cause initiale du scénario AN-BUG-02 n’a pas été reproduite avant
correction ; cette réserve diagnostique demeure malgré le parcours final correct.
Les scripts autonomes DEV sont inclus dans le lot. Aucune nouvelle correction.

Campagnes déjà réalisées, non cumulées : AN-01 24 backend, 3 PostgreSQL,
131 Angular ; FIX-01 153 Angular ; FIX-02 63 Angular et 10 tests de distribution
revérifiés. Build final et 91 ressources HTTPS conformes à la dernière publication.
Consolidation sans nouveau test/build/SQL/redémarrage/publication Angular.
Contrôle léger le 15/12 : PID 27660, health/readiness locale/plateforme HTTP 200,
bundle servi `main-SSPIJNYK.js`, SHA-256
`f30aaec2d4cb2422a5ac23551b3ee6f3dc5cdc2b7b1b56533f4e7b845bf4f787`.

Toutes les réserves restent maintenues, notamment 24 Dashboard bloqués en
préparation SQLite, catégories absentes du DEV testées uniquement en isolation,
provenance synthétique, limites des indicateurs/devise, WCAG non exhaustif et
qualification du démarrage Docker Desktop entièrement arrêté/redémarrage Windows
complet non démontrée. [Statut et réserves consolidés](project-status.md).
Prochaine fonctionnalité métier prioritaire : **Predictive insights**, non commencée.

## Historique avant consolidation

Les sections suivantes relatent les états et réserves au moment des livraisons.
Les mentions « recette attendue », « ouvert », anciens bundles/PID et absence de
commit concernent ces étapes historiques ; le statut ci-dessus fait référence.


## Mise à jour AN-01-FIX-02 — 14/12/2026

Les deux anomalies fonctionnelles sont confirmées résolues par l’utilisateur
sur ses parcours. Les sept finitions UI/UX (08, 12, 14–18) sont publiées dans DEV,
sans modification métier/backend. **63 tests ciblés réussis**, puis **10 tests de
distribution revérifiés** après ajustement du contraste ; campagnes non additionnées
aux 153 tests FIX-01 ni aux campagnes initiales.

Un seul build final, aucun redémarrage ; PID 27660 conservé. Bundle réellement
servi : `main-SSPIJNYK.js`, SHA-256
`f30aaec2d4cb2422a5ac23551b3ee6f3dc5cdc2b7b1b56533f4e7b845bf4f787`.
91 ressources HTTPS conformes et health/readiness locale/plateforme HTTP 200.
Les bundles/PID cités plus bas sont historiques. Données, ADMIN, TLS, scripts DEV
et autres modifications non consolidées préservés. La validation visuelle du
correctif reste exclusivement humaine ; **AN-01 n’est pas clôturé**.
[Rapport FIX-02, limites et recette finale](an-01-fix-02.md).


## Mise à jour AN-01-FIX-01 — 14/12/2026

La recette humaine initiale a validé les indicateurs, périodes, filtres et liens
Equipment Monitoring/Alertes/R102 sur les données observées. Le correctif intégré
livre les deux points de navigation/transfert et treize améliorations UI/UX.
**153 tests Angular ciblés réussis**, un seul build et une publication DEV ;
les campagnes initiales ci-dessous restent historiques et ne sont pas additionnées.
Bundle actif `main-LC3UGE54.js`, SHA-256
`4fe65cfe683ce29987b2f0ab9ff646e9ba9958f133ed22135d103c410ad5d0ea`,
PID 27660 inchangé ; 91 ressources HTTPS conformes, health/readiness HTTP 200.
Le bundle et le PID initiaux cités plus bas décrivent la première livraison.
Aucun changement des données, contrats backend, formules, permissions ou migrations.

Le cas Maintenance avec site explicitement sélectionné n’a pas été reproduit
avant correctif : son diagnostic reste réservé. Le transfert est désormais explicite
à partir du périmètre validé, avec résolution du parent si équipement seul.
La nouvelle recette humaine est attendue ; **AN-01 n’est pas clôturé**.
[Rapport détaillé et tableau des quinze points](an-01-fix-01.md).


Développement autorisé le 14 décembre 2026, depuis main
`a798e0b029c77108df70e477757e91f1cdb7af0a`, branche
`feature/an-01-analytics`. Aucun commit, merge, push ou clôture AN-01 avant
validation humaine et autorisation de consolidation.

## Périmètre livré

Page réelle « Analyses métier », route lazy `/analytics`, intégrée au shell
professionnel et à PREPARATION_ROUTES. Synthèse compacte, six sections métier,
graphiques quotidiens/distributions, classement, liens contextuels et états
chargement/erreur/vide/indisponible. Filtres entreprise/site/équipement et période,
30 jours par défaut, raccourcis 7/30/90 jours, période personnalisée au plus
365 × 24 heures. Date/heure UTC et fractions de seconde séparées ; heures non
inventées, offset et précision de l’URL conservés si inchangés.

Analytics est descriptif. Pas de prédiction, nouveau modèle, workflow, écriture
métier, migration, stockage, acquittement ou nouvelle évaluation R102.5.
Les indicateurs exclus sont MTBF/MTTR/ROI/disponibilité industrielle réelle,
économies évitées et nouveaux scores prédictifs. Le taux d’observations anormales
reste différé faute de qualification des preuves contradictoires.

## API et autorisation

GET `/api/v1/analytics`, dans le runtime professionnel existant, avant les routes
génériques. Paramètres obligatoires `company_id`, `start_time`, `end_time` ;
facultatifs `site_id`, `equipment_id`. Aucun autre paramètre ou doublon accepté.
Dates ISO avec T et offset explicite, jusqu’à six décimales, début inclus/fin
exclue, `début < fin <= calculated_at`, durée maximale 365 jours.
Les erreurs de période/combinaison site-équipement sont 422 ; session absente
401 ; autorisation/origine/périmètre refusé 403 ; défaillance de stockage ou preuve
non fiable refusée via le mécanisme de sécurité existant.

Permissions cumulées : `companies:read`, `assets:read`, `measurements:read`,
`predictions:read`. Ni `maintenance:write` ni `predictions:analyze` nécessaires.
Session professionnelle, origine, contexte X-Company-ID et rattachements validés
côté serveur avant agrégation. Aucun grant, compte, rôle ou permission élargi.
Guard, menu, transport et admission serveur raccordés explicitement.

DTO `AnalyticsRead` : scope/period, equipment/signals, alerts, maintenance,
effectiveness, documentation, data, ranking et facettes sites/équipements.
Chaque ratio transporte numerator/denominator/percentage ; chaque moyenne
transporte valeur, unité, effectif valide, effectif éligible et couverture.
Dénominateur nul → null. Le backend ne réalise aucun arrondi Analytics ; seules
les valeurs de présentation sont arrondies en français.

## Définitions et sources

| Bloc | Règle exacte et limite |
|---|---|
| Équipements | Statuts Dashboard actuels ; opérationnels / total. Signaux de la projection SQL EM-01 sur tout le périmètre, sans lire ses historiques plafonnés. ANOMALY et ACTION_REQUIRED se recoupent ; INSUFFICIENT_DATA n’est pas un état normal. |
| Alertes | Projection canonique AL-01 : une mesure par alerte, première date de détection enregistrée dans la période. Nouvelles/acquittées et sévérité actuelles de cette cohorte ; inconnu reste UNAVAILABLE. Série quotidienne UTC avec jours à zéro. Acquittées / total. |
| Délai d’acquittement | Moyenne des différences acknowledged_at − detected_at, seulement si detected_at <= acknowledged_at <= calculated_at. Valeur en secondes dans l’API, heures à l’écran ; effectif et couverture des dates valides parmi les acquittées, sans assimiler les nouvelles à zéro. |
| Maintenance actuelle | Ouvertes planned/in_progress, retard de démarrage planned sans started_at avec planned_at antérieur au calcul, dossiers sans planification ; reprise du Dashboard. |
| Maintenance sur période | completed_at dans la période et statut completed ; répartition par type et corrective / total. Date de création distincte. Série quotidienne de clôtures. |
| Durée qualifiée | Moyenne completed_at − started_at, seulement pour MaintenanceExecution completed/version 2, même entreprise/équipement et dates identiques à MaintenanceRecord, valides et ordonnées. Couverture parmi toutes les clôtures de la période. Durée écoulée, pas temps actif ou MTTR. |
| Transformation R102 | Recommandations enregistrées dans la période dont le suivi actuel est ACTION_REQUIRED ; proportion ayant un lien valide vers une intervention. Recommandations distinctes, sans nouvelle analyse. |
| Classement | Équipements classés par nombre décroissant d’alertes distinctes de la cohorte, ID croissant à égalité. Top 20 explicite, total d’équipements concernés exposé ; cette limite n’affecte aucun agrégat. |
| R102.5 | Interventions terminées de la période avec dates de démarrage/clôture disponibles et ordonnées : éligibles au cycle d’évaluation. Dernière séquence disponible au calcul par intervention, preuve/empreinte/règle contrôlées. Evaluées / éligibles ; sans évaluation séparé d’INSUFFICIENT_DATA. Jamais de retour à une ancienne évaluation favorable ni de taux global d’efficacité. |
| Arrêts et coûts | Somme des downtime_minutes valides des clôtures de la période et couverture. Zéro dossier → somme 0, ratio null ; dossiers sans valeur valide → somme null ; sinon somme partielle explicite. Heures = minutes / 60 sans arrondi serveur. Coûts : couverture des valeurs finies positives ou égales à zéro, aucun total monétaire ni devise inventée. Les arrêts déclarés peuvent se chevaucher. |
| Qualité/couverture | Équipements avec capteur actuellement actif / équipements ; capteurs actuellement actifs ayant émis dans la période / actifs ; nombre de mesures et qualité good déclarée / mesures. Mesures distinctes ayant au moins une analyse admissible persistée / mesures sur la période de mesure, sans inférer une normalité pour les autres. |
| Provenance | Distribution des preuves d’analyse admissibles dans la période de mesure : SYNTHETIC, DECLARED_NON_SYNTHETIC, UNKNOWN. Les témoins multiples restent multiples dans ce seul comptage documentaire, pas dans les alertes ou observations. Déclaré non synthétique ne prouve pas l’authenticité. |

État actuel, événements de la période et dernière évaluation connue sont
explicitement distingués. Le GET ne reconstitue pas un état historique du parc.
Un horodatage de calcul commun est utilisé pour Dashboard et les nouveaux blocs.

## Réutilisation et fichiers

Backend : nouveaux `app/api/routes/analytics.py`, `app/services/analytics.py`,
`app/schemas/analytics.py` ; raccordement `app/local_auth_runtime.py`.
DashboardService conservé comme service canonique : deux options internes
compatibles permettent d’utiliser le même calculated_at et d’omettre les
dernières mesures inutiles à Analytics. Les appels Dashboard existants gardent
leurs valeurs par défaut. Les ratios Analytics sont restitués sans l’arrondi
historique Dashboard. DTO Dashboard, projections EM-01/AL-01, tables R102,
MaintenanceExecution et validation d’empreinte R102.5 réutilisés.

Frontend : nouveau `features/analytics/` (routes, composant TS/HTML/SCSS, service
API, modèle/validation DTO, tests et fixture isolée). Navigation/configuration
des routes, guard, sidebar, icône, interceptor et admission FastAPI transport
étendus. La fixture est construite à partir de données isolées de tests,
pas d’une capture DEV et n’est pas chargée par l’application.
DailyVolumeChart existant paramétré (titre/libellés/état vide/table exacte
repliable), valeurs par défaut Dashboard conservées et testées. Aucun nouveau
graphique externe. Nebular, PageHeader, DashboardKpiCard, DistributionChart,
LoadingState/ErrorState, helpers Mesures/Maintenance et tokens/mixins SCSS
réutilisés ; styles locaux, aucun changement de stylesheet global.

## Tests réellement exécutés — campagnes séparées

- **Backend final : 24 réussis**, `tests/core/test_analytics.py` et
  `tests/b2b_runtime/test_analytics_routes.py`, 407 dépréciations historiques
  datetime.utcnow. Agrégations, déduplication, cohortes, UTC/offset/microsecondes,
  365 jours, date future, somme 0/null, ratios non arrondis, dernière évaluation,
  preuve corrompue, périmètres et quatre permissions, admission réelle du runtime
  assemblé avec sessions/SQL isolés, absence de commit.
- **PostgreSQL final : 3 réussis**, `tests/analytics_postgres/test_analytics.py`,
  19 mêmes dépréciations. Schéma an01_test_<uuid> jetable, aucun INSERT/UPDATE
  sur public ni appel des séquences métier. Contraintes copiées intactes,
  compteurs/borne exclue/microsecondes, fuseau de session Pacific/Auckland,
  déduplication, dernière évaluation, isolation entreprise et contrat Dashboard
  par défaut avec derniers relevés. Schéma supprimé après la campagne.
- **Angular final : 131 réussis, quatre fichiers** : analytics.spec.ts,
  daily-volume-chart.component.spec.ts, app.routes.spec.ts, local-auth.spec.ts.
  Arbre PREPARATION_ROUTES réel et composants lazy, chacun des quatre droits,
  menu actif, transport bearer de lecture, paramètres précis, périodes rapides,
  réinitialisation atomique, filtre parents, changement d’entreprise/annulation,
  KPI, six sections, erreurs, ratios indisponibles, graphiques et liens métier.
  JSDOM/fixtures HTTP uniquement ; aucun navigateur ni appel DEV.

Les campagnes ne sont pas additionnées ni cumulées avec les livraisons antérieures.
Les essais ont corrigé des fixtures pour respecter les CHECK PostgreSQL, une
assertion de flottant et une réinitialisation Angular à deux navigations. La
boucle asyncio Windows nécessitait son socket local hors du bac à sable ; aucun
réseau DEV utilisé par les tests backend isolés.

**Réserve de compatibilité : 24 tests historiques Dashboard échouent avant les
assertions**, à la préparation SQLite `Base.metadata.create_all`, sur les
contraintes PostgreSQL antérieures (`~`/interval, tables de sessions/P101).
Même blocage lors de leur exécution séparée ; ces tables/contraintes ne sont pas
modifiées par AN-01. Pas de correction de cette infrastructure historique dans
ce chantier. Le comportement Dashboard réutilisé a été qualifié séparément sur
PostgreSQL réel dans la campagne de trois tests ci-dessus.

## Build, assemblage et publication

Un build local-auth réussi en **27,328 s** :
`npm run build -- --configuration local-auth --output-path dist/an-01-candidate`.
Bundle `main-GJUSLXKM.js`, SHA-256 :

```text
2fa7d40c79c5fb47bed821bcc6e009a72978a694f6d7339c786c0db7bc4de471
```

Assemblage du lanceur réel qualifié avant activation ; GET Analytics/Alertes
sans session refusés en 401, distinctement des tests autorisés isolés.
Projections réelles avec le rôle app exécutées en transaction READ ONLY, sans
fabriquer ni récupérer une session humaine. Ces lectures ne sont pas une recette
HTTP authentifiée ou une validation visuelle.

Au contrôle d’activation, le PID historique 18148 était absent et aucun listener
n’était présent sur 4443 ; HTTPS refusait la connexion (10061), avant toute
opération d’arrêt. Activation avec le lanceur existant, sans arrêt de processus :
wrapper 4308, FastAPI **PID 13908**. PostgreSQL, TLS, comptes, RBAC, configuration
et worktree ADMIN conservés. Anciens assets et index de retour préservés ;
assemblage précédent disponible localement pour retour applicatif sans données.

**Publication vérifiée** : 91 ressources récupérées en HTTPS et comparées à
leurs SHA-256 candidats ; index `/analytics?company_id=2` conforme, main et styles
reconfirmés après la boucle complète. Health, readiness locale/plateforme et
pages Analytics/Alertes/Prédictions : HTTP 200. GET Analytics/Alertes sans session :
401. PID 13908 confirmé ; zéro exception ASGI et zéro nouveau Windows 10054 dans
le journal d’activation, sans lever la réserve historique.

Empreintes des 17 tables métier/comptes/permissions et révisions historiques
inchangées ; acquittements et événements R102 également comparés avant/après.
Aucun schéma an01_test_ restant, aucun changement PostgreSQL/TLS/configuration/
ADMIN. Branche et HEAD/main de référence conservés, index non préparé.
Une erreur de syntaxe dans un contrôle SQL de métadonnées a été corrigée dans
l’outil local de vérification après la boucle HTTPS ; aucun changement applicatif,
build ou nouvelle activation nécessaire. Aucun retour arrière exécuté.

Les réponses autorisées sont qualifiées par les tests ASGI isolés et les
projections SQL app réelles. L’appel HTTPS avec une session humaine et le rendu
Angular authentifié restent à vérifier pendant la recette utilisateur ; aucune
session humaine n’a été fabriquée, récupérée ou journalisée.
Artefacts opérationnels sous `frontend/dist/an-01-activation/`, ignoré par Git.

## Recette humaine — données existantes, aucune création requise

Après publication, actualiser une fois le document Angular, se reconnecter dans
DEV si nécessaire, puis ouvrir **https://127.0.0.1:4443/analytics?company_id=2**,
menu « Analyses métier ». Aucun Computer Use ou parcours navigateur automatisé
réalisé par Codex. Validation humaine attendue ; AN-01 non clôturé.

Lecture de référence du 14/12/2026 vers 16:24 UTC, 30 jours :

| Contrôle | Attendu sur ce jeu inchangé |
|---|---|
| A — Parc actuel | 1 équipement opérationnel / 1 ; anomalie 1, action requise 1, insuffisant 0. Les deux premiers signaux se recoupent. |
| B — Alertes | 2 au total, nouvelle 1, acquittée 1, taux 50 %, gravité indisponible. Délai moyen environ 143,04 h, 1 date valide / 1 acquittée. |
| C — Maintenance | Ouverte 1, retard 0, planifiée sans date 1. Terminées 5 : préventives 4, corrective 1, part corrective 20 %. Transformation R102 3/3. Classement G301 : 2 alertes. |
| D — R102.5 | Éligibles 5, évaluées 2 (40 %), sans évaluation 3 ; dernières évaluations INSUFFICIENT_DATA 2. Aucune efficacité globale affichée. |
| E — Documents | Arrêts déclarés 180 min / 3 h, couverture 5/5 ; coûts renseignés 5/5 sans montant ni devise inventée. |
| F — Données | 11 mesures ; analyse persistée sur 1/11 (9,09 %). Équipement couvert 1/1 ; capteurs actifs ayant émis 1/2. |

Les références temporelles changent avec la date de recette : les valeurs
doivent être comparées sur la même période. #29 appartient à la cohorte d’alertes
par première détection, mais sa mesure du 11 novembre est hors des 30 jours :
le nombre d’alertes et la couverture des analyses n’ont pas le même dénominateur.

Comparaison des raccourcis sur la même lecture du 14/12/2026 (jeu inchangé) :

| Période | Alertes détectées | Interventions terminées | Mesures |
|---|---:|---:|---:|
| 7 jours | 0 | 5 | 0 |
| 30 jours | 2 | 5 | 11 |
| 90 jours | 2 | 5 | 28 |

Les deux interventions évaluées restent dans ces trois cohortes de clôture.
Le signal actuel ANOMALY de G301 peut rester présent même avec zéro alerte
détectée et zéro mesure dans les sept derniers jours ; son ancienneté ne doit
pas être confondue avec une nouvelle observation.

Parcours : vérifier les six sections et libellés temporels ; modifier site/
équipement puis périodes 7/30/90 et bornes personnalisées UTC ; vérifier erreurs
et réinitialisation ; ouvrir tableaux quotidiens exacts ; suivre G301 vers EM-01,
Alertes #40/#29, Prédictions/R102 et Maintenance. Le lien Maintenance conserve
le périmètre sans appliquer la période à created_at. Ne pas acquitter #29,
modifier #40, lancer P101 ni cliquer une nouvelle évaluation R102.5.
Vérifier clavier/contrastes/largeurs utiles et accès selon les comptes disponibles.

## Réserves maintenues

Données synthétiques, absence de qualification industrielle/causalité réelle,
devises et disponibilité réelle non établies. Dernière évaluation sélectionnée
sans preuve de comparabilité globale, pas de taux d’efficacité. Top classement
limité explicitement à 20. Multipage, comparaison multi-comptes/multi-entreprises,
responsive/accessibilité non exhaustivement qualifiés humainement en DEV.
Readiness Google 503 désactivée et incident Windows 10054 historiques ; réserves
antérieures EM-01/AL-01/R102/AUTH/ADMIN et préparation SQLite Dashboard conservées.
La livraison DEV n’est ni une clôture AN-01 ni une qualification commerciale ou
de production complète.

## Commandes de qualification finale

```text
backend/.venv/Scripts/python.exe -m pytest tests/core/test_analytics.py tests/b2b_runtime/test_analytics_routes.py -q --tb=short

PYTHONPATH=backend;infra/development
AN01_POSTGRES_QUALIFY=1
AN01_DEV_CONFIG=D:/integration/industrial-predict/development/config.json
backend/.venv/Scripts/python.exe -m pytest tests/analytics_postgres/test_analytics.py -q --tb=short

npm test -- --watch=false --include=src/app/features/analytics/analytics.spec.ts --include=src/app/features/dashboard/components/daily-volume-chart/daily-volume-chart.component.spec.ts --include=src/app/app.routes.spec.ts --include=src/app/features/auth/local-auth.spec.ts
```

Les trois variables PostgreSQL sont des variables d’environnement pour le test
opt-in, pas une modification du service ou de sa configuration. Aucun secret,
certificat ou sauvegarde destiné au dépôt ; les artefacts de publication restent
locaux et ignorés par Git.
