# ING-01.2 — Socle commun et API d’ingestion automatisée

## Clôture officielle — 23 décembre 2026

**ING-01.2-A/B et FIX-01/FIX-02 sont clos sur leur périmètre de recette**,
validé par Matar NDIAYE avec son mentor ChatGPT les 22 et 23 décembre 2026.
[Bilan de clôture et preuves humaines](ing-01-2-consolidation.md).
Backend : rotation, 201/200/200/409 sans nouvelle admission sur conflit, mesure
42 entreprise 2/capteur 5, lot `a463ee45-5364-4f85-b5f6-e64505f17ae6`, 42.125 °C
suspect, lecture Angular/F5, révocation puis 401 et conservation validés.
Les attentes de recette des sections suivantes sont historiques. Consolidation
Git autorisée séparément ; aucun nouveau test/build/SQL ou changement DEV.
Priorité suivante ING-01.1, non commencé. Q-MVP-04 reste clos documentairement ;
Q-MVP-03, Phase 14, X01–X09 et toutes les réserves restent ouverts.

## État courant — validation A/B et correctif FIX-01

Matar NDIAYE déclare ING-01.2-A/B validés humainement sur les parcours réalisés
le 22 décembre 2026. [Preuves déclarées et livraison des 27 améliorations FIX-01](ing-01-2-fix-01-ui-traceability.md).
La recette du correctif reste attendue avant consolidation Git. Les bilans
ci-dessous sont historiques et préservés ; Q-MVP-03, Phase 14 et toutes les
réserves restent ouverts. Aucun développement ING-01.1 ou ING-01.3 commencé.

## Acquis et extension ING-01.2-B

Le backend ING-01.2 est déclaré validé humainement par Matar NDIAYE dans
l’instruction ING-01.2-B. La consolidation reste différée jusqu’à validation
de [l’interface de gestion Angular](ing-01-2-b-source-management.md).
Les sections suivantes conservent le bilan initial et ses preuves dans leur
portée historique. L’extension ajoute une autorité professionnelle serveur
bornée, sans exposer les commandes opérateur ni changer le canal technique.
Q-MVP-03, Phase 14 et toutes les réserves restent ouverts.

## Portée et état

Développement vertical autorisé après la clôture documentaire de
[Q-MVP-04](q-mvp-04-ingestion-framing.md). Branche `codex/ing-01-2`, base
`a28566a6c5a6e5918d9fab724737b288ce6cb54a`. Diff documentaire Q-MVP-04 conservé.
Livraison technique soumise à recette et validation humaine de Matar NDIAYE ;
aucun commit, merge ou push. Aucun développement CSV, Angular ou connecteur.

Chaîne implémentée : identité technique → JSON strict → autorisation de source
et capteurs → transaction atomique → Measurement/provenance → reçu → lectures
métier existantes. Aucun entraînement, calcul ML ou qualification industrielle.

## Fichiers et architecture

| Couche | Fichiers |
| --- | --- |
| Contrats | backend/app/schemas/ingestion.py |
| Persistance | backend/app/models/ingestion.py, repositories/ingestion_repository.py |
| Admission et gestion des identités | backend/app/services/ingestion.py |
| HTTP | backend/app/api/routes/ingestion.py |
| Assemblage opt-in | backend/app/local_auth_runtime.py, infra/development/auth_mvp.py |
| Qualification SQL | backend/app/ingestion_activation.py |
| Migration | backend/ingestion_migrations/env.py et versions/ing_0001_admission.py |
| Commandes opérateur | infra/development/ingestion_migrate.py, ingestion_operator.py |
| Recette API humaine | infra/development/ingestion_recipe.py |
| Tests | tests/ingestion/test_contracts.py, test_routes.py, test_postgres.py ; tests/b2b_runtime/test_ingestion_assembly.py |

Trois tables additives : ingestion_sources, ingestion_batches et ingestion_lines.
Registre Alembic indépendant ingestion_alembic_version ; aucune modification du
registre AUTH/RBAC, aucun backfill historique et aucune nouvelle séquence publique.
Sources et mesures sont réutilisées par leurs identifiants existants.

La migration ajoute contraintes FK RESTRICT/composites, unicité source/clé de lot,
unicité partielle source/event_id et capteur/instant pour les événements originaux,
contrôles de compteurs, index et triggers de cohérence/immutabilité. Elle ajoute
un garde UPDATE/DELETE sur Measurement : seules les mesures liées à une ligne
d’ingestion deviennent immuables ; aucun historique n’est réécrit. Les cascades
vers des mesures admises sont ainsi bloquées, sans purge automatique des preuves.

Le rôle applicatif lit les trois objets et insère seulement lots/lignes. Le seul
UPDATE de colonne ajouté est celui de l’id de source, nécessaire au verrouillage ;
le trigger interdit toute mutation de source par ce rôle. Provisionnement,
rotation et révocation appartiennent au rôle propriétaire qualifié existant.
Les ACL des tables historiques et les grants des comptes ne sont pas élargis.

## Identités et autorisations

Une source possède une identité technique `ig1.<source UUID>.<secret aléatoire>`.
Le secret comporte 32 octets aléatoires ; seul le condensat SHA-256 du jeton à
forte entropie est persisté. Comparaison via hmac.compare_digest. Le jeton n’est
pas un mot de passe choisi par l’utilisateur et n’est jamais stocké en clair.

Permissions techniques explicitement fournies au provisionnement :
`measurements:ingest` pour POST et son reçu de résultat ; `ingestion:read` pour
GET des reçus. Elles ne sont pas des grants B2B supplémentaires. L’autorité de
gestion est celle de la commande opérateur avec connexion propriétaire vérifiée,
pas celle d’un company_admin ou d’un ADMIN plateforme implicite. Aucune API de
création de sources ni interface Angular n’est exposée dans cette verticale.

La commande opérateur exige un terminal privé interactif et une confirmation du
plan. Elle vérifie destination, TLS, rôle propriétaire, révision et stockage.
Le nouveau secret n’est affiché qu’après commit, une seule fois ; ne pas rediriger
la sortie ou enregistrer ce terminal. Rotation : ancien secret immédiatement
inutilisable après commit. Révocation : source définitivement refusée, preuves
conservées. Un changement de mapping ou de permissions exige une nouvelle source
dans cette première version ; aucune mutation silencieuse de son périmètre.

Entreprise déduite de la source ; mapping limité à ses capteurs préexistants,
actifs et rattachés à cette entreprise. Les reçus sont limités à cette même source.
Aucun capteur/équipement créé, aucun rôle utilisateur modifié, aucun accès
industriel automatique pour ADMIN. Le canal refuse cookies, Origin, Sec-Fetch-Site
et X-Company-ID : il utilise exclusivement le bearer technique sous HTTPS.

## Contrats REST JSON

POST `/api/v1/ingestion/batches`, Content-Type exact `application/json`, UTF-8,
Authorization `Bearer <jeton technique>`. Aucun paramètre de requête.

```json
{
  "schema_version": "ingestion-v1",
  "batch_key": "ING012-HUMAN-SYNTHETIC-run-001",
  "events": [{
    "event_id": "ING012-HUMAN-SYNTHETIC-event-001",
    "sensor_ref": "temperature",
    "observed_at": "2026-12-22T12:00:00.123456Z",
    "value": 42.125,
    "unit": "°C",
    "quality": "suspect"
  }]
}
```

L’horodatage ci-dessus illustre le format ; la recette génère un instant actuel.
event_id est requis pour JSON. Champs supplémentaires, clés JSON dupliquées,
chaînes numériques, booléens, null, non-finis, dates sans fuseau et fractions
supérieures à six décimales sont refusés. Normalisation UTC sans perte silencieuse
de précision temporelle ; entier refusé si sa conversion Float perd sa valeur.
Qualité explicite : good/suspect/bad/missing/estimated, conservée sans promotion.
Une qualité missing exige encore une valeur finie dans ce modèle ; une absence
de valeur n’est pas transformée en zéro. Aucun seuil physique n’est inventé.

Mapping déclaratif version 1 : sensor_ref → sensor_id et unité attendue, sans
expression exécutable, conversion ou alias implicite. L’unité reçue est conservée
avec chaque ligne. La provenance annonce REST_JSON, origine déclarée
synthetic_test ou declared_external, et qualification NOT_QUALIFIED. Le snapshot
du mapping est immuable ; source_version trace aussi les rotations de secret.

GET `/api/v1/ingestion/batches/{batch_id}` restitue le reçu avec autorisation
actuelle. Une autre source, même dans l’entreprise, obtient 404. Source révoquée
ou mauvais secret : 401 ; droit manquant : 403.

Le reçu expose schéma, lot/clé/source/entreprise, dates serveur, source_version,
provenance, état COMPLETED, compteurs total/inserted/repeated/rejected et lignes
(position, event_id, capteur, measurement_id, disposition, mesure canonique).
Succès uniquement après commit : 201 pour nouveau lot, 200 pour rejeu identique.
Une nouvelle clé contenant un événement déjà admis produit un nouveau reçu avec
REPEATED, sans nouvelle mesure. Aucun secret ne figure dans le reçu.

Erreurs : detail.code, correlation_id, admitted, position/field lorsque disponibles.
Les erreurs de schéma incluent au maximum 20 localisations/types et le total,
sans valeur d’entrée ou exception SQL. 408 corps trop lent ; 413 limites ;
415 transport ; 422 contrat/unité/fenêtre temporelle ; 409 conflit ; 429 quota ;
503 indisponibilité. Sur 503, admitted=null signifie résultat non confirmé,
notamment après perte de connexion au commit : consulter/rejouer avec la même
clé, ne pas déduire zéro insertion. Autres refus connus : admitted=0.

## Atomicité, collisions et concurrence

Une seule transaction READ COMMITTED par lot, sur le PostgreSQL existant.
Verrou exclusif de la source jusqu’au commit : admission, rotation et révocation
sont sérialisées. Verrous consultatifs des capteurs en ordre croissant, puis
verrous partagés sur Sensor/Equipment/Site : deux sources ne peuvent pas admettre
simultanément un même capteur/instant ou changer son rattachement en cours de lot.
Toute autorisation et le mapping sont recontrôlés avant les écritures finales.

Même clé de lot et données normalisées identiques : même reçu. Contenu divergent :
409. Même événement et mesure canonique identique : répétition. Changement de
valeur/qualité/unité/capteur/date : conflit. Les doublons identiques internes au
lot sont comptés comme répétitions ; les contradictions rejettent tout le lot.

Une mesure historique au capteur/instant bloque une nouvelle admission, même si
ses valeurs semblent identiques ; aucun rattachement rétroactif ou écrasement.
Une identité distincte au même instant est également refusée entre sources.
Aucune contrainte unique ajoutée rétroactivement à measurements. La garantie
suppose que les écrivains autorisés suivent le protocole ; les écritures génériques
restent refusées par READ_ONLY_WORKSPACE. Une écriture SQL opérateur hors protocole
n’est pas couverte. Aucune correction auditée de l’historique n’est livrée.

Après erreur, rollback intégral : aucune mesure, ligne ou lot partiel. Les refus
ne réservent pas les clés. Cette verticale ne conserve pas de lot REJECTED/FAILED
durable : elle fournit une erreur structurée corrélée, sans contenu brut ; un
journal persistant des tentatives serait une extension distincte.

## Limites configurables et conservation

| Paramètre par source | Défaut / bornes |
| --- | --- |
| max_rows | 100 / 1..1000 |
| max_bytes | 65536 / 1024..1048576 |
| batches_per_minute | 60 / 1..600 |
| max_age_seconds | 2592000 / 1..315360000 |
| future_tolerance_seconds | 30 / 0..300 |
| retention_days | 365 / 1..3650 |

Limites serveur : corps 1 MiB, réception 10 s, verrous 3 s, instruction SQL 5 s,
contrôle de durée avant commit 10 s. Ces délais ne constituent pas un SLA global
de transport/qualification. Le quota compte les nouveaux lots réussis sur la minute
glissante ; les rejeux exacts ne le consomment pas. Il ne remplace pas une protection
globale contre le trafic malveillant ou les échecs d’authentification.

Pas de fichier brut écrit. Les données JSON conservées sont normalisées pour
idempotence/provenance. retention_days fixe retain_until, durée minimale de
conservation annoncée ; aucune suppression automatique n’est livrée. Les preuves
et clés sont actuellement gardées au-delà de cette date afin de préserver
l’idempotence. Une purge/archivage avec conservation de témoins d’idempotence
nécessitera un contrat distinct avant utilisation en rétention strictement bornée.

## Tests effectivement obtenus

- **74 tests ciblés réussis** : contrats/HTTP/assemblage et régressions des routes
  professionnelles Alerts/Predictions. Campagne finale hors PostgreSQL.
- **11 tests PostgreSQL réussis** : schéma jetable sur le serveur existant,
  séquences locales, rôle applicatif pour l’admission ; aucune donnée publique
  écrite par ces tests. Création puis suppression contrôlée du seul schéma de test.
- Chaîne HTTP réelle ASGI → PostgreSQL → reçu → read_business existant ; valeur,
  qualité et isolation vérifiées. Pas de session navigateur ou recette humaine.
- Authentification erronée, permissions, rotation/révocation, portée des capteurs
  et reçus, unités/dates/limites, répétitions/conflits et historique intact.
- Rollback après ligne tardivement refusée, échec après écritures et échec de
  commit injecté ; compteurs et preuves immuables. Les pannes réseau réelles au
  commit ne sont pas reproduites ; le contrat public les traite comme non confirmées.
- Concurrence entre sources, rejeu concurrent de lot et révocation concurrente ;
  attentes de verrous PostgreSQL effectivement observées, pas seulement temporisées.
- Migration/qualification finales répétées dans une transaction DEV intégralement
  annulée avant application. Contraintes, index, ACL et triggers contrôlés.

Commandes de campagne :

```powershell
backend/.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider -o 'pythonpath=backend tests infra/development' tests/ingestion/test_contracts.py tests/ingestion/test_routes.py tests/b2b_runtime/test_ingestion_assembly.py tests/b2b_runtime/test_alerts_routes.py tests/b2b_runtime/test_professional_predictions.py

$env:ING012_POSTGRES_QUALIFY='1'
$env:ING012_DEV_CONFIG='D:/integration/industrial-predict/development/config.json'
backend/.venv/Scripts/python.exe -B -m pytest -q -x --tb=short -p no:cacheprovider -o 'pythonpath=backend tests infra/development' tests/ingestion/test_postgres.py
```

Historique conservé : premier accès PostgreSQL refusé par le bac à sable (huit
erreurs de connexion, aucun test fonctionnel exécuté), puis relance autorisée ;
les premiers tests d’assemblage ont exposé deux défauts de harnais (retour du guard
simulé, puis nouvelle boucle événementielle interdite par la fixture sans I/O).
Harnais corrigé pour réutiliser la boucle existante ; campagne finale 74 réussie.
Les campagnes intermédiaires 72 et huit PostgreSQL ne s’additionnent pas aux finales.
Avertissements de dépréciation TestClient/httpx et utcnow des modèles historiques
conservés ; aucune mise à jour de dépendance engagée. Aucun build Angular requis.

## Procédure de migration et activation DEV

La commande de migration réutilise les connexions/TLS et contrôles d’identité
existants. Transaction propriétaire, lock_timeout/statement_timeout, verrou SHARE
de measurements et contrôle de son effectif avant/après ; registre indépendant,
DDL additive, ACL limitées aux nouveaux objets, qualification avant commit.
Un downgrade destructif est explicitement refusé.

```powershell
backend/.venv/Scripts/python.exe -B infra/development/ingestion_migrate.py --sql
# Seulement sur autorisation de cette opération :
backend/.venv/Scripts/python.exe -B infra/development/ingestion_migrate.py --apply --config D:/integration/industrial-predict/development/config.json
```

Activation opt-in `ingestion=True` dans la factory existante, ou `--ingestion`
pour la commande serve. Sans opt-in, routes absentes ; sans stockage qualifié,
activation refusée. Aucun démarrage ne migre ou ne provisionne automatiquement.
La publication de cette mission utilise le lanceur HTTPS DEV existant ; sauvegarde
locale et preuves dans frontend/dist/ing-01-2-activation, hors Git. Retour applicatif :
retirer l’opt-in et recharger le même lanceur, sans downgrade ni suppression de données.
Seul changement au lanceur hors dépôt
`D:/integration/industrial-predict/development/p101-second-case-20261207T132717Z/serve-second-case.py` :
ajout de `ingestion=True` à l’appel existant de prepare_app. Configuration, TLS,
SMTP, ADMIN et sélection du bundle conservés. Le programme de publication et
les fichiers publication-before.json/publication.json/http-checks.json ainsi que
la sauvegarde du lanceur restent des artefacts opérateur locaux hors Git.

État technique observé après publication : FastAPI HTTPS **PID 28176** ; health,
readiness locale et plateforme **HTTP 200**. Canal d’ingestion sans identité ou
avec identité inconnue sur contrat valide : **401** ; contrat invalide : **422** ;
écriture générique Measurement : **403** ; provisionnement HTTP de source : **404** ;
readiness Google : **503** attendu. Aucun jeton réel utilisé dans ces contrôles,
aucune mesure admise dans DEV avant recette humaine.

Bundle conservé `main-VU45WG75.js`, SHA-256
`b4fc3687a2ed41844194d79d11fc58cd23462ec3fd5b6f36f273f5daff1f26c8`.
Conteneur, démarrage PostgreSQL du 21 décembre 2026 à 15:38:20 UTC et montages
préservés lors du contrôle final ; aucun redémarrage PostgreSQL. ADMIN propre à
`d87acb28b7f3df7e790213236fdd9033e3584f2a`, inchangé.

Incident de publication conservé : le premier contrôle d’inventaire Docker,
comparant les montages sans normalisation, a déclenché un retour applicatif
automatique. DEV a été rétabli à 200 avec l’ancien opt-in, sans downgrade de la
migration ni suppression de source. La reprise a enregistré l’inventaire trié
par destination et vérifié son identité avant/après ; activation finale réussie.
Cette reprise ne constitue pas une répétition de restauration M12.

## Recette humaine reproductible

La source préparée est identifiée dans le fichier local non secret
`frontend/dist/ing-01-2-activation/recipe-source.json`. Elle est limitée à
l’entreprise 2, capteur 5, référence temperature, unité °C ; origine synthetic_test,
10 lignes/16 KiB, trois nouveaux lots/minute, âge maximal un jour, aucun futur,
conservation minimale 30 jours. Aucun grant utilisateur ajouté.
UUID de la source préparée : `097cc08b-1af3-413c-a8d3-366f8750f085` (non secret).

Son secret initial n’a été ni affiché ni conservé lors de la préparation. Dans
un terminal privé, renouveler le secret avec l’UUID indiqué dans ce fichier :

```powershell
backend/.venv/Scripts/python.exe -B infra/development/ingestion_operator.py rotate --config D:/integration/industrial-predict/development/config.json --company-id 2 --source-id 097cc08b-1af3-413c-a8d3-366f8750f085
backend/.venv/Scripts/python.exe -B infra/development/ingestion_recipe.py --config D:/integration/industrial-predict/development/config.json --admit-synthetic-test
```

Le script demande le jeton sans écho et utilise la CA vérifiée, sans contournement
TLS. Il admet **une mesure synthétique suspect** sur le capteur existant, puis
rejoue à l’identique, lit le reçu et soumet un contenu divergent. Attendus :
201/200/200/409 ; même identifiant de mesure et absence d’écrasement. La mesure
reste identifiée dans sa provenance comme synthetic_test/NOT_QUALIFIED ; elle
ne doit pas être présentée comme une observation physique qualifiée.

Avec une session professionnelle autorisée, retrouver le measurement_id dans
Measurements ou la surveillance de l’équipement du capteur, vérifier UTC, valeur
42.125, qualité suspect et persistance après actualisation. Cette vérification
humaine est distincte de la lecture métier automatisée isolée.

Pour relire uniquement un reçu :

```powershell
backend/.venv/Scripts/python.exe -B infra/development/ingestion_recipe.py --config D:/integration/industrial-predict/development/config.json --receipt-id <UUID_LOT>
```

Enfin révoquer la source via la commande ci-dessous ; relire avec l’ancien jeton
doit retourner 401. Ne transmettre aucun jeton, cookie ou en-tête Authorization
dans le rapport de recette. Une nouvelle recette après révocation exige une
nouvelle source : la révocation est définitive.

```powershell
backend/.venv/Scripts/python.exe -B infra/development/ingestion_operator.py revoke --config D:/integration/industrial-predict/development/config.json --company-id 2 --source-id 097cc08b-1af3-413c-a8d3-366f8750f085
```

Provisionnement supplémentaire sans SQL manuel : fichier SourceCommand JSON
non secret puis `ingestion_operator.py provision --config ... --source-config ...`.
Un lecteur technique reçoit seulement ingestion:read ; un profil étranger et les
collisions historiques sont déjà couverts techniquement, sans revendiquer leur
recette humaine DEV. Aucune création d’actif implicite n’est effectuée.

## Qualification restante et réserves

X01–X09 restent ouverts pour leur qualification d’acquisition : les preuves ciblées
ci-dessus ne valent ni campagne humaine complète, ni qualification industrielle.
CSV/ING-01.1 et connecteurs/ING-01.3 non commencés. Débit soutenu, gros volumes,
purge, journal durable des refus, gestion par utilisateurs B2B et autres modes
d’authentification de source restent hors de cette verticale.

Q-MVP-03 et Phase 14 restent ouverts. M12/restauration effective sur cible isolée
reste obligatoire avant pilote persistant ; restauration Google non qualifiée.
Limites historiques PostgreSQL/concurrence, Measurements/Sensors, unités anciennes,
cascades, secrets et autres réserves des rapports sources conservées. La protection
de cette verticale ne sécurise pas rétroactivement toutes les interfaces historiques.

Failure Risk : GO méthodologique / NO-GO opérationnel ; Health Score : GO descriptif
uniquement ; RUL : GO méthodologique / NO-GO prédictif et industriel ; fraîcheur
NOT_QUALIFIED. Gardes 503 et abstentions maintenues. Performance humaine précédente
5–6 s estimées, cible trois secondes non satisfaite, sélecteur PI intégral non
chronométré, couverture multi-comptes/accessibilité non exhaustive : réserves conservées.
Recette navigateur exclusivement utilisateur et mentor ChatGPT, aucun Computer Use.
