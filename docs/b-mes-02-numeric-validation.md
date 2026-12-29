# B-MES-02 — Fiabilisation de la validation numérique Measurements

## Clôture officielle du 29 décembre 2026

Branche `codex/b-mes-02`, référence main
`f3341af95a1891d4fde52ecb574e8a81cd11c94a`. L'utilisateur déclare la recette humaine
définitivement validée le 29 décembre 2026. B-MES-02 est officiellement clos sur
ce périmètre. AGENTS.md respecté, sans Computer Use.

### Preuves et validation humaine déclarées

La preuve de recette consignée est le retour explicite de l'utilisateur dans la
conversation de consolidation du 29 décembre 2026, avec les références métier
suivantes :

- Les six valeurs invalides sont refusées ; l'importation invalide est bloquée.
- Les deux mesures valides **#46 et #47** sont réellement enregistrées et
  restituées avec leur précision numérique et temporelle.

Ces résultats humains sont distincts des tests automatisés et contrôles techniques
ci-dessous. Aucune vérification SQL supplémentaire ni nouvelle recette réalisée
par Codex pour la clôture ; aucune capture, aucun résultat supplémentaire ou
scénario facultatif non déclaré n'est présenté comme validé humainement.
Les deux mesures #46/#47 et toutes les données existantes sont conservées, sans
nettoyage ni retour à l'état antérieur à la recette.

### Consolidation autorisée

Changements limités aux fichiers B-MES-02 validés : trois commits distincts pour
backend/tests, frontend, puis documentation/clôture. Intégration dans main
exclusivement par `--ff-only`, publication GitHub sans force-push et branche
`codex/b-mes-02` conservée. La concordance main local/origin/main/GitHub est
contrôlée après publication et les hashes sont fournis dans le bilan de livraison.
Aucun test, build, audit, déploiement ou redémarrage relancé pour consolider.
Le bundle publié `main-TEGJ4CHT.js`, ADMIN, les neuf capteurs et toutes les mesures
existantes, dont #46 et #47, restent préservés. Aucune opération sur PostgreSQL.

La prochaine priorité confirmée est **B-MES-03** : distinguer omission et null,
refuser null pour les champs SQL obligatoires et préciser les identifiants
positifs, selon le backlog Measurements. Aucun développement B-MES-03 commencé.

## Divergences et contrat retenu

Les DTO Measurements utilisaient un `float` coercitif : booléens, chaînes et
objets numériques convertibles pouvaient être acceptés, ainsi que NaN et les
infinis. Le contrat Event de l'acquisition API était déjà strict ; le parseur CSV
convertissait explicitement les cellules textuelles conformément aux profils
validés. Ces deux contrats d'acquisition ne sont pas réécrits.

Le validateur Measurements accepte exclusivement des nombres natifs entiers ou
flottants finis, compatibles avec le stockage PostgreSQL en double précision
binaire (binary64). Il refuse les booléens, chaînes, Decimal et coercitions
implicites, les dépassements et les entiers perdant de la précision à la conversion.
Un entier supérieur à 2^53 reste accepté s'il est exactement représentable
(2^53+2), contrairement à 2^53+1. Aucun arrondi décimal ni écrêtage ajouté :
flottants finis, maximum fini, sous-normal minimal et zéro signé sont conservés
dans Measurements. Les limites intrinsèques de binary64 restent applicables ;
aucune précision décimale arbitraire ni restitution du texte JSON initial promise.
L'acquisition Event conserve sa normalisation préexistante de -0 vers +0.

Les refus de requêtes des routes historiques Measurements renvoient 422 avec
localisation, code et message, sans réémettre la valeur rejetée ni un contexte
d'exception pouvant rendre NaN/Infinity non sérialisable. Ces routes d'écriture
restent non exposées dans le DEV professionnel. Les lectures professionnelles et
historiques refusent explicitement une valeur stockée non finie : 503 et code fixe
`MEASUREMENT_VALUE_UNAVAILABLE`, sans SQL interne, remplacement par zéro, omission
silencieuse de lignes ou réparation des données. Le périmètre de lecture et les
contrôles multi-entreprises restent appliqués avant projection numérique.

Aucune migration, contrainte SQL, modification de privilège, du seed ou du
lanceur. Les lectures seules des données DEV n'ont identifié aucune mesure non
finie. Les écritures externes contournant les DTO ne sont pas empêchées par une
nouvelle contrainte SQL ; une anomalie stockée provoquerait le refus explicite
décrit ci-dessus, à traiter séparément. Null et omission PATCH restent inchangés
(B-MES-03) ; transactions et autres dettes B-MES-04 ne sont pas traitées.

## Angular : parcours existants

Les listes et fiches Measurements vérifient les nombres finis sans coercition et
affichent un message français explicite sur une réponse numérique invalide. Le
transport d'authentification transmet uniquement le code fixe de cette erreur
Measurements ; aucune réponse serveur arbitraire n'est exposée.

L'import CSV existant explique les refus de non-finis, booléens et entiers sans
représentation exacte. Les profils décimale point et décimale virgule restent
inchangés. Un aperçu contenant une valeur numérique invalide est refusé côté
adaptateur ; fichier et saisies sont conservés, sans confirmation automatique ni
nouvelle tentative automatique. Aucun écran artificiel ni formulaire d'écriture
Measurements ajouté. Présentation existante et design system conservés.

## Vérifications automatisées ciblées

- **153 tests backend hors ligne réussis** : matrices des DTO, types refusés,
  bornes binary64, zéro signé, erreurs HTTP sûres, régressions temporelles et
  conversions CSV légitimes/refusées, contrat Event et admission API.
- **4 tests PostgreSQL réussis**, sur schémas temporaires isolés du serveur DEV :
  aller-retour des valeurs bit pour bit, refus de lectures NaN/Infinity stockées,
  isolation interentreprises, refus des écritures directes Measurements,
  acquisition CSV et API jusqu'à la lecture métier, régression des écritures
  Sensors et du conflit de version. Schémas nettoyés ; aucune écriture publique.
- **269 tests Angular réussis dans huit fichiers** : 259 dans sept fichiers puis
  dix tests de l'adaptateur d'aperçu CSV. Validation, consultation, diagnostics
  français, transport d'erreurs sûr et conservation du fichier après refus.
- Build `local-auth` réussi. Aucune campagne générale ni build combiné relancé.
  Les avertissements de dépréciation backend préexistants restent présents.

Journaux techniques locaux ignorés par Git : `frontend/dist/b-mes-02/`.

## Publication et préservation

Publication dans le DEV quotidien exclusivement, sans environnement, base ou
conteneur supplémentaire. FastAPI seul redémarré ; PostgreSQL n'est pas redémarré.
Bundle effectivement servi : **main-TEGJ4CHT.js**, SHA-256
`ed7722059631f41e41db4850a91d2734d142ef769cd5f2517c1083796daae030`.
Index SHA-256 :
`581196dc1e89dd69081f8812c77cc2c1875d4e5ddcd07cab68f997399f619673`.
FastAPI PID 16084 ; `/health`, readiness auth locale et plateforme : HTTP 200.
Les 96 modules JavaScript sont vérifiés par HTTPS et SHA-256, ainsi que l'index
servi aux routes existantes connexion, Sensors, Measurements et acquisition.
Les contrôles d'authentification restent 401 pour les lectures/écritures protégées
sans session ; suppressions Sensors, création directe Measurements et modification
Equipment restent 403 `READ_ONLY_WORKSPACE`. Aucun appel d'écriture publique
authentifié effectué pendant la publication.

Comparaison avant/après publication, antérieure à la recette humaine : neuf capteurs,
56 mesures, empreintes des lignes
inchangées, `DEV-SEN-TEMP-001` conservé, conteneur PostgreSQL et démarrage inchangés,
ADMIN propre et inchangé, lanceur inchangé et 98 anciennes ressources conservées.
Les écritures Sensors restent montées avec leurs protections existantes. La
disponibilité et les empreintes constituent des contrôles techniques, pas une
recette visuelle ou fonctionnelle humaine.

## Parcours proposé lors de la livraison — référence historique

Les étapes ci-dessous décrivent la proposition initiale. Les résultats humains
effectivement déclarés et la clôture figurent en tête du bilan.

Compte existant `admin@entreprise2.com`, entreprise 2. Ouvrir
`https://127.0.0.1:4443/data-acquisition?company_id=2`, onglet CSV, source active
**ING011 CSV FIX FINAL** (CSV_ONLY, correspondance `temperature`, capteur 5,
équipement 4, site 3, unité °C). Aucune création de source ni clé API nécessaire.

Les fichiers locaux préparés sont sous
`frontend/dist/b-mes-02/recette/`, préfixe événement
`BMES02-20261229T121151`. Ils ne sont pas importés par Codex.

1. Choisir le profil **UTF-8 · virgule · décimale point (v1)** et
   `BMES02-refus-numeriques.csv`. Prévisualiser : six lignes refusées (NaN,
   Infinity, -Infinity, true, entier 9007199254740993 et dépassement 1e309),
   diagnostics français, confirmation impossible et fichier sélectionné conservé.
2. Remplacer par `BMES02-valide-point.csv`, même profil. Deux lignes valides,
   valeurs 42.125 et 1.2345678901234567. Confirmer volontairement l'import : seul
   un succès serveur et son reçu doivent confirmer les deux insertions.
3. Dans Measurements, sélectionner le même capteur et la période UTC
   `[2026-12-29T12:11:51.123450Z, 2026-12-29T12:11:53.123450Z)`.
   Les deux mesures doivent être visibles avec leurs valeurs, puis après
   rechargement et dans la fiche. Le séparateur décimal affiché peut être français.
4. Facultatif : prévisualiser `BMES02-valide-virgule.csv` avec le profil
   **UTF-8 · point-virgule · décimale virgule (v1)** : mêmes deux valeurs. Ce fichier
   reprend les identifiants du fichier valide précédent ; aucune seconde
   confirmation nécessaire pour vérifier la conversion.

L'import valide était prévu pour ajouter volontairement deux mesures identifiables
(56 vers 58 si aucune autre recette n'intervenait). Ce calcul prévisionnel n'est
pas un nouveau comptage SQL de clôture. Les mesures de recette #46/#47 sont
confirmées par l'utilisateur ; aucun nettoyage ni retour arrière automatique.
Les timestamps doivent rester dans la fenêtre d'âge autorisée de la source
(30 jours) ; différer la recette au-delà nécessiterait des fichiers datés à nouveau,
sans élargir la politique d'acquisition. L'API machine est vérifiée automatiquement
avec PostgreSQL isolé ; aucune recette par écran de saisie numérique inexistant.

## Réserves maintenues

B-MES-03/04 et DEV-DATA-01 restent hors périmètre. Les écritures directes
Measurements et suppressions Sensors restent interdites (`READ_ONLY_WORKSPACE`).
Les écritures Sensors habilitées et leur validation humaine antérieure sont
préservées. M12/restauration, sécurité opérationnelle, performance, pagination sous
ingestion concurrente, unité non historique, seed strict, accessibilité, budgets
CSS du build combiné en échec, Q-MVP-03/Phase 14, X01–X09 PARTIELLE et toutes les
réserves ML, industrielles et opérationnelles restent ouvertes. Aucun GO global
production, industriel ou MVP commercial ne découle de cette livraison.
