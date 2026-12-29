# Phase 17 — SEN-WRITE-01 : écritures Sensors en DEV

## SEN-WRITE-01 et FIX-01 — clôture officielle du 29 décembre 2026

Validation humaine définitive déclarée par l'utilisateur le 29 décembre 2026 :
création avec persistance, modification réelle, refus du doublon, refus d'une
version périmée depuis deux onglets et conservation des saisies. SEN-WRITE-01 et
son correctif d'accès sont officiellement clos sur ce périmètre validé dans le
DEV quotidien. Les preuves automatisées restent distinctes de la recette humaine ;
aucune qualification exhaustive des autres profils, du réseau ou de la production
n'est déduite de cette clôture.

Le capteur de recette DEV-SEN-TEMP-001 et toutes les données légitimement créées
ou modifiées sont conservés dans leur état courant. Aucun nettoyage de recette,
retour à un ancien snapshot, changement de seed, migration, privilège, déploiement
ou redémarrage n'est effectué pour consolider. DEV reste sur main-O3ID4ECD.js ;
ADMIN, PostgreSQL, les habilitations et toutes les protections sont préservés.
Création/PATCH restent réservés aux habilitations explicites ; DELETE Sensors et
les autres écritures protégées restent fermés par READ_ONLY_WORKSPACE.

Consolidation autorisée de 35 fichiers en trois commits distincts : backend/tests
et outils SQL de ce périmètre, frontend/FIX-01, puis documentation. Main intégré
exclusivement par --ff-only, publication GitHub sans force-push et branche
codex/sen-write-01 conservée. Concordance main local/origin/main/GitHub vérifiée
après publication. Aucun test, build, audit ou redémarrage relancé.

Toutes les réserves historiques restent maintenues : M12/restauration avant pilote
persistant, sécurité opérationnelle et ACL globales des autres tables, performance,
accessibilité, budgets CSS du build combiné, qualification industrielle/ML,
Q-MVP-03/Phase 14 et X01–X09 PARTIELLE. Les cas ciblés de concurrence sont validés
sans garantie globale de charge, d'exactly-once, de reprise réseau ou de
suppression/cascade. Aucun GO production, industriel ou commercial global.

### Prochaine priorité métier proposée — B-MES-01, non commencée

Harmoniser les fuseaux, bornes temporelles, tris et erreurs des lectures
spécialisées Measurements avec le contrat paginé, pour fiabiliser la consultation
et l'analyse chronologique des mesures. Cette réserve reste ouverte dans le
backlog Measurements ; elle précède B-MES-02/03/04. Elle peut être traitée sans
partenaire industriel, avec les composants FastAPI/Angular existants, sans activer
les écritures manuelles Measurements. Périmètre à confirmer lors de la mission ;
aucun développement commencé pendant la consolidation.

Les sections précédant la décision de clôture sont des états historiques de
livraison ; leurs mentions de recette attendue, de non-publication Git ou de
prochaine activation Sensors sont remplacées par la présente décision, uniquement
dans le périmètre humainement validé. Les réserves restent applicables.

## SEN-WRITE-01-FIX-01 — accès depuis une adresse de prévisualisation

Le 29 décembre 2026, blocage humain signalé avec admin@entreprise2.com et une URL
de création contenant preview=1. Cause confirmée par l'adresse transmise : ce
paramètre impose volontairement la validation locale, même si le compte est
habilité. Le compte existant est actif, company_admin de l'entreprise 2, avec
can_create/can_update ; résolution fraîche de sa session persistée et capacités
serveur positives vérifiées en lecture seule. Les autres comptes professionnels
existants sont readers sans habilitation Sensors. Aucun droit ni compte modifié.

Le menu/lien actuel n'ajoute pas preview=1. Pour les anciennes adresses, un bouton
Nebular « Passer à l’enregistrement » est proposé uniquement après confirmation
de l'habilitation correspondante. L'action retire preview par navigation Angular,
conserve les paramètres de retour et le brouillon, sans POST/PATCH. Le formulaire
suit désormais les changements de ce paramètre et affiche Enregistrer après le
changement explicite. Même correction pour la modification. Sans habilitation,
aucune bascule possible ; le mode local et les protections backend restent intacts.

Validation ciblée : **34 tests Angular réussis dans trois fichiers**, couvrant
restauration réelle du profil via le transport isolé/intercepteur, capacités
positives/négatives, lien menu sans preview, URL signalée, bascule explicite sans
perte du brouillon et sans POST automatique, PATCH avec version initiale,
conservation des refus des autres écritures. Ces tests isolés ne constituent pas
une recette humaine ni une sauvegarde authentifiée sur le public DEV.

Build local-auth réussi ; publication statique du 29 décembre 2026 :
**main-O3ID4ECD.js**, SHA-256
`f903ea08e72408cd796513efc50901baea4d477c122da979f0f534ca234a47e2` ; index
`804648292a267a1a0bd204004b7744dd023bb270e9b07e317a8838ac4faa3d22`.
99 fichiers candidats vérifiés sur disque et 95 JavaScript vérifiés en HTTPS.
Health et les deux readiness : 200. Écritures et capacités Sensors sans session :
401 ; DELETE Sensors et autres écritures métier contrôlées : 403 READ_ONLY_WORKSPACE.
Backend inchangé au PID 18676 ; aucun changement SQL/de droits ni redémarrage.
À la livraison technique de FIX-01, aucun commit, merge ou push ; aucune recette
navigateur réalisée par Codex. La consolidation autorisée est consignée en tête.
Les réserves SEN-WRITE-01 ci-dessous restent applicables.

Parcours de recette désormais validé pour admin@entreprise2.com, après rechargement complet du
frontend (Ctrl+F5). Depuis /sensors?company_id=2, Nouveau capteur doit ouvrir
une URL sans preview et afficher Enregistrer après confirmation des capacités.
Depuis l'ancienne URL contenant preview=1, choisir Passer à l’enregistrement :
les saisies restent présentes et aucune création n'a lieu avant Enregistrer.
Vérifier ensuite création, rechargement, modification et nouvelle relecture.

## Portée et état

Développement sur `codex/sen-write-01`, base main
`ebcf06fe836c8dfd0da2ad5846badeccebf933f2`. Livré et activé techniquement le
28 décembre 2026 dans le DEV quotidien ;
recette humaine des scénarios de sauvegarde réels définitivement validée le
29 décembre 2026. Clôture et consolidation décrites en tête du présent bilan.
Les clôtures B-SEN-02/03 restent limitées à leurs périmètres historiques validés.

Le parcours réutilise les validations B-SEN-02, les transactions B-SEN-03 et les
formulaires Nebular existants. Création et PATCH seulement ; aucune suppression.
L'ouverture est une option serveur explicite, fausse par défaut, limitée à
l'origine du DEV quotidien `https://127.0.0.1:4443`. Aucun autre environnement,
base ou conteneur n'est créé. READ_ONLY_WORKSPACE reste appliqué aux autres
écritures métier et à DELETE/PUT Sensors.

## Autorisation et transaction

- Routes professionnelles dédiées ; aucun montage du CRUD historique non scopé.
  Session applicative persistée, compte actif, origine/surface de requête et
  X-Company-ID unique contrôlés. L'identité ne provient jamais du corps métier.
- Permissions existantes `companies:read` et `assets:read`, appartenance active
  d'entreprise et habilitation Sensors explicite par membership. Les plafonds
  reader/technician/company_admin existants ne sont pas élargis. Un reader ne
  peut pas écrire, même avec une ligne d'habilitation erronée. Un rôle seul
  n'accorde aucune écriture. Les habilitations spécifiques restent administrées
  par l'opérateur SQL habilité ; le panneau RBAC existant ne les administre pas.
- Au déploiement, seule l'appartenance existante 1 (utilisateur 1, administrateur
  de l'entreprise 2) reçoit can_create/can_update. Aucun compte, mot de passe,
  permission historique ou accès interentreprises n'est modifié.
- Équipement/site/entreprise joints et verrouillés dans l'entreprise autorisée.
  PATCH verrouille/recharge le capteur dans ce scope. Rattachement, type et unité
  immuables côté serveur ; seuls nom, code, description et statut sont modifiables.
  Les champs supplémentaires sont refusés ; null et omission restent distincts.
- Compte/session/permissions/habilitation et rattachement recontrôlés avant
  l'unique commit. Les changements d'habilitation prennent le verrou utilisateur
  par un trigger propriétaire ALWAYS, commun avec l'autorisation des sessions :
  révocation et écriture en cours sont sérialisées, sans réussite après une
  révocation déjà confirmée. Les délais de session sont réévalués après verrous.
- Audit dans la même transaction : acteur, entreprise, capteur, opération,
  versions avant/après et horodatage serveur. Échec d'audit : rollback métier.
  Les erreurs métier n'exposent aucun SQL, diagnostic driver ou contenu étranger.

## Extension SQL non destructive

Plan/application explicites : `infra/development/sensor_write.py`, après contrôle
de l'identité DEV et de TLS verify-full, puis du contrat RBAC existant.
`backend/auth_mvp_migrations/sen_write_01.sql` ajoute sensor_write_grants et
sensor_write_audit et leur marqueur d'extension SEN-WRITE-01:v1. La révision
Alembic composite rbac_042_permissions est conservée : extension opt-in qualifiée
séparément, aucune migration automatique au démarrage. Une seconde application
est refusée ; après résultat incertain, contrôler l'état sans relancer l'application.

Les privilèges DML historiquement larges de ui47_app sur Sensors sont remplacés
par INSERT sur les seules colonnes de création et UPDATE sur les seules colonnes
mutables et updated_at. Pas d'INSERT id, UPDATE équipement/type/unité, DELETE,
TRUNCATE ou délégation ; séquence limitée à USAGE. Habilitations en SELECT seul
pour l'application, audit en INSERT sur ses colonnes de commande seulement.
Les propriétaires, ACL, colonnes, contraintes, trigger et son corps sont contrôlés
avant activation. Aucun privilège supplémentaire sur les parents n'est accordé.
Les ACL des autres modules restent inchangées ; leurs réserves PostgreSQL globales
ne sont pas levées par ce périmètre Sensors.

Aucune ligne métier existante, seed ou donnée ADMIN n'est modifiée par la
migration. Les données de test créées/modifiées volontairement lors des prochaines
recettes sont autorisées par l'utilisateur ; aucune réinitialisation PostgreSQL.

## Concurrence et résultat incertain

La fiche retourne une empreinte write_version de son état serveur. PATCH exige
cette version dans If-Match et la compare après verrouillage : version manquante
428 SENSOR_VERSION_REQUIRED ; version périmée 409 SENSOR_STALE_VERSION.
Deux utilisateurs modifiant la même version ne peuvent pas tous deux écraser
leurs changements. L'index unique PostgreSQL arbitre les créations de même code.
Les erreurs de concurrence/verrou sont bornées et traduites ; aucun retry automatique.

Une perte d'acquittement peut survenir après un commit durable : 503 ne signifie
pas absence d'écriture. Le formulaire conserve les saisies, bloque la nouvelle
soumission et demande de vérifier liste/fiche. Pour une création, rechercher le
code exact avant toute reprise et ne pas changer le code pour relancer à l'aveugle.
Pour PATCH, recharger la fiche et réconcilier les modifications avant reprise.
Le bouton de reprise reste une confirmation humaine explicite. Il n'existe ni
garantie exactly-once, ni clé d'idempotence durable, ni reprise réseau automatique.

## Angular

Le serveur expose les capacités Sensors de l'entreprise courante. Sans capacité
confirmée, le formulaire reste en validation locale sans appel d'écriture.
Un accès explicite `preview=1` reste sans enregistrement même pour un utilisateur
habilité. Les liens habituels Nouveau capteur/Modifier ouvrent les formulaires,
dont le mode dépend des capacités serveur ; les gardes de lecture et d'entreprise
restent exigées. Les autres formulaires restent soumis à leurs gardes existantes.

En mode autorisé : Enregistrer, POST/PATCH réels via le transport d'authentification
isolé, bearer et entreprise attachés seulement aux destinations prévues, version
initiale envoyée pour PATCH. Confirmation seulement après réponse serveur valide,
puis navigation vers une fiche relue du serveur. Pas de succès optimiste, de retry
ou de perte du brouillon lors d'un refus. Messages français issus de codes fermés,
aucun texte SQL brut affiché. Le design system et les validations locales sont conservés.

## Validation ciblée

- 80 tests backend réussis : 23 contrats professionnels, 20 transactions B-SEN-03,
  8 CRUD Sensors, 6 protections du runtime fermé et 23 cas PostgreSQL.
- PostgreSQL : schémas UUID temporaires dans le serveur existant, supprimés après
  chaque cas. Véritables sessions persistées, rôle ui47_app et assemblage HTTP
  professionnel complet ; aucune écriture métier public par les tests. Création,
  relecture/PATCH, null/omission/immutabilité, doublon, étrangers et reader refusés,
  deux utilisateurs concurrents, version périmée, rollback métier/audit,
  recontrôle avant commit, acquittement perdu après commit réel, privilèges SQL
  minimaux et refus d'ACL élargie. Révocation concurrente réellement bloquée
  attestée par pg_blocking_pids, puis refus des requêtes suivantes. DELETE Sensors
  et écritures Sites/Equipments/Measurements toujours 403 READ_ONLY_WORKSPACE.
- 207 tests Angular dans cinq fichiers réussis ; les 28 tests du sous-ensemble
  navigation/transport sont revérifiés avec succès sur les sources finales avant publication.
  Ces nombres ne s'additionnent pas aux campagnes antérieures.
- Build local-auth final réussi. Aucune campagne globale, audit transversal ou Computer Use.

## Publication DEV du 28 décembre 2026

Extension SQL appliquée en une transaction puis vérifiée indépendamment, sans
modification de la révision RBAC, des données métier ou du seed. Le lanceur DEV
quotidien existant reçoit explicitement sensors_write=True ; aucun autre lanceur,
environnement, conteneur ou base n'est créé. Préqualification sur le runtime réel
avant activation. Redémarrage nécessaire de FastAPI seul : PID 4740 vers 18676 ;
PostgreSQL conservé en fonctionnement. L'ancien lanceur est sauvegardé localement.

Frontend local-auth publié par copie des ressources et remplacement atomique de
l'index : **main-N5EZ25DX.js**, SHA-256
`645c05ae999b472abab3661787712a8fbaed9d13b31c9ea5fa333a9d7ae86504` ; index
`b983e1078948db2e56bb464a704ec35a78b2169d42b388e8fc989106d394fc00`.
99 fichiers candidats vérifiés sur disque, 95 JavaScript vérifiés en HTTPS/SHA-256,
pages connexion/liste/création/modification servies au nouvel index. Health,
local-auth/readiness et platform/readiness : 200. POST/PATCH et capacités Sensors
sans session : 401 ; DELETE Sensors, POST Measurements et PATCH Equipments :
403 READ_ONLY_WORKSPACE exact. Les anciennes ressources statiques restent disponibles.

Les contrôles du DEV publié ne créent ni ne modifient de capteur public : les preuves
automatisées d'écriture authentifiée restent les tests PostgreSQL isolés décrits
ci-dessus. La recette humaine de création/modification et des conflits déclarés est
définitivement validée le 29 décembre 2026 ; elle n'est pas réexécutée pour consolider.
Les traces locales (journaux, empreintes, ancien index/lanceur) sont sous
frontend/dist/sen-write-01/, non versionnées et sans publication GitHub.

Contrôle final de préservation réussi : les huit capteurs publics et leur empreinte
sont inchangés, de même que le conteneur PostgreSQL, son démarrage et ses montages.
Les 97 anciennes ressources statiques sont intactes. ADMIN reste propre au HEAD
`d87acb28b7f3df7e790213236fdd9033e3584f2a`. Aucun commit, merge ou push effectué ;
branche codex/sen-write-01 conservée à la référence initiale avec les changements
de cette mission non commités.

## Parcours de recette et portée de la validation humaine

1. Ouvrir DEV et se connecter avec l'administrateur existant de l'entreprise 2.
   Dans Sensors, choisir un site/équipement de cette entreprise puis Nouveau capteur.
   Attendre la vérification du rattachement ; le bouton doit afficher Enregistrer.
2. Créer un capteur de test avec un code inédit, par exemple DEV-SEN-WRITE-RECETTE-01.
   Vérifier la confirmation serveur, la fiche, puis la présence dans la liste et
   la persistance après rechargement.
3. Modifier nom/description/statut/code autorisés, enregistrer et recharger la fiche.
   Équipement, type et unité restent immuables.
4. Essayer une création au même code : conflit explicite, aucun second capteur,
   brouillon conservé. Champs invalides : messages français, aucune sauvegarde.
5. Ouvrir deux modifications du même capteur, enregistrer la première puis la
   seconde : la seconde doit signaler la version périmée et conserver les saisies.
6. Avec un profil non habilité, ou une URL explicite preview=1, vérifier Valider la
   saisie et l'absence d'enregistrement. Ne pas déduire une qualification humaine
   de ces profils tant qu'ils n'ont pas été réellement recettés.

## Réserves maintenues

La recette humaine est validée sur les scénarios déclarés en tête du bilan ;
les profils non habilités restent couverts par les preuves techniques ciblées,
sans validation humaine exhaustive déduite.
Les preuves HTTP PostgreSQL sont isolées/en processus, sans prétendre qualifier une
rupture réseau réelle, toute charge/concurrence possible ou la sécurité globale.
DELETE/cascades, B-MES-01 à 04, ING-01.3, seed strict Sensor 1, budgets CSS combinés,
Q-MVP-03, Phase 14, M12/restauration, qualification globale X01–X09 PARTIELLE,
réserves ML/industrielles/opérationnelles, performance, sécurité globale et
accessibilité restent maintenus. Failure Risk NO-GO opérationnel, Health Score
descriptif, RUL NO-GO prédictif/industriel, fraîcheur NOT_QUALIFIED.
Aucun GO MVP commercial, pilote ou production n'est déduit de cette activation DEV.


## Références de consolidation Git

Contrôle de préservation de la consolidation : neuf capteurs présents, dont
DEV-SEN-TEMP-001 identifié explicitement ; l'empreinte complète de l'état de
recette est la référence conservée, sans retour à l'état historique de huit lignes.
Le bundle main-O3ID4ECD.js, son index et ses 98 autres fichiers restent inchangés,
ainsi que le PID 18676, le lanceur et ADMIN. Les contrôles sont en lecture seule.

- backend : `b4ec01af4d488de03716dabb1f64ca0890b11148`.
- frontend : `eb24c864edbb3443a7adadc25af91251a78a7477`.

La clôture, la roadmap et le statut projet font l'objet du troisième commit
contenant ce bilan. Son hash final est communiqué après publication et vérification
main local/origin/main/GitHub, sans force-push ni commit de fusion.
