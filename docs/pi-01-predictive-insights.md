# PI-01 — Predictive Insights

Clôture officielle validée humainement le **21 décembre 2026** pour PI-01,
PI-BUG-01 et PI-01-FIX-01. Les parcours vérifiés et les 17 améliorations UI/UX
sont acceptés. Branche `codex/pi-01-predictive-insights`, base
`c9ef81180c9ca2bcb40025dc77a047a177ac03ca`.

**Failure Risk — NO-GO opérationnel. Health Score — GO descriptif uniquement.
RUL — NO-GO prédictif et industriel. Fraîcheur opérationnelle — NOT_QUALIFIED.**
La qualification industrielle reste différée jusqu’à un pilote adapté.

Les sections de campagne ci-dessous retracent les étapes et leurs états à la date
de livraison. La présente clôture remplace leurs attentes de validation humaine.

## Contrat de lecture

| Accès | Périmètre |
| --- | --- |
| `GET /api/v1/predictive-insights` | Entreprise active, filtres optionnels `company_id`, `site_id`, `equipment_id`, pagination `page` / `page_size` (maximum 100). Indicateurs sur tout le périmètre après filtres et avant pagination. |
| `GET /api/v1/predictive-insights/{equipment_id}` | Équipement de l'entreprise active, contrat `observable_condition` d'EM-01, références par observation, actions ouvertes et historique lié. Seul `company_id` est accepté comme paramètre. |
| Angular `/predictive-insights` et `/predictive-insights/:equipmentId` | Navigation professionnelle, filtres, indicateurs et liste, preuves et liens contextuels. Le shell réel, `PREPARATION_ROUTES`, le transport session et le fallback SPA sont raccordés. |

L'isolation repose sur le même mécanisme qu'EM-01 et les trois permissions
`assets:read`, `measurements:read` et `predictions:read`. L'entreprise
est établie par la session et l'en-tête professionnel. Les filtres étrangers
sont refusés. Le détail d'un équipement étranger est indistinguable d'un
équipement absent. Les liens ouvrent les parcours existants avec leurs
propres contrôles de session et de périmètre.

La liste réutilise les mesures et témoins P101/R102 d'EM-01. Elle compte les
dernières observations analysées et évalue leurs votes avant pagination. Un
écart statistique concordant et admissible à la description suffit à signaler
un écart sur l'équipement. Une absence d'écart exige un résultat descriptif
sur chaque capteur. Le tri place les actions existantes avant les écarts
observés, puis les autres équipements, avec départage par nom et identifiant.
Le défaut de couverture est indépendant de ce tri. Il signale l'absence de
capteurs ou de dernière mesure analysée sur un capteur. Les catégories des
indicateurs peuvent se recouper.

Le détail conserve les dates, motifs, exclusions de provenance et limites
d'affichage de `observable_condition`. Les références AL-01 sont regroupées
par identifiant de mesure sans effacer les différents témoins. Les références
d'action utilisent les règles EM-01 sur les interventions ouvertes et les
décisions R102. Elles sont bornées à 20 par type et signalent une éventuelle
troncature. La liste effectue trois lectures par défaut, hors autorisation et
contrôle facultatif des filtres. Le détail a un coût borné en nombre de
requêtes, sans boucle de lectures par capteur ou par témoin.

## Limites conservées

Failure Risk reste non qualifié opérationnellement. La condition observable
est descriptive, avec fraîcheur `NOT_QUALIFIED`. RUL reste non qualifié, sans
durée ni intervalle opérationnel. Les trois états viennent du serveur. Les
anciens scores et unités restent consultables uniquement via leurs contrats
historiques. PI-01 n'attribue aucun score composite ni urgence ML. Les gardes
503 historiques restent en place. [PI-ML-06](pi-ml-06-backblaze-failure-risk.md),
[PI-ML-07](pi-ml-07-health-score.md) et [PI-ML-08](pi-ml-08-c-rul.md).

Les sources synthétiques ou de provenance indéterminée peuvent être décrites,
avec indication de leur provenance et de leur inéligibilité opérationnelle.
Les limites historiques relatives à la causalité, à la performance et aux
pilotes terrain restent applicables. La qualification PostgreSQL isolée
établit la compatibilité des lectures couvertes. La qualification industrielle
et la recette fonctionnelle humaine relèvent de campagnes distinctes.

## Qualification technique

| Campagne | Résultat final |
| --- | --- |
| Backend ciblé | **19 réussis**. Projection, pagination, isolation, permissions, absence d’écriture, non-régression EM-01 et gardes 503 historiques. SQLite et doubles de session ASGI. |
| PostgreSQL isolé | **1 réussi**. Lectures de liste et de détail sur le vrai PostgreSQL, projection de preuves P101/R102, isolation et absence de DML pendant la consultation. Le dispositif analytique existant crée un schéma jetable et le supprime. Les seules écritures sont les fixtures de ce schéma. |
| Angular ciblé | **127 réussis**. Service HTTP, routes et garde, transport professionnel, navigation, réponse obsolète, filtres, pagination, erreur et rendu des preuves sans valeurs prédictives non qualifiées. Exécution dans le harnais de tests Angular. |
| Build `local-auth` | **Réussi**, candidat dans `frontend/dist/pi-01-qualification`. Entrée initiale 763,60 kB, bloc différé PI-01 33,51 kB. L’artefact reste local. |

Les premiers passages ont révélé une incompatibilité entre fixtures SQLite et
ASGI lorsqu’elles étaient importées dans le même module, un instantané de test
R102 incomplet pour la contrainte PostgreSQL et des attentes historiques de la
liste de navigation. Les campagnes finales ci-dessus passent après leur
correction. Les avertissements backend de dépréciation de
`datetime.utcnow()` relèvent des valeurs par défaut existantes.

Aucune modification des données métier DEV, migration, publication ou recette
navigateur. Aucun commit, merge ou push. ADMIN reste à `d87acb28`.

## Recette humaine proposée après autorisation de publication

1. Ouvrir le menu professionnel Predictive Insights. Vérifier les filtres
   entreprise, site et identifiant d'équipement avec les données disponibles.
2. Vérifier que les indicateurs restent stables en changeant de page et que
   l'ordre commence par les actions ouvertes. Vérifier les défauts de
   couverture séparément.
3. Ouvrir un équipement et vérifier les trois états, les dates, la provenance
   et les motifs. Comparer la condition et les preuves à Surveillance.
4. Suivre les liens vers Prédictions, Alertes, R102 et Maintenance. Vérifier
   que le contexte entreprise/site/équipement reste correct, puis recharger
   l'URL du détail.
5. Lorsque les comptes et données existants le permettent, vérifier une
   absence de résultats, une couverture incomplète et un accès refusé. Ne
   pas créer de données métier pour simuler les cas absents en DEV.


## PI-01-FIX-01 — candidat Angular du 19 décembre 2026

La recette humaine initiale PI-01 est fonctionnellement validée sur les parcours
vérifiés. PI-BUG-01 est corrigé. Le présent candidat attend une nouvelle recette
après autorisation de publication. Branche `codex/pi-01-predictive-insights`.

| Demande | Réalisation |
| --- | --- |
| PI-UX-01 | Sélecteur par nom métier, sites et entreprises nommés. Les équipements du site appliqué sont lus par pages via ReferenceDataApiService. Sans site, toutes les pages des équipements des sites accessibles de l’entreprise sont parcourues. |
| PI-UX-02 | Icônes locales équipements, recommandations, mesures et capteurs sur les KPI. |
| PI-UX-03 | Teintes neutres pour les observations, ambre pour actions et couverture à examiner. Aucune urgence physique déduite. |
| PI-UX-04 | Même badge de qualification pour les trois capacités, dans la liste et le détail. |
| PI-UX-05 | Actions, condition et défaut de couverture présentés en badges. |
| PI-UX-06 | Styles partagés EM-01 pour tableau, table-action, boutons et pagination conservés. |
| PI-UX-07 | Textes de qualification abrégés, exclusions opérationnelles maintenues. |
| PI-UX-08 | Nom, code et site précèdent les capacités dans le détail. |
| PI-UX-09 | Icônes métier communes sur retour, surveillance, prédictions, alertes et maintenance. |
| PI-UX-10 | Fractions accompagnées de barres natives accessibles, uniquement si le dénominateur est positif. Aucun score agrégé. |
| PI-UX-11 | Noms et types réels via SensorsApiService, pagination par équipement. Repli explicite si métadonnées indisponibles. |
| PI-UX-12 | Mappings recommendationStatus et maintenanceStatus d’EM-01 réutilisés. |
| PI-UX-13 | Sections distinctes avec titres et icônes recommandations et interventions. |
| PI-UX-14 | Limites de qualification et fraîcheur séparées du signal de couverture incomplète. |
| PI-UX-15 | Témoins compacts, métadonnées sur lignes secondaires, source et identifiant conservés. |
| PI-UX-16 | Motifs d’abstention regroupés par capteur, chaque motif conserve la liste source/identifiant des témoins affichés. |
| PI-UX-17 | Liens mesures et alertes avec icônes métier et contexte entreprise conservé. |

### Réutilisation et limites

PageHeaderComponent, DashboardKpiCardComponent, IconComponent, LoadingStateComponent,
ErrorStateComponent et monitoring.scss restent les composants et styles partagés.
Les lectures complémentaires utilisent les services Angular existants. Aucun
contrat API ni backend adapté. Les métadonnées sont facultatives, avec annulation
des anciennes lectures et délai de dix secondes. Leurs échecs conservent les
observations accessibles. Les tests emploient des doubles pour ces lectures.
Le sélecteur parcourt toutes les pages de sites de l’entreprise active puis
les pages d’équipements des sites admissibles. Un site sélectionné restreint
immédiatement les choix et réinitialise le choix équipement. La pagination
du tableau ne recharge pas le référentiel. Un échec est signalé explicitement,
sans substitution par les équipements de la page courante. Les lectures sont
annulées lors d’un changement de contexte. Les réponses hors entreprise ou
hors site sont écartées. Les types de capteurs sont
les libellés fournis par le référentiel. Le regroupement des abstentions porte
sur les témoins affichés, avec leurs compteurs conservés.

Failure Risk et RUL restent non qualifiés, sans valeur numérique prédictive.
La condition reste descriptive et la fraîcheur opérationnelle NOT_QUALIFIED.
Les limites PostgreSQL et industrielles des qualifications antérieures demeurent.

### Qualification technique du candidat

14 tests Angular ciblés réussis, 80 tests hors filtre ignorés, dans insights.spec.ts
et local-auth.spec.ts. Sont couverts le contexte entreprise, les permissions, les
liens, la pagination, l’erreur, la réponse vide, la navigation réelle du menu
PI-BUG-01, les métadonnées absentes, les fractions à dénominateur nul et les
abstentions regroupées avec traçabilité. Les premiers passages ont détecté des
erreurs de compilation de template, d’encodage et d’accès au mapping de statut,
corrigées avant le passage final réussi.

Un seul build local-auth de livraison a réussi après les tests, dans
`frontend/dist/pi-01-fix-01-qualification`. Entrée `main-YTE6W2CW.js`, module
Predictive Insights `chunk-RM4G6W3O.js`. Aucun déploiement du candidat.
Aucun commit, merge ou push. ADMIN vérifié propre à d87acb2. Aucune intervention
sur DEV, PostgreSQL ou les services backend pendant cette mission.

### Recette humaine du correctif après publication autorisée

1. Entrer par le menu, vérifier la sortie du chargement et les trois qualifications.
2. Appliquer un site, choisir un équipement par son nom, changer de page et réinitialiser.
3. Vérifier KPI, badges et absence de suggestion de bonne santé physique.
4. Ouvrir le détail, contrôler identité, fractions, capteurs et témoins avec abstentions.
5. Comparer recommandations et interventions, suivre mesures, alertes et historiques.
6. Vérifier les contextes entreprise après navigation et rechargement, puis les états
   vides ou indisponibles lorsque les données existantes permettent ces parcours.


## Complément PI-01-FIX-01 — sélecteur complet et publication DEV

Le 19 décembre 2026, la limitation du sélecteur est levée avec les GET existants
ReferenceDataApiService.getSites(companyId) et getEquipments(siteId). Toutes les
pages sont parcourues. Le changement de site restreint immédiatement les choix.
Les sites hors entreprise et les équipements hors site sont écartés. Un changement
de contexte annule les lectures précédentes. Le détail ne charge pas ce sélecteur.
La pagination PI reste indépendante. Le délai de lecture est borné à dix secondes,
avec une erreur explicite en cas d’échec, sans liste partielle présentée comme complète.

16 tests Angular ciblés réussis, 80 tests hors filtre ignorés. Les deux nouveaux
scénarios utilisent les vrais services HTTP avec transport simulé pour vérifier
les pages multiples de sites et équipements, les équipements hors page PI, le
filtrage par site, l’annulation interentreprises et l’échec du référentiel. Le test
du menu professionnel contrôle également le transport authentifié du GET sites.
Les non-régressions PI-BUG-01 et les tests de présentation précédents passent.
Une incompatibilité de configuration des doubles TestBed a été corrigée avant
le passage final réussi.

Un build final local-auth a réussi dans `frontend/dist/pi-01-fix-01-final`.
La première tentative a compilé puis échoué à l’écriture de sortie avec EPERM.
Une reprise identique avec les permissions d’écriture nécessaires a réussi.
Le candidat est publié dans le DEV existant par le mécanisme Angular précédent,
avec sauvegarde de l’index et retour arrière prévu en cas d’échec des contrôles.

- Entrée servie `main-H7CZ3HHW.js`, SHA-256 `76e41d4e4c07f94fa8544170d9eb794a099242847481b2755c33582e2541dd6b`.
- Module PI servi `chunk-VBLLHZYD.js`, SHA-256 `ac8dbf07ff84b3bc4c34620aed8bfbc887e4be6f2ac61d37c3288163d60f42b9`.
- Empreintes des fichiers JavaScript servis vérifiées face au candidat local.
- HTTPS liste et détail PI, health, readiness locale et plateforme à 200.
- Readiness Google à 503 attendu et API PI sans session à 401 attendu.
- FastAPI reste au PID 3680. Identité, démarrage et volumes PostgreSQL inchangés.
- ADMIN propre au commit d87acb28. Aucun changement backend ou contrat API,
  accès SQL, commit, merge ou push pendant cette correction.

Les 17 améliorations, les réserves ML et la fraîcheur NOT_QUALIFIED sont conservées.
La recette humaine doit vérifier un équipement hors première page sans filtre site,
la restriction immédiate par site, la pagination du tableau puis le retour à tous
les sites et les navigations métier. Ces contrôles techniques ne remplacent pas
la recette humaine, qui reste attendue.


## Clôture officielle du 21 décembre 2026

La validation humaine finale couvre PI-01, PI-BUG-01, les 17 améliorations
PI-UX-01 à PI-UX-17 et le sélecteur complet indépendant de la pagination PI.

PI-BUG-01 provenait de la redirection Angular qui injectait company_id sous
forme numérique dans le UrlTree. La comparaison avec une chaîne empêchait le
GET et conservait le chargement. Le guard normalise désormais la valeur en
chaîne. Une divergence de contexte produit une erreur explicite. Succès, erreur,
réponse vide et expiration du délai de lecture quittent le chargement. Le test
par le vrai menu professionnel conserve cette non-régression.

Les résultats acquis restent 19 tests backend ciblés, 1 test PostgreSQL isolé,
127 tests Angular initiaux, puis 16 tests Angular ciblés sur le candidat final
(80 hors filtre ignorés). Ces campagnes distinctes ne sont pas additionnées.
Le build final local-auth a réussi après la reprise EPERM documentée. Aucun
test, build, accès SQL ou déploiement supplémentaire pendant la consolidation.

L’inventaire destiné à Git contient uniquement les sources, contrats, tests et
les trois documents PI-01. Les builds, scripts locaux de publication, journaux,
secrets et fichiers temporaires restent exclus. Consolidation autorisée en trois
commits backend, frontend et documentation, puis avance rapide exclusive de main
et publication sans force. La branche PI-01 est conservée.

Lors du contrôle préalable, ADMIN est propre à
`d87acb28b7f3df7e790213236fdd9033e3584f2a`. Les bundles DEV conservés sur disque
ont les empreintes finales documentées ci-dessus. Le PID FastAPI 3680 et le
listener 4443 sont absents le 21 décembre. Aucun redémarrage n’a été effectué.
Les résultats HTTP du 19 décembre restent des preuves de publication historiques.

La prochaine étape de la roadmap est le cadrage de Qualification MVP, sur mission
humaine distincte. Les limites scientifiques, de provenance et de généralisation
ainsi que les gardes HTTP 503 restent conservées. La compatibilité PostgreSQL
isolée établie par PI-01 ne qualifie aucune prédiction industrielle.
