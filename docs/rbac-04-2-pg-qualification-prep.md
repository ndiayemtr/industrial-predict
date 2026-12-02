# RBAC-04.2 / PG-QUALIFICATION-PREP — 1 decembre 2026

> **Rapport historique de preparation.** Les etats, autorisations, PID, HEAD,
> blocages et resultats ci-dessous decrivent uniquement l'etape rapportee.
> L'interface et les routes RBAC-04.2 sont depuis activees en DEV ; voir
> [l'etat actuel et la cloture du 2 decembre 2026](rbac-04-2-dev-integration.md#etat-actuel-dev--cloture-du-2-decembre-2026).
> Les commandes historiques ne constituent pas une nouvelle autorisation
> d'execution. Les limites des scenarios non executes restent explicites.

## Resultat et limite d'autorisation

Preparation terminee. **Aucune connexion ni execution SQL, aucun demarrage de
conteneur.** Seuls le conteneur, volume et reseau neufs nommes dans le plan
approuve ont ete crees. Aucun conteneur auxiliaire, proxy, environnement parallele,
nettoyage ou suppression. Aucune qualification PostgreSQL reelle revendiquee.

La creation Docker n'execute pas l'entrypoint : le conteneur est `created`, PID 0,
StartedAt nul. **initdb n'a pas ete execute ; la base synthetique et les roles de
campagne n'existent pas encore.** Les mots de passe sont des fichiers preparatoires,
pas des comptes SQL crees. Aucun acces SQL a DEV ou au cluster neuf.

## Corrections du runner

Fichiers modifies :

- `tests/rbac042_postgres/runner.py`
- `tests/rbac042_postgres/scenarios.py`
- `tests/rbac042_postgres/test_preparation.py`
- Le present rapport.

L'admission est limitee a la campagne
`a2822604-a7f6-4855-b7cc-fe3f5bcf8fa8`, aux noms approuves, a l'image exacte et au
seul port 55445 sur 127.0.0.1. Ancien conteneur historique explicitement refuse,
aucun repli vers DEV, aucun port alternatif (y compris 55446 dans cette preparation).

Le manifeste ferme lie les ID conteneur/reseau, volume/CreatedAt, image, chemins
prives et empreintes des fichiers d'execution. Attestation Docker avant engine :
nom/image/labels/commande exacts, reseau bridge interne sans autre membre,
binding loopback unique, limites 2 CPU/1 Gio, restart=no, pas de privilege, PID host,
montage supplementaire ou volume historique. Seuls le volume neuf RW et le bind
prive exact RO sont admis. Le chemin VM explicite de Docker Desktop est reconnu
comme representation du meme bind Windows ; aucun chemin generique n'est accepte.

Les options reseau ajoutees automatiquement par Docker
`com.docker.network.enable_ipv4=true` et `com.docker.network.enable_ipv6=false`
sont verifiees exactement, ainsi que Internal=true, IPv6=false, Attachable=false,
Ingress=false. Une autre option est refusee. Le premier controle d'attestation
s'est arrete sur ces options non anticipees ; le garde a ete precise et teste,
sans recreer, modifier ou demarrer les ressources.

Un manifeste de preparation avec `identity_attested=false`, OID et system_identifier
nuls peut produire un plan hors connexion. **admit refuse toujours son execution**,
meme avec un fichier d'approbation de phase. Il faudra une identite SQL mesuree,
un nouveau manifeste atteste et une approbation distincte. Aucune identite n'est
inventee. Refus des PG* ambiantes, des reponses/ressources substituees et des
approbations absentes/perimees ; TLS verify-full, NullPool, delais et absence de
retry conserves. Les fichiers prives restent lies aux chemins de cette campagne.

## Correction des fixtures

Les trois utilisateurs synthetiques recoivent chacun une ligne local_credentials,
un credential_id UUID, un issuer `urn:industrial-predict:local-password:v1`, un
subject egal a ce UUID et les liens user/external_identity/session coherents.
Hashes Argon2id generes avec la politique locale existante et emails uniques
`@rbac042.synthetic.invalid`. Aucune fixture reelle, aucun mot de passe expose.

Le writer SQL, son controle d'issuer/credential et tout le backend metier sont
strictement inchanges. Les corrections portent uniquement sur le harnais de test.

## Tests hors connexion

```powershell
$env:PYTHONPATH = 'backend;tests'
& backend/.venv/Scripts/python.exe -m pytest tests/rbac042_postgres/test_preparation.py -q
```

**77 tests reussis, zero echec**. Aucune suite globale.
Le harnais interdit socket.connect/create_connection, subprocess.run et
sqlalchemy.create_engine ; seules les attestations Docker unitaires utilisent des
reponses simulees injectees explicitement. Le test de seed capture les INSERT
construits dans un faux objet de session, sans connexion ni execution PostgreSQL.

### Admission de destination

Image, campagne, noms/ID, fichiers, ports DEV/historiques/55444/55446, champ DSN
supplementaire, manifeste incomplet, autorisation perimee ou manquante : refus.

### Isolation des ressources

Attestation positive en etat created ou running simule ; refus de volume historique,
reseau externe/partage, pair etranger, bind en ecriture, chemin prive etranger,
port publie sur 0.0.0.0, montage/option ajoute, privilege ou restart elargi.

### Identite SQL et fixtures

Refus d'execution avant identite attestee ; aucune attestation SQL fabriquee dans
un manifeste de preparation. Controles db/role/OID/system_identifier/TLS conserves.
Liens d'identite locale et parametres Argon2id testes sur les seules fixtures.

Ces tests sont hors connexion : ils ne qualifient ni le writer PostgreSQL ni ses
scenarios transactionnels. Les complements bloquants du plan restent ouverts.

## Ressources reellement preparees

| Ressource | Identite et etat |
| --- | --- |
| Conteneur | `industrial-predict-rbac042-qual-a2822604` |
| ID complet | `2e7823782a41a0da985e4ba1021f7f94b7349f14edb71c8c1d2b7fef06ed5d26` |
| Etat final | `created`, Running=false, PID=0, StartedAt=`0001-01-01T00:00:00Z` |
| Image locale | `sha256:7958605b474b3d264a969cb3a123d6aa00ad1e1fe9da8a69984dabb704d93317`, PostgreSQL 17.10 linux/amd64, sans pull |
| Volume neuf | `industrial-predict-rbac042-qual-a2822604-data`, local, cree `2026-12-01T15:11:03Z`, aucune option detournant le stockage |
| Reseau neuf | `industrial-predict-rbac042-qual-a2822604-net` |
| ID reseau | `2215f12d2b4c19b1d557389f1d91cf36715e8496514edf5d44ed212eca6b0d34` |
| Isolation reseau | Internal=true, bridge, IPv4 `172.20.0.0/16`, gateway `172.20.0.1`, aucun conteneur actif attache |
| Binding prepare | `127.0.0.1:55445` vers `55445/tcp`, aucune ecoute actuelle puisque non demarre |
| Base proposee | `rbac042_a2822604a7f64855b7ccfe3f5bcf8fa8`, **non creee** |
| cluster_name prepare | `industrial-predict-rbac042-qual-a2822604` |
| OID/system_identifier | Non mesures, null ; aucune connexion SQL autorisee |

Labels exacts sur les trois ressources :
`industrial-predict.qualification=rbac042` et
`industrial-predict.campaign=a2822604-a7f6-4855-b7cc-fe3f5bcf8fa8`.

## TLS et montages

Repertoire prive prepare :
`D:/integration/industrial-predict/qualification/rbac042/a2822604-a7f6-4855-b7cc-fe3f5bcf8fa8/`.
Droits de fichiers limites au compte operateur et SYSTEM sur ce seul nouveau
repertoire, sans modification d'un repertoire parent ou d'ACL PostgreSQL.

CA/cle et certificat serveur neufs, RSA 3072, chaine et SAN IP 127.0.0.1 verifies
hors connexion. Aucun fichier TLS/secret DEV reutilise. Cle de CA hors montage.
Certificat serveur valide jusqu'au **8 decembre 2026 a 15:09:46 UTC** : revalider
sa validite avant execution, et arreter s'il est expire.
Empreinte du fichier CA PEM :
`41c1510e42dd936c7815deebb3da37c4ae496483b60dda40bc1bc52b343839af`.

Deux montages seulement :

- Nouveau volume vers `/var/lib/postgresql/data`, RW.
- Sous-repertoire prive `runtime/` vers `/run/rbac042-input`, **RO**. Le chemin
  Docker Desktop observe est `/run/desktop/mnt/host/d/integration/industrial-predict/qualification/rbac042/a2822604-a7f6-4855-b7cc-fe3f5bcf8fa8/runtime`.

Ce bind contient CA publique, certificat/cle serveur, fichier de mot de passe
initial et pg_hba.conf. Avant un futur lancement PostgreSQL, l'entrypoint copiera
la cle dans `/run/rbac042-tls` possede par postgres, repertoire 0700 et cle 0600,
hors PGDATA pour ne pas perturber initdb. Il configure TLS obligatoire dans HBA
(hostssl SCRAM, hostnossl reject), port 55445, cluster_name exact et TLS minimum 1.2.
POSTGRES_PASSWORD_FILE contient seulement un chemin ; aucun mot de passe dans
les options Docker ou dans les journaux/manifestes. Aucun entrypoint execute ici.

## Isolation avec DEV

Les noms etaient absents avant creation ; image et port ont ete revalides.
Les volumes DEV/historique ne figurent dans aucun montage neuf. Le reseau interne
ne partage aucun membre avec DEV et ne publie aucun port hors loopback. Les ports
5433, 5434, 55432 et 55444 ne sont jamais utilises. Aucun proxy 55446 cree/lance.

Aucune operation sur les conteneurs existants, aucune connexion PostgreSQL,
aucune migration ou modification de grants/ACL SQL. Aucun AUTH-MVP restart ni
publication Angular. Les 114 fichiers statiques Angular publies sont identiques
au manifeste UI-FIX-01-DEPLOY.

## Manifestes et commandes prepares

Preuves non secretes dans `frontend/dist/rbac042-pg-prep-20261201/`, ignore par Git :

- `manifest.prepared.json` : ressources physiques mesurees, identite SQL absente.
  Copie egalement presente dans le repertoire prive.
- `operations.proposed.json` : initialisation future, roles/base/ACL de campagne,
  quatre phases et scenarios restant non qualifies ; execution_authorized=false.
- `commands.pending.ps1` : commandes exactes de demarrage et du runner pour chaque
  phase, **bloquees par un throw initial**. Aucune commande de ce fichier executee.
- `docker-create-argv.json`, `creation-journal.json`, `resource-attestation.json`,
  `final-resources.json` : parametres et identites des seules ressources neuves.
- `private-inputs.json` : empreintes des entrees, aucun contenu de secret.

Empreinte canonique du manifeste prepare :
`abbcfd53bd6cd01dd51d59684256a31f8615c94e252d72a300a1c033cdebb712`.
Empreinte canonique des operations proposees :
`178ef19e14d51cc3d86dfac4de513c20546c98cb98401a6a36430b3e312577e7`.
Executor actuel (runner/bootstrap/scenarios) :
`4e2b4439d69beb33a5bdd976a1dfcf7f2acb5f95661fc4142f6b2c1c77842132`.
Bootstrap rendu :
`d577fa494ee6cbfa6e87575fb98a82b2046ee129b1b3c64e4ad1c98a1760db1c`.
SQL de revue :
`6c82d1f4701448e794abd353da7bd04e4e26f8d05471aa5b0abce75df044ec90`.

Le CLI sans phase a ete lance sur le manifeste prepare :
connection_attempted=false, execution_authorized=false, identity_attested=false.
Aucun fichier d'approbation valide ou identifiant SQL fictif n'a ete genere.

## Conditions pour une execution ulterieure

1. Autorisation distincte du **demarrage et de l'initialisation du cluster neuf**.
   Le premier start executera initdb et ecrira ses catalogues PostgreSQL : cette
   consequence doit etre explicitement autorisee. Le present accord PREP ne
   l'autorise pas.
2. Autorisation de creer uniquement la base/roles synthetiques declares et leurs
   ACL de campagne, puis de se connecter pour mesurer OID/system_identifier/TLS.
   Aucun role ou compte DEV vise. Verifier l'acces precis a pg_control_system(),
   sans rendre ui47_app superuser ni elargir ses appartenances.
3. Recontrole de toutes les ressources, ports, fichiers TLS et empreintes. Arret
   sur derive, collision, certificat expire ou identite ambigue ; aucun repli.
4. Nouveau `manifest.attested.json` contenant les valeurs SQL **observees**,
   identity_attested=true. Validation operateur de cette identite et empreinte.
5. Approbation separee de bootstrap, install, smoke et scenarios, chacune liee au
   manifeste et expirant dans les 15 minutes ; confirmation CLI explicite.
   Verifier chaque issue avant la suivante, aucun retry apres COMMIT incertain.

Les commandes exactes de ces quatre phases sont preparees dans
`commands.pending.ps1`, avec le chemin prive exact du futur manifeste atteste.
Elles restent inexecutable en l'etat de preparation.

Les scenarios logout/perte d'autorite pendant attente, login concurrent,
combinaisons completes de plafonds et perte reelle d'accuse COMMIT restent
non qualifies/non completes. Le runner conserve scenario_campaign_passed=false.
Le canal de faute 55446 n'est pas admis par cette adaptation ; il demandera une
preparation et une autorisation specifiques avant un tel essai.

## Etat Git final

Branche `feature/rbac-04-2-permissions`, HEAD
`0da85b43c50c7922ed71ad37d39f9878b0b891c9` inchanges. Les trois fichiers de harnais
ci-dessus sont modifies ; les **47 autres fichiers preexistants** sont strictement
identiques. Ce rapport est ajoute. Backend, writer, migrations et Angular
preserves. Index Git inchange, aucun commit ni push, diff --check conforme.

Arret avant tout demarrage ou toute execution SQL. Les trois ressources neuves
sont conservees, sans nettoyage automatique, en attente d'autorisation.
