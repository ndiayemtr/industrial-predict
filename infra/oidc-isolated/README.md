# AUTH-B2B-GOOGLE-02 — raccordement préparé, non activé

Le lanceur backend préparé ultérieurement dans GOOGLE-03 est décrit séparément
dans [LAUNCHER.md](LAUNCHER.md). Les limites ci-dessous décrivent le lot GOOGLE-02.
La préparation hors connexion du provisionnement est décrite dans
[PROVISIONING.md](PROVISIONING.md) (GOOGLE-04B), sans exécution automatique.

Ce lot ne démarre aucun service et ne fournit pas de lanceur PostgreSQL/FastAPI
isolé. Aucun certificat, secret Google, migration, base ou conteneur n'est créé.
Les fichiers ACT-5, les proxys DEV et les protections OIDC/B2B restent intacts.

## Activation Angular explicite

Les builds normaux importent `auth-deployment.ts` (`null`). `app.config.ts`
résout cette valeur via `PROFESSIONAL_AUTH_CONFIGURATION` : aucun appel de
readiness et aucun clic Google possible sans configuration.

Seul le build `oidc-isolated` remplace ce module par des coordonnées publiques :

- profil `oidc-isolated` ; origine exacte `https://localhost:4443` ;
- callback exact `https://localhost:4443/auth/oidc/google/callback` ;
- aucune URL d'API configurable : les cinq chemins existants restent fixes.

Le navigateur doit afficher cette même origine. HTTP, autre port/hôte, callback
différent ou champs supplémentaires ferment la configuration. Le readiness réel
reste obligatoire ensuite ; une configuration valide ne suffit pas à activer le
bouton. Aucun paramètre d'URL, stockage navigateur ou global JavaScript n'active
le profil. Les routes métier restent derrière `preparationOnlyGuard`.

Le répertoire de sortie est distinct des builds normaux :
`frontend/dist/industrial-predict-ui-oidc-isolated/browser`.
Il n'existe volontairement aucune configuration `ng serve` isolée : le modèle
sert uniquement le build statique via HTTPS, sans proxy vers DEV.

## Contrat du futur proxy HTTPS

`nginx.conf.example` est un modèle à relire et copier ultérieurement dans un
répertoire privé approuvé, avec `auth-only-upstream.inc` et le `mime.types` de
la distribution Nginx choisie. Remplacer uniquement les emplacements de
certificat/clé par des fichiers privés autorisés ; ne jamais les ajouter à Git.
Le certificat doit être approuvé par le navigateur pour `localhost`.

Coordonnées préparées, non déployées :

| Élément | Valeur |
|---|---|
| Écoute HTTPS | `127.0.0.1:4443` |
| Host public obligatoire | `localhost:4443` (autre Host : 421) |
| API isolée future | `http://127.0.0.1:8002` |
| Origin/callback FastAPI | identiques aux coordonnées Angular ci-dessus |
| Uvicorn futur | `proxy_headers=True`, `forwarded_allow_ips='127.0.0.1'` |

Le port 8002 est un contrat futur, pas un backend existant. Le lanceur
`infra/development/manage.py --runtime-profile auth-only` reste lié à DEV et au
port 8001 : **ne pas le lancer et ne pas rediriger ce proxy vers 8001/8000**.
Un assemblage isolé avec qualification destination/TLS/schéma/ACL/fonctions et
`install_google_b2b(..., browser_profile=...)` reste à livrer séparément.

Seuls cinq `location =` vont à FastAPI : start, callback, readiness, me, logout.
Les autres chemins `/api*`, `/auth*`, `/__dev*` et les diagnostics listés sont
fermés. Le backend garde sa propre restriction auth-only et ses contrôles de
méthode, origine, admission, session et autorisation.

Le proxy conserve le chemin et la query sans réécriture, le Location Google et
Set-Cookie sans modification. Il coupe la transmission générale des en-têtes et
ne transmet que Host fixe, métadonnées forwarded reconstruites, Accept,
Authorization, Cookie, Origin et Sec-Fetch-Site. Aucun Forwarded ou
X-Forwarded-* fourni par le client ne détermine le protocole, Host ou IP backend.
Origin/Sec-Fetch-Site restent ceux du navigateur, vérifiés par FastAPI ; ne pas
les remplacer par une valeur autorisée. Aucun CORS n'est nécessaire.

La SPA utilise COOP `same-origin-allow-popups`. Le callback n'hérite pas de ce
header et conserve sa politique par défaut `unsafe-none`, pour le retour dans
la popup. Ne pas ajouter COOP `same-origin`, `noopener` ou COEP par une couche
externe. Le comportement navigateur/Google restera à vérifier lors de la recette
autorisée ; les contrôles exacts `event.origin`, `event.source`, opener et le
bearer en mémoire ne changent pas.

Access logs désactivés, erreurs limitées à `emerg`, aucun retry d'upstream ni
cache proxy. Avant activation, vérifier aussi les collecteurs externes et ne
jamais y enregistrer query callback, Authorization, cookies ou corps. Le modèle
ne peut pas certifier les politiques de journalisation de la machine hôte.

Références : [NGINX proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html),
[Chrome : COOP et OAuth](https://developer.chrome.com/docs/modern-web-guidance/guides/security/security?hl=en).

## Validation locale ciblée, sans service

Depuis `D:\projets\industrial-predict` :

```powershell
node --test infra/oidc-isolated/proxy-config.test.cjs
Set-Location frontend
& '.\node_modules\.bin\ng.cmd' test --watch=false --include='src/app/app.config.spec.ts' --include='src/app/app.routes.spec.ts' --include='src/app/features/auth/*.spec.ts'
& '.\node_modules\.bin\ng.cmd' build --configuration oidc-isolated
Set-Location ..
git diff --check
```

Ces commandes ne démarrent pas d'application. Les HTTP Angular utilisent des
doubles ; les contrôles Nginx lisent seulement les fichiers et comparent les
routes aux sources Angular/FastAPI. Ils ne constituent pas un `nginx -t`, ni une
preuve TLS, réseau, PostgreSQL, Google ou navigateur réel. Aucun test backend,
campagne ACT-5 ou suite générale n'est requis par ce raccordement.

Résultat GOOGLE-02 : **169 tests Angular réussis dans 7 fichiers**, **6 contrôles
statiques réussis**, build `oidc-isolated` réussi et `git diff --check` sans erreur.
Le premier build avait compilé mais échoué à l'écriture (`EPERM` Windows) ; sa
relance avec autorisation locale a terminé normalement. Aucun service démarré.
Les empreintes SHA-256 des cinq fichiers ACT-5 sont identiques à celles relevées
avant ce lot. Nginx n'est pas disponible dans PATH : sa validation syntaxique et
la recette navigateur réelle restent à faire ultérieurement.

## Recette ultérieure — autorisation distincte obligatoire

1. Faire approuver et provisionner séparément le backend/base isolés, l'identité
   `(issuer, sub)` et ses droits B2B, le client Google Web, le secret serveur,
   le callback Google exact et HTTPS. Ne pas utiliser DEV.
2. Relire le modèle privé complété ; faire `nginx -t` avec son préfixe privé et
   sa configuration explicite. Aucun démarrage n'est autorisé par ce document.
3. Après autorisation de lancement séparée : vérifier l'origine publique, les
   forwarded headers reconstruits malgré des valeurs client falsifiées, et que
   FastAPI voit `https://localhost:4443`. Vérifier readiness 200 auth-only,
   `/me` sans bearer 401 et `/api/v1/companies/` 404.
4. Ouvrir `https://localhost:4443/connexion` : aucune popup spontanée ; readiness
   valide requis ; une navigation métier revient à `/connexion`.
5. **S'arrêter avant le clic Google.** `/auth/oidc/google/start` écrit déjà une
   transaction SQL et redirige vers Google. Exiger l'autorisation humaine de ce
   premier parcours réel, puis vérifier popup → callback → profil → logout 204,
   refus de l'ancien bearer, absence de stockage persistant et de fuite de logs.

GOOGLE-02 ne lève pas le NO-GO opérationnel de GOOGLE-01. Aucun commit/push avant
validation humaine du diff et des résultats.
