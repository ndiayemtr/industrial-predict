# Google identity test — HTTPS local

Ce mode réutilise le client OIDC et le gestionnaire de transactions existants.
Il ne crée aucune session B2B, aucun compte local et aucune permission métier.
L'interface reçoit uniquement un résultat non sensible ; email, sub et jetons
restent côté serveur. Le profil professionnel Workspace reste inchangé.

## Recette manuelle confirmée

Le 18 novembre 2026, l'opérateur a confirmé dans Chrome le résultat réel :
« Identité Google vérifiée — accès professionnel non encore autorisé ».
Cette recette confirme le parcours de vérification d'identité du profil isolé ;
elle n'accorde aucune admission B2B, session professionnelle ou permission métier.

## Configuration fermée

- Origine : https://localhost:4443
- Callback : https://localhost:4443/auth/oidc/google/callback
- Client Web : 518062606827-f0qridk261ppj5cadj651b96u98oqnuf.apps.googleusercontent.com
- Seul compte de test : ndiayemtr@gmail.com (comparaison exacte, sans alias)
- Aucun autre Gmail ou domaine personnel n'est accepté.
- Ce profil est interdit dans GoogleSessionLogin et ne peut fournir d'assurance
  professionnelle. Signature RS256, issuer, audience/azp, exp/iat, nonce, sub,
  email_verified, PKCE S256, state et liaison navigateur restent obligatoires.
- Importer le module ne démarre rien. Aucun flag navigateur, URL ou stockage
  navigateur ne peut activer le profil. Le build Angular normal reste désactivé.

## Fichiers privés à préparer après autorisation distincte

Uniquement sous D:\IndustrialPredict-OIDC-Isolated :

| Fichier | Contrat |
|---|---|
| google-identity-test-client-secret.txt | Secret du client Google Web, saisi localement avec masquage, ASCII sans espace ; au plus une fin de ligne |
| google-identity-test-fernet.key | Clé Fernet dédiée de 32 octets encodés en base64url canonique (44 caractères), générée et enregistrée localement ; jamais en argument ou variable d'environnement |
| google-identity-test-localhost.pem | Certificat serveur PEM, CA=false, serverAuth uniquement, SAN DNS localhost et IP 127.0.0.1, valide |
| google-identity-test-localhost-key.pem | Clé serveur RSA >=2048 bits, PEM PKCS8 non chiffrée pour le démarrage TLS, protégée par NTFS |
| google-identity-test-local-ca.cer | Certificat public DER de la CA locale dédiée signant le certificat serveur |

La clé privée de la CA reste chiffrée et hors du serveur ; ce programme ne la lit
pas. Aucun certificat, secret ou clé n'est généré par le programme. Un fichier
absent, une clé incorrecte, une chaîne/identité TLS invalide ou un build absent
refusent le démarrage. Aucun repli sur DEV ou configuration arbitraire.

Le propriétaire doit être l'opérateur courant. La racine NTFS a une DACL protégée,
trois ACE explicites FullControl (opérateur, SYSTEM, Administrateurs) avec héritage
fichiers/sous-dossiers. Les fichiers doivent être accessibles exclusivement à ces
trois SID, avec propriétaire opérateur ; ils peuvent hériter de cette racine
protégée. Aucun ReparsePoint, chemin redirigé ou hardlink n'est accepté. Le parent
D:\ ne doit pas conférer DELETE_CHILD, WRITE_DAC ou WRITE_OWNER aux autres SID.
Le programme vérifie ces métadonnées via Windows PowerShell 5.1 et un PSModulePath
réservé au sous-processus ; il ne modifie pas les ACL ni l'environnement global.
Les empreintes des cinq fichiers sont figées au lancement et revérifiées avant
readiness/start/callback : un remplacement impose un arrêt puis une nouvelle revue.

Le fichier google-identity-test.sqlite3 est créé seulement après validation des
entrées et du build. Il hérite des permissions privées de la racine et est contrôlé
avant le démarrage. Transactions et journaux ne contiennent que des métadonnées
hachées et un contexte chiffré Fernet. FULL synchronous et BEGIN IMMEDIATE
garantissent la consommation atomique ; un commit incertain ne produit aucun
succès. Expiration et anti-rejeu sont conservés. Le démarrage d'une seule instance
invalide toutes les tentatives antérieures, même avec la clé conservée. Ne jamais
lancer deux instances ; aucun reload, worker supplémentaire ou restauration.

## Confiance HTTPS : opération séparément autorisée

Créer une CA locale dédiée et un certificat serveur court, vérifier leur chaîne,
les SAN, l'EKU et la correspondance clé/certificat. Ne réutiliser aucun certificat
DEV. Après vérification de l'empreinte publique et autorisation, importer seulement
le certificat PUBLIC dans le magasin Root de l'utilisateur Windows :

~~~powershell
certutil -user -addstore Root "D:\IndustrialPredict-OIDC-Isolated\google-identity-test-local-ca.cer"
~~~

Aucun ajout automatique au magasin de confiance. Le navigateur doit valider le
certificat sans contournement d'avertissement TLS. Aucun besoin d'installer Nginx,
un logiciel, PostgreSQL ou Docker.

## Premier démarrage — commandes futures, après autorisation

Vérifier d'abord la branche, les changements ACT-5, les ACL et le port 4443 libre.

~~~powershell
Set-Location D:\projets\industrial-predict\frontend
node ./node_modules/@angular/cli/bin/ng.js build --configuration google-identity-test

Set-Location D:\projets\industrial-predict\backend
& '.\.venv\Scripts\python.exe' -B -m app.google_identity_test --integration-test --local-https --client-id '518062606827-f0qridk261ppj5cadj651b96u98oqnuf.apps.googleusercontent.com' --test-account 'ndiayemtr@gmail.com'
~~~

Un seul processus Uvicorn HTTPS écoute 127.0.0.1:4443 et sert le build Angular
google-identity-test. Aucun backend en 8002, proxy réseau, CORS ou confiance dans
Forwarded/X-Forwarded-* : les requêtes contenant ces en-têtes sont refusées.
Pas d'access logs ni de logs de diagnostic contenant des paramètres OIDC.

Le lancement émet sur stderr les messages fixes
IDENTITY_TEST_PREPARATION_COMPLETE puis IDENTITY_TEST_HTTPS_START_ATTEMPT.
Ils ne prouvent pas encore l'écoute du serveur. En cas d'échec Uvicorn, le message
IDENTITY_TEST_HTTPS_START_FAILED exit_code=N conserve le code de sortie numérique
non nul (par exemple 3). Les autres exceptions et sorties non numériques donnent
le code 1 sans exposer leur contenu. Les logs Uvicorn restent au niveau critical.

Seules les trois routes API ci-dessous existent ; /connexion et les assets
Angular sont servis avec les protections de contenu et de popup :

- GET /auth/integration/google/readiness
- GET /auth/integration/google/start
- GET /auth/oidc/google/callback

/api/v1/auth/me, logout, les API métier, l'ancien start professionnel, les
diagnostics et docs sont refusés. Les URL métier directes renvoient 404 ; les
navigations Angular restent bloquées par le garde de préparation. Les fichiers
privés sont hors de la racine statique. La page conserve window.opener via
same-origin-allow-popups ; le callback conserve son CSP à nonce sans COOP.

## Validation Angular et premier clic

1. Ouvrir https://localhost:4443/connexion. Vérifier TLS et le libellé de test.
2. Constater le readiness 200 avec profile=google-identity-integration,
   Cache-Control=no-store ; aucune requête professionnelle /auth/me.
3. Vérifier le refus des routes métier et l'absence de session professionnelle.
4. STOP avant « Continuer avec Google » sans autorisation explicite distincte.
5. Après autorisation, utiliser uniquement le compte confirmé. Le serveur consomme
   la transaction avant l'échange Google ; la popup retourne uniquement
   {kind, verified:true, professionalAccess:false}.
6. Constater réellement dans Angular :
   « Identité Google vérifiée — accès professionnel non encore autorisé ».
   Le message est une présentation, jamais un justificatif d'accès à une API.
7. Vérifier l'absence de session B2B et le maintien des refus métier. Le rejeu,
   les mauvaises origines/fenêtres et les expirations ne doivent rien autoriser.
   Après arrêt/redémarrage, recommencer une nouvelle tentative.

## Tests ciblés, sans opération réelle

~~~powershell
& '.\backend\.venv\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider tests/core/test_google_identity_startup.py tests/core/test_google_identity_https.py
~~~

Cette sélection couvre les diagnostics de démarrage, l'acceptation du Client ID
corrigé (cadj651) et le refus de l'ancien (cadi651), ainsi que les contrôles du
profil HTTPS isolé. Les tests OIDC complémentaires existants restent dans
tests/core/test_google_identity_test.py et tests/core/test_oidc_client.py.

SQLite et les signatures sont réellement exercés avec des fixtures jetables.
Google et le serveur HTTPS ne sont pas contactés/démarrés. Les métadonnées NTFS
sont simulées pour les cas de refus ; aucun changement d'ACL. Les clés/certificats
de test sont synthétiques, sans création de matériel opérationnel dans la racine
privée. Ces tests ne qualifient ni le client Google réel ni la confiance navigateur.
