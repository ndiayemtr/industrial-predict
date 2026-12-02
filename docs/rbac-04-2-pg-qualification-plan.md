# RBAC-04.2 / PG-QUALIFICATION — plan soumis a approbation

> **Rapport historique de preparation.** Les etats, autorisations, PID, HEAD,
> blocages et resultats ci-dessous decrivent uniquement l'etape rapportee.
> L'interface et les routes RBAC-04.2 sont depuis activees en DEV ; voir
> [l'etat actuel et la cloture du 2 decembre 2026](rbac-04-2-dev-integration.md#etat-actuel-dev--cloture-du-2-decembre-2026).
> Les commandes historiques ne constituent pas une nouvelle autorisation
> d'execution. Les limites des scenarios non executes restent explicites.

## Decision et operations reellement effectuees

**Aucune qualification PostgreSQL executee. Aucune destination deja approuvee
pour cette campagne n'a ete identifiee dans la conversation ou les pieces
consultees. Arret avant toute creation ou tout demarrage Docker.**

Branche `feature/rbac-04-2-permissions`, HEAD
`0da85b43c50c7922ed71ad37d39f9878b0b891c9`.

Controles effectues : lecture du runner, bootstrap, scenarios, writer et contrat
composite ; inventaire Docker et image inspect en lecture seule ; lecture des
sockets a l'ecoute ; rendu SQL et calcul d'empreintes hors connexion.
Aucun docker create/start/run/pull/network create/volume create, aucun moteur SQL
cree, aucune connexion SQL, aucune migration, aucun test reel execute.

## Destination existante refusee

Le runner accepte uniquement :

- Conteneur `3b9b223b8b9458345774f75663c822bf9ce74ca348d601ab4c3806c4f41a1cd4`.
- Volume `industrial-predict-b2b-deploy-qual-4h3-20261114-data`.
- Reseau `none`, aucun port Docker publie ; relais TLS hote 55443 preexistant exige.
- cluster_name `industrial-predict-b2b-qual-4h3`.

L'inspection confirme que ce conteneur est **arrete**, avec ce volume historique
monte RW. Son existence n'autorise ni redemarrage ni nouvelle ecriture. Les notes
RBAC-04.2-04 excluent explicitement sa reutilisation sans nouvelle autorisation.
Il reste intact. Le runner actuel ne peut pas servir une nouvelle instance sans
adaptation ciblee de son admission ; aucun patch ou contournement n'a ete applique.

Les instances DEV actuellement en fonctionnement sur 5433 et 5434, l'ancien
conteneur P101 sur 55432 et leurs volumes sont exclus. Le port 55444 est exclu
explicitement, ainsi que 5433/5434/55432. Aucun repli de connexion.

## Destination neuve proposee — rien n'est cree

Campagne proposee : `a2822604-a7f6-4855-b7cc-fe3f5bcf8fa8`.

| Element | Valeur proposee a approuver |
| --- | --- |
| Conteneur | `industrial-predict-rbac042-qual-a2822604` |
| Volume de donnees neuf | `industrial-predict-rbac042-qual-a2822604-data` |
| Reseau neuf | `industrial-predict-rbac042-qual-a2822604-net`, bridge interne, aucun rattachement DEV |
| Image locale | PostgreSQL 17.10 linux/amd64, sans pull |
| Image exacte | `sha256:7958605b474b3d264a969cb3a123d6aa00ad1e1fe9da8a69984dabb704d93317` |
| Ecoute publiee | **127.0.0.1:55445 uniquement**, vers PostgreSQL interne 55445 |
| Base de campagne | `rbac042_a2822604a7f64855b7ccfe3f5bcf8fa8`, neuve et vide |
| cluster_name | `industrial-predict-rbac042-qual-a2822604` |
| Identifiant systeme/OID de base | A mesurer apres creation ; jamais inventes ou repris de DEV |
| Limites | 2 CPU, 1 Gio de RAM, restart=no, aucun mode privilegie/host PID/host IPC/socket Docker monte |
| Labels conteneur/volume/reseau | `industrial-predict.qualification=rbac042`, `industrial-predict.campaign=a2822604-a7f6-4855-b7cc-fe3f5bcf8fa8` |
| Fichiers prives proposes | `D:/integration/industrial-predict/qualification/rbac042/a2822604-a7f6-4855-b7cc-fe3f5bcf8fa8/` |
| Montage des donnees | Nouveau volume seul vers `/var/lib/postgresql/data`, aucune donnee historique |
| Montage de configuration | Sous-repertoire prive `runtime/` en lecture seule vers `/run/rbac042-input`, fichiers TLS et mot de passe initial uniquement |
| Canal de panne propose | Proxy TCP TLS opaque local **127.0.0.1:55446 → 127.0.0.1:55445**, uniquement pour le scenario de perte d'accuse COMMIT |

Les noms proposes sont absents de l'inventaire consulte. Aucune ecoute 55445 n'a
ete observee au controle. Tous noms, ports et empreintes devront etre revalides
juste avant creation ; si occupes ou ambigus, arret, sans autre port automatique.
Le port 55446 devra aussi etre verifie avant le scenario de panne.

CA et certificat serveur neufs, SAN 127.0.0.1, TLS verify-full pour chaque client.
Cle de CA conservee hors montage ; certificats/cle serveur copies au demarrage
dans un repertoire prive du conteneur avec proprietaire postgres et modes stricts,
hors PGDATA avant initdb. Aucun secret dans argv, logs, manifeste ou variables
Docker inspectables ; POSTGRES_PASSWORD_FILE peut pointer vers le fichier prive
monte en lecture seule. Aucun profil ni fichier TLS/secret DEV reutilise.

Administration d'initialisation limitee au cluster neuf, sous un compte
`rbac042_cluster_admin` distinct. Creer dans ce cluster uniquement les roles
`ui47_migrator` (proprietaire de la base et des objets du contrat) et `ui47_app`
(compte applicatif sans SUPERUSER/CREATEROLE/CREATEDB et sans appartenance elargie),
avec mots de passe neufs distincts. Les noms sont imposes par le SQL existant et
ne designent pas les comptes DEV. Aucune restauration d'un dump DEV.

## Deux niveaux d'approbation

### A — Preparation et provisioning de la nouvelle infrastructure

Faire approuver explicitement les ressources ci-dessus, le repertoire prive, les
creations de roles/base, TLS et l'adaptation ciblee du runner. Cette approbation
n'est pas une approbation d'executer les quatre phases SQL.

Apres cette approbation seulement : verifier l'absence des noms et ports ; creer
le reseau, volume, configuration privee et unique conteneur epingle ; initialiser
le cluster neuf, roles et base vide ; recueillir les identites reelles.
Attester l'ID complet conteneur/image, ID reseau, labels, volume/CreatedAt/options,
montages exacts, binding loopback, cluster system_identifier, OID base, proprietaires
et TLS. Comparer aux exclusions DEV/historiques. Refuser les liens/reparse points,
volumes supplementaires, options de stockage redirigees et rattachements partages.

L'absence d'autorisation actuelle interdit aussi la creation de fichiers secrets,
certificats, reseau ou volume. Ce document n'en cree aucun.

### B — Execution SQL sur identite attestee

Constituer ensuite un manifeste exact, ferme, sans DSN implicite : campagne,
ressources observees, image/reseau/montages approuves, host/port serveur et port de
transport autorise, base/OID/system_identifier/cluster_name, CA et empreinte,
fichier bootstrap et empreinte, SQL de revue et empreinte, executor_sha256,
chemins de secrets distincts et synthetic_only=true. Le canal 55446 n'est admis
que pour la phase de faute de transport et conserve une verification independante
du port PostgreSQL serveur 55445. Aucune equivalence implicite host/serveur/proxy.

L'operateur approuve ce manifeste atteste. Conserver un fichier d'approbation
separe pour chaque phase, lie a son empreinte, a la phase et a une expiration UTC
de 15 minutes au plus. Le CLI demande `EXECUTE <empreinte>`. Ces fichiers doivent
exprimer une autorisation operateur reelle ; ne pas les fabriquer pour franchir
le garde. Aucun lancement groupe des phases.

## Adaptations prealables du runner a approuver

1. Remplacer la destination historique epinglee par l'admission exacte du nouveau
   manifeste approuve, sans option generique de contournement. Conserver le refus
   des identites DEV/historiques et des ports interdits. Attester le reseau interne
   neuf, ses seuls membres, le nouveau volume et le bind prive exact ; le controle
   actuel `network=none` doit etre adapte explicitement, pas ignore.
2. Garder l'admission avant lecture des secrets/creation d'engine, refus des PG*
   ambiantes, TLS verify-full, NullPool, delais bornes et aucune relance automatique.
3. Verifier que les deux roles peuvent lire `pg_control_system()` pour attester
   l'identite. Si necessaire, accorder uniquement le droit de lecture/execution
   precis dans le cluster jetable approuve ; aucun role applicatif superuser ni
   elargissement DEV. Arreter si le contrat exact ne permet pas cette attestation.
4. Corriger la fixture `scenarios.seed` : elle cree actuellement une identite
   `https://rbac042.synthetic.invalid` sans ligne local_credentials. Le writer
   exige l'issuer `urn:industrial-predict:local-password:v1`, un subject egal au
   credential_id et le lien local_credentials. Le premier scenario positif serait
   refuse `RBAC042_SESSION_REQUIRED`. C'est une anomalie deduite du code, **pas un
   echec PostgreSQL observe**. Corriger les seules donnees synthetiques du harnais,
   sans affaiblir le writer ni changer l'authentification metier.
5. Ajouter les scenarios bloquants manquants et les resultats individuels.
   Le runner retourne actuellement `scenario_campaign_passed=false` meme lorsque
   ses scenarios partiels passent : ne pas convertir ce resultat en qualification
   complete sans preuves de tous les complements.

Aucune de ces modifications n'est realisee dans ce plan. Apres modification,
recalculer les empreintes d'execution et relancer uniquement les tests hors
connexion de preparation/refus (ajouter 55444, mauvaise image/reseau/volume,
substitution de manifeste et absence d'autorisation). Ces tests ne qualifient
pas PostgreSQL. Toute nouvelle empreinte doit etre reprise dans l'approbation SQL.

## Phases SQL prevues apres approbation B

1. **bootstrap** : base neuve sans objets utilisateurs dans aucun schema non
   systeme ; installer les onze tables synthetiques et ACL source via le rendu
   existant ; verifier check_source. Commit seulement si tous les gardes passent.
2. **install** : revalider la source RBAC-03, installer storage_sql et writer_sql
   existants, avancer uniquement cette base de `inv_0001_company_invitations` a
   `rbac_042_permissions`, puis executer la qualification composite avant commit.
   Ne pas executer aveuglement le SQL de revue termine par ROLLBACK et ne pas
   presenter le bootstrap comme une validation de toute la chaine Alembic DEV.
3. **smoke** : relecture independante du contrat installe, contraintes validees,
   proprietaires, matrice des roles, triggers ALWAYS, SECURITY DEFINER/search_path,
   privileges applicatifs et absence de PUBLIC/WITH GRANT OPTION.
4. **scenarios** : donnees exclusivement synthetiques neuves et connexions
   PostgreSQL reelles distinctes. Rapport de chaque scenario et preuve de l'etat
   final. Arret immediat sur issue incertaine, sans retry du writer ou COMMIT.

Apres adaptation approuvee et manifeste reel, reutiliser le CLI existant :
`runner.py --manifest <manifeste atteste> --phase <phase approuvee> --approval <approbation de cette phase>`.
Aucune commande executable contre une destination fictivement attestee n'est
fournie ou lancee ici.

## Matrice de qualification ciblee

| Controle | Couverture actuelle / complement requis |
| --- | --- |
| Attribution, retrait, no-op | Scenarios presents, apres correction des identites synthetiques ; comparer grants/version/audit/revocations exacts |
| Plafonds et droits proteges | Quelques refus reader seulement ; completer les 3 roles x droits delegables, inconnus/proteges, auto-modification, cible etrangere/inactive, autorite acteur insuffisante |
| ACL writer | Refus DML direct presents ; verifier aussi grants effectifs, proprietaires, EXECUTE/PUBLIC, privilege de delegation et aucun chemin d'ecriture concurrent |
| Audit et revocation atomiques | Etendre a plusieurs sessions cibles, dont autre entreprise ; verifier audit unique, contenu du delta/motif, compteur et toutes les revocations attendues |
| Meme ETag | Deux connexions et transactions reelles, une seule mutation/audit et un conflit, aucune ecriture perdue |
| Logout/perte d'autorite pendant attente | Completer avec barriers et verrous verifies ; refuser apres attente, aucun grant/audit/revocation parasite |
| Login cible concurrent | Completer les deux ordres de serialisation avec le mecanisme de session reel ; aucune session preexistante ne doit echapper a la revocation |
| Rollbacks audit/revocation | Injections de trigger presentes dans la seule base jetable ; comparer grants/version/audit/sessions avant et apres, supprimer uniquement les triggers de campagne apres issue connue |
| Echec transaction/COMMIT et accuse perdu | Complement reel : proxy 55446 laisse passer COMMIT puis retient les octets serveur ; connexion observatrice confirme l'audit commite, fermeture du canal sans livrer la reponse ; client voit une issue incertaine, aucune repetition, relecture admise et preuve d'un seul audit |

Pour la perte d'accuse : le proxy est un processus de test local specifique,
transparent au TLS, aucun nouveau conteneur ni certificat DEV. Synchronisation
hors du flux chiffre pour bloquer le sens serveur→client juste avant COMMIT ;
preuve par une connexion observatrice distincte que la transaction est visible
avant fermeture du canal. Le client est borne par un timeout et ne rejoue pas.
Si cette sequence n'est pas demonstrable, conserver le scenario **non qualifie**,
sans le remplacer par un mock ou un simple rollback de trigger.

## Empreintes verifiees hors connexion

- Image locale inspectee : `sha256:7958605b474b3d264a969cb3a123d6aa00ad1e1fe9da8a69984dabb704d93317`.
- Executor actuel (runner/bootstrap/scenarios) :
  `317b8d0aa1ed948c1192e23cea2ed8abefde5e0f61b3f459400f8b80ff3af326`.
- Bootstrap rendu :
  `d577fa494ee6cbfa6e87575fb98a82b2046ee129b1b3c64e4ad1c98a1760db1c`, identique au fichier deja prepare.
- SQL de revue :
  `6c82d1f4701448e794abd353da7bd04e4e26f8d05471aa5b0abce75df044ec90`, sidecar conforme, identique a contract.review_sql().

Ces empreintes ne sont ni une approbation ni une preuve d'execution SQL.
Aucun manifeste d'execution contenant des OID/identifiants inventes n'a ete cree.

## Cloture et activation DEV

Conserver les preuves et la destination jetable apres la campagne, jusqu'a
approbation de nettoyage distincte. Jamais de suppression du volume historique.
Aucun DROP/kill automatique ; en cas de doute, conserver l'etat atteint.

**Tous les scenarios PostgreSQL restent non qualifies dans cette mission.**
L'activation DEV exige ensuite les preuves completes de qualification, la revue
des anomalies/correctifs, et des autorisations distinctes pour toute migration ou
ACL DEV, octroi initial reel, options RBAC-04.2 et eventuel redemarrage AUTH-MVP.
Aucune de ces operations n'est autorisee ni effectuee ici. Angular et P101 restent
intacts. Aucun commit ni push.
