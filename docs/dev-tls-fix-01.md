# DEV-TLS-FIX-01 — Confiance HTTPS locale

5 décembre 2026. Import autorisé explicitement par l'utilisateur après vérification
stricte de la CA. L'import est terminé. La confiance HTTPS dans Chrome est confirmée par
l'utilisateur ; la vérification stricte de révocation Schannel reste non satisfaite.

## Autorité importée

- Sujet et émetteur : CN=Industrial Predict AI DEV CA, racine auto-signée.
- Magasin modifié : Cert:\CurrentUser\Root uniquement.
- Certificat public source : D:/integration/industrial-predict/development/tls/dev-ca.crt.
- SHA-256 du fichier PEM :
  586B130493EFED6A9BBDF8E1ADB6020B4409BB0D1EA482076CB31B6B297C63CF.
- SHA-256 du certificat DER réellement importé :
  7C02114CADE601D4EEBE1778923D5289E93D24867D32F99D33F24FE01F3AF2B4.
- Empreinte Windows SHA-1, utilisée seulement comme identifiant de sélection :
  3A3A92A03211035491F504B068084A536663D70A.
- Validité : 2026-11-13T11:35:05Z à 2027-11-13T11:35:05Z.
- RSA 3072 bits, signature SHA-256, BasicConstraints CA=true, keyCertSign/crlSign.
- HasPrivateKey=false pour l'objet importé.

Avant l'import, empreintes du fichier et du DER, sujet, auto-émission, validité et
absence de clé privée ont été vérifiés. Le DER public vérifié a été ajouté par
X509Store(Root, CurrentUser), puis relu dans ce magasin. L'ajout est unique et
conforme à l'empreinte attendue. Les inventaires LocalMachine/Root avant et après
sont identiques ; aucune autorité n'a été installée dans ce magasin.

Aucune clé privée n'a été chargée ou affichée pendant l'import. Aucun certificat
n'a été régénéré. Aucun réglage global TLS ou de révocation n'a été désactivé.
Angular, FastAPI, PostgreSQL, RBAC et le processus DEV n'ont pas été modifiés.
Aucun build, bootstrap, changement de permissions ou redémarrage n'a été effectué.

## Certificat serveur concerné

D:/integration/industrial-predict/development/tls/server.crt, CN=127.0.0.1,
SAN IP:127.0.0.1, EKU serverAuth, valide du 2026-11-13T11:36:38Z au
2027-11-13T11:36:38Z. Empreinte SHA-256 DER :
2F6D9137B85A330917AF75AD8AFE1BF7625443179E5C79DE291B46BBD4512041.
Lors du diagnostic préalable, sa signature, la racine et l'identité IP ont été
vérifiées ; le certificat servi en TLSv1.3 correspondait exactement au fichier.

## Vérifications après import : blocage de révocation

Commande réellement exécutée, sans -k ni CA explicite :

```powershell
curl.exe -I --max-time 15 https://127.0.0.1:4443/styles-B5MRKVUZ.css
```

Résultat : code curl 35, CRYPT_E_NO_REVOCATION_CHECK (0x80092012).
Un essai avec curl.exe -q (ignorant les options curlrc), toujours sans -k ni
contournement TLS, donne le même résultat. SEC_E_UNTRUSTED_ROOT n'est plus
l'erreur retournée : la confiance racine est établie, mais Schannel ne peut pas
vérifier la révocation du certificat feuille.

Le certificat serveur ne contient ni CRL Distribution Points, ni Authority
Information Access/OCSP, ni FreshestCRL. La CA n'en contient pas non plus.
certutil.exe -user -verify server.crt construit la chaîne complète dans
HCCE_CURRENT_USER : statut de la racine sans erreur, statut du certificat feuille
CERT_TRUST_REVOCATION_STATUS_UNKNOWN et erreur 0x80092012. Le code processus 0 de
certutil ne signifie donc pas que son diagnostic de révocation est réussi.
Un premier diagnostic sans -user utilisait HCCE_LOCAL_MACHINE ; son absence de
racine est attendue et ne motive aucun import dans LocalMachine.

Les trois chargements CSS/JS prévus via curl Schannel ont été arrêtés dès cet échec.
Les succès précédents obtenus avec une CA explicite/OpenSSL ne sont pas utilisés
comme preuve de réussite de la validation native Windows après import.
Le 5 décembre 2026, l'utilisateur confirme en navigation privée Chrome : HTTPS
valide, certificat fiable, TLS 1.3 et toutes les ressources diffusées de façon
sécurisée. Le CSS retourne HTTP 200. Il confirme également HTTP 200 avec
`curl.exe --ssl-revoke-best-effort`. Cette option tolère l'indisponibilité des
informations de révocation : elle ne prouve pas une vérification stricte réussie.
Ces constats sont rapportés par l'utilisateur, sans automatisation de Chrome.
La stabilité sur trois rechargements et les parcours authentifiés entreprise et
plateforme restent à confirmer pendant la recette finale intégrée R102.2.

La correction supplémentaire de la publication ou de la mise à disposition des
informations de révocation n'est pas incluse dans l'autorisation d'import de cette
seule CA. Aucune CRL n'a été fabriquée/importée, aucune politique de révocation
modifiée et aucune réémission de certificat entreprise. La suite doit faire l'objet
d'une décision distincte compatible avec les restrictions utilisateur.

Référence : [validation et révocation Windows](https://learn.microsoft.com/en-us/windows-server/identity/ad-cs/configure-certificate-path-validation-revocation-policy),
notamment la distinction entre construction de chaîne et disponibilité CRL/OCSP.

## Retrait ciblé, uniquement si l'utilisateur décide le retour arrière

La commande suivante retire seulement cette autorité du magasin utilisateur ; elle
n'a PAS été exécutée. Elle ne supprime aucun fichier ni aucune clé privée.
Le SHA-256 DER est contrôlé avant le retrait, l'empreinte SHA-1 servant à localiser
l'objet exact dans le magasin.

```powershell
$ErrorActionPreference = 'Stop'
$thumb = '3A3A92A03211035491F504B068084A536663D70A'
$expected = '7C02114CADE601D4EEBE1778923D5289E93D24867D32F99D33F24FE01F3AF2B4'
$path = 'Cert:\CurrentUser\Root\' + $thumb
$cert = Get-Item -LiteralPath $path
$sha = [System.Security.Cryptography.SHA256]::Create()
try {
    $actual = ([BitConverter]::ToString($sha.ComputeHash($cert.RawData))).Replace('-', '')
} finally {
    $sha.Dispose()
}
if ($actual -ne $expected) { throw 'Certificat inattendu : retrait refuse' }
Remove-Item -LiteralPath $path
if (Test-Path -LiteralPath $path) { throw 'Retrait non confirme' }
```

Le retrait rétablirait l'absence de confiance de cette CA pour l'utilisateur.
Il faut l'exécuter sous le même compte Windows, sans sélectionner un magasin machine.

## Critères restants

La confiance Chrome est confirmée comme indiqué ci-dessus. Restent la stabilité
sur trois rechargements complets sans erreur CSS/JS et les parcours authentifiés
entreprise/plateforme après publication du candidat intégré. La recette Chrome
finale est manuelle. Le critère curl Schannel strict sans tolérance de révocation
reste non satisfait (0x80092012) ; aucun changement TLS supplémentaire n'est prévu.

Ces éléments en attente correspondent au contrôle précédant la recette finale.
Lors de CONSOLIDATION-FINAL, l'utilisateur valide les recettes fonctionnelles et
graphiques dans Angular DEV : CA reconnue par Chrome, HTTPS valide en navigation
privée et chargement des styles fonctionnel. Les parcours ADMIN et R102.2 sont
également confirmés par l'utilisateur. Aucun nouveau contrôle navigateur n'est
effectué par l'agent pendant la consolidation, et aucune mesure supplémentaire
de stabilité propre à Chrome n'est inventée à partir des seuls cycles HTTP.
La limitation de révocation Schannel reste ouverte ; cette validation humaine
n'est pas une réussite du contrôle strict de révocation.

## Contrôle après publication intégrée R102.2

Le 5 décembre 2026, l'agent vérifie sur le nouveau backend intégré :
`curl.exe -q -I --ssl-revoke-best-effort --max-time 15 https://127.0.0.1:4443/styles-B5MRKVUZ.css`
retourne HTTP 200, Content-Type text/css et Content-Length 39872. Aucun `-k` ni
réglage TLS global n'est utilisé ; la tolérance de révocation de cette seule
commande ne satisfait toujours pas le contrôle Schannel strict.

Les 74 fichiers du candidat intégré sont téléchargés avec une SSLContext Python
liée à la CA publique DEV existante : validation de signature, validité et IP,
empreintes SHA-256 identiques au manifeste. Trois cycles HTTP index/main/CSS
réussissent. Ces sondes ne simulent pas la navigation Chrome, ne vérifient pas
la révocation Schannel et ne remplacent pas la recette authentifiée manuelle.
