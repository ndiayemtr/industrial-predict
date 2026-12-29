# B-MES-03 — Null, omission et zéro dans Measurements

## Clôture officielle B-MES-03 et FIX-01 du 29 décembre 2026

Branche `codex/b-mes-03`, base main
`50bed424ed75731b8256c50e11b99a44d2edc876`. AGENTS.md respecté, sans Computer Use.
L'utilisateur déclare B-MES-03 et FIX-01 définitivement validés humainement le
29 décembre 2026. Les deux lots sont officiellement clos sur les parcours testés.
B-MES-02 reste clos sur son périmètre validé, notamment les mesures #46/#47.

### Preuves et validation humaine déclarées

Le retour explicite de l'utilisateur dans la conversation de consolidation du
29 décembre 2026 constitue la preuve de recette consignée :

- Refus des valeurs nulles, vides et omises lorsqu'elles ne sont pas autorisées.
- Enregistrement réel de la mesure **#48**, valeur **zéro**, qualité **Manquante**,
  et persistance après rechargement.
- Diagnostic précis de colonne obligatoire absente, validant le correctif FIX-01.

Ces validations sont limitées aux parcours testés et déclarés par l'utilisateur.
Elles restent distinctes des résultats automatisés et contrôles techniques
ci-dessous ; aucun autre scénario, capture ou contrôle SQL supplémentaire n'est
présenté comme preuve humaine. Les neuf capteurs et les 59 mesures, dont #48,
ainsi que toutes les données existantes, sont conservés sans nettoyage ni rejeu.

### Consolidation et prochaine priorité

Consolidation limitée aux 23 fichiers du périmètre validé, en trois commits :
backend/tests, frontend/correctif, documentation/clôture. Intégration dans main
exclusivement par `--ff-only`, publication GitHub sans force-push et branche
`codex/b-mes-03` conservée. La concordance main local/origin/main/GitHub est
contrôlée après publication ; les hashes sont fournis dans le bilan de livraison.
Aucun test, build, audit, déploiement, redémarrage ou opération PostgreSQL relancé
pour consolider. DEV conserve **main-EZMLZW4E.js**, son index et toutes les
protections existantes ; ADMIN reste inchangé.

**Prochaine priorité confirmée : B-MES-04**, selon le backlog Measurements :
traduction des IntegrityError et rollback, conflits/concurrence, doublons,
idempotence et corrections auditables. Aucune nouvelle contrainte UNIQUE
sensor/timestamp sans décision métier. Aucun développement B-MES-04 ou
DEV-DATA-01 commencé pendant cette consolidation.

## FIX-01 — correctif UX des colonnes CSV validé

Retour humain du 29 décembre 2026 : recette favorable sur le refus des valeurs
nulles/vides et sur l'importation réelle de la mesure **#48**, valeur **zéro**,
qualité **Manquante**. Ces validations déclarées restent distinctes des tests
automatisés. La validation définitive du lot et du correctif est consignée en tête
du bilan ; ce premier retour favorable reste une étape historique de la recette.

Cause exacte du message générique : le transport FastAPI Angular projetait bien
les erreurs CSV, mais `ProfessionalAuthService.ingestionManagement` recréait une
erreur avec le seul statut HTTP et supprimait cette projection. Le formulaire
recevait donc 422 sans code et affichait son message de secours. Par ailleurs,
le backend utilisait `CSV_HEADERS_INVALID` sans préciser la colonne manquante.

Le parseur ajoute au même code une liste `missing_columns`, construite uniquement
depuis les cinq noms publics du contrat (sensor_ref, observed_at, value, unit,
quality). Aucun en-tête fourni, nom inconnu, contenu de cellule ou détail SQL
n'est renvoyé. En-têtes inconnus/répétés sans colonne manquante : diagnostic
général conservé. Les règles d'acceptation CSV ne changent pas.

La projection existante autorise cette liste uniquement sur 422 et
CSV_HEADERS_INVALID, avec contrôle de taille, noms, unicité et ordre canonique.
La couche session conserve cette projection filtrée uniquement si session et
entreprise sont toujours courantes ; diagnostics tardifs de contexte précédent
écartés. Le formulaire affiche par exemple :
« La colonne obligatoire “value” est manquante dans le fichier CSV. »
Plusieurs colonnes manquantes sont nommées au pluriel. Sans diagnostic exploitable,
le message général sûr reste utilisé. Fichier et contenu conservés ; aucune
confirmation ou ingestion automatique après refus, aucun changement de permission.

Vérifications ciblées réussies : 26 tests du parseur CSV, un test HTTP PostgreSQL
isolé couvrant les cinq colonnes, les refus sans session/interentreprises et
l'absence d'admission, 107 tests Angular dans quatre fichiers (diagnostics,
transport, session/acquisition réelle et composant CSV). Le test HTTP a d'abord
nécessité une correction de raccordement à l'application du fixture existant ;
son exécution finale est réussie. Aucun test de campagne générale relancé.
Journaux locaux ignorés : `frontend/dist/b-mes-03-fix-01/`.

Recette courte du correctif : avec le même compte habilité, source et profil CSV,
réanalyser `BMES03-colonne-value-absente.csv`. Attendre le message nommant “value”,
le fichier toujours sélectionné et aucune confirmation possible. Aucun nouvel
import de zéro nécessaire : conserver #48 et toutes les mesures existantes.
Une variante omettant une autre colonne obligatoire doit nommer cette colonne ;
les noms inconnus ou doublons conservent le diagnostic général sûr.

Build local-auth réussi ; backend et frontend republiés dans le DEV quotidien.
Bundle effectivement servi **main-EZMLZW4E.js**, SHA-256
`8f2fc3b29a75362bbb6184f9e3a8d6b20722b12b817205290c05673eec05b743` ; index
`a188a69f405e0d8bd1c5e99b90ed5c47ee062b451d11a3b173637a64fb7700e1`.
95 modules JavaScript conformes HTTPS/SHA-256, index des routes existantes
vérifié et trois health/readiness 200. FastAPI seul redémarré, PID 22560 ; aucun
redémarrage PostgreSQL, migration ou changement de privilège.

Comparaison avant/après réussie : neuf capteurs et **59 mesures** inchangés par
empreintes globales, dont les empreintes individuelles **#46/#47/#48**, ainsi que
DEV-SEN-TEMP-001. ADMIN propre et inchangé, lanceur et conteneur PostgreSQL
inchangés ; 99 anciennes ressources conservées. Aucune ingestion publique par
Codex, aucun nettoyage ni réinitialisation. Refus 401 et
403 READ_ONLY_WORKSPACE des opérations protégées vérifiés pendant la publication.
Ces contrôles techniques ne valent pas validation humaine du correctif.
Toutes les réserves historiques sont maintenues ; B-MES-04 et DEV-DATA-01 ne sont
pas commencés. La publication DEV décrite précède la consolidation Git autorisée
après la validation humaine définitive ; branche codex/b-mes-03 conservée.

## Écarts constatés et corrections

PATCH acceptait explicitement null pour timestamp, value et quality, trois
colonnes PostgreSQL NOT NULL. Le service appliquait ces valeurs avec
`exclude_unset=True`, donc pouvait provoquer un refus SQL au lieu d'une erreur
de validation préalable. L'omission doit au contraire préserver la valeur stockée.
Le défaut `quality=good` était légitime en création mais hérité aussi en lecture,
où il pouvait masquer un champ absent. Les identifiants DTO n'étaient pas
explicitement positifs et pouvaient être coercitifs.

| Contrat Measurements | Obligatoire | Omission | Null explicite |
| --- | --- | --- | --- |
| Création : sensor_id, timestamp, value | Oui | Refus 422 | Refus 422 |
| Création : quality | Non | Défaut existant good | Refus 422 |
| PATCH : timestamp, value, quality | Non | Valeur existante conservée | Refus 422 |
| Lecture : id, sensor_id, timestamp, value, quality | Oui | Réponse invalide, aucun défaut inventé | Refus de validation |

Aucun champ de mesure stocké n'est nullable. Le défaut quality=good reste
applicatif (DTO/ORM), sans ajout de défaut serveur SQL. Les valeurs internes par défaut du
DTO PATCH représentent uniquement l'omission ; elles ne font jamais partie du
payload `exclude_unset`. Les propriétés du schéma sont non nullable. PATCH vide
reste permis, sans inventer une nouvelle règle métier. Le service conserve son
filtrage des champs omis ; aucune transaction ou gestion IntegrityError réécrite.

Les DTO id/sensor_id exigent des entiers natifs strictement positifs ; les routes
historiques spécialisées contrôlent leurs identifiants de chemin positifs. Aucune
nouvelle limite supérieure arbitraire. Les erreurs requises/null/identifiant des
routes Measurements sont françaises, localisées et sans valeur soumise réémise.
Le code null est `measurement_null_not_allowed`. Les contrôles d'autorisation
professionnels et le routage DEV restent inchangés.

Zéro et -0 restent des nombres présents, soumis au contrat binary64 B-MES-02 ;
aucun `or 0`, remplissage ou conversion de null/absence vers zéro. Contrat temporel
UTC, microsecondes, bornes et ordre B-MES-01 conservé. Aucun changement SQL,
migration, privilège, seed ou donnée publique pour le développement.

## Acquisition API et CSV préservée, Angular aligné

Event API conserve tous ses champs obligatoires, y compris quality ; omission et
null restent refusés avant admission. Aucun défaut de création DTO étendu à
l'acquisition. Le CSV conserve ses cinq colonnes obligatoires, les conversions
textuelles légitimes et la génération préexistante d'event_id lorsqu'il est omis
ou vide. Une cellule numérique vide, blanche ou contenant le texte null reste
invalide. Une qualité vide/null reste invalide ; `missing` est une qualité valide
mais ne dispense jamais de fournir un nombre fini. Zéro avec quality=missing est
valide. Aucun changement des parseurs ni des codes d'acquisition existants.

Angular précise les colonnes obligatoires et les messages français des cellules
vides/null et des qualités invalides. Les adaptateurs de consultation Measurements
et d'aperçu CSV distinguent une valeur nulle, absente et numérique égale à zéro,
sans conversion ni remplacement. Le fichier et son contenu restent sélectionnés
après refus, sans confirmation ni nouvelle tentative automatique. Les composants,
styles et écrans existants sont réutilisés ; aucun formulaire artificiel créé.

## Tests ciblés

- 193 tests backend hors ligne réussis : contrats DTO, schéma non nullable,
  obligatoire/facultatif/défaut, refus HTTP préalables, identifiants, Event et CSV,
  régressions numériques B-MES-02 et temporelles B-MES-01. Deux tests d'admission
  API null/omission ajoutés après les 191 premiers résultats, sans répéter la suite.
- Trois tests PostgreSQL isolés réussis sur schémas temporaires du serveur DEV :
  contraintes NOT NULL réelles, création par défaut, omission et zéro persistés,
  aperçu CSV vide/null refusé sans mesure créée, ingestion réelle zéro/missing et
  lecture avec microsecondes, contrôles d'accès et refus des écritures directes.
  Schémas nettoyés ; aucune donnée publique modifiée.
- 264 tests Angular réussis dans sept fichiers : consultation Measurements,
  distinction null/absence/zéro, diagnostics CSV, préservation du fichier après
  refus et refus des aperçus invalides. La première compilation a détecté un
  typage unknown dans un nouveau test ; il a été corrigé avant l'exécution réussie.
  Aucun échec de test restant.
- Build local-auth réussi et publié. Les dépréciations backend préexistantes restent
  présentes ; aucune campagne globale ou build combiné relancé.

Journaux locaux ignorés par Git : `frontend/dist/b-mes-03/`.

## Publication et préservation

Publication limitée au backend et au build local-auth dans le DEV quotidien.
Aucun nouvel environnement, base ou conteneur permanent. FastAPI seul redémarré,
PID 34356 (précédent 16084) ; PostgreSQL n'a pas été redémarré.

Bundle effectivement servi **main-U6BXLXXM.js**, SHA-256
`bbb74d00dd430765e96a49f186c4c1f02aa13f7b914844ae40adb8fcc962e8b3`.
Index SHA-256 :
`416d1bea3d9ca7f77f7d54e72d60d89c0d4d630e856d3b52387533ca4f3a4082`.
96 modules JavaScript conformes par HTTPS/SHA-256 ; index conforme sur connexion,
Sensors, Measurements et acquisition ; trois health/readiness HTTP 200.
Sans session, les routes protégées contrôlées restent 401 ; suppressions Sensors,
création directe Measurements et modification Equipment restent 403 avec le code
READ_ONLY_WORKSPACE. Le précontrôle du lanceur confirme les écritures Sensors
montées, l'acquisition API/CSV et l'absence de POST direct Measurements exposé.

Comparaison avant/après réussie : neuf capteurs et 58 mesures, empreintes globales
des lignes inchangées, dont les empreintes individuelles #46/#47 et
DEV-SEN-TEMP-001. Conteneur PostgreSQL, date de démarrage, lanceur et ADMIN propre
inchangés ; 99 anciennes ressources conservées. Aucune écriture publique
authentifiée exercée pendant cette publication. Les valeurs et dates de recette
B-MES-02 ne sont ni rejouées ni nettoyées. Ces vérifications techniques ne valent
pas recette humaine B-MES-03.

## Parcours proposé à la livraison — référence historique

Les résultats humains effectivement déclarés et la clôture figurent en tête du
bilan. Les étapes ci-dessous conservent le parcours proposé initialement.

Compte `admin@entreprise2.com`, entreprise 2. Dans
`https://127.0.0.1:4443/data-acquisition?company_id=2`, onglet CSV, choisir la source
active **ING011 CSV FIX FINAL** et le profil **UTF-8 · virgule · décimale point (v1)**.
Source existante CSV_ONLY, sensor_ref temperature → capteur 5, équipement 4, site 3,
unité °C ; aucune création de source ni clé nécessaire.

Fichiers locaux : `frontend/dist/b-mes-03/recette/`, préfixe
`BMES03-20261229T134400`. Codex ne les a pas importés dans les données publiques.

1. Prévisualiser `BMES03-null-vides-refuses.csv` : trois lignes refusées (valeur
   vide, texte null, qualité vide), messages français, aucun bouton de confirmation
   exploitable et fichier conservé. Puis `BMES03-colonne-value-absente.csv` : refus
   explicite de colonne obligatoire manquante, sans insertion.
2. Remplacer par `BMES03-zero-valide.csv` : aperçu d'une valeur **0** avec qualité
   **missing**, pas de valeur absente. Confirmer volontairement ; seul le reçu de
   succès serveur doit confirmer une insertion réelle identifiable.
3. Dans Measurements, capteur 5, période UTC
   `[2026-12-29T13:44:00.370517Z, 2026-12-29T13:44:02.370517Z)` : retrouver zéro et
   qualité missing (Manquante), ouvrir la fiche et recharger. Aucun remplacement par une valeur
   absente ni perte des microsecondes. Les mesures antérieures, dont #46/#47,
   restent conservées.

Cette recette prévoyait l'ajout d'une mesure identifiée BMES03 (58 vers 59 sans
autre opération). L'utilisateur confirme la mesure #48 ; aucun nettoyage ni
nouveau comptage SQL de clôture effectué. La fenêtre d'âge de la
source reste de 30 jours ; des fichiers plus récents seront nécessaires si la
recette est différée au-delà. Le PATCH direct n'est pas un parcours de recette DEV :
son contrat est vérifié automatiquement en isolation, sans ouvrir ces écritures.
Les validations humaines définitives de B-MES-03 et FIX-01 figurent en tête du
bilan ; aucune recette supplémentaire n'est demandée pour cette consolidation.

## Limites et réserves

B-MES-04 (transactions, contraintes, doublons et corrections auditables) et
DEV-DATA-01 restent hors périmètre. Les écritures directes Measurements et les
opérations protégées restent 403 READ_ONLY_WORKSPACE ; écritures Sensors validées,
habilitations et isolation multi-entreprises préservées. Aucun assainissement des
données externes contournant les DTO, ni qualification de nouvelles écritures
directes Measurements. Toutes les réserves historiques restent maintenues :
M12/restauration, sécurité opérationnelle, performance/pagination concurrente,
unité non historique, seed strict, accessibilité, budgets CSS du build combiné en
échec, Q-MVP-03/Phase 14, X01–X09 PARTIELLE, ML, qualifications industrielles et
opérationnelles. Aucun GO global production, industriel ou MVP commercial.
