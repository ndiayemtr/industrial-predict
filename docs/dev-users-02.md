# DEV-USERS-02 — Dashboard local à deux utilisateurs fictifs

Mode de démonstration distinct de l'authentification professionnelle. Aucune
preuve d'identité, aucun OIDC, SQL, provisioning ou accès aux données réelles.
Le bandeau « DÉMONSTRATION LOCALE — identité non vérifiée » reste visible.

## Démarrage Windows PowerShell

Depuis le dépôt, construire une fois le point d'entrée Angular dédié :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict\frontend'
node ./node_modules/@angular/cli/bin/ng.js build --configuration dev-users
if ($LASTEXITCODE -ne 0) { throw 'Build DEV-USERS refusé' }
```

Puis, dans le terminal qui restera ouvert :

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict\backend'
& '.\.venv\Scripts\python.exe' -B -m app.dev_users --demo-users
```

Ouvrir **http://127.0.0.1:4450/demo** dans Chrome. Utiliser cette adresse exacte,
pas localhost, un proxy ou ng serve. Un seul processus FastAPI sert le build et
les API DEV de la même origine ; aucun autre service n'est requis. Le port 4450
doit être libre. Ctrl+C arrête la démonstration et invalide toutes ses sessions.
Le marqueur du build refuse de servir un build professionnel à sa place.

## Recette Chrome

1. Vérifier le bandeau permanent et les deux choix Utilisateur A / Utilisateur B.
2. Choisir A : seul le Dashboard INDUSTRIE DEMO A apparaît. Aucun site énergétique,
   groupe électrogène ou mesure de l'entreprise B ne doit apparaître.
3. Se déconnecter : les résultats disparaissent immédiatement ; attendre la
   confirmation de fermeture serveur avant de choisir B.
4. Choisir B : seul le Dashboard INDUSTRIE DEMO B apparaît. Aucune pompe,
   compresseur, convoyeur ou mesure de A ne doit apparaître.
5. Actualiser recharge uniquement le périmètre courant. Le rechargement complet
   de la page revient au choix des utilisateurs, sans restaurer de session.
6. Pour comparer simultanément, ouvrir aussi l'URL dans un second profil Chrome
   ou en navigation privée, puis choisir l'autre utilisateur. Les jetons restent
   en mémoire dans chaque page : aucun cookie, localStorage ou sessionStorage.

| Utilisateur | Entreprise locale | Sites | Équipements | Capteurs / actifs | Mesures |
|---|---|---:|---:|---:|---:|
| A | 1 — UI47-COMP-A | 2 | 3 | 4 / 3 | 12 |
| B | 2 — UI47-COMP-B | 1 | 1 | 2 / 2 | 6 |

Les IDs 1 et 2 sont propres à cette démonstration, sans correspondance avec des
IDs PostgreSQL. Les mesures du fichier vont du 14 au 16 octobre 2026 ; les KPI
portent sur toutes ces données fictives, pas sur une période glissante. Les
sites, équipements, capteurs et mesures sont filtrés par filiation côté serveur.
Les noms des deux entreprises sont publics dans le sélecteur local ; leurs
données métier ne sont retournées qu'après contrôle de la session DEV.

### Vérifier directement les refus FastAPI

Dans un second terminal PowerShell, ces commandes créent seulement une session
DEV supplémentaire en mémoire. Le jeton est conservé en variable, jamais affiché.

```powershell
$demoOrigin = 'http://127.0.0.1:4450'
$demoHeaders = @{ Origin = $demoOrigin; 'Sec-Fetch-Site' = 'same-origin' }

function Get-DemoStatus {
    param([string]$Path, [string]$Token)
    $requestHeaders = @{ Origin = $demoOrigin }
    if ($Token) { $requestHeaders.Authorization = 'Bearer ' + $Token }
    try {
        [int](Invoke-WebRequest -UseBasicParsing -Uri ($demoOrigin + $Path) -Headers $requestHeaders).StatusCode
    } catch {
        if ($null -eq $_.Exception.Response) { throw }
        [int]$_.Exception.Response.StatusCode
    }
}

Get-DemoStatus '/api/dev-users/companies/1/dashboard' # Attendu : 401

$demoA = Invoke-RestMethod -Method Post -Uri "$demoOrigin/api/dev-users/session" `
    -Headers $demoHeaders -ContentType 'application/json' -Body '{"user":"A"}'
Get-DemoStatus '/api/dev-users/companies/1/dashboard' $demoA.token # 200
Get-DemoStatus '/api/dev-users/companies/2/dashboard' $demoA.token # 403

$demoHeaders.Authorization = 'Bearer ' + $demoA.token
Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$demoOrigin/api/dev-users/logout" `
    -Headers $demoHeaders | Out-Null
Get-DemoStatus '/api/dev-users/companies/1/dashboard' $demoA.token # 401
Get-DemoStatus '/api/v1/auth/me' $demoA.token # 404 : API professionnelle absente
Remove-Variable demoA, demoHeaders
```

## Séparation et limites

- Écoute 127.0.0.1 uniquement, Host/origine fixes, refus des forwarded headers et
  des requêtes navigateur d'une autre origine ; aucun CORS ni proxy.
- Deux sélections fictives fixes, sans mot de passe : tout utilisateur local
  peut choisir A ou B. Ce mode ne constitue jamais une authentification.
- Jetons aléatoires de 32 octets préfixés `dev-users-v1.`, incompatibles avec le
  format des sessions B2B. Le serveur ne conserve que leurs empreintes et leur
  association DEV, pendant 30 minutes au maximum. Logout révoque la session
  concernée ; redémarrer invalide toutes les sessions. Aucun renouvellement.
- Les décisions réutilisent `decide_authorization`, avec une appartenance reader
  DEV explicite par utilisateur. Les objets de politique synthétiques ne sont
  jamais transmis à l'admission, aux stores ou aux routes professionnelles.
- Chargement mémoire de `infra/development/demo-data.json` uniquement ; aucune
  configuration de base ou de fournisseur d'identité n'est lue. Maintenance,
  écriture d'équipement et notifications restent hors périmètre.
- Les contrôles locaux ne protègent pas contre un processus hostile du même
  poste. HTTP loopback n'est pas un déploiement de production ; ne pas exposer
  ce serveur, le tunneliser ou y introduire des données réelles.
- Les tests qualifient le parcours DEV et ses périmètres, pas OIDC, PostgreSQL ou
  l'isolation des API B2B réelles. Aucune recette Chrome réelle n'est revendiquée.

## Validation et fichiers

Tests ciblés : `tests/core/test_dev_users.py` (ASGI en mémoire, SQL/réseau externe
interdits) et `frontend/src/app/features/dev-users/demo-users.spec.ts` (HTTP
synthétique, rendu Angular A → logout → B, expiration et refus). Build dev-users.

Résultats : **14 tests backend et 8 tests Angular réussis**, build `dev-users`
réussi et `git diff --check` conforme. Les tests Windows ASGI ont été exécutés
hors sandbox pour permettre la paire interne asyncio ; aucune écoute réseau,
connexion SQL ou requête Google n'a été effectuée. La recette Chrome reste à
réaliser par l'opérateur avec les commandes ci-dessus.

Fichiers du lot :

- `backend/app/dev_users.py`
- `tests/core/test_dev_users.py`
- `frontend/angular.json` (une configuration de build supplémentaire)
- `frontend/src/main.dev-users.ts`
- `frontend/dev-users-public/dev-users-profile.json`
- `frontend/src/app/features/dev-users/demo-users.service.ts`
- `frontend/src/app/features/dev-users/demo-users.component.ts`
- `frontend/src/app/features/dev-users/demo-users.component.html`
- `frontend/src/app/features/dev-users/demo-users.component.scss`
- `frontend/src/app/features/dev-users/demo-users.spec.ts`
- `docs/dev-users-02.md`

Les cinq fichiers ACT-5 sont inchangés ; les commits et protections B2B existants
sont préservés. Aucun commit ni push automatique.
