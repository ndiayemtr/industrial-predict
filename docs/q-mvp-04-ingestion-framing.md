# Q-MVP-04 — Cadrage de l’acquisition des données industrielles

## Validation et portée de la clôture

Le cadrage et les arbitrages ont été validés humainement par **Matar NDIAYE,
avec son mentor ChatGPT, le 22 décembre 2026**. Q-MVP-04 est clôturé sur son
seul périmètre documentaire. Cette décision ne vaut ni livraison d’un canal,
ni qualification d’acquisition, ni autorisation de développement ou de déploiement.

Référence consultée : `main`, `a28566a6c5a6e5918d9fab724737b288ce6cb54a`.
La mission de clôture modifie uniquement la documentation, sans test, build,
accès SQL, migration, Computer Use, changement DEV/ADMIN, commit ou push.
Q-MVP-03 et la Phase 14 restent ouverts ; X01–X09 restent NON EXÉCUTÉ.

## Éléments effectivement consultés

- [Roadmap](roadmap.md), [statut du projet](project-status.md),
  [architecture](architecture.md), [architecture Angular](frontend-architecture.md).
- [Matrice Q-MVP](q-mvp-acceptance-matrix.md),
  [bilan transverse](q-mvp-qualification-transversale.md), [FIX-02](q-mvp-fix-02.md).
- [Contrats Measurements](etape-ui-7.1-measurements.md),
  [livraison et réserves Measurements](ui-7.6-measurements-delivery.md).
- Modèle, schémas, service et repository Measurement ; modèle Sensor ; utilitaire
  de validation des fuseaux ; runtime local et routes professionnelles ; politique
  d’autorisation, capacités et transactions du runtime B2B.
- Extracteur SQL, règles de qualité et détecteur de doublons du data pipeline ;
  vérificateur de provenance de recette P101 ; transport Angular Measurements.
- [Adaptateur SQL/ML local](ml-5.2-local-sql-ml-adapter.md) et éléments de
  [persistance/API locale](ml-5.5a-local-predictions-api.md), dans leur portée historique.

Les lectures de code ont uniquement confirmé les possibilités de réutilisation.
Elles ne constituent pas un audit global ni une nouvelle preuve d’exécution.

## Existant et réutilisation

| Élément | Réutilisation | Limite à conserver |
| --- | --- | --- |
| Company → Site → Equipment → Sensor | Référentiel et chaîne de rattachement | Une FK ne constitue pas une autorisation |
| Measurement | Stockage et exploitation par les lectures existantes | id, sensor_id, timestamp, value, quality seulement ; aucune provenance ou unité historique |
| MeasurementRepository | Insertion avec flush et lectures | Pas de validation d’admission ou d’idempotence |
| MeasurementService | Comportements historiques à préserver | Commit par mesure ; ne pas l’appeler en boucle pour un lot atomique |
| Runtime professionnel | Session, entreprise, permissions et recontrôle avant commit | Aucun droit d’ingestion ; écritures génériques refusées |
| Data pipeline | Extraction, règles de qualité et détection de doublons | Intervient après stockage ; ne protège pas l’admission |
| Angular Measurements | DTO de lecture, temps, composants et états communs | Module en lecture seule, sans formulaire d’import |
| Recette P101 | Exemple de preuve contrôlée | Recette synthétique spécifique ; aucune preuve d’acquisition physique |

Le schéma historique impose un fuseau mais reste permissif sur les coercitions
et valeurs non finies. Aucune unicité capteur/date n’est garantie ; l’unité vient
du Sensor actuel. Les garanties du futur canal ne corrigent pas rétroactivement
ces limites. Aucun canal CSV/JSON sécurisé ni connecteur industriel n’a été
identifié dans les éléments examinés, sans prétention d’exhaustivité.

## Décisions d’architecture validées

Socle commun dans FastAPI et PostgreSQL, suivant Route → Service → Repository.
Les adaptateurs CSV, JSON et industriels convergent vers une validation canonique,
une admission transactionnelle et un reçu commun. Un IngestionService possède
la transaction complète ; les opérations sans commit du repository sont réutilisables.

Persistance additive :

- **Sources** : entreprise, état, capteurs autorisés, mapping et politique versionnés.
- **Lots** : source, acteur humain ou technique, canal, clé d’idempotence,
  état, dates serveur, compteurs et corrélation.
- **Lignes** : référence d’événement, données canoniques et provenance nécessaires,
  résultat, erreur éventuelle et lien vers Measurement après admission.

Les liens, contraintes et règles de conservation devront préserver les preuves
face aux cascades historiques. Pas de migration rétroactive, de backfill ou de
modification du DTO de lecture Measurement nécessaire pour le premier canal.

Transactions atomiques par lots bornés et traitement synchrone au MVP. Aucun
broker ou microservice supplémentaire. Limites d’octets, lignes, champs, fréquence,
durée et conservation configurables, avec bornes serveur et refus explicite.
Pas de conservation permanente des fichiers bruts par défaut ; toute rétention
temporaire doit avoir une finalité et une purge définies. La preuve conservée
repose sur les données canoniques, versions, acteurs et reçus, pas sur le fichier brut.

## Contrat canonique et mapping

| Champ | Règle |
| --- | --- |
| schema_version | Version explicite du contrat |
| event_id | Identifiant stable par source ; stratégie CSV détaillée ci-dessous |
| sensor_ref | Référence externe résolue par mapping autorisé vers un capteur existant |
| observed_at | Fuseau obligatoire, normalisation UTC ; précision maximale microseconde, sans troncature silencieuse |
| value | Nombre fini ; refus de null, booléens, NaN, infinis et coercitions trompeuses |
| unit | Unité explicite compatible avec le capteur et le mapping |
| quality | Qualité explicite reconnue ; aucun défaut silencieux good |
| Contexte serveur | Entreprise, source authentifiée, capteur résolu, réception UTC, lot, acteur et versions |

Mapping déclaratif, versionné et sans expression exécutable ; profil CSV explicite
pour encodage, séparateur, décimales et colonnes. Aucun équipement ou capteur créé
implicitement. Les dates sans fuseau ou ambiguës sont refusées. Les politiques
de retard et de date future sont explicites par source ; la date observée est conservée.

Au MVP, unité attendue et alias approuvés ; conversions générales différées.
Conserver l’unité reçue et le mapping appliqué. Les qualités dégradées sont
conservées sans promotion en good lorsqu’une valeur numérique existe. Une absence
de valeur ne devient jamais zéro ; événements de silence sans valeur différés.
Identité authentifiée, origine déclarée et qualification physique restent distinctes.

## Identification stable des événements CSV sans event_id

Le profil CSV MVP admet au plus un événement par source, capteur et instant.
Sans event_id fourni, générer une référence déterministe dans un espace réservé
`csv-v1`, à partir du tuple **source persistante, sensor_id résolu, observed_at UTC**.
La représentation canonique est versionnée : identifiants non ambigus et date
UTC à six décimales. Une empreinte SHA-256 de cette représentation peut fournir
la référence technique ; elle ne constitue pas une authentification de la source.
Le tuple reste conservé et comparé, sans dépendre uniquement de l’empreinte.

Nom du fichier, numéro de ligne, ordre des lignes, lot, valeur, qualité et version
du mapping ne participent pas à l’identité. Ainsi, renommage, réordonnancement ou
changement d’offset représentant le même instant ne créent pas de nouvel événement.
Une valeur ou qualité corrigée au même instant produit un conflit, jamais un nouvel
événement contournant la protection. Les versions du mapping sont tracées séparément.

Pour une identité déjà admise : données sémantiques canoniques identiques
(capteur, instant, valeur, unité et qualité) → réutilisation du résultat existant,
sans nouvelle mesure ; données différentes → conflit explicite du lot.
Les répétitions identiques dans un fichier sont signalées comme doublons et ne
produisent qu’une mesure ; les variantes contradictoires font rejeter le lot.
Les compteurs distinguent lignes nouvelles, répétitions et rejets.

Si plusieurs événements légitimes partagent source/capteur/instant, ce profil est
insuffisant : un event_id stable fourni par le producteur et une politique métier
validée sont nécessaires. Changer de source ou de mapping ne permet pas de contourner
la protection des collisions capteur/date décrite ci-dessous.

## Collisions historiques et concurrence

Avant toute nouvelle insertion, rechercher les mesures du capteur à l’instant UTC
canonique, y compris celles sans provenance d’ingestion. Une mesure historique
existante entraîne un **conflit explicite**, même si valeur et qualité paraissent
identiques : son origine ne peut pas être attribuée automatiquement à la source.
Plusieurs lignes historiques à cet instant constituent également un conflit.

Aucun UPDATE, DELETE, fusion, rattachement automatique, réétiquetage de provenance
ou ajout rétroactif d’event_id. Les lignes historiques restent intactes ; le rejet
et sa corrélation sont tracés sans exposer de données étrangères. Une éventuelle
réconciliation serait une mission distincte avec validation humaine.

Pour une mesure déjà admise par le socle, la répétition de son événement identique
retrouve son reçu ; une autre identité au même capteur/instant est un conflit,
y compris depuis une autre source. Les reçus de lignes rejetées ne réservent pas
définitivement une identité d’événement.

Prévoir des contraintes uniques pour événements admis et clés de lots, une protection
capteur/instant entre lignes admises, et une sérialisation par capteur couvrant
recherche historique et insertion, avec ordre de verrouillage déterministe.
Cette stratégie devra être démontrée sur PostgreSQL isolé. Elle suppose que tous
les chemins autorisés d’écriture de mesures suivent le même protocole ; les
écritures génériques restent fermées. Une écriture SQL opérateur hors protocole
sort de cette garantie et exige une coordination d’exploitation explicite.
Aucune contrainte unique rétroactive n’est proposée sur measurements.

## Identités, droits et isolation

Session professionnelle et contrôles d’origine pour le CSV. Pour l’API automatisée,
identité technique révocable et renouvelable, liée à une entreprise et à des
capteurs explicitement autorisés ; secrets sous TLS et jamais journalisés.
L’identité machine reste à implémenter, sans réutilisation des cookies navigateur.

Permissions proposées : measurements:ingest pour l’admission, ingestion:manage
pour gérer sources, mappings et identités ; droit de consultation des lots à figer
dans le contrat vertical. Python, contraintes SQL, plafonds de rôles et capacités
doivent évoluer explicitement, sans grant automatique aux comptes existants.
ADMIN plateforme ne reçoit aucune autorité industrielle implicite.

Entreprise déduite de l’autorité serveur ; contrôle de la chaîne industrielle,
de la source, des capteurs, des droits et du mapping avant admission et commit.
Les reçus et rejets sont également isolés par entreprise et source. Rejouer un
reçu exige une autorisation actuelle. READ_ONLY_WORKSPACE reste effectif sur les
routes génériques ; seules des routes dédiées pourront être admises explicitement.

## Imports, erreurs et reçus

CSV : validation préalable et aperçu sans mesure insérée, confirmation humaine,
puis nouvelle vérification complète au commit. API : soumission directe d’un lot
avec les mêmes validations. États proposés : VALIDATED, REJECTED, COMPLETED, FAILED.
Un aperçu ne réserve ni données, ni droit, ni version de mapping.

Tout conflit ou ligne invalide rejette atomiquement le lot, sans nouvelles mesures.
Les répétitions identiques déjà reconnues sont distinguées des rejets. Les nouvelles
mesures, liens et reçu de succès sont commités ensemble. Après rollback, une trace
d’échec éventuelle est enregistrée séparément, sans faux compteur d’admission.
En cas de résultat réseau incertain, consultation du reçu ou répétition avec la
même clé de lot ; même clé et contenu différent → conflit.

Reçus : identifiant, état, compteurs, liens vers les mesures et erreurs stables
par ligne/champ. Journalisation sans secret, bornée et corrélée. Codes proposés :
401/403 identité ou droits, 413 taille, 415 format, 422 données, 409 conflit,
429 quota, 503 indisponibilité. Nombre d’erreurs détaillées borné, total explicite.
CSV : pas d’archive ou chemin client ; aperçu échappé et exports de rejets protégés
contre l’interprétation de cellules comme formules.

## Roadmap validée et frontière MVP/pilote

| Ordre | Fonctionnalité ou étape | Portée et état |
| --- | --- | --- |
| 1 | ING-01.2 — Socle commun et API d’ingestion automatisée | Prochaine priorité ; développement non commencé, mission à valider |
| 2 | ING-01.1 — Importation CSV sécurisée | MVP, même socle ; non commencé |
| 3 | Qualification de l’acquisition X01–X09 | Campagne distincte, critères NON EXÉCUTÉ |
| 4 | ING-01.3 — Intégration industrielle | SCADA, OPC UA, MQTT, Modbus et IoT selon besoins confirmés du pilote ; non commencé |

Les identifiants ING-01.1/01.2/01.3 sont conservés malgré cet ordre.
MVP : REST JSON puis CSV, lots bornés, référentiel existant, mapping déclaratif,
reçus, droits, provenance et idempotence. Différés : gros imports asynchrones,
conversions générales, correction d’historique, création automatique d’actifs,
collecte continue et infrastructure supplémentaire.

ING-01.3 n’impose pas tous les protocoles : SCADA exige de connaître l’interface
disponible ; OPC UA, les nœuds/dates/qualités ; MQTT, les topics/payloads et rejeux ;
Modbus, les registres/types/ordre des octets/échelles et dates de collecte ; IoT,
les identités, passerelles et besoins hors connexion. Une passerelle de site
adaptant vers REST est une option à confirmer. Tampon, reprise, débit et supervision
dépendent du pilote ; aucune commande d’actionneur incluse.

## Acceptation et stratégie de tests futurs

| Critères | Preuves attendues, aucune acquise ici |
| --- | --- |
| X01–X02 | Révocation, permissions minimales, source/capteurs étrangers refusés, reçus isolés |
| X03–X05 | JSON strict, fuseaux/UTC/retards/unités/qualités contrôlés, non-finis et coercitions refusés |
| X06 | Rejeux sans nouvelle mesure, conflits explicites, doublons CSV et collisions historiques sans mutation, concurrence PostgreSQL |
| X07 | Rollback complet, compteurs cohérents, échecs de commit/réponse sans faux succès |
| X08 | Mesure admise retrouvée par les lectures existantes, sans génération ML implicite |
| X09 | Refus génériques, droits, session et séparation ADMIN préservés |

Tests ciblés à prévoir : unités parseurs/mappings/canonicalisation ; FastAPI
authentification et contrats ; PostgreSQL isolé pour contraintes, concurrence,
révocation et transactions ; Angular lors d’ING-01.1 pour aperçu et confirmation.
Tester explicitement renommage/réordonnancement CSV, offsets équivalents,
changement de valeur, historique identique ou dupliqué et refus interentreprises.
La recette navigateur est exclusivement humaine avec l’utilisateur et son mentor.
Les tests verticaux futurs ne valent pas clôture automatique de X01–X09.

## Proposition de mission verticale ING-01.2 — validation attendue

Livrer une chaîne complète **identité technique → lot JSON → admission atomique
→ Measurement et provenance → reçu → lecture métier existante**, pour des
capteurs préexistants et une entreprise explicitement autorisée.

- Figer les contrats JSON/reçus et paramètres bornés ; event_id requis pour JSON.
- Implémenter les trois objets additifs, leurs contraintes et une migration opt-in,
  uniquement après autorisation explicite sur une cible isolée.
- Ajouter authentification technique, révocation/rotation, contrôle des capteurs
  et permissions explicites ; mécanisme minimal de provisionnement maîtrisé,
  sans interface d’administration Angular dans cette verticale.
- Ajouter routes dédiées d’admission et consultation de reçus, validation commune,
  collisions historiques, idempotence et transaction unique.
- Vérifier par tests ciblés backend et PostgreSQL isolé le parcours positif et
  les refus, rollback, concurrence et rejeux ; documenter les preuves et limites.
- Préserver les lectures et refus génériques ; aucun calcul ML automatique.

Hors mission proposée : CSV/Angular, connecteurs, modification de données
historiques, activation DEV/ADMIN, déploiement, restauration ou qualification
industrielle. Toute publication et application de migration nécessiteraient
une autorisation distincte. Aucun développement ING-01.2 n’est autorisé par la
présente clôture documentaire.

## Dépendances, arbitrages d’exécution et réserves

Les principes ci-dessus sont validés ; restent à fixer dans la mission ING-01.2 :
valeurs initiales des limites configurables, droits exacts de lecture/gestion,
bénéficiaires des grants, mécanisme de provisionnement/rotation, durées de
conservation des preuves et comportement face aux suppressions d’ancêtres.
Le pilote devra fournir ses actifs, unités, horloges, débit et interfaces.

Les réserves historiques ne sont pas levées : validation Measurements/Sensors,
coercitions et non-finis du CRUD, doublons historiques, unité historique absente,
limites PostgreSQL/concurrence, cascades, COUNT/offset, dette de secrets et autres
réserves des rapports sources. Le nouveau canal n’atteste pas la validité physique.

Failure Risk : GO méthodologique / NO-GO opérationnel. Health Score : GO descriptif
uniquement. RUL : GO méthodologique / NO-GO prédictif et industriel. Fraîcheur :
NOT_QUALIFIED. Gardes 503 et abstentions conservées ; qualification industrielle
différée. Aucune acquisition ne lève les réserves scientifiques des corpus et modèles.

Performance humaine estimée à 5–6 s, cible 3 s NON SATISFAIT, sélecteur PI intégral
non chronométré ; couverture humaine multi-comptes et accessibilité non exhaustive ;
restauration Google non qualifiée. M12, restauration effective sur cible isolée,
reste obligatoire avant pilote persistant et relève d’une mission distincte.
Q-MVP-03 et Phase 14 restent ouverts ; aucun GO global MVP, client ou industriel.
