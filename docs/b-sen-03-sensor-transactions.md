# Phase 17 — B-SEN-03 : transactions et conflits Sensors

## État et portée

Développé le 28 décembre 2026 sur `codex/b-sen-03`, base main
`b9d33c433d72146c9151b13681bede613acadfbe`. B-SEN-02 et ses correctifs restent
clos dans leur portée. Le 28 décembre 2026, l'utilisateur valide la recette humaine
de B-SEN-03 sur le périmètre accessible en DEV. B-SEN-03 est officiellement clos
sur ce périmètre validé. Les tests isolés ne constituent pas une recette humaine
des écritures réelles ; aucune recette navigateur réalisée par Codex.

**READ_ONLY_WORKSPACE demeure actif : aucune écriture réelle Sensors n'est
autorisée ni qualifiée humainement dans DEV.** Les preuves d'écriture ci-dessous
sont isolées. Aucun endpoint CRUD historique n'est ajouté au runtime professionnel.

## Défauts constatés et corrections

- Le repository commitait, puis le service répétait commit/refresh. Une erreur
  du second commit ou du refresh pouvait survenir après une écriture déjà durable.
  Le service est désormais l'unique propriétaire de la transaction ; le repository
  ajoute/supprime/flush sans commit. Tout refresh nécessaire est exécuté avant
  l'unique commit. Les champs de réponse restent chargés au commit, puis le
  réglage expire_on_commit de la session est restauré : pas de lecture de réponse
  ajoutée après validation de la transaction.
- Le précontrôle du code ne protégeait pas la course entre deux transactions.
  Il reste utile, mais l'index unique PostgreSQL arbitre réellement la course.
  IntegrityError est traduit après rollback, selon SQLSTATE et les diagnostics
  structurés de la contrainte ; le texte SQL/driver n'est jamais retourné.
- Le parent pouvait disparaître après vérification : la violation FK est traduite
  par un code de rattachement indisponible, sans écriture partielle.
- PATCH prend un verrou FOR UPDATE sur le capteur et recharge l'instance dans
  l'identity map avant les contrôles et modifications. Deux modifications du même
  capteur sont sérialisées ; les champs omis ne sont pas écrasés. Capteur disparu :
  404 métier sans détails internes.
- Toute exception avant commit entraîne un rollback ; les sessions restent
  réutilisables. Rollback impossible : invalidation de la session et résultat
  incertain 503. Deadlock, échec de sérialisation ou verrou indisponible donnent
  un conflit sans retry automatique. Une perte d'acquittement après commit donne
  également 503 : un rollback ne peut pas annuler un commit déjà effectué.

L'ownership transactionnel commun est aussi appliqué au DELETE historique, avec
deux contrôles unitaires de commit/rollback. Ses règles de cascade sont inchangées ;
la suppression en cascade avec dépendances réelles n'est pas qualifiée par ce lot
et reste fermée en DEV. Le premier test SQLite de DELETE manquait d'une table
dépendante : la fixture a reçu cette table vide, sans exercer de règle ni de CRUD
Measurements. Aucun défaut de production n'est déduit de cette préparation.

Le service conserve son contrat de session dédiée à la requête ; il ne doit pas
être utilisé comme sous-transaction d'une unité de travail externe non adaptée.
Aucun schéma applicatif, migration, règle de validation B-SEN-02, rattachement,
conversion d'unité, permission ou prédicat multi-entreprises n'est modifié.

## Contrat des erreurs

Les routes CRUD isolées renvoient `detail: {code, message, field?}`. Messages
français fixes, sans requête SQL, nom de contrainte, valeur d'une autre entreprise
ou diagnostic driver. Le 409 historique reste un conflit ; le code distingue
le doublon du parent indisponible.

| Code | HTTP | Champ éventuel |
| --- | --- | --- |
| SENSOR_CODE_CONFLICT | 409 | code |
| SENSOR_EQUIPMENT_UNAVAILABLE | 409 | equipment_id |
| SENSOR_CONCURRENT_WRITE | 409 | Aucun |
| SENSOR_CONSTRAINT_CONFLICT | 409 | Aucun |
| SENSOR_NOT_FOUND | 404 | Aucun |
| SENSOR_WRITE_UNCONFIRMED | 503 | Aucun ; issue à réconcilier avant nouvelle soumission |

Angular complète le traducteur de B-SEN-02 avec une liste fermée des quatre codes
409 connus. Il souligne Code ou Équipement uniquement si approprié ; l'édition
n'attribue pas d'erreur de champ à un rattachement immuable. Les messages bruts
du serveur sont ignorés ; codes inconnus : message générique existant. Saisies,
absence de retry, blocage des résultats incertains et prévisualisation DEV conservés.

## Preuves ciblées

- **86 tests backend réussis** : 20 transactions/erreurs, huit CRUD Sensors,
  52 validations B-SEN-02 et six refus POST/PATCH/DELETE du runtime professionnel
  avec/sans session. Scopes Sensors/parent étrangers vérifiés avec les prédicats
  réels sur SQLite isolé ; aucune extension aux autres modules.
- **9 tests PostgreSQL distincts réussis** (huit initiaux puis un cas supplémentaire,
  sans cumul de relances). Schémas UUID temporaires, tables et séquences locales,
  deux entreprises synthétiques, commits réellement effectués, connexions séparées.
  Deux créations et deux PATCH concurrents passent le précontrôle ensemble : un
  gagnant commité et un perdant en 409/rollback ; aucun champ partiel du perdant.
  Un verrou PostgreSQL réellement bloquant est attesté via pg_blocking_pids ;
  deux PATCH de champs distincts conservent leurs résultats. Suppression du parent
  après précontrôle en création/PATCH : FK refusée et capteur initial conservé.
  Échecs injectés après flush mais avant commit : rollback intégral et session
  réutilisable. Acquittement perdu simulé après un commit réel : un seul enregistrement
  complet, 503 et aucune relance automatique.
- Les neuf schémas sont supprimés, absence vérifiée. Aucun DML public, migration,
  changement de seed ou grant applicatif. Les bornes lock/statement utilisées
  dans les tests sont SET LOCAL, pas une configuration de performance DEV.
- **142 tests Angular réussis dans quatre fichiers** : traducteur, pages de
  création/modification et navigation professionnelle sans enregistrement.
  Conflits connus/inconnus, confidentialité, conservation de saisie, champs
  immuables, droits et absence de POST/PATCH en prévisualisation vérifiés.
- Build `local-auth` réussi, candidat `frontend/dist/b-sen-03-candidate`.
  Aucun audit transversal ni campagne globale. Avertissements historiques
  datetime.utcnow/TestClient conservés. Les résultats ne sont pas additionnés
  aux campagnes historiques B-SEN-02.

Publication statique frontend du 28 décembre 2026 réussie :
**main-HJV4K75I.js**, SHA-256
`5175d19f401aa7dd335629ee567bd1882c1bebcc9962468432479c95da920b98`, index
`b0c7b84ae433d7f96b65abba5da6893fb2001af5411d3264e5160597cd24aec9`.
97 ressources du candidat contrôlées sur disque, sept JS concernés conformes
en HTTPS/SHA-256. Health/readiness locale/plateforme 200, GET Sensors sans session
401, POST/PATCH 403 READ_ONLY_WORKSPACE exacts. PID FastAPI 4740 inchangé,
PostgreSQL/conteneur/démarrage/montages inchangés, huit lignes Sensors et empreinte
identiques au constat antérieur aux tests ; ADMIN propre au même HEAD, lanceur
et 97 anciens assets conservés. Le contrôle a normalisé l'ordre variable des
montages retournés par Docker, sans ignorer leurs propriétés ni modifier la référence.
Contrôles de préservation en lecture seule ; aucun redémarrage ni nouvelle
infrastructure. Traces locales sous `frontend/dist/b-sen-03-activation/` et
`frontend/dist/b-sen-03-evidence/`, non versionnées.
Le backend est livré dans les sources et qualifié sur les assemblages isolés ;
aucun endpoint d'écriture B-SEN-03 n'est exposé dans DEV et aucun redémarrage
du runtime professionnel n'est nécessaire pour cette publication de messages.

## Limites et conditions avant une ouverture future des écritures

1. Concevoir/qualifier des commandes professionnelles explicitement autorisées :
   permissions dédiées, session fraîche, entreprise et ressource autorisées,
   parent de la même entreprise, champs mutables bornés, contrôle après verrou
   et recontrôle avant commit. Ne pas monter tel quel le CRUD historique non scopé.
2. Vérifier les privilèges SQL minimaux du rôle effectif et l'intégration de
   l'ownership de transaction avec les gardes d'autorisation et l'audit. Aucun
   grant ni canal d'écriture n'est accordé par les tests d'un rôle de qualification.
3. Qualifier HTTP authentifié + PostgreSQL avec les rôles effectifs : révocation,
   permissions retirées avant commit, références étrangères et courses complètes.
   Les preuves de concurrence du service ne qualifient pas ce parcours futur.
4. Décider la politique de modification périmée côté client : aucun ETag/version
   optimiste ajouté. Deux PATCH concurrents du même champ sont sérialisés mais
   le dernier accepté peut remplacer la valeur du premier. Le verrou ne détecte
   pas une intention fondée sur une ancienne lecture utilisateur.
5. Définir réconciliation/idempotence et reprise explicite après résultat incertain.
   Aucun retry automatique, aucune garantie exactement-une-fois ou de séquence
   d'identifiants sans trous ; la perte réelle de connexion réseau n'est pas
   qualifiée par la simulation d'acquittement. Définir les bornes opérationnelles
   propres aux futures commandes, sans déduire de SLA ou de capacité globale.
6. Conserver l'interdiction actuelle jusqu'à validation distincte et recette humaine
   d'écritures réelles sur un périmètre autorisé. DELETE/cascades restent une portée
   distincte à qualifier avant toute exposition. Restauration effective M12 requise
   avant un pilote persistant, toujours non démontrée.

B-MES-01 à B-MES-04, ING-01.3, seed strict Sensor 1, réserves ML/industrielles,
PostgreSQL globales, performance, sécurité Google/Schannel, accessibilité et profils
humains non exhaustifs restent maintenus. Échec des budgets CSS du build combiné
production,local-auth conservé ; aucun seuil relevé. Q-MVP-03/Phase 14 non globalement
clos et qualification globale X01–X09 PARTIELLE : X03/X05/X08 satisfaits techniquement,
les autres partiels. Failure Risk NO-GO opérationnel, Health Score descriptif,
RUL NO-GO prédictif/industriel, fraîcheur NOT_QUALIFIED. Aucun GO global MVP/client.


## Consolidation officielle et prochaine priorité

Consolidation autorisée en trois commits distincts (backend/tests, frontend,
documentation), intégration main exclusivement `--ff-only`, publication GitHub
sans force-push et branche codex/b-sen-03 conservée. Vérification finale de
l'identité main local/origin/main/GitHub après publication ; hash final communiqué
au bilan de livraison. Aucun test, build, audit, redémarrage ni nouvelle publication
DEV exécuté pour cette consolidation. Le bundle main-HJV4K75I.js, ADMIN,
PostgreSQL et les données existantes sont préservés par des contrôles en lecture seule.

La clôture ne lève aucune réserve sur la concurrence HTTP authentifiée, la reprise
après résultat de commit incertain, les écritures réelles DEV ou DELETE/cascades.
L'échec des budgets CSS combinés et toutes les réserves historiques restent maintenus.

**Prochaine priorité proposée, non commencée : activation sécurisée des écritures
réelles Sensors dans l'environnement DEV existant.** Les conditions techniques
ci-dessus restent nécessaires avant ouverture, puis les sauvegardes réelles devront
être recettées humainement. Aucun writer ni droit n'est activé pendant la consolidation.

L'utilisateur autorise désormais les créations et modifications volontaires de
données de test dans PostgreSQL DEV lors des prochaines recettes autorisées.
Cette autorisation future ne qualifie aucune écriture passée et ne lève pas
READ_ONLY_WORKSPACE dans le runtime actuel.

Commits sources consolidés :

- backend : `467ecd9a3f7fd4bb9cb39cba4e21a4ce583f1014`.
- frontend : `e18bfc4280e291ba0d8aa11848c6c3b65a4d7884`.

La documentation fait l'objet du troisième commit distinct contenant ce bilan.
