# Phase 15.2 — ING-01.1 : Importation CSV sécurisée

## Clôture humaine — ING-01.1, FIX-01 et FIX-02, 23 décembre 2026

Les sept scénarios ci-dessous sont validés humainement le 23 décembre 2026
dans DEV : deux mesures, reçus/provenance, rejeu initial, refus des conflits,
erreurs métier et périmètre, doublons et deux profils.
La sélection initialement bloquée provenait d’une source non encore créée :
aucun bug de création de source n’est confirmé.

[FIX-01 : onze corrections, mode CSV sans jeton et recette finale](ing-01-1-fix-01-csv-journey.md).
ING-01.1, les onze corrections FIX-01 et la retouche visuelle FIX-02 sont
officiellement validés humainement sur leur périmètre testé le 23 décembre 2026.
[Clôture, preuves et consolidation](ing-01-1-consolidation.md).
Le bundle final DEV conservé est main-4NV7QXJT.js ; les versions antérieures
dans les bilans de livraison ci-dessous sont historiques.
Le formulaire est accessible depuis Import CSV, sans identité API.
Les étapes Sources API/génération de jeton plus bas décrivent la livraison
initiale ; elles ne sont plus requises pour une nouvelle source CSV uniquement.
La livraison initiale sans migration reste historique : FIX-01 ajoute une
migration de fonction bornée, sans table ni réécriture de données.

## Portée et état

Développement intégré sur `codex/ing-01-1-csv`, depuis main
`008055e2c8a72e561bb96e07c767cf9e0387dd6e`. ING-01.2-A/B et ses correctifs
restent clos sur leur périmètre validé ; Q-MVP-04 reste clos documentairement.
ING-01.1, FIX-01 et FIX-02 sont **clos sur leur périmètre testé et validé
humainement le 23 décembre 2026**. La consolidation est autorisée en trois
commits, main par --ff-only et publication GitHub sans force-push.
Conformément à AGENTS.md, aucune recette navigateur par Codex, aucun Computer Use.

## Parcours réellement implémenté

Dans **Acquisition de données → Import CSV** : source autorisée, profil explicite,
fichier, **Analyser le fichier**, aperçu/diagnostics, case de confirmation,
**Confirmer l’importation**, résultat puis **Consulter le reçu**. L'historique
commun distingue **Import CSV** et **API REST JSON** ; la provenance d'une mesure
et sa navigation vers le reçu conservent cette distinction.

Composant CSV intégré au module existant, boutons fondés sur le mixin d'actions
validé, tableaux défilants, noms des sources/actifs, états chargement/refus/conflit/
erreur/succès et disposition adaptative. Aucun nouveau style global ; les styles
et cases Nebular FIX-02 sont conservés. La confirmation CSV utilise une case
native dimensionnée comme l'éditeur de permissions existant. Le rendu visuel,
le clavier et les largeurs devront être recettés humainement, sans certification
exhaustive d'accessibilité/responsive.

## Réutilisation et persistance

Le CSV est un adaptateur vers **le même IngestionService**. Le corps transactionnel
d'admission ING-01.2 est extrait en `admit_in_transaction` ; le point d'entrée
technique JSON conserve authentification, contrat, reçu et codes 201/200.
Source, Mapping, Event, BatchCommand, verrous, collisions, quota, Measurement,
lots/lignes et reçus sont réutilisés. Aucun deuxième stockage ni moteur métier.

**Livraison initiale : aucune migration nécessaire.** FIX-01 ajoute uniquement
la migration de fonction ing_0003_csv_sources, déjà appliquée et qualifiée
avant consolidation, sans table ni DML métier. Les lots CSV enregistrent dans leur payload JSON
existant un petit contexte serveur `_transport` (canal CSV, profil, empreinte du
fichier) et `_actor` (utilisateur professionnel auteur de l'admission). Aucune
donnée brute ni nom/chemin client n'est persisté. Les événements canoniques et le
snapshot de source restent les preuves durables ; les lignes pointent vers les
Measurement comme pour l'API. Les lots historiques sont lus comme REST_JSON en
l'absence de ces champs, sans UPDATE ni backfill.

Le reçu CSV restitue profil et acteur d'origine. Un rejeu du même lot retrouve
son reçu original, même par un autre utilisateur actuellement autorisé ; il
n'attribue pas rétroactivement l'admission au nouvel utilisateur. Le journal
durable des tentatives/refus n'est toujours pas implémenté.

## Contrats et endpoints

POST professionnels dédiés, sous `/api/v1/ingestion-management` :

| Route | Résultat |
| --- | --- |
| `/csv/preview` | 200 : source/version, profil, lignes, aperçu, diagnostics bornés, compteurs prévus, confirmation si admissible |
| `/csv/confirm` | 200 après commit : source, reçu commun, `replay` ; un rejeu ne crée aucune mesure |

Le transport professionnel existant attend 200. Cette convention ne modifie pas
les codes 201/200 des endpoints techniques ING-01.2.

Corps JSON borné transportant les **octets du fichier en base64**, sans multipart,
écriture temporaire sur disque ou archive :

```json
{
  "source_id": "UUID_DE_LA_SOURCE",
  "profile": "csv-v1-comma-dot",
  "filename": "synthetic.csv",
  "content_base64": "OCTETS_UTF8_EN_BASE64"
}
```

`batch_key` est facultatif et limité par Identifier. S'il est absent, le serveur
le dérive de source/profil/empreinte des octets ; il exclut le nom du fichier.
Confirmation : renvoyer **le même corps**, avec le champ `confirmation` fourni
par l'aperçu et `confirmed=true`. Ne pas ajouter/changer batch_key entre ces deux
requêtes. Une divergence nécessite un nouvel aperçu.

Le serveur valide l'enveloppe stricte, refuse clés JSON dupliquées et champs
supplémentaires. Origine HTTPS exacte, `X-Company-ID` unique et Bearer de session
professionnelle sont exigés ; aucune query, compression ou redirection. Le jeton
technique de source n'est ni demandé ni renvoyé par l'import CSV.

## Profil, mapping et validation

- `csv-v1-comma-dot` : UTF-8, BOM initial accepté, virgule, décimale point.
- `csv-v1-semicolon-comma` : UTF-8, BOM initial accepté, point-virgule,
  décimale virgule. Pas d'auto-détection silencieuse.
- Cinq colonnes obligatoires : `sensor_ref`, `observed_at`, `value`, `unit`,
  `quality` ; `event_id` facultative. Ordre des colonnes libre ; doublons,
  colonnes inconnues/manquantes et lignes de largeur incorrecte refusés.
- Parser CSV strict avec guillemets ; pas de chemin client, archive ou binaire.
  Extension `.csv`, basename sans séparateur/contrôle/lettre de lecteur.
- Nombres syntaxiquement stricts selon le profil, signe/exposant autorisés ;
  pas de séparateur de milliers ou espace coercitif. Validation Event existante
  des non-finis, booléens/null et entiers dont Float perd la valeur.
- Dates ISO avec fuseau obligatoire, UTC et précision microseconde sans troncature ;
  fenêtres de retard/futur existantes. Unité exactement compatible, sans conversion.
- Mapping immuable sensor_ref → capteur existant actif et unité. Aucune création
  implicite d'entreprise/site/équipement/capteur. Qualité explicite conservée ;
  une valeur manquante ne devient ni zéro ni `good`.

## Identité stable et conflits

Sans event_id : `csv-v1:` + SHA-256 du tuple canonique versionné
`["csv-v1", source_id, sensor_id résolu, observed_at UTC à six décimales]`.
Le tuple reste identifiable dans source/ligne/mesure canonique et est comparé ;
l'empreinte n'est ni une authentification ni l'unique preuve d'égalité.
Le préfixe réservé est refusé pour un event_id explicitement fourni en CSV.

Nom du fichier, position, ordre, valeur, qualité et version du mapping sont exclus
de **l'identité de l'événement**. Un renommage donne le même lot si les octets sont
identiques. Un réordonnancement ou offset équivalent peut produire un autre lot
(empreinte de fichier différente), mais ses événements reconnus sont répétés,
jamais dupliqués. Le mapping peut présenter un autre alias du même capteur sans
changer l'identité générée. La clé de lot conserve son contrat strict de contenu.

Identité existante/données identiques : réutilisation. Valeur/qualité divergente :
conflit ; doublons internes identiques : répétitions, contradictions : rejet.
Une autre source ou une autre identité au même capteur/instant entre en conflit.
Mesure historique sans provenance : conflit même si sa valeur paraît identique,
sans fusion, réétiquetage ou modification rétroactive. Les verrous par source et
capteur et contraintes ING-01.2 restent actifs, sans contrainte rétroactive sur
Measurement. Un écrivain SQL opérateur hors protocole sort toujours de la garantie.

## Sécurité de l'aperçu et de la confirmation

Admission humaine réservée à l'autorité de gestion existante : appartenance
active `company_admin` et les cinq droits explicites `companies:read`,
`assets:read`, `measurements:read`, `memberships:manage`, `permissions:manage`.
La source doit en plus posséder `measurements:ingest`. Ce choix conservateur
n'ouvre pas l'import aux simples lecteurs ou aux administrateurs plateforme
sans appartenance industrielle. Aucun grant automatique ni droit SQL ajouté.

Authentification/droits avant lecture du corps ; nouvelle vérification lors du
traitement, puis avant commit. Entreprise établie par la session autorisée et le
contexte serveur, source et chaîne industrielle contrôlées. Révocation/rotation,
état du capteur, mapping et droits restent protégés par les verrous communs.

L'aperçu n'effectue **aucun INSERT/UPDATE/commit**, ne consomme pas de séquence de
mesure et ne réserve pas de données. Il exécute les contrôles communs en mode
lecture sous les mêmes verrous, puis libère sa transaction. Les validations
canoniques/mapping sont diagnostiquées par ligne ; un conflit transactionnel peut
arrêter l'examen : les autres conflits ne sont pas tous énumérés en une seule passe.
Les compteurs de lignes décrivent les contrôles effectués, pas une garantie physique
ou une admission. Les prévisions ne sont retournées que si le lot a passé le moteur.

Une confirmation opaque HMAC est liée aux octets/enveloppe, profil, source/version,
entreprise, session et expiration (300 s par défaut). Aucun fichier/cache de
prévisualisation n'est stocké côté serveur. La clé aléatoire du processus n'est
ni exposée ni journalisée ; un redémarrage invalide les aperçus, pas les reçus.
TTL injectable côté serveur entre 30 et 900 s. À la confirmation, le serveur
revérifie ce lien, reparse et revalide entièrement avant la transaction atomique.

Angular garde le fichier et la confirmation uniquement en mémoire, les efface
sur changement de contexte/déconnexion/destruction, invalide l'aperçu au changement
de source/profil/fichier, refuse les doubles soumissions et écarte les réponses
tardives. Cellules affichées par interpolation échappée ; aucun HTML importé ou
export de rejets à formules n'est proposé. Si un export est ajouté ultérieurement,
la neutralisation des formules reste obligatoire.

Une confirmation déjà envoyée peut terminer même si la navigation annule la
requête côté navigateur : ne pas assimiler annulation HTTP à rollback serveur.
En résultat incertain, consulter l'historique puis réanalyser/rejouer le même
fichier, profil et source ; la clé dérivée permet de retrouver le reçu existant.

## Limites et erreurs

Limites de source inchangées : max_rows 100 par défaut (1..1000), max_bytes 65 536
(1 024..1 048 576), lots réussis/minute 60 (1..600), fenêtres temporelles et
conservation existantes. max_bytes compte les **octets CSV décodés** ; l'enveloppe
JSON/base64 a un plafond distinct de **1 400 000 octets**, réception **10 s**.
Ces plafonds de transport n'élargissent aucune limite de source.

Politique serveur CsvPolicy injectable : champ 2 048 caractères par défaut
(64..8192), parsing 3 s (1..5), aperçu 10 lignes (1..10), diagnostics retournés
20 (1..20), nombre total signalé. Six colonnes maximum. Contrôles de durée du
moteur commun avant chaque événement et avant commit : 10 s ; timeouts SQL
et verrouillage ING-01.2 conservés. Les échecs d'aperçu ne sont pas un quota
distribué anti-abus : la qualification opérationnelle reste ouverte.

200 avec `can_confirm=false` pour les erreurs par ligne/conflits détectés lors
de l'aperçu ; structure/enveloppe invalide 422, format 415, limite 413,
temps de réception/parsing 408, droits 401/403, source étrangère/absente 404,
source révoquée/contexte expiré/conflit à la confirmation 409, quota 429,
indisponibilité 503. Erreurs structurées et corrélées sans valeurs d'entrée,
exceptions SQL ni secret. Aucun faux succès avant commit ; rollback complet.
Sur panne de commit, aucune admission n'est déduite comme nulle sans preuve.

## Tests ciblés et fichiers modifiés

- **64 tests backend réussis** : CSV parsing/limites et non-régression contrats,
  routes JSON et assemblage professionnel (CSV protégé, écritures génériques fermées).
- **25 tests PostgreSQL isolés réussis** : 19 acquis revérifiés + 6 CSV
  (aperçu sans DML, confirmation liée au contexte/session/version/TTL, HTTP,
  rejeu, concurrence entre deux utilisateurs, collisions après aperçu,
  rollback d'une première insertion, origine et reçus). Schémas jetables et
  séquences locales existants, aucune base ou conteneur ajouté.
- **93 tests Angular réussis**, cinq fichiers : CSV, Acquisition, transport,
  provenance et détail de mesure. Fichier/aperçu/confirmation, erreurs échappées,
  contexte modifié, réponses tardives, doubles soumissions, résultat incertain,
  droits et non-régression des parcours existants.
- Revue finale des boutons CSV : réutilisation du mixin d'actions, suivie d'une
  revérification de **6 tests CSV réussis** et du build. Un défaut d'encodage
  introduit pendant cet ajustement a été détecté par les assertions françaises
  et corrigé en UTF-8 avant publication. Mapping/unité ensuite factorisés dans
  un résolveur commun : 64 backend et 25 PostgreSQL revérifiés avec succès,
  incluant la lecture métier existante de la mesure CSV et le refus interentreprises.
  Campagnes répétées non additionnées.
- Avertissements Python de dépendances préexistants (Starlette/httpx, utcnow
  SQLAlchemy) conservés ; aucune qualification globale déduite de ces succès.

Principaux fichiers : services `ingestion_csv.py` et `ingestion.py`, route
`ingestion_csv.py`, assemblage management/local runtime, projections des reçus
et canaux ; composant Angular `csv-import.*`, transport/contrats et onglet du
module Ingestion, libellé du canal dans Provenance ; tests CSV Python/Angular
et adaptation isolée du search_path de fixture ; sept fichiers synthétiques
dans `docs/fixtures/ing-01-1`. Aucun fichier ADMIN modifié.

Commandes (racine du dépôt pour Python, frontend pour npm) :

```powershell
.\backend\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider -o 'pythonpath=backend tests infra/development' tests/ingestion/test_csv.py tests/ingestion/test_contracts.py tests/ingestion/test_routes.py tests/b2b_runtime/test_ingestion_assembly.py
$env:ING012_POSTGRES_QUALIFY='1'
$env:ING012_DEV_CONFIG='D:/integration/industrial-predict/development/config.json'
.\backend\.venv\Scripts\python.exe -B -m pytest -q -x --tb=short -p no:cacheprovider -o 'pythonpath=backend tests infra/development' tests/ingestion/test_postgres.py tests/ingestion/test_management_postgres.py tests/ingestion/test_csv_postgres.py
npm test -- --watch=false --include=src/app/features/ingestion/ingestion.spec.ts --include=src/app/features/ingestion/ingestion-transport.spec.ts --include=src/app/features/ingestion/csv-import.spec.ts --include=src/app/features/measurements/components/measurement-provenance.spec.ts --include=src/app/features/measurements/pages/measurement-detail/measurement-detail.component.spec.ts
npm run build -- --configuration local-auth --output-path dist/ing-01-1-csv-candidate
```

## État DEV — publication initiale historique

**Publication réussie le 23 décembre 2026**, API existante redémarrée de PID 26776
vers **20636**, PostgreSQL conservé en fonctionnement. Aucun nouveau service,
base, conteneur ou changement de launcher/configuration. Identité, date de
démarrage et montages PostgreSQL comparés inchangés ; ADMIN propre au même HEAD
`d87acb28b7f3df7e790213236fdd9033e3584f2a`.

Build final local-auth : **803,75 kB initiaux**, module Acquisition/CSV différé
**80,93 kB**, sans revendication de performance humaine. 96 ressources du candidat
contrôlées sur disque ; entrée, module Acquisition et module Provenance conformes
octet pour octet par HTTPS :

| Ressource | Fichier | SHA-256 |
| --- | --- | --- |
| Entrée Angular | `main-W4DVMYZY.js` | `2a33fd526738d04b0ca28f097992374966b593f1596556430ee3c67bc8a3cd51` |
| Acquisition / CSV | `chunk-JJZAK6W6.js` | `61c7e1eb6085eff047b3dd59c78bccc4055619b37c84a546d598edf9e0c31533` |
| Provenance | `chunk-NBFSQU4H.js` | `12da3beeae6ea0c1e2327af7f728382113dcf53e0580888e88d30ce5eafecfe0` |

CSS global **styles-VW5DPP54.css inchangé** ; fichier de thème Nebular FIX-02
identique à HEAD. SCSS CSV limité au nouveau composant.
Health, readiness locale et plateforme : **200**. Routes Angular acquisition,
mesure 43 et reçu existant : **200**, index conforme, sans prétendre observer leur
contenu authentifié dans un navigateur. Sources/lots/catalogue/provenance/rotation
sans session : **401** ; preview/confirm CSV sans session : **401** ; origine CSV
étrangère : **403** ; écritures génériques : **403** ; canal technique sans jeton :
**401** ; readiness Google : **503 attendu**, réserve inchangée.

Le premier contrôle préalable de route s'est arrêté avant tout redémarrage,
car l'inventaire direct ne développait pas les routeurs différés FastAPI.
Le contrôle utilise désormais les chemins OpenAPI enregistrés ; reprise réussie,
sans modification de production, nouveau test ou build pour ce seul ajustement
du script de publication. Sauvegarde d'index et retour préparés, non utilisés.

Aucune migration ni nouvelle source/mesure de recette créée automatiquement.
Les preuves positives sont obtenues en PostgreSQL isolé ; le parcours authentifié
DEV attend exclusivement la recette humaine. Les artefacts de publication et
sauvegardes restent locaux ignorés dans `frontend/dist/ing-01-1-csv-activation`.

## Procédure initiale des sept scénarios — validés humainement le 23 décembre 2026

1. Se connecter à [DEV](https://127.0.0.1:4443/connexion), ouvrir **Acquisition de
   données**, entreprise **2** par son nom. Les trois anciennes sources ont été
   déclarées révoquées lors de la clôture ING-01.2 : ne pas les réactiver.
2. Dans **Sources API**, créer une source **ING011 CSV SYNTHETIC** d'origine
   **Synthétique (test)**. Réutiliser les noms site/équipement/capteur de la source
   ING012 TEST ANGULAR pour sélectionner **le capteur 5**, unité °C. Ajouter
   la référence **temperature**, cocher admission et lecture des reçus, garder
   les limites par défaut. Créer ; fermer/effacer le jeton sans le communiquer :
   il n'est pas requis pour le CSV. Aucun droit de compte à ajouter.
3. Ouvrir **Import CSV**, choisir cette source et le profil **UTF-8 · virgule ·
   décimale point (v1)**. Sélectionner
   [01-valide.csv](fixtures/ing-01-1/01-valide.csv) depuis
   `D:\projets\industrial-predict\docs\fixtures\ing-01-1`.
4. **Analyser le fichier** : deux lignes conformes, zéro erreur, **2 nouvelles,
   0 répétition prévue** si les instants sont libres. Contrôler les noms,
   mapping/version, dates UTC, 42,125 °C suspect et 42,25 °C estimated. Aucune
   mesure insérée tant que la confirmation n'a pas été envoyée. Un conflit
   historique doit bloquer, jamais être supprimé ou écrasé pour faire passer la recette.
5. Cocher la confirmation puis **Confirmer l’importation** une fois. Résultat
   après commit, compteurs **2 admises / 0 répétition**. Relever lot et IDs de
   mesures, sans secret. **Consulter le reçu**, vérifier canal **Import CSV**,
   origine synthétique/non qualifiée, valeurs/qualités, puis **Consulter la mesure**.
   Dans **Provenance et ingestion**, canal CSV et lien retour au reçu ; F5 conserve
   les mesures et reçus via les lectures existantes.
6. [02-rejeu-identique.csv](fixtures/ing-01-1/02-rejeu-identique.csv) : même contenu
   avec autre nom. Aperçu indique lot déjà admis ; confirmation restitue **le même
   reçu et les mêmes IDs**, aucune nouvelle mesure. Les compteurs du reçu original
   restent 2/0 : ne pas les interpréter comme une nouvelle admission du rejeu.
7. [03-conflit.csv](fixtures/ing-01-1/03-conflit.csv) après le valide : valeur
   modifiée au même instant → aperçu bloqué, conflit d'événement ; aucune nouvelle
   mesure, reçu initial et valeurs inchangés.
8. [04-erreurs-metier.csv](fixtures/ing-01-1/04-erreurs-metier.csv) : trois erreurs
   (NaN, date sans fuseau, qualité inconnue), confirmation indisponible.
   [05-perimetre-refuse.csv](fixtures/ing-01-1/05-perimetre-refuse.csv) : référence
   non autorisée, diagnostic de périmètre et aucune admission.
9. [06-doublons-identiques.csv](fixtures/ing-01-1/06-doublons-identiques.csv) après
   le valide : deux occurrences du premier événement → **0 nouvelle / 2 répétitions**,
   nouveau reçu sans nouvelle mesure. Profil point-virgule avec
   [07-point-virgule.csv](fixtures/ing-01-1/07-point-virgule.csv) : **0 / 2 répétitions**,
   mêmes événements reconnus ; mauvais profil doit être refusé.
10. Analyser puis changer profil/source/fichier ou entreprise : ancien aperçu
    non confirmable. Attendre cinq minutes : aperçu expiré. Avec les comptes
    existants disponibles seulement, vérifier consultation sans import et refus
    de périmètre. Ne pas créer de grants pour réussir la recette.
11. Vérifier clavier, focus, petites/grandes largeurs, erreurs et succès ;
    noter uniquement les parcours/profils effectivement observés. Révoquer la
    source synthétique si souhaité, puis vérifier conservation des reçus et
    refus d'un nouvel import ; ne pas modifier les mesures historiques 42/43.

Fichiers datés **23 décembre 2026, 10:00:01/02 UTC**, microsecondes 123456.
Ils supposent des instants disponibles et la fenêtre de retard par défaut de
30 jours. Pour une recette ultérieure, changer les deux instants de façon
cohérente dans **tous** les fichiers, sans réécrire d'anciennes mesures.
Ce jeu peut admettre deux mesures synthétiques **uniquement à l'action humaine**.
Aucune donnée industrielle réelle ou confidentielle, aucun secret dans les fichiers.

## Réserves conservées

X01–X09 : preuves ciblées nouvelles mais qualification globale toujours ouverte.
Q-MVP-03 et Phase 14 ouverts ; Q-MVP-04 clos documentairement uniquement.
Failure Risk GO méthodologique / NO-GO opérationnel ; Health Score GO descriptif
uniquement ; RUL GO méthodologique / NO-GO prédictif et industriel ; fraîcheur
NOT_QUALIFIED. Aucun entraînement ou calcul ML activé par une admission.
Réserves industrielles, sécurité opérationnelle, performance (cible trois secondes
non satisfaite), PostgreSQL/concurrence historiques, multi-comptes/accessibilité,
restauration effective/M12 et restauration Google non qualifiée maintenues.
Pas de GO client/pilote persistant. Pas d'import massif/asynchrone, conversion
générale d'unités, traitement d'archives, export de rejets ou connecteur ING-01.3.
La recette humaine ING-01.1/FIX-01/FIX-02 est acquise dans sa portée ; la
consolidation autorisée ne clôture aucune réserve globale.
