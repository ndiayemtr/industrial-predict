# Phase 17 — B-MES-01 : lectures temporelles Measurements

## B-MES-01 — clôture officielle du 29 décembre 2026

L'utilisateur déclare la recette humaine de B-MES-01 validée le 29 décembre 2026.
Le lot est officiellement clos sur son périmètre livré : lectures temporelles
Measurements, contrat UTC et microsecondes, bornes [début, fin), ordre déterministe,
filtres et présentation Angular. Les résultats automatisés consignés au bilan
restent distincts de cette validation humaine ; aucune qualification globale ou
d'un scénario supplémentaire non déclaré n'est déduite de la clôture.

Consolidation limitée aux 19 fichiers validés en trois commits distincts :
backend/tests, frontend, documentation/clôture. Intégration main exclusivement
par --ff-only, publication GitHub sans force-push, branche codex/b-mes-01 conservée.
La concordance main local/origin/main/GitHub est vérifiée après publication.
Aucun test, build, audit, déploiement ou redémarrage relancé pour consolider.

DEV reste sur main-GCP7CEKT.js ; ADMIN, PostgreSQL, les neuf capteurs et les
56 mesures dans leur état courant sont conservés, ainsi que DEV-SEN-TEMP-001,
le lanceur, les habilitations et les écritures Sensors validées. Aucun nettoyage
ou retour à un état de données antérieur. Les écritures Measurements et les
opérations protégées restent refusées ; aucune garde multi-entreprises modifiée.

Toutes les réserves historiques restent maintenues : B-MES-02/03/04 et les autres
dettes Measurements, M12/restauration, sécurité opérationnelle et qualification
globale, performance et pagination sous ingestion concurrente, unité non historique,
seed strict, accessibilité, échec des budgets CSS du build combiné, Q-MVP-03/Phase 14,
X01–X09 PARTIELLE et réserves ML/industrielles/opérationnelles. Aucun GO global
production, pilote industriel ou MVP commercial déduit de cette clôture.

### Prochaine priorité confirmée — B-MES-02, non commencée

Fiabiliser le contrat numérique Measurements : refus des valeurs non finies,
arbitrage explicite des booléens/chaînes/coercitions et garantie des réponses
numériques. L'identifiant et la dette sont ceux du backlog Measurements existant.
Aucun développement, changement de règle ou activation d'écriture Measurements
commencé pendant cette consolidation. B-MES-03/04 restent des missions distinctes.

Les sections de livraison antérieures restent historiques. Leurs mentions de
validation humaine attendue ou de B-MES-01 non commencé sont remplacées par la
présente clôture, uniquement sur son périmètre validé. Les réserves restent ouvertes.

## Portée et état

Développement sur codex/b-mes-01 depuis main
`2a4a5bf47bce0c753988a033d091daa2f6280732`. Recette humaine déclarée validée le
29 décembre 2026 ; lot clos sur son périmètre, consolidation autorisée. La recette visuelle
reste exclusivement humaine, sans Computer Use.

Cette mission concerne les lectures, leurs filtres et leur présentation. Aucun
changement des contrats de création/modification Measurements, de valeur numérique,
null/omission, doublon, IntegrityError ou idempotence : B-MES-02/03/04 restent ouverts.
Aucune migration, écriture métier, modification du seed, des droits SQL ou d'ADMIN.
Les écritures Sensors validées et DEV-SEN-TEMP-001 sont conservés.

## Divergences constatées et contrat retenu

- La lecture spécialisée period incluait la borne de fin et triait par date
  croissante, tandis que le paginé utilisait une fin exclue et un ordre décroissant.
  Elle acceptait aussi deux bornes égales et ne validait pas leurs fuseaux.
- Les listes historiques par capteur et générales ne départageaient pas les
  horodatages égaux. La liste professionnelle DEV triait par id croissant,
  sans respecter la chronologie documentée.
- Le parseur professionnel acceptait des formes ISO plus larges que l'UI et
  pouvait tronquer des décimales supplémentaires via datetime.fromisoformat.
  Les réponses pouvaient conserver le fuseau de session au lieu d'une projection UTC.

Contrat commun de lecture :

1. Borne ISO avec T, date réelle, heure/minute et fuseau explicite Z ou ±HH:MM ;
   secondes facultatives, fraction de 1 à 6 chiffres si fournie. Pas de fuseau
   local supposé, de date seule, de timestamp Unix ou de troncature silencieuse.
2. Normalisation des bornes en UTC avant comparaison/SQL, sans perte de microsecondes.
   Instant UTC représentable entre les années 0001 et 9999 ; dépassement par
   conversion d'offset explicitement refusé. Les offsets invalides ne sont pas normalisés.
3. Intervalle [début, fin), début strictement antérieur à la fin. Bornes facultatives
   indépendamment pour le paginé ; toutes deux requises pour la lecture period.
4. Ordre timestamp DESC, id DESC sur les listes générales, par capteur, period,
   paginées et professionnelles. Le même ordre s'applique avant OFFSET/LIMIT.
   Il départage les égalités sans promettre une pagination stable sous ingestion concurrente.
5. Projection MeasurementRead en UTC pour liste/détail, sans modifier le modèle ORM,
   les instants stockés ni les schémas d'écriture. Le fuseau d'origine n'est pas
   stocké par timestamptz ; ne pas le reconstruire à partir de l'offset reçu.

Date, fuseau, précision ou instant non représentable : HTTP 422,
MEASUREMENT_TIME_INVALID, champ start_time/end_time. Période égale ou inversée,
y compris avec offsets équivalents : HTTP 400, MEASUREMENT_PERIOD_INVALID.
Codes et messages français fixes, sans diagnostic SQL. Les paramètres requis
omis restent des 422 FastAPI. Les comportements d'absence de capteur historiques
ne sont pas redéfinis par ce lot.

Le runtime professionnel conserve ses sessions, permissions et prédicats
entreprise/parents. Les routes historiques spécialisées restent non montées dans
DEV : aucune exposition d'un CRUD non scopé ni nouveau canal d'écriture.

## Angular

Les filtres existants étaient déjà [début, fin), UTC et microsecondes : ils sont
réutilisés. Le validateur refuse désormais également les instants dont l'offset
conduit hors des années UTC 0001–9999, comme le backend. L'URL d'origine, ses
offsets et ses fractions restent conservés tant que l'utilisateur ne les modifie pas.

La liste annonce son ordre décroissant et le départage par id ; la fiche précise
la projection UTC et l'absence de conservation du fuseau source. Erreurs 400/422
expliquées en français, sans afficher du texte serveur arbitraire, sans retry
automatique ni perte des filtres saisis. Les composants et styles existants sont
conservés ; aucune refonte ou nouvel écran.

## Validation technique ciblée

- 39 tests backend hors ligne réussis : normalisation, formats invalides, bornes,
  ordre et cohérence des lectures historiques/professionnelles ; contrôles de
  scope existants associés à professional_business.
- 3 tests de régression Measurements de pagination réussis, 4 sous-cas : bornes
  semi-ouvertes/uniques, périodes égales/inversées et dates sans fuseau. La fixture
  SQLite a été limitée aux six tables métier qu'elle utilise, pour ne pas créer
  des tables d'authentification à CHECK PostgreSQL. Le premier échec de préparation
  de cette fixture ne constituait pas un défaut de production.
- 4 tests PostgreSQL réussis : trois tests temporels natifs avec sessions persistées,
  HTTP professionnel, rôle ui47_app, offsets équivalents, hydratation fraîche,
  microsecondes, fin exclue, ordre sur trois pages, erreurs explicites et refus
  multi-entreprises/permissions ; un test ciblé de non-régression création/PATCH
  Sensors avec version et doublon. Schémas temporaires du serveur existant nettoyés ;
  aucun DML public, nouvelle base ou nouveau conteneur.
- 289 tests Angular réussis dans six fichiers : temps, brouillon temporel, accès
  API, facade, liste et détail. Pas de campagne globale ni d'audit transversal.

Build local-auth réussi et backend/frontend publiés le 29 décembre 2026.
Les résultats automatisés ne valent pas validation humaine, qualification
industrielle ou preuve de performance.

## Publication dans le DEV quotidien

Préqualification du runtime réel avec le lanceur et les options existants :
écritures Sensors toujours montées, aucune écriture Measurements exposée. Les
30 mesures du capteur 5 de l'entreprise 2 concordent avec l'ordre SQL ; la période
de recette contient deux mesures, id 45 puis 44. Les bornes en UTC et +05:30 sont
équivalentes et la fin exacte est exclue. Contrôles en lecture seule, aucun DML public.

Redémarrage nécessaire de FastAPI seul (PID 18676 vers 36948), lanceur inchangé,
PostgreSQL maintenu en fonctionnement. Publication statique atomique :
**main-GCP7CEKT.js**, SHA-256
`678b4bff4ecec85cc798d64dd7bd8ae9120fd0416f17bc105854cca84282456a`, index
`06c005aaee233152b374b2d0a7854a14414aa8687f24a2f310ea05bfe595c374`.
99 fichiers candidats contrôlés sur disque, 95 JavaScript vérifiés en HTTPS/SHA-256 ;
pages Measurements/Sensors et nouvel index conformes. Health et deux readiness :
200. GET Measurements, capacités et POST/PATCH Sensors sans session : 401.
DELETE Sensors, POST Measurements et PATCH Equipments restent 403 READ_ONLY_WORKSPACE.
Traces locales non versionnées dans frontend/dist/b-mes-01/.

Préservation finale vérifiée : empreintes des neuf capteurs et des 56 mesures
publiques inchangées, DEV-SEN-TEMP-001 conservé ; conteneur PostgreSQL, démarrage
et montages identiques. Les 98 anciens fichiers statiques sont intacts. ADMIN
reste propre au HEAD d87acb28b7f3df7e790213236fdd9033e3584f2a ; lanceur et options
SEN-WRITE-01 inchangés. Ce constat de livraison précède la consolidation autorisée
décrite en tête du présent bilan.

## Parcours de recette livré, désormais validé dans le périmètre déclaré

Utiliser le compte habilité existant de l'entreprise 2. La recette est une lecture,
sans création/modification de mesure ou capteur.

1. Ouvrir [les mesures du capteur 5](https://127.0.0.1:4443/measurements?company_id=2&site_id=3&equipment_id=4&sensor_id=5)
   (UI47-SEN-GEN-TEMP, 30 mesures au constat initial). Vérifier les dates UTC,
   l'ordre du plus récent au plus ancien et le retour liste/fiche sans décalage.
2. Appliquer [la période UTC du 23 décembre 2026, 10:00:00 inclus à 10:00:03 exclu](https://127.0.0.1:4443/measurements?company_id=2&site_id=3&equipment_id=4&sensor_id=5&start_time=2026-12-23T10%3A00%3A00Z&end_time=2026-12-23T10%3A00%3A03Z),
   puis consulter une fiche et revenir. Conserver les fractions si une borne
   utilise des microsecondes. Au constat technique : deux mesures, id 45 puis 44.
3. Comparer avec [la même période en +05:30, 15:30:00 à 15:30:03](https://127.0.0.1:4443/measurements?company_id=2&site_id=3&equipment_id=4&sensor_id=5&start_time=2026-12-23T15%3A30%3A00%2B05%3A30&end_time=2026-12-23T15%3A30%3A03%2B05%3A30) :
   mêmes mesures et instants affichés en UTC. Les contrôles de saisie restent UTC.
4. Mettre la fin exactement à l'horodatage de la mesure la plus récente : cette
   mesure et celles au même instant doivent être exclues. Une borne de début au
   même instant les inclut. Avec deux bornes égales/inversées ou une date invalide,
   attendre un message français sans liste fabriquée ni envoi d'écriture.

## Réserves maintenues

B-MES-02/03/04, écritures Measurements interdites, suppression/cascades Sensors,
coût COUNT/OFFSET et pages mouvantes (B-MES-06), unité non historique (B-MES-07),
seed strict Sensor 1, profils humains non exhaustifs, sécurité opérationnelle et
qualification globale, M12/restauration, performance/accessibilité et budgets CSS
du build combiné restent inchangés. Pas de nouvelle qualification X01–X09,
Q-MVP-03 ou Phase 14 ; réserves ML/industrielles/opérationnelles maintenues :
Failure Risk NO-GO opérationnel, Health Score descriptif, RUL NO-GO prédictif/
industriel, fraîcheur NOT_QUALIFIED. Aucun GO global production/pilote/commercial.


## Références de consolidation

Constat en lecture seule : main-GCP7CEKT.js et ses 99 fichiers publiés, PID 36948,
neuf capteurs dont DEV-SEN-TEMP-001, 56 mesures, lanceur et ADMIN préservés.
Les empreintes de l'état courant de recette font référence pour le contrôle
avant/après ; aucun jeu de données n'est recréé ou nettoyé.

- backend : `6116b554f0c4e3b4437f00c99a9dc64b2c6b684c`.
- frontend : `7f4d9ffa9deeb656bf30d16077a1a00a464f290b`.

Le troisième commit distinct contient la documentation et la clôture. Le hash final
est communiqué après intégration --ff-only et publication sans force-push, avec
concordance main local/origin/main/GitHub vérifiée. Branche codex/b-mes-01 conservée.
