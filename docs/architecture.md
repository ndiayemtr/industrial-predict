# Architecture - Industrial Predict AI

## Session locale et qualification transversale — décembre 2026

FIX-01 restaure la session local-auth via le POST /api/v1/auth/local/session,
avec cookie __Host-ip-local-session Secure/HttpOnly/SameSite=Strict. Le runtime
vérifie session et appartenances. Le bearer reste en mémoire Angular, sans
localStorage/sessionStorage. Le profil expose les noms des seules entreprises
actives de l’utilisateur, sans grant métier supplémentaire.

FIX-02 inclut le profil déjà validé dans la réponse de restauration, évitant
un second /me. L’initialisation est bornée et précède les guards. Les ressources
publiques du SPA local sont servies sans lecture SQL ; les API/auth/diagnostics
conservent une qualification complète par requête. La preuve est réutilisée
uniquement dans la requête, sans cache interrequêtes. RBAC et session sont
contrôlés par les services existants. Aucun changement de READ_ONLY_WORKSPACE.

Les durées Server-Timing et Performance sont locales et sans jeton ni identité.
Les recettes humaines sont acceptées sur leurs scénarios. Après FIX-02, délai
humain estimé à 5–6 secondes jusqu’aux données principales contre 40–45 avant,
sans mesure instrumentée. Cible 3 secondes non atteinte, sélecteur PI intégral
non chronométré. Le gain HTTP du graphe statique ne vaut pas mesure de rendu.

Le parcours transversal validé sur G301 est en lecture d’états existants.
L’acquisition externe sécurisée et la restauration effective avant pilote
persistant restent à qualifier. Ni qualification industrielle ni clôture globale
de Phase 14. Voir la [matrice](q-mvp-acceptance-matrix.md) et le
[bilan de qualification](q-mvp-qualification-transversale.md).


## Consolidation finale AN-01 et correctifs — 15/12/2026

Validation humaine finale déclarée par l’utilisateur le **15 décembre 2026**
pour AN-01, AN-01-FIX-01 et AN-01-FIX-02. Statut final du lot : **clôturé**,
effectif après réussite des quatre commits, de l’intégration `--ff-only` dans
`main` et de sa publication GitHub. Cette validation humaine ne remplace pas les
preuves techniques et ne constitue pas une qualification commerciale, industrielle
ou WCAG exhaustive.

Contrat livré : un GET `/api/v1/analytics` tenant/RBAC, lecture cumulative
companies:read/assets:read/measurements:read/predictions:read, agrégations des
six dimensions, périmètre industriel et UTC [début, fin), 365 jours maximum.
Réutilisation de Dashboard, EM-01, AL-01, P101/R102/R102.5 et Maintenance sans
nouveau moteur ML, migration ou écriture de qualification. Les options Dashboard
conservent leurs valeurs par défaut et les calculs Analytics restent descriptifs.

Validation humaine finale acquise pour les périodes, filtres, KPI, distributions,
histogrammes, navigations, deux anomalies et corrections UX-01 à UX-18.
Les campagnes distinctes, limites métier et réserves historiques restent détaillées
dans [le statut final](project-status.md) et [AN-01](an-01-analytics.md).
La cause initiale AN-BUG-02 n’a pas été reproduite avant correction ; le parcours
final est confirmé par l’utilisateur. Scripts DEV autonomes livrés sans nouvelle
infrastructure : [procédure](dev-runtime.md). Aucun nouveau contrôle SQL, test,
build, redémarrage ou changement métier pendant la consolidation.


## AN-01 — Analytics descriptif intégré, livraison clôturée

GET `/api/v1/analytics` dans le runtime professionnel existant ; lecture cumulée
companies:read/assets:read/measurements:read/predictions:read. Scope validé avant
agrégation, UTC [début, fin), maximum 365 jours. Réutilisation Dashboard et DTO
compatibles, projections SQL EM-01/AL-01 exhaustives, exécution Maintenance et
dernières évaluations R102.5 persistées avec empreintes contrôlées. Aucun P101
ou nouvelle évaluation déclenché, aucune écriture, persistance ou migration.
Horodatage partagé ; ratios et valeurs Analytics non arrondis côté serveur.

Route lazy `/analytics` présente dans PREPARATION_ROUTES, menu, guard, transport
et admission serveur. Filtres/périodes précises et six sections, graphiques
quotidiens paramétrés depuis Dashboard, distributions, top 20 explicite et liens
métier. Nebular, états/KPI/helpers/tokens réutilisés sans changement global.
Le détail des DTO, règles et réserves est dans [AN-01](an-01-analytics.md).
Les appels Dashboard gardent leurs options par défaut ; Analytics peut omettre
les dernières mesures inutilisées et fournir le même calculated_at.
Aucune nouvelle dépendance graphique. Validation humaine exclusivement utilisateur.


## AL-01 — projection d’alertes et acquittement minimal, livraison clôturée

GET `/api/v1/alerts`, `/indicators`, `/{measurement_id}` et POST
`/{measurement_id}/acknowledgement`, dans le runtime professionnel existant.
Critères de témoins P101 admissibles EM-01 réutilisés, sélection d’une observation
par mesure, première détection et source représentative déterministes ; preuves
R102/P101 conservées sans nouvelle analyse. Gravité source uniquement, null explicite.
RBAC lecture assets:read/measurements:read/predictions:read ; acquittement avec
maintenance:write en plus, auteur serveur et recontrôle au commit, origine/session/
scope validés. Aucun droit de compte ajouté ni nouveau rôle.

Table additive `alert_acknowledgements` (migration opt-in dédiée
`al_0001_acknowledgements` et registre séparé), unique par mesure, FK RESTRICT,
rattachement et source contrôlés, trace initiale immuable, verrou transactionnel
PostgreSQL et INSERT ON CONFLICT DO NOTHING. ACL SELECT/INSERT sur ce seul nouvel
objet ; pas d’UPDATE sur les sources. Aucun changement de décision R102 ou workflow
Maintenance, aucune nouvelle migration AUTH/R102. Campagnes historiques distinctes :
35 tests backend isolés et 2 PostgreSQL en schéma jetable ; aucune relance ni SQL
pendant la consolidation. Validation humaine finale acquise ; clôture AL-01 sous
contrôle final Git, sans qualification industrielle/production complète.
[Contrats, migration, validations et réserves](al-01-alerts.md).

## EM-01 — surveillance agrégée en lecture seule, validée le 12 décembre 2026

`equipment_monitoring.py` (service et DTO) expose deux GET via le routeur
professionnel existant : `/api/v1/equipment-monitoring` et
`/api/v1/equipment-monitoring/{equipment_id}`. Liste : `company_id`, recherche,
site, signal, page et taille 1..100 ; détail : `company_id`. Le contexte
`X-Company-ID` autorisé doit correspondre aux paramètres. Session, origine,
permissions cumulées `assets:read`, `measurements:read`, `predictions:read` et
`authorized_company_read` protègent les projections. Site étranger ou paramètre
contradictoire refusé ; équipement étranger/inexistant 404. Aucune autorité de
commit, écriture métier, migration, modification RBAC ou règle P101/R102 ajoutée.

Réutilisation Company/Site/Equipment, Sensor/Measurement, PredictionRecord,
snapshots COMPUTED R102, suivi R102 et liens MaintenanceRecord. Les classements
SQL choisissent les mesures et témoins par date d’observation avant leur date
d’enregistrement. KPI sur recherche/site avant signal ; action requise distincte
du résultat d’analyse. L’absence d’anomalie nécessite la couverture des dernières
mesures de tous les capteurs et ne garantit aucune santé physique. Aucun seuil
d’obsolescence ni score de santé. Témoins synthétiques identifiés et conservés.

Détail borné : 100 dernières mesures/capteur et 20 derniers témoins,
recommandations/interventions, avec totaux. FIX-01 est uniquement Angular ;
regroupement des témoins exclusivement visuel par capteur+mesure+date identiques.
41 tests backend ciblés historiques réussis ; pas de nouvelle exécution pendant
FIX-01 ou la consolidation. Validation humaine finale acquise, avec les réserves
de couverture DEV et antérieures conservées. [Contrat et qualification EM-01](em-01-equipment-monitoring.md).

## R102.5 — efficacité observée et preuves immuables (9 décembre 2026)

MaintenanceEffectivenessService réutilise MaintenanceRecord/MaintenanceExecution,
Equipment/Site/Company, Sensor/Measurement et le service P101 existant. Les cibles
sont sélectionnées sur des fenêtres configurables (72 h avant/après par défaut,
1..720 h), hors exécution et futur. La qualité, l’unité et les dix références
quotidiennes exactes, la variance et le seuil appartiennent exclusivement à P101.
Une source synthétique, non vérifiée ou non comparable impose INSUFFICIENT_DATA.
Les quatre états d’efficacité agrègent les fractions d’anomalies par capteur,
avec effectifs égaux ; ils n’établissent aucune causalité physique.

Routes professionnelles : POST/GET `/api/v1/maintenance/{id}/effectiveness`,
GET `/api/v1/maintenance/{id}/effectiveness/{evaluation_id}` ; historique paginé
serveur de 20 lignes, tri par séquence décroissante. Session, origine et entreprise
obligatoires ; lecture assets:read/measurements:read/predictions:read ; évaluation
avec maintenance:write/predictions:analyze en plus. Aucun droit RBAC créé.

Après les instantanés P101 en lecture seule, une transaction distincte verrouille
MaintenanceRecord (FOR UPDATE), recontrôle état/dates/version/périmètre, alloue
la séquence et ajoute l’évaluation. Autorisation fraîche avant commit, SQLSTATE
de contention exposés en 409 sans retry. Une répétition produit une nouvelle ligne.
Les instantanés de cibles sont distincts, pas un snapshot SQL global ; la disponibilité
historique et la causalité ne sont pas attestées.

Migration additive `r102_0006_effectiveness` après `r102_0005_execution` : table
`maintenance_effectiveness`, FK RESTRICT et acteur membre de l’entreprise,
séquence unique, version des règles, preuve JSONB et empreinte canonique SHA-256.
Triggers d’immuabilité UPDATE/DELETE/TRUNCATE et cohérence de l’intervention ;
empreinte recontrôlée à la lecture. Aucun backfill ou changement des données
intervention/recommandation/événements/mesures. ACL uniquement sur les nouveaux
objets : SELECT/INSERT table et USAGE séquence au rôle app existant.

Angular distingue déclaré et observé ; timeline FIX-01 et détail par évaluation,
identité autorisée actuelle et identifiant historique stable. Le parcours principal
#8, l’évaluation n°3 et les preuves sont validés humainement. Les détails n°1/n°2,
fermeture/focus, responsive/clavier complets et une nouvelle recette #9 restent
non attestés. Aucune preuve d’efficacité physique sur les données synthétiques,
restauration non testée et refus d’un membre actif en lecture seule non qualifié
en DEV. Détails et autres limites : [R102.5](r102-5-effectiveness.md).

La consolidation Git ne change ni schéma actif, ni ACL/RBAC, ni configuration,
services ou données DEV. Les sections suivantes conservent l’architecture historique.

## R102.4-B — exécution et clôture Maintenance (9 décembre 2026)

Le cycle explicite planned → in_progress → completed réutilise MaintenanceRecord.
Le suivi compagnon `maintenance_execution` est unique par intervention ; version 1
au démarrage puis 2 à la clôture, responsable, acteurs, dates réelles serveur et
résultat/compte rendu. `maintenance_execution_events` conserve les transitions,
payloads et auteurs, avec unicité (maintenance_id, version). La migration additive
`r102_0005_execution` succède à `r102_0004_intervention`, sans backfill des anciens
dossiers ni modification des versions AUTH/RBAC et ADMIN. Aucun downgrade
destructif automatique de l'audit.

Routes spécifiques du runtime professionnel, avant les routes génériques :
GET/POST `/api/v1/maintenance/{id}/execution` et
GET `/api/v1/maintenance/{id}/execution-assignees?page=...`.
MaintenanceExecutionService reçoit la session et l'entreprise explicites ; le
runtime vérifie le rattachement Maintenance → Equipment → Site → Company et les
permissions fraîches. Consultation assets:read ; écriture et liste de responsables
requièrent aussi maintenance:write. Aucun droit ajouté et aucune autorisation
industrielle implicite à la session plateforme.

Responsable : compte actif, appartenance active à la même entreprise, rôle
technician/company_admin, grants effectifs assets:read et maintenance:write.
Le filtrage précède les verrous, puis l'éligibilité est revérifiée sous verrou.
La source d'identité/permission reste celle du magasin de sessions : requêtes
PostgreSQL directes verrouillées en mode postgresql, fonctions b2b_lock dans le
mode b2b prévu. Mode inconnu ou erreur de résolution : refus, sans fallback.
Identité et droits de l'acteur sont réévalués avant commit.

Le service sérialise sur l'intervention, vérifie expected_version et enregistre
MaintenanceRecord, état et événement dans une seule transaction. Dates UTC et
auteurs sont serveur ; compte rendu/actions requis à la clôture, résultat explicite
RESOLVED/PARTIALLY_RESOLVED/UNRESOLVED, durée et coût facultatifs validés sans
devise inventée. Historique immuable, FK d'entreprise/affectation, transition
unique et contraintes différées de cohérence empêchent un état sans son événement,
une double clôture ou la réécriture des métadonnées de démarrage. Les routes CRUD
Maintenance restent fermées en écriture dans ce parcours ; pas de contournement.
Les anciens dossiers sans état qualifié ne sont pas dotés d'un historique fictif.

La concurrence PostgreSQL réelle qualifiée montre une seconde transaction bloquée
par la première, puis un gagnant commité et un conflit du perdant. Les courses
HTTPS ont aussi un 200/un 409 par transition, avec admission synthétique par Bearer
sur identités existantes ; elles ne qualifient pas le login par mot de passe.
Les états et instantanés R102 ainsi que les liens d'origine restent inchangés :
clôturer Maintenance ne clôture pas automatiquement une recommandation.

La liste professionnelle Maintenance utilise created_at DESC, id DESC **avant**
OFFSET/LIMIT ; la correction porte sur cette ressource seulement, sans changement
de filtres ou d'isolation. Qualification, validation humaine et réserves :
[rapport R102.4-B](r102-4-b-execution.md). Restauration non testée, Schannel,
UNRESOLVED sans recette humaine, trois fixtures immuables conservées, responsive
et #8 après dernier correctif non spécifiquement validés ; 12 attentes de routage
et 13 tests SQLite préexistants restent documentés sans résolution nouvelle.

### Architecture précédente : création d'intervention


## R102.4-A — intervention traçable depuis une décision (8 décembre 2026)

Le parcours actuel s'appuie sur R102.2/R102.3 : depuis `ACTION_REQUIRED`, un POST
explicite crée un `MaintenanceRecord` à l'état `planned`. GET/POST utilisent
`/api/v1/equipments/{equipment_id}/r102-recommendations/{record_id}/maintenance`.
Le runtime professionnel existant contrôle session, origine en écriture, entreprise
et permissions de lecture R102 ; la création exige aussi `maintenance:write`.
Aucun droit industriel implicite n'est accordé à une session plateforme.

`r102_0004_intervention` ajoute `r102_maintenance_links` : FK RESTRICT, unicité par
recommandation et par intervention, acteur/horodatage/version et formulaire initial
immuables. Le writer PostgreSQL SECURITY DEFINER à search_path fixé vérifie les
autorités et l'état sous verrous puis insère intervention et trace dans une seule
transaction. Une première création commitée exclut une seconde création dans ce
parcours. Aucun nouveau DML général n'est accordé ; les ACL Maintenance historiques
constatées restent inchangées. La décision, ses événements et l'instantané R102
ne sont pas réécrits. Un downgrade destructif automatique est refusé.

Le GET professionnel Maintenance peut exposer une origine R102, par lecture jointe
bornée et après contrôle supplémentaire des droits R102. Aucun annuaire global,
requête par ligne d'historique, nouvelle permission ou schéma supplémentaire pour
l'UI. Les provenances synthétiques restent explicites. Exécution et clôture de
l'intervention sont hors périmètre. Qualification, recettes et limites :
[rapport R102.4-A](r102-4-a-intervention.md).

Les sections suivantes conservent les étapes d'architecture historiques.

## Première campagne P101 REAL-1

Le chemin reste CampaignExecutor → PostgresBackend. Une entrée dédiée
execute_approved valide l'Intent Ed25519 existant, une readiness distincte et ses
prérequis, réserve l'opération avant réseau et arme LiveConnector pour ce seul
parcours. L'ancienne entrée run_live reste interdite. Le protocole RW réutilise
les primitives TLS/SCRAM INFRA-3 sur la même SSLSocket ; valeurs liées via le
protocole étendu, aucune seconde sonde TLS et aucun contournement psycopg.

Le rôle `<database>_p101_writer` est propre à la campagne ; les profils B2B ne sont
pas modifiés. Quatre GRANT fixes et signés sont exécutés après les 14 révisions
dans leur transaction, sans rôle créé par l'exécuteur. Contrôle des droits effectifs,
verrous avant snapshot, contraintes différées forcées, COMMIT unique de la paire,
puis observation physique/PID distincte et comparaison complète restent au même
endroit dans le noyau. Un acquittement incertain ne déclenche aucune nouvelle tentative.

Un précontrôle P101 distinct lit l'Engine sur l'hôte, puis est revu/signé avant
transfert au runner. Il exige un volume neuf de registre en plus du volume PG,
permettant le ledger durable malgré la racine RO, sans socket Docker ni mount DEV.
La readiness protège les déclarations approuvées ; elle ne prouve pas les routes
ni les effets d'une panne électrique. Ceux-ci restent à qualifier indépendamment.
Voir [REAL-1](../tests/p101_postgres_qualification/REAL-1.md) pour le contrat des
artefacts, la racine publique immuable et les étapes opérateur. Aucun essai serveur.

### Qualification isolée P101 EXEC-2 — livraison historique

La chaîne de qualification reste distincte de l'application : CampaignExecutor
EXEC-1 → PostgresBackend → commandes DB-API figées. Seul OfflineChannelPool est
admis à ce stade, sans réseau. Le noyau conserve signatures Ed25519, réservation
anti-rejeu et contrôle des sources. QualificationObserver relit via une session RO
distincte, avec contrôles socket/handle/PID et comparaison exhaustive, y compris
les IDs obtenus par le writer. Aucun endpoint ou writer métier n'est raccordé.

Les transactions prévoient SERIALIZABLE READ WRITE et REPEATABLE READ READ ONLY,
contrôle du catalogue, fixtures synthétiques, journal avant prédiction, contraintes
différées forcées puis COMMIT unique. Une perte d'acquittement reste incertaine ;
la clé d'opération est disponible pour une réconciliation future sans retry.
Les erreurs exposées ne conservent pas les diagnostics privés du pilote.

Psycopg 3.3.4 fournit le descripteur et ssl_in_use, sans DER du pair sur ce canal.
PsycopgBoundConnector et run_live refusent donc tout accès réel. Le transport
INFRA-3 avec certificat même SSLSocket reste limité aux métadonnées RO et inchangé.
Un pont natif même canal ou une extension revue du protocole INFRA-3 reste à
qualifier, ainsi que les privilèges effectifs, le catalogue et la durabilité du
registre. Aucune seconde connexion TLS ne remplace cette preuve.
Voir [EXEC-2](../tests/p101_postgres_qualification/EXEC-2.md) et ses limites.

## Vue générale

```text
Frontend Angular
        |
        v
REST API FastAPI
        |
        v
     Services
     /      \
    v        v
Repositories  ML / Predictive Analytics
    |        |
    v        v
PostgreSQL   Models / Scoring / Recommendation Engine
```

## Frontend

Le socle Angular standalone UI 1.1 à UI 1.8 est livré et fusionné dans `main` : Shell Nebular,
Sidebar, Header global, routing avec chargement différé, page 404 et gestion
accessible du focus. Dashboard V1 et Companies MVP sont livrés dans `main`.
Sites et Équipements MVP sont intégrés dans `main` (référence locale `a76e49c`).
Sensors et Measurements MVP sont intégrés dans main local, ce dernier à `15c956b`.
Maintenance MVP et sa livraison sont intégrés dans main. Prédictions MVP de
consultation est implémenté sur `feature/frontend-predictions` à `edb7b6c` ;
UI 9.7 prépare la livraison. main et origin/main locaux sont à `05545a8`,
incluant UI 9.1, sans fetch ni fusion de la feature. Recommandations reste un
placeholder, distinct du ML backend.

L'architecture présente sépare `layout` (structure globale), `features` (pages
métier), `shared` (présentation réutilisable et pages transversales) et `core`
(configuration HTTP, services et modèles de références). Le dossier `core`
est implémenté ; `features/dashboard`, `features/companies`, `features/sites`, `features/equipments`
ainsi que `features/sensors`, `features/measurements`, `features/maintenance`
et `features/predictions` existent.

UI 1.7 a livré quatre composants de présentation dans
`shared/components/` : PageHeader, LoadingState, EmptyState et ErrorState.
Ils sont implémentés et testés, indépendants du backend et
des modules métier. Leurs contrats figurent dans
`frontend-architecture.md` ; les règles visuelles figurent dans `ui-design.md`.

UI 2.1 à UI 2.8 ont livré et validé le Dashboard V1, fusionné dans `main`
via `f3f6f2c` et publié sur GitHub (référence `23e28e5`) :
page standalone lazy → façade locale → DashboardApiService → agrégats existants
de `GET /api/v1/dashboard`. `ReferenceDataApiService` consomme les CRUD paginés
existants pour entreprises, sites et équipements. Les composants de présentation
ne calculent aucun nouveau KPI et ne font aucun appel HTTP.
`provideHttpClient()` est configuré ; l'URL relative `/api/v1` et le proxy
Angular historique vers `http://127.0.0.1:8000` restent présents (D014).
Le démarrage permanent [DEV](../infra/development/README.md) utilise désormais
Angular 4201 et un proxy contrôlé vers FastAPI 8001, puis PostgreSQL 5434 /
`industrial_predict_dev`, sans repli vers 8000.
Le reverse proxy de production reste à configurer et n'est pas livré ici.
La route Dashboard n'a pas d'autorisation multi-entreprises démontrée ; sélection
et filtrage ne remplacent pas authentification/RBAC. Cette livraison ne constitue
pas une préparation à la production SaaS multi-tenant.
Les fonctionnalités ML backend ci-dessous restent livrées, mais leur consommation
est hors périmètre Dashboard V1. UI 2.8 a clôturé la documentation Dashboard.
Companies MVP couvre liste/recherche serveur paginée, détail, création et
modification. La liste suit page → façade locale → CompaniesApiService ; le
GET liste réutilise ReferenceDataApiService. Détail et formulaire partagé
création/modification ont des états locaux et utilisent le même service API.
CompanyRead, Page et ReferencePageQuery sont réutilisés ; CompanyCreate et
CompanyUpdate décrivent les écritures. Les routes Companies sont différées
par `loadChildren`, puis `loadComponent`, sous le Shell existant.

POST crée une entreprise ; PATCH ne transmet que les champs modifiés et ne
part pas sans changement. Un succès déclenche un toast Nebular et une navigation
vers le détail, avec confirmation textuelle persistante. L'overlay est configuré
au niveau application. Aucun DELETE n'est exposé par l'UI ou le service Angular :
la cascade backend justifie son exclusion du MVP. L'endpoint DELETE reste
accessible directement dans l'API existante.

L'intégration FastAPI réelle UI 3.7 est limitée aux lectures ; les écritures
POST/PATCH ont été simulées. Ni autorisation multi-entreprises ni sécurité de
production SaaS multi-tenant ne sont démontrées. UI 3.1 à UI 3.7.1 sont terminées ;
UI 3.8 a finalisé les documents avant la fusion Companies `537822c`.
Les tests historiques (348 tests Angular,
trois suites séquentielles réussies en UI 3.7.1), les observations responsive et
les limites sont détaillés dans [project-status.md](project-status.md).
L'architecture frontend actuelle figure dans
[frontend-architecture.md](frontend-architecture.md) ;
[etape-ui-3.1-companies.md](etape-ui-3.1-companies.md) conserve la conception
initiale et les écarts d'implémentation. Aucun backend ni contrat modifié ici.

Sites suit la même séparation page/façade locale/service de transport, avec
un formulaire propre à la feature, des pages création/édition distinctes et un
PATCH différentiel limité à name/code/description. Entreprise non transférable,
aucun DELETE frontend ; ces restrictions UI ne sécurisent pas l'API backend.
La validation réelle Angular/FastAPI/PostgreSQL et les limites sont décrites dans
le [statut Sites](project-status.md#sites-mvp---livraison-préparée-ui-48), sans
réexécution en UI 4.8. Aucun contrôle d'authentification ou d'autorisation
multi-tenant n'est actuellement livré.

Équipements réutilise les modèles core et le transport de références via
EquipmentsApiService. La liste utilise une façade locale, les pages détail,
création et édition orchestrent leurs états et EquipmentForm est partagé.
La résolution réelle Equipment -> Site -> Company est indépendante du contexte URL.
POST inclut site_id validé, jamais company_id ; PATCH ne contient que les six
champs éditables modifiés. Aucun transfert ou DELETE frontend. Les descendants
et données prédictives ne sont ni chargés ni inventés dans cette fiche.
Voir l'[architecture implémentée](frontend-architecture.md#équipements-mvp---architecture-implémentée-ui-5)
et le [bilan de livraison](ui-5.8-equipments-delivery.md) pour les références,
les preuves réelles/simulées et les limites de sécurité. Aucun backend modifié.

Sensors possède ses DTO stricts et SensorsApiService (GET paginé/détail, POST,
PATCH), une façade locale de liste et un formulaire partagé création/édition.
La chaîne Sensor -> Equipment -> Site -> Company est vérifiée sur les données
réelles ; les références indisponibles ne font pas disparaître la fiche Sensor.
L'API Sensors ne reçoit jamais company_id/site_id depuis Angular. La whitelist
PATCH ne contient que name/code/status/description réellement modifiés ; parent,
type et unité immuables en édition. Code globalement unique, aucun DELETE
frontend. Les liens Equipment <-> Sensors utilisent les parents réels, sans
transférer les filtres entre modules. Aucune mesure ou prédiction inventée.

B-SEN-01 rétablit SensorRepository.get_by_code par égalité exacte globale dans
`4defbe9`, avec tests isolés ; B-SEN-02/03 restent ouverts. Les restrictions UI
n'interdisent pas directement les opérations backend plus permissives.
L'[architecture Sensors](frontend-architecture.md#sensors-mvp---architecture-implémentée-ui-6)
décrit les flux ; le [statut Sensors](project-status.md#sensors-mvp---livraison-préparée-ui-68)
centralise preuves, réserves et limite de validation PostgreSQL.
[UI 6.8](ui-6.8-sensors-delivery.md) conserve la préparation historique Sensors,
intégrée dans main à 20293a4.

Measurements suit page -> façade locale -> MeasurementsApiService pour la liste,
et états locaux pour le détail. Le service expose seulement GET paginé avec
sensor_id obligatoire et GET détail, aucun POST/PATCH/DELETE frontend. Les
contrats temporels spécialisés backend restent distincts et inutilisés.
Quatre choix explicites valident Sensor -> Equipment -> Site -> Company ; les
parents de contexte ne partent pas dans la query Measurements. Qualité déclarée
parmi cinq valeurs et périodes UTC [début, fin) filtrent la pagination serveur.

Les horodatages restent des chaînes ISO avec offsets et microsecondes, sans
Date/toISOString ; l'affichage UTC est explicite. L'unité est celle du Sensor
actuel, pas un snapshot garanti. Une référence indisponible conserve la mesure.
Sensor -> Measurements utilise les quatre ids réels et page=1/page_size=20 ;
liste/détail/retour préservent leur contexte. Styles d'actions existants réutilisés.
Aucun graphique, polling, flux temps réel ou calcul prédictif fictif.

L'[architecture Measurements](frontend-architecture.md#measurements-mvp---architecture-implémentée-ui-7)
détaille les flux ; le [statut Measurements](project-status.md#measurements-mvp---livraison-préparée-ui-76)
centralise les preuves historiques et dettes : 1 482 tests/build/605,65 kB, GET
réels et SQL concordants, 40 lignes conservées, empreintes des huit tables
inchangées. Ni la chaîne UI ni la recette DEV ne fournissent une autorisation
multi-tenant. [UI 7.6](ui-7.6-measurements-delivery.md) conserve la préparation
historique ; Measurements et sa documentation sont intégrés dans main local à
15c956b. Aucun résultat historique n'est requalifié en nouvelle validation.

### Maintenance MVP de consultation

Liste lazy et façade locale -> MaintenanceApiService -> FastAPI -> service ->
repository -> PostgreSQL, sans changement backend. Le détail utilise ses états
locaux et résout Maintenance -> Equipment -> Site -> Company ; une référence
indisponible ne masque pas les données du dossier. Page<T>, services de référence,
composants shared et styles d'actions existants sont réutilisés.
Deux GET seulement : `/api/v1/maintenance` paginé, equipment_id obligatoire côté
Angular, et `/api/v1/maintenance/{id}`. Whitelist equipment_id, maintenance_type,
status, priority, search, start_time, end_time, page, page_size ; aucun filtre
company_id/site_id.
Période sur created_at [début, fin), tri created_at DESC/id DESC. Chaînes ISO
précises, offsets préservés ; dates administratives naïves sans UTC supposé.
18 champs réels, coût sans devise garantie et indisponibilité déclarée.
Aucun POST/PATCH/DELETE ou transition frontend ; predictive ne prouve aucune IA.
Navigation Equipment <-> Maintenance par références vérifiées, retour contextuel.

Le [statut Maintenance](project-status.md#maintenance-mvp---livraison-préparée-ui-87)
centralise validations historiques, recette de lecture et réserves B-MAIN-01 à 09.
Le [dossier UI 8.7](ui-8.7-maintenance-delivery.md) prépare la fusion sans nouvelle
recette ni changement exécutable. Le MVP DEV ne garantit aucune sécurité SaaS.

### Prédictions MVP de consultation

Sidebar -> route lazy `/predictions` -> PredictionsListComponent standalone ->
PredictionsListFacade locale (signals/switchMap) -> PredictionsApiService ->
GET `/api/v1/equipments/{equipment_id}/predictions` -> backend existant ->
PostgreSQL. La façade utilise ReferenceDataApiService pour vérifier la chaîne
Equipment -> Site -> Company avant historique ; aucune sélection automatique
ou autorisation tenant déduite.
Page partagé, DTO strict de 14 champs, validation défensive des réponses et de
l'équipement de chaque ligne. Aucun endpoint détail/latest ajouté.
Whitelist page/page_size/prediction_type/level/is_alert/start_time/end_time,
sans company_id/site_id ; false est transmis explicitement.
Période predicted_at [début, fin] inclusive, égalité autorisée, offsets et
microsecondes conservés ; aucune convention [début, fin) des autres modules
transposée. Scores des quatre types selon contrat/provenance, détails locaux
sans nouveau GET et JSON échappé. Limites 10 000 caractères/six niveaux
uniquement de présentation, jamais réseau/backend.
Navigation Equipment <-> Predictions, retour pre_ validé avec filtres appliqués
et pagination ; actions Voir/Retour exclusives, autres actions conservées.
Aucun POST/PATCH/DELETE, polling, calcul ML ou génération automatique.

La [livraison UI 9.7](ui-9.7-predictions-delivery.md) distingue tests isolés,
HTTP indépendants, observations Angular et SQL UI 9.6. DEV ne contient aucune
prédiction : scores/JSON réels, sélectivité et pagination multiligne non prouvés,
capture XHR brute absente. B-PRE-01 à B-PRE-11 non corrigés ; absence de sécurité
multi-tenant bloquante pour production SaaS. Aucun changement backend en UI 9.

## Backend

```text
app/
├── api/
│   └── routes/
├── models/
├── schemas/
├── repositories/
├── services/
├── core/
├── data_pipeline/
└── ml/
```

## Modèle métier

```text
Company
└── Site
    └── Equipment
        ├── Sensor
        │   └── Measurement
        ├── MaintenanceRecord
        ├── PredictionRecord
        └── MaintenanceRecommendation
```

## Entités principales

### Company

Représente une entreprise cliente de la plateforme.

Une entreprise peut posséder zéro à plusieurs sites.

### Site

Représente un site industriel appartenant à une entreprise.

Un site possède un ou plusieurs équipements.

### Equipment

Représente un actif industriel surveillé.

Un équipement peut posséder :

- plusieurs capteurs ;
- plusieurs enregistrements de maintenance ;
- plusieurs prédictions ;
- plusieurs recommandations de maintenance.

### Sensor

Représente un capteur associé à un équipement.

Il collecte les données utilisées par les fonctions d'analyse et de prédiction.

### Measurement

Représente une mesure remontée par un capteur.

Les mesures constituent la principale source de données du pipeline analytique et ML.

### MaintenanceRecord

Représente une intervention de maintenance réalisée ou planifiée sur un équipement.

Les maintenances correctives sont notamment utilisées pour :

- générer les labels de panne ;
- calculer le Remaining Useful Life.

### PredictionRecord

Représente une prédiction persistée pour un équipement.

Types de prédictions supportés :

- `anomaly`
- `failure_risk`
- `health_score`
- `rul`

Cette entité permet notamment :

- l'historisation des prédictions ;
- les filtres par type, niveau, alerte et période ;
- l'utilisation des prédictions par le moteur de recommandations.

### MaintenanceRecommendation

Représente une recommandation de maintenance générée à partir des signaux prédictifs disponibles.

Une recommandation contient notamment :

- une priorité ;
- un type de recommandation ;
- un titre ;
- une raison ;
- une action recommandée ;
- les signaux utilisés ;
- la date de génération.

## Architecture applicative

Le backend suit le principe :

```text
Route
→ Service
→ Repository
→ Database
```

Les routes HTTP ne doivent pas contenir de logique métier.

### Routes API

Responsabilités :

- exposition des endpoints HTTP ;
- validation des paramètres ;
- injection des dépendances ;
- conversion des erreurs métier en codes HTTP ;
- sérialisation des réponses.

Les routes ne doivent pas contenir de logique métier ou ML.

### Services

Responsabilités :

- orchestration métier ;
- validation fonctionnelle ;
- coordination entre plusieurs repositories ;
- coordination avec les composants ML ;
- génération et persistance des prédictions ou recommandations.

### Repositories

Responsabilités :

- accès aux données ;
- requêtes SQLAlchemy ;
- création, lecture et filtrage des entités ;
- pagination ;
- agrégations lorsque nécessaire.

La logique métier ne doit pas être placée dans les repositories.

### Models

Les modèles SQLAlchemy représentent les entités persistées dans PostgreSQL.

Ils définissent notamment :

- les colonnes ;
- les contraintes ;
- les clés étrangères ;
- les relations entre entités.

### Schemas

Les schémas Pydantic sont utilisés pour :

- validation des entrées API ;
- validation des sorties ;
- contrats entre couches applicatives ;
- typage des structures métier.

## Pipeline prédictif

```text
Measurements
    ↓
Data Pipeline
    ↓
Feature Preparation
    ↓
ML Models
    ├── Anomaly Detection
    ├── Failure Risk
    ├── Health Score
    └── Remaining Useful Life
    ↓
PredictionRecord
    ↓
Recommendation Engine
    ↓
MaintenanceRecommendation
```

## Data Pipeline

Le dossier :

```text
app/data_pipeline/
```

contient les composants de préparation des datasets utilisés par les modèles ML.

Responsabilités principales :

- génération de labels ;
- construction de datasets supervisés ;
- préparation des données temporelles ;
- calcul du Remaining Useful Life ;
- gestion des observations censurées lorsque nécessaire.

## Machine Learning

Le dossier :

```text
app/ml/
```

contient les composants ML et analytiques.

La logique ML doit rester indépendante de la couche API.

### Anomaly Detection

Objectif : détecter des comportements anormaux dans les mesures des capteurs.

Approches utilisées :

- Z-score classique ;
- Z-score robuste ;
- Isolation Forest ;
- score d'anomalie unifié.

### Failure Risk

Objectif : estimer la probabilité qu'une panne corrective survienne dans un horizon donné.

Composants principaux :

- génération des labels de panne ;
- préparation du dataset supervisé ;
- baseline classifier ;
- Random Forest ;
- évaluation ;
- score de risque ;
- niveaux de risque ;
- explicabilité.

### Health Score

Objectif : produire un indicateur synthétique de l'état de santé d'un équipement.

Composantes principales :

- Failure Health ;
- Anomaly Health ;
- Data Quality Health ;
- Maintenance Health.

Le Health Score final est obtenu par agrégation pondérée.

### Remaining Useful Life

Objectif : estimer le nombre d'heures restantes avant la prochaine panne corrective connue.

Définition V1 :

```text
RUL(t) =
temps entre l'instant t
et la prochaine maintenance corrective connue
du même équipement
```

Principes :

- uniquement les maintenances correctives ;
- `started_at` obligatoire ;
- calcul par équipement ;
- unité : heures ;
- les observations sans panne future connue sont censurées ;
- les observations censurées sont exclues de l'entraînement V1.

Modèles :

- baseline `DummyRegressor` avec stratégie médiane ;
- `RandomForestRegressor`.

Évaluation :

- MAE ;
- RMSE ;
- R².

Classification RUL :

```text
critical : <= 24 h
warning  : <= 72 h
watch    : <= 168 h
healthy  : > 168 h
```

## Persistance des prédictions

Les résultats analytiques importants sont persistés dans `PredictionRecord`.

Flux :

```text
ML / Analytics
      ↓
PredictionService
      ↓
PredictionRepository
      ↓
prediction_records
```

La persistance permet :

- l'historisation ;
- la consultation des dernières prédictions ;
- les filtres ;
- la pagination ;
- l'exploitation par le moteur de recommandations.

## Recommendation Engine

Le moteur de recommandations transforme les signaux prédictifs en action de maintenance compréhensible.

Entrées possibles :

- anomaly score ;
- failure probability ;
- Health Score ;
- RUL.

Flux :

```text
PredictionRecord
      ↓
RecommendationService
      ↓
RecommendationPriorityResolver
      ↓
RecommendationEngine
      ↓
RecommendationExplainer
      ↓
MaintenanceRecommendation
```

## Priorités de recommandation

```text
critical
high
medium
low
```

La priorité la plus sévère déterminée par les signaux disponibles prévaut.

Ordre :

```text
critical > high > medium > low
```

## Types de recommandations

Types actuellement supportés :

- `urgent_maintenance`
- `inspection`
- `planned_maintenance`
- `monitoring`
- `no_action`

Le moteur produit une seule recommandation principale pour éviter des actions contradictoires.

## Principales règles V1

### Critical

Une priorité `critical` peut notamment être déclenchée par :

- RUL <= 24 heures ;
- failure probability >= 0.75 ;
- Health Score < 30.

Action principale : `urgent_maintenance`.

### High

Peut notamment être déclenchée par :

- RUL <= 72 heures ;
- Health Score entre 30 inclus et 50 exclus.

Actions possibles :

- `planned_maintenance`
- `inspection`

### Medium

Peut notamment être déclenchée par :

- RUL <= 168 heures ;
- anomaly score >= 0.50.

Actions possibles :

- `planned_maintenance`
- `monitoring`

### Low

Lorsqu'aucun signal significatif de risque ou de dégradation n'est détecté : `no_action`.

## Explicabilité

Les prédictions et recommandations doivent rester interprétables.

Une recommandation contient notamment :

- la priorité ;
- le type ;
- le titre ;
- la raison ;
- l'action recommandée ;
- les signaux ayant participé à la décision.

L'objectif est de permettre à un opérateur ou responsable maintenance de comprendre pourquoi une action est recommandée.

## API prédictive

Les principales API prédictives incluent notamment :

```text
POST /api/v1/equipments/{equipment_id}/health-score
POST /api/v1/equipments/{equipment_id}/rul
GET  /api/v1/equipments/{equipment_id}/predictions
```

## API recommandations

Génération d'une recommandation :

```text
POST /api/v1/equipments/{equipment_id}/recommendations
```

Cette opération :

- récupère les dernières prédictions disponibles ;
- génère une recommandation ;
- persiste la recommandation ;
- retourne la recommandation générée.

Historique :

```text
GET /api/v1/equipments/{equipment_id}/recommendations
```

Filtres supportés :

- `priority`
- `recommendation_type`
- `start_time`
- `end_time`

L'historique utilise la même convention de pagination que l'historique des prédictions.

## Principe REST

Une opération `GET` ne doit pas modifier l'état du système.

Par conséquent, `POST /recommendations` est utilisé pour générer et persister une nouvelle recommandation, tandis que `GET /recommendations` sert uniquement à consulter l'historique.

## Séparation ML / API

La logique ML ne doit jamais être directement implémentée dans les routes HTTP.

Flux recommandé :

```text
Route
→ Service
→ ML / Recommendation Engine
→ Repository
→ Database
```

Les composants ML doivent rester :

- testables indépendamment ;
- réutilisables ;
- découplés de FastAPI ;
- indépendants de la présentation frontend.

## Base de données

PostgreSQL est utilisé comme base principale.

Les migrations sont gérées par Alembic.

Principales entités persistées :

```text
companies
sites
equipments
sensors
measurements
maintenance_records
prediction_records
maintenance_recommendations
```

## Qualification P101 isolée - noyau EXEC-1 hors ligne

Le parcours P101 vers Angular DEV est un objectif futur : calcul existant,
prédiction et journal atomiquement persistés, puis consultation via une intégration
explicitement autorisée. Aucun nouveau parcours HTTP ou writer n'est activé ici.

Sous `tests/p101_postgres_qualification`, EXEC-1 sépare :

- compilation des 14 sources épinglées par décodeur AST fermé et rendu PostgreSQL
  Alembic hors ligne ; aucun import/exécution du Python des révisions ;
- intentions Ed25519 liées aux ressources, destination, sources et SQL, avec
  réservations locales anti-rejeu exclusives et persistantes entre objets ;
- noyau transactionnel et comparateur de relecture sur backend **simulé uniquement**.

Le plan prévoit une transaction unique pour le seed synthétique puis la réservation
complète du journal avant la prédiction associée, sous contraintes différées. Un commit perdu
reste incertain ; aucun retry automatique. La relecture compare contenu complet,
associations et empreintes, avec objets session/socket et PID distincts dans le
simulateur. Ces doubles ne prouvent pas une indépendance PostgreSQL réelle.

`run_live`, les entrées RUNNER-1, les gardes Alembic et le writer métier restent
fermés. REAL-1 refuse aussi `execute-approved` tant que le collecteur Docker ne
fournit pas une provenance authentifiée distincte de la readiness signée. Le
catalogue vérifie les drapeaux/politiques RLS et le rôle de comptage sans
SUPERUSER/BYPASSRLS avant toute preuve de vacuité. Ces contrôles ne sont testés
que hors ligne. Le modèle `p101_prediction_operations` et le SQL compilé ne prouvent pas
que la table est installée. Le runner n'est pas qualifié sur PostgreSQL réel.
Aucun environnement DEV, P101 historique ou OIDC n'est modifié.

Avant activation : collecteur Docker authentifié lié à ses observations, artefacts immuables et lock transitif, consentement humain et
racines de confiance administrées, stockage local avec ACL/reprise qualifiées,
inventaire frais, backend RW avec certificat sur sa propre session TLS/SCRAM,
catalogue/ACL normalisés et approuvés, verrouillage des sources et observateur
indépendant. La signature seule n'apporte aucune approbation opérationnelle acquise.
Voir [EXEC-1](../tests/p101_postgres_qualification/EXEC-1.md) pour le contrat de rendu
SQL natif et les limites exactes des simulations. Aucune équivalence d'exécution
sur PostgreSQL n'est démontrée par la validation hors ligne.

## Tests

Le backend utilise `pytest`.

Les tests couvrent notamment :

- repositories ;
- services ;
- API ;
- pipeline de données ;
- composants ML ;
- persistance des prédictions ;
- RUL ;
- moteur de recommandations ;
- historique et pagination.

Les tests nécessitant une base PostgreSQL réelle peuvent être marqués comme tests d'intégration et ignorés lorsqu'un environnement PostgreSQL n'est pas disponible.

## Principes d'évolution

Toute nouvelle fonctionnalité doit respecter :

```text
Route
→ Service
→ Repository
```

ou, pour les fonctionnalités prédictives :

```text
Route
→ Service
→ ML / Analytics
→ Repository
```

Les règles suivantes doivent être conservées :

- aucune logique métier dans les routes ;
- aucune logique HTTP dans les composants ML ;
- aucune duplication de logique métier ;
- tests obligatoires pour les nouvelles fonctionnalités ;
- migrations Alembic pour toute évolution de schéma ;
- contrats API stables sauf décision explicite ;
- séparation claire entre prédiction et recommandation ;
- persistance des résultats importants nécessaires à l'historisation.

## Responsabilité opérationnelle

Industrial Predict AI fournit une aide à la décision.

Les prédictions et recommandations ne provoquent pas automatiquement :

- l'arrêt d'un équipement ;
- la création d'un ordre de travail ;
- l'affectation d'un technicien ;
- l'exécution d'une maintenance.

La décision opérationnelle finale reste sous la responsabilité des utilisateurs autorisés.
