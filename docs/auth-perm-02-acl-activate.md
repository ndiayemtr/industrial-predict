# AUTH-PERM-02-ACL-ACTIVATE — Point d'arrêt avant application

## Rapport court

1. **SQL conforme.** `companies_acl_fix.review.sql` cible uniquement les ACL de
   `public.companies` pour `ui47_app`, sur `industrial_predict_dev`. Les deux seules
   mutations prévues retirent UPDATE de table puis accordent UPDATE sur `name`,
   `code`, `description`, `updated_at`. Les snapshots pré/post conservent les autres
   ACL, y compris SELECT/INSERT/DELETE et les droits des autres rôles. Aucun accès
   modificatif aux appartenances, comptes ou sessions n'est inclus. BEGIN,
   contrôles d'identité/ACL, délais de verrouillage et ROLLBACK sont présents.
2. **Processus.** Aucun service lancé par `manage.py`, ni écoute sur 8001, identifié
   lors de l'inventaire. 4443 est écouté par le PID **18724**, enfant du PID
   **23532**, tous deux lancés le **2026-11-21 à 17:55:01 UTC**, via
   `auth_mvp.py serve --config D:\integration\industrial-predict\development\config.json`.
   Il s'agit d'AUTH-MVP, dont le parcours de qualification dédié n'appelle pas
   `inspect_runtime_rights`. Aucun rechargement de ce service n'est requis pour
   la seule correction ACL.
3. **Chargement.** `manage.py` a été modifié le **2026-11-22 à 12:14:51 UTC**,
   après le démarrage du service, sans option d'autoreload dans sa commande.
   La nouvelle version n'était donc pas chargée à son démarrage. L'inventaire ne
   permet pas de prouver ou d'exclure un importlib.reload manuel ultérieur ; aucun
   accès intrusif à la mémoire des processus n'a été effectué. Les noyaux Jupyter
   PID 11628/13792 ne sont pas des lanceurs de service identifiés ; leurs imports
   internes ne sont pas attestés et ils ne doivent pas être arrêtés pour ce lot.
4. **Exécution préparée**, non effectuée : commande exacte ci-dessous, avec
   vérification des octets et de l'identité, puis confirmation administrative
   existante avant toute connexion modificative. Aucun fichier COMMIT n'est créé.
5. **Alembic cohérent.** Les colonnes autorisées et les préconditions ACL cibles
   de `perm_0001_companies_update` correspondent au résultat préparé. Le refus
   d'UPDATE global sera levé si l'application ACL réussit. Les autres gardes
   restent inchangées et devront toujours réussir. Aucune migration exécutée ou
   invoquée dans cette préparation.

SHA-256 recalculé du fichier de revue, conforme à l'attendu :

```text
79888da6d2025a2bb4ede54fa6c36b7afa287799f2f9a3d885a25fae8d1278ba
```

SHA-256 du candidat logique persistant (seul le ROLLBACK terminal devient COMMIT),
calculé en mémoire, sans écrire ni exécuter ce candidat :

```text
6393bd29b0db36b5fdeb4c210010321b342c207c69d680dc10ab9565ffa55c59
```

**État : préparation prête pour approbation ; arrêt obligatoire avant exécution.**
L'autorisation doit porter explicitement sur cette transaction ACL. Elle ne vaut
ni reprise de migration, ni attribution de `companies:update`, ni redémarrage.

## Préconditions opératoires

- Vérifier à nouveau les processus/ports juste avant l'intervention. Si un service
  historique appelant `inspect_runtime_rights` est apparu, confirmer qu'il utilise
  le contrôle adapté avant toute réduction ; sinon arrêter la procédure et faire
  approuver son rechargement. Aucun service historique nécessitant cela n'est
  identifié dans l'inventaire présent.
- Conserver la configuration privée existante, le TLS verify-full et les secrets
  dans les chemins déjà approuvés. Ni connexion parallèle vers une nouvelle cible,
  ni changement d'environnement ou de paramètres de sécurité.
- Le plan exige la révision `mvp_0001_local_auth`, le propriétaire/rôle attendus,
  l'identité du cluster, la base/OID/marqueur, TLS et l'ACL diagnostiquée. Toute dérive
  impose une nouvelle revue ; aucun élargissement, modification du plan ou retry
  automatique pour faire passer les préconditions.
- L'ACCESS EXCLUSIVE prévu peut bloquer brièvement les lectures/écritures sur
  companies : délai de verrouillage 5 s, délai d'instruction 30 s. Choisir une
  fenêtre approuvée pour cette courte contention.

## Commande persistante exacte — NE PAS EXÉCUTER dans cette mission

Depuis un terminal PowerShell interactif. Cette commande reste une procédure
documentée : elle n'a pas été exécutée, même partiellement, contre PostgreSQL.
Elle conserve le fichier de revue en ROLLBACK, contrôle son SHA-256 et sa conformité
au générateur, vérifie séparément le candidat logique COMMIT, puis extrait seulement
le corps contrôlé. La transaction persistante appartient à `engine.begin()`.
Les appels sont ceux d'AUTH-MVP existant ; aucun nouveau lanceur n'est installé.

```powershell
& 'D:\projets\industrial-predict\backend\.venv\Scripts\python.exe' -B -c @'
import sys
from pathlib import Path
from hashlib import sha256

root = Path(r'D:\projets\industrial-predict')
sys.path[:0] = [str(root / 'infra/development'), str(root / 'backend')]
import auth_mvp as runner
import company_acl_fix

expected_review = '79888da6d2025a2bb4ede54fa6c36b7afa287799f2f9a3d885a25fae8d1278ba'
expected_persistent = '6393bd29b0db36b5fdeb4c210010321b342c207c69d680dc10ab9565ffa55c59'
policy = runner.manage.b2b.policy()
raw = (root / 'backend/auth_mvp_migrations/companies_acl_fix.review.sql').read_bytes()
if sha256(raw).hexdigest() != expected_review:
    raise SystemExit('REFUS : empreinte du fichier de revue différente')
if raw != company_acl_fix.review_sql(policy['destination']).encode('utf-8'):
    raise SystemExit('REFUS : contenu différent du générateur contrôlé')
terminal = b'ROLLBACK;\n'
marker = b'\nBEGIN;\n'
if not raw.endswith(terminal) or raw.count(marker) != 1:
    raise SystemExit('REFUS : enveloppe transactionnelle inattendue')
persistent = raw[:-len(terminal)] + b'COMMIT;\n'
if sha256(persistent).hexdigest() != expected_persistent:
    raise SystemExit('REFUS : candidat persistant différent')
body = raw.split(marker, 1)[1][:-len(terminal)].decode('utf-8')
dev = runner.manage.load_config(policy['profile'])
runner.confirm('ACTIVATE-COMPANIES-ACL-FIX', {
    'destination': policy['destination'],
    'revision': 'mvp_0001_local_auth',
    'role': 'ui47_app',
    'scope': 'public.companies UPDATE: table -> name,code,description,updated_at',
    'review_sha256': expected_review,
    'persistent_sha256': expected_persistent,
})

engine = None
try:
    engine = runner.engine(dev, 'migrator')
    with engine.begin() as connection:
        runner.identity(connection, dev, 'migrator', revision='mvp_0001_local_auth')
        connection.exec_driver_sql(body, execution_options={'no_parameters': True})
    print('Transaction ACL validée ; effectuer les contrôles de lecture seule.')
except BaseException:
    print('ARRÊT : aucun retry ; contrôler en lecture seule si le commit est confirmé ou incertain.')
    raise SystemExit(1) from None
finally:
    if engine is not None:
        engine.dispose()
'@
```

Le mode `no_parameters` transmet le corps littéral au pilote sans interpréter le
caractère `%` de la garde de version comme un paramètre. Il ne change pas le mode
transactionnel. Le corps ne contient ni BEGIN, ni COMMIT, ni ROLLBACK englobant ;
le contexte SQLAlchemy valide seulement si toutes les gardes et assertions finales
ont réussi, et effectue un rollback en cas d'erreur avant commit.

## Contrôles de réussite après une future application autorisée

Sur une nouvelle connexion existante, commencer une transaction de lecture seule,
vérifier l'identité DEV et inspecter `relacl`, `attacl` et les privilèges effectifs :

- `has_table_privilege('ui47_app','public.companies','UPDATE')` = false.
- UPDATE de colonne = true uniquement pour `name`, `code`, `description`,
  `updated_at` ; false pour `id`, `created_at` ; aucune délégation UPDATE.
- SELECT, INSERT, DELETE de table = true, sans délégation ; lecture des six colonnes
  = true ; toutes les autres ACL et les grantors conservés.
- Le contrôle adapté `inspect_company_update_columns` passe sous le rôle `ui47_app`.
  Ne pas l'appeler sous `ui47_migrator`, qui est propriétaire de la table.
- Révision inchangée `mvp_0001_local_auth`, CHECK d'origine toujours validé,
  aucun octroi `companies:update`. Aucun compte ni enregistrement de session modifié.
- Sur 4443, vérifier les lectures existantes. Le bouton Modifier reste désactivé
  sans octroi explicite ; ne pas transformer cette vérification en test d'écriture.

Le plan vérifie déjà dans sa transaction la conservation des autres ACL par
comparaison exacte de snapshots, et l'état effectif final des droits. La lecture
après commit confirme la visibilité durable de cet état ; elle ne remplace pas
les assertions avant commit.

## Échec ou résultat incertain

- Précondition, verrou ou assertion refusé avant commit : laisser la transaction
  s'annuler ; ne pas modifier le SQL, ne pas retirer d'autres droits, ne pas relancer
  la migration ni répéter automatiquement cette opération.
- Coupure ou erreur pendant la confirmation du commit : considérer le résultat
  comme incertain. Inspecter les ACL et la révision en lecture seule sur la même
  destination qualifiée. Ne pas déduire un rollback d'une exception côté client.
- Si l'ACL réduite est déjà présente, ne pas réexécuter le plan : il exige l'ACL
  initiale et doit refuser une répétition. Si l'état est différent des deux états
  attendus, arrêter et soumettre les observations à une nouvelle approbation.
- Aucun rétablissement automatique de l'UPDATE global, aucun octroi B2B et aucun
  redémarrage ne font partie de la conduite autorisée.

## Rechargement éventuel et sessions

Aucun rechargement requis n'est identifié pour la correction ACL seule sur le
service AUTH-MVP actuel. Si une intervention ultérieure autorise explicitement
son rechargement, arrêter proprement le serveur dans son terminal d'origine,
vérifier que 4443 est libéré, puis relancer sa commande existante :

```powershell
& 'D:\projets\industrial-predict\backend\.venv\Scripts\python.exe' -B 'D:\projets\industrial-predict\infra\development\auth_mvp.py' serve --config 'D:\integration\industrial-predict\development\config.json'
```

Commande non exécutée, non nécessaire ici. Ne pas arrêter les noyaux Jupyter ou
d'autres Python par nom. Un redémarrage interrompt temporairement 4443 et les
requêtes en cours ; il ne révoque pas en lui-même les sessions PostgreSQL. Une
reconnexion peut néanmoins être nécessaire si le navigateur recharge la page ou
perd son bearer en mémoire. Ne pas utiliser `--companies-update` à ce stade : la
révision cible n'est pas installée. Le futur changement de révision/service fera
l'objet d'une intervention distincte.

## Vérifications réalisées dans cette mission

- Inventaire Windows des processus/ports en lecture seule, sans rechargement.
- Octets du SQL identiques au rendu offline et SHA-256 attendus ; constantes ACL
  cibles identiques entre le contrôle historique et `app.company_permission_plan`.
- **54 tests ciblés réussis**, cinq avertissements `datetime.utcnow` des modèles :

```powershell
.\backend\.venv\Scripts\python.exe -u -m pytest infra/development/test_company_acl_fix.py tests/core/test_company_permission_migration.py infra/development/test_auth_mvp_launcher.py -q
```

Tests sur doubles et SQLite mémoire ; aucun SQL PostgreSQL exécuté. La commande
persistante ci-dessus est documentée et contrôlée syntaxiquement, sans application.
Seul ce rapport est ajouté dans ce lot. Aucun code applicatif, fichier SQL ou
fichier ACT-5 n'est modifié ; aucun commit/push.
