# B-MES-04 — Contraintes, transactions et erreurs Measurements

## Clôture officielle du 29 décembre 2026

Branche `codex/b-mes-04`, base main
`e3e26e1d1414711739c05201bc3f8d4968f62615`. AGENTS.md respecté, sans Computer Use.
L'utilisateur déclare la recette humaine B-MES-04 validée le 29 décembre 2026.
B-MES-04 est officiellement clos sur le périmètre livré, avec la distinction de
preuves et les limites ci-dessous. B-MES-01/02/03 et FIX-01 restent clos sur leurs
périmètres validés ; les données de recette sont conservées.

### Preuves humaines — parcours CSV uniquement

Le retour explicite de l'utilisateur dans la conversation de consolidation du
29 décembre 2026 confirme : conflit CSV correctement détecté, importation du lot
bloquée, aucune nouvelle mesure visible et mesure **#48 intacte**.
Cette validation humaine concerne le parcours d'acquisition CSV testé. Aucune
preuve SQL, capture ou recette supplémentaire n'est inventée ou déduite de ce
retour ; elle ne qualifie pas les écritures du service historique Measurements.

### Preuves techniques — service historique et régressions ciblées

Les 164 tests hors ligne et 13 tests PostgreSQL déjà réussis sont des preuves
automatisées antérieures à la clôture, détaillées plus bas. Ils couvrent notamment
les contraintes, rollback, verrous, échecs de commit et acquittement incertain du
service historique, ainsi que quatre régressions d'acquisition/accès. Les schémas
PostgreSQL étaient isolés des données publiques. Ces preuves ne constituent ni
une recette humaine de ce service ni une autorisation d'écriture directe en DEV.
Les contrôles techniques HTTPS/disponibilité restent une troisième catégorie de
preuves, distincte des tests et du retour humain.

### Consolidation autorisée et prochaine mission

Consolidation limitée aux neuf fichiers du périmètre validé : un commit
backend/tests, puis un commit documentation/clôture. Aucun fichier frontend
modifié, donc aucun commit frontend artificiel. Intégration dans main exclusivement
par `--ff-only`, publication GitHub sans force-push, branche `codex/b-mes-04`
conservée. Concordance main local/origin/main/GitHub contrôlée après publication ;
les hashes sont fournis dans le bilan de livraison.

Aucun test, build, audit, déploiement, redémarrage ni opération PostgreSQL relancé
pour consolider. DEV conserve main-EZMLZW4E.js, ADMIN, les neuf capteurs et les
59 mesures, notamment #48, sans nettoyage ni modification de données. Les
restrictions d'écriture directe Measurements restent intégralement maintenues.

**Prochaine mission décidée : DEV-DATA-01** — enrichir le DEV quotidien avec
deux entreprises opérationnelles, tous les profils RBAC existants et des données
métier cohérentes. Aucun développement, création de compte, changement de rôle,
seed ou enrichissement de données commencé pendant cette consolidation.

## Défauts constatés et corrections

Le service historique Measurements effectuait flush/commit sans protection
transactionnelle propre, et un refresh après commit. Les routes ne traitaient
que ValueError ; IntegrityError pouvait donc laisser une session en échec, et une
erreur de refresh pouvait survenir après la persistance. Aucun message métier
stable ne distinguait ces situations. Les mises à jour ne rechargeaient pas la
ligne sous verrou et la vérification du capteur ne verrouillait pas sa chaîne
industrielle.

Le service réutilise les principes B-SEN-03 : transaction détenue par le service
dans une session de requête, commit unique, rollback centralisé et erreurs
publiques fixes indépendantes du texte SQL. Les repositories conservent leurs
flush/refresh avant commit, puis la projection MeasurementRead est validée avant
commit. expire_on_commit est désactivé pour le commit et restauré ensuite ; aucun
refresh/lecture SQL après commit pour préparer la réponse. Aucun retry automatique.

Les mises à jour/suppressions historiques verrouillent la ligne et la rechargent
avec populate_existing. Des PATCH portant sur des champs distincts conservent les
modifications déjà commises par l'autre transaction. Une ligne disparue est
explicitement indisponible ; un rattachement inattendu provoque un conflit.
Le capteur, son équipement et son site sont verrouillés en partage jusqu'au
commit, selon le mécanisme de chaîne industrielle utilisé par l'acquisition.
Ces verrous assurent l'intégrité ; ils ne constituent pas une autorisation.

| Situation | Code public | HTTP |
| --- | --- | --- |
| Rattachement capteur absent / FK Measurements | MEASUREMENT_SENSOR_UNAVAILABLE | 409 |
| Violation d'une unicité existante | MEASUREMENT_UNIQUENESS_CONFLICT | 409 |
| NOT NULL, CHECK, taille ou plage SQL incompatibles | MEASUREMENT_CONSTRAINT_CONFLICT | 409 |
| Sérialisation, deadlock, attente de verrou, ligne devenue obsolète | MEASUREMENT_CONCURRENT_WRITE | 409 |
| Mesure disparue sous verrou | MEASUREMENT_NOT_FOUND | 404 |
| Échec de stockage avant tentative de commit | MEASUREMENT_STORAGE_UNAVAILABLE | 503 |
| Commit non acquitté ou rollback impossible | MEASUREMENT_WRITE_UNCONFIRMED | 503 |

Si le rollback échoue, la session est invalidée ; les erreurs de nettoyage ne
remplacent pas le message public sûr. Une violation de contrainte au commit
(contrainte différée) implique un échec confirmé de transaction et reste un
conflit, distinct d'un acquittement perdu. Après acquittement perdu, rollback local
ne signifie pas annulation d'un commit déjà exécuté : aucun succès ni absence de
persistance n'est annoncé. Vérification des données nécessaire avant resoumission.

## Périmètre d'acquisition et d'interface

Les routes d'écriture historiques Measurements restent non exposées en DEV et
refusées par READ_ONLY_WORKSPACE. Leur correction n'active ni création manuelle,
ni édition, ni suppression dans Angular. Les contrôles d'accès professionnels,
les écritures Sensors et l'isolation multi-entreprises sont inchangés.

L'acquisition API/CSV conserve son moteur transactionnel existant : verrous de
source et capteurs, vérification des rattachements et autorisations avant commit,
lot atomique, identités d'événement/lot et reçus, refus des conflits sans upsert,
rejeu identique idempotent. Aucun parser, contrat d'admission, route ou privilège
SQL d'acquisition modifié. Seules les régressions directement pertinentes ont été
exécutées, sans nouvelle campagne ING-01.1/01.2.

Angular réutilise sans modification les diagnostics validés par FIX-01 : conflit
d'événement/instant/lot explicite en français, fichier conservé, confirmation
bloquée, acquittement incertain signalé et historique à consulter. Aucun écran
artificiel ni changement de design system. Aucune source Angular modifiée : ni
test Angular ni rebuild/frontend redéployé inutilement. Bundle conservé
**main-EZMLZW4E.js**. Publication du backend seulement.

## Règles et limites à conserver

Aucune migration, donnée publique, contrainte SQL ou privilège modifié.
L'unicité sensor/timestamp n'est pas introduite : la table Measurements permet
des lignes au même instant, tandis que l'acquisition applique sa règle existante
de conflit par capteur/instant. Le code d'unicité ne prétend pas qu'une telle
contrainte métier existe ; il traite les contraintes effectivement rencontrées
(notamment la clé primaire).

La déduplication et l'idempotence qualifiées restent celles de l'acquisition.
Le service historique n'est pas rendu idempotent et ne constitue pas une API
d'écriture SaaS autorisée. Les verrous ne fournissent pas de version optimiste
client : deux modifications du même champ resteraient séquentielles, la dernière
valeur prenant effet. Aucune qualification humaine de concurrence des écritures
directes n'est déduite des tests isolés.

Les corrections auditables d'une mesure acquise ne sont pas ajoutées par un
écrasement silencieux ou un nouveau modèle de données : la règle d'acquisition
existante refuse la réécriture. Un futur parcours de correction devra définir
explicitement identité, historique, auteur, motif, liens aux reçus et contrôle
de version, avant toute ouverture de ces écritures. Ce point reste une réserve
de qualification et ne doit pas être présenté comme une fonctionnalité livrée.
La nouvelle transaction suppose une session de requête détenue par ce service,
pas une unité de travail imbriquée combinant arbitrairement plusieurs services.

## Vérifications ciblées

- **164 tests backend hors ligne réussis** : traduction des erreurs SQL, rollback
  unique, invalidation après échec de nettoyage, commit non confirmé sans retry,
  message HTTP sûr, régressions null/omission et numérique B-MES-02/03.
- **13 tests PostgreSQL réussis**, dont douze dans la sélection initiale puis un
  test supplémentaire ciblé PATCH/unicité existante sans rejouer la sélection :
  neuf cas nouveaux de transactions et quatre régressions ciblées.
  Contraintes FK, PK, NOT NULL et longueur réelles ; FK différée uniquement dans
  le schéma de test pour vérifier l'échec au commit ; absence d'écriture partielle,
  réutilisation de session après rollback, PATCH concurrent réellement bloqué sur
  verrou, chaîne industrielle protégée, commit exécuté mais acquittement simulé
  perdu (une seule insertion, réponse non confirmée).
  Régressions : protections des routes professionnelles, rollback d'un lot CSV
  après collision, rejeux CSV concurrents et échec de commit d'acquisition API.
- Schémas temporaires sur le serveur DEV existant, nettoyés par les fixtures.
  Aucun environnement, base ou conteneur supplémentaire ; aucune écriture publique.
  Les dépréciations backend préexistantes restent présentes. Aucun test global,
  audit, test Angular ou build combiné lancé.

Journaux locaux ignorés : `frontend/dist/b-mes-04/`.

## Publication DEV et préservation

Le précontrôle du lanceur quotidien confirme les lectures existantes, les
écritures Sensors montées et l'absence de POST direct Measurements exposé.
Backend publié dans le DEV quotidien ; FastAPI seul redémarré, PID **33200**
(précédent 22560). Aucun redémarrage PostgreSQL, migration ou privilège modifié.
`/health`, readiness auth locale et plateforme : HTTP 200. Index des routes
connexion, Measurements et acquisition conforme par HTTPS/SHA-256.

Frontend effectivement servi inchangé : **main-EZMLZW4E.js**, SHA-256
`8f2fc3b29a75362bbb6184f9e3a8d6b20722b12b817205290c05673eec05b743` ; index
`a188a69f405e0d8bd1c5e99b90ed5c47ee062b451d11a3b173637a64fb7700e1`.
Les 98 ressources du bundle antérieur hors index sont conservées par empreinte.
Les refus POST/PATCH/DELETE Measurements, DELETE Sensors et PATCH Equipment restent
403 READ_ONLY_WORKSPACE. Lecture Measurements, écritures Sensors et aperçu CSV
sans session restent 401 (requêtes Sensors syntaxiquement valides pour atteindre
le contrôle d'authentification).

Un contrôle HTTPS a rencontré une lecture de corps incomplète ; les contrôles
ont été complétés avec fermeture explicite des connexions. Aucun correctif de
transport, test de charge ou nouvelle qualification opérationnelle n'en découle.

Comparaison avant/après réussie en lecture seule : **neuf capteurs, 59 mesures**,
empreintes globales inchangées et empreintes individuelles #46/#47/#48 conservées,
ainsi que DEV-SEN-TEMP-001. ADMIN propre et inchangé, lanceur et conteneur
PostgreSQL/date de démarrage inchangés. Aucune écriture métier publique authentifiée
effectuée par Codex, aucun nettoyage. Contrôles techniques distincts de la recette
humaine du parcours CSV consignée en tête du bilan.

## Parcours CSV proposé à la livraison — référence historique

Le résultat humain effectivement déclaré et sa portée figurent en tête du bilan.
Les étapes ci-dessous conservent la proposition initiale de recette.

Dans le DEV quotidien, compte habilité `admin@entreprise2.com`, entreprise 2,
Acquisition → CSV, source **ING011 CSV FIX FINAL**, profil **UTF-8 · virgule ·
décimale point (v1)**. Le fichier local
`frontend/dist/b-mes-04/recette/BMES04-lot-conflit-sans-insertion.csv` contient :

- Une première ligne numérique valide, événement identifiable
  `BMES04-20261229T143710-non-insere`, instant
  `2026-12-29T14:37:10.612299Z`, capteur 5.
- Une seconde ligne reprenant l'identifiant d'événement et l'instant de #48,
  avec une valeur différente (1 au lieu de 0), pour provoquer le conflit métier.

1. Analyser le fichier : attendre le diagnostic de conflit d'événement pour la
   seconde ligne, sans remplacement autorisé, fichier conservé, import impossible.
   Ne pas chercher à confirmer ni à forcer un import.
2. Dans Measurements, capteur 5, période UTC
   `[2026-12-29T14:37:10.612299Z, 2026-12-29T14:37:11.612299Z)`, vérifier que la
   première ligne n'a pas été créée. Vérifier aussi que #48 reste zéro/Manquante
   après rechargement.

Ce scénario diffère des recettes null/colonnes antérieures et ne crée aucune
nouvelle donnée. Aucun conflit SQL ni défaut réseau à provoquer dans DEV : les
contraintes et acquittements sont testés en isolation. La source garde sa fenêtre
d'âge de 30 jours ; préparer de nouveau la première ligne si la recette est trop
différée, sans changer la ligne de conflit #48 ni la politique d'admission.
Codex a préparé le CSV par lecture seule de la provenance existante, sans import.
La validation humaine déclarée de ce parcours CSV est consignée en tête du bilan ;
aucune recette du service historique n'en est déduite.

## Réserves historiques

DEV-DATA-01 est la prochaine mission décidée, non commencée. Les limites de version
optimiste, d'idempotence du service historique et de correction auditable décrites
plus haut restent ouvertes malgré la clôture. Toutes les autres réserves restent maintenues :
M12/restauration, sécurité opérationnelle, performances et pagination concurrente,
unité non historique, seed strict, accessibilité, budgets CSS du build combiné en
échec, Q-MVP-03/Phase 14, X01–X09 PARTIELLE, ML, qualifications industrielles et
opérationnelles. Aucun GO global production, industriel ou MVP commercial.
