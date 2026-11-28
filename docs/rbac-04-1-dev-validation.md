# RBAC-04.1 / DEV-VALIDATION

## DEV-ACTIVATION du 28 novembre 2026 — publication et contrôles réussis

L'autorisation explicite de publication du candidat combiné a été reçue avec
son empreinte approuvée. Les sections préparatoires ci-dessous restent conservées
comme historique. La validation visuelle authentifiée est maintenant confiée
à l'utilisateur ; elle n'a pas été exécutée par l'agent dans cette activation.

### Sauvegarde et intégrité

- Destination DEV, commande, PID 29812 et port 4443 revérifiés avant interruption.
- Candidat de 69 fichiers et manifeste approuvé revérifiés, sans dérive.
- Build P101 précédent copié intégralement dans
  `frontend/dist/industrial-predict-ui-local-auth-before-rbac-04-1-20261128`.
  Les chemins, tailles et SHA-256 ont été comparés au manifeste avant remplacement.
- Ancien répertoire actif également conservé dans
  `frontend/dist/rbac-04-1-dev-validation/published-retired-p101`.
- Source d'assemblage de retour arrière P101 et trois sources candidates
  revérifiées contre leurs empreintes préparées. Aucun retour à HEAD ni aucune
  substitution de source n'a été effectué.
- Publication exacte du candidat à l'emplacement habituel :
  `frontend/dist/industrial-predict-ui-local-auth/browser`.
- Les 69 fichiers sur disque et les 69 fichiers récupérés par HTTP correspondent
  au candidat. Manifeste effectivement publié :
  `5535b4badc65dd287cbd5d4ae40efaefa8d863ddc1e89ab2f58e5486b35ef54f`.
- Index servi :
  `247cabf1cf30c58d3e9b8a0e548aca71eaca5b991adb301e0c445c1511c2cd6e`.

### Processus rechargé

Après arrêt du seul PID 29812 vérifié et contrôle du port libre, AUTH-MVP a été
relancé avec le même venv, répertoire, configuration et options. La confirmation
administrative `SERVE-RBAC03` du lanceur a été conservée et saisie dans le cadre
de l'autorisation reçue. Aucun démarrage concurrent sur 4443.

État final : **PID 37768**, parent venv **27716**, unique écoute sur
`127.0.0.1:4443`, démarrage `2026-11-28T12:24:16Z`.
Commande conservée :

```powershell
& D:/projets/industrial-predict/backend/.venv/Scripts/python.exe -B ./infra/development/auth_mvp.py serve --config D:/integration/industrial-predict/development/config.json --companies-update --invitations-storage --invitations-enabled
```

### Vérifications après activation

HTTPS vérifié avec la CA DEV existante, sans désactiver TLS :

| Contrôle | Résultat |
| --- | --- |
| `/health` | 200, healthy, professional-local |
| `/api/v1/auth/local/readiness` | 200, ready, local-auth |
| `/api/v1/auth/invitations/readiness` | 200, identityAvailable=true et registrationAvailable=true |
| `/`, `/connexion`, `/utilisateurs`, `/mes-acces`, `/invitation`, `/predictions` | 200, octets de l'index candidat |
| 69 fichiers du manifeste récupérés par HTTP | 200, intégrité identique au candidat |
| `/api/v1/auth/me` sans session | 401 |
| GET `/api/v1/professional/users` sans session | 401 |
| GET `/api/v1/professional/users/1/access` sans session | **401**, nouveau GET monté et protégé ; auparavant 404 |
| POST/PATCH/DELETE/PUT sur ce nouveau chemin | 404, aucune méthode d'écriture exposée |
| GET `/api/v1/equipments/1/predictions` sans session | 401, historique P101 protégé |
| POST `/api/v1/equipments/1/p101-analysis`, requête conforme mais sans session | 401 ; aucun calcul autorisé ou résultat produit |
| GET recommandations et `/openapi.json` | 404, surface fermée conservée |

Les requêtes de protection fournissaient les headers d'entreprise et d'origine
attendus mais aucun bearer. Aucun login, consultation authentifiée d'un
collaborateur, envoi/révocation d'invitation ou analyse autorisée n'a été déclenché.
La présence de la page Connexion et des readiness ne prouve pas une nouvelle
connexion humaine réussie.

Résultats assainis conservés dans `availability-after.json`, manifeste et
snapshots dans le même répertoire d'evidence ignoré par Git. Aucun contrôle
essentiel en échec, aucune anomalie de publication détectée et aucun retour
arrière nécessaire. Les sauvegardes P101 vérifiées restent disponibles.

### Préservation RBAC-03/P101 et limites

Les paramètres RBAC-03 et le binding existant sont conservés. Les pages et
readiness répondent comme attendu ; les parcours authentifiés restent à valider
visuellement. Aucune modification de leurs sources ou de leurs données.

Les routes P101 restent montées et protégées. Le vérificateur de provenance
n'a pas été ajouté ou contourné. Aucun grant n'a été ajouté pour débloquer P101,
aucun résultat fictif ou enregistrement de prédiction n'a été produit.

### Recette manuelle à effectuer par l'utilisateur

1. Recharger l'application sur l'origine DEV existante et se reconnecter si
   nécessaire avec l'administrateur existant.
2. Ouvrir **Utilisateurs → Collaborateur → Détail des accès**.
3. Vérifier rôle, états, permissions attribuées/effectives, entreprise entière,
   avertissement de ressource non évaluée et les 50 actions dans 16 groupes.
4. Vérifier les quatre états selon les grants réels. Pour l'administrateur sans
   droits P101, historique/analyse doivent être FORBIDDEN. Les préconditions
   d'invitation permettent d'observer PRECONDITION_REQUIRED sans créer d'invitation.
5. Vérifier fermeture/changement de collaborateur, changement d'entreprise si
   disponible, pagination, déconnexion, affichage desktop et mobile.
6. Consigner les scénarios impossibles faute de données/comptes existants ;
   ne créer aucun compte et ne modifier aucune permission pour cette recette.

### État Git

Branche `feature/p101-integration-ui`, HEAD
`4331aace79a5ba2382dcddbaa56ccdb94dbb5113` inchangé, index vide et
`git diff --check` conforme. Les modifications P101/RBAC non commitées sont
conservées ; seul ce rapport est actualisé dans les sources documentaires.
Builds, scripts opératoires et preuves restent dans `frontend/dist`, ignoré par
Git. Aucun staging, commit, push, changement PostgreSQL/Docker/ACL, migration,
modification de permissions ou du moteur P101. Aucun test global supplémentaire.

## État au 28 novembre 2026 — phases A/B terminées, phase C en attente

Aucune publication ni interruption/recharge AUTH-MVP effectuée dans cette mission.
La recette authentifiée, desktop et mobile reste à exécuter après confirmation
explicite. Aucun changement de source fonctionnelle, permission, ACL, PostgreSQL,
Docker, migration, staging, commit ou push. Aucun test global relancé.

## Sources et protection P101

- Branche : `feature/p101-integration-ui`.
- HEAD : `4331aace79a5ba2382dcddbaa56ccdb94dbb5113`, index vide.
- Les 17 chemins du manifeste RBAC-04.1 correspondent à leurs empreintes validées.
- Parmi les 25 chemins initialement préservés avant RBAC, 21 sont inchangés ;
  les quatre fichiers partagés portent les ajouts additifs prévus.
- `git diff --check` conforme. Aucun conflit ni dérive de source détecté.
- La publication P101 actuelle est vérifiée contre son manifeste complet :
  69 fichiers identiques au candidat P101-UI-02 effectivement publié.

Les preuves et snapshots propres à cette préparation sont dans
`frontend/dist/rbac-04-1-dev-validation/`, ignoré par Git. Les preuves P101 et
le patch RBAC isolé sont conservés.

## AUTH-MVP et disponibilité avant publication

Origine : `https://127.0.0.1:4443`. Profil `professional-local`, Google désactivé,
venv `D:/projets/industrial-predict/backend/.venv`, cwd à la racine du dépôt.
Les fichiers TLS privés existants sont présents ; aucune valeur de clé n'a été
lue ou affichée. La configuration est validée sans construire de moteur SQL.
Transport SQL existant configuré en `verify-full`.

Écoute unique : PID **29812**, parent venv **23596**, démarrage
`2026-11-28T10:26:33Z`. Commande d'origine à préserver :

```powershell
& D:/projets/industrial-predict/backend/.venv/Scripts/python.exe -B ./infra/development/auth_mvp.py serve --config D:/integration/industrial-predict/development/config.json --companies-update --invitations-storage --invitations-enabled
```

Le rechargement conservera les mêmes paramètres, utilisateur, configuration,
fichiers TLS/SMTP et confirmation administrative `SERVE-RBAC03` du lanceur.
Aucun nouveau service, port, runtime B2B ou conteneur n'est prévu.

Contrôles GET HTTPS réalisés avec la CA DEV existante, sans désactivation TLS :

| URL | Résultat avant publication |
| --- | --- |
| `/health` | 200, healthy, professional-local |
| `/connexion`, `/utilisateurs`, `/invitation`, `/predictions` | 200, index P101 actuellement publié |
| `/api/v1/auth/local/readiness` | 200, ready, local-auth |
| `/api/v1/auth/invitations/readiness` | 200, identityAvailable=true, registrationAvailable=true |
| `/api/v1/professional/users/1/access` | 404, nouveau GET non encore chargé |
| `/api/v1/equipments/1/predictions` avec entreprise mais sans bearer | 401, lecture P101 protégée |

Les gardes existantes du serveur peuvent effectuer leurs propres lectures SQL
READ ONLY pour ces GET ; aucune intervention PostgreSQL directe n'a été faite.
Aucun login, envoi ou création d'invitation n'a été effectué dans cette préparation.

## Build candidat non publié

Commande exécutée depuis `frontend` :

```powershell
npm run build -- --configuration=local-auth --output-path=dist/industrial-predict-ui-local-auth-rbac-04-1-staged
```

- Code de sortie 0 ; compilation réussie, aucune erreur ou alerte remontée.
- Profil `local-auth` existant, sans modification d'angular.json.
- Candidat : `frontend/dist/industrial-predict-ui-local-auth-rbac-04-1-staged/browser`.
- **69 fichiers** ; marqueur exact local-auth/origine 4443 ; aucune source map ;
  assets d'entrée présents et locaux ; absence de lien symbolique.
- Bundles vérifiés : chemins et états P101 conservés ; panneau RBAC, version
  de catalogue et quatre états présents. Cela ne prouve pas une recette visuelle.
- Taille initiale affichée : 670,15 kB ; transfert estimé 170,53 kB.
- SHA-256 du manifeste candidat :
  `5535b4badc65dd287cbd5d4ae40efaefa8d863ddc1e89ab2f58e5486b35ef54f`.
- SHA-256 de l'index candidat :
  `247cabf1cf30c58d3e9b8a0e548aca71eaca5b991adb301e0c445c1511c2cd6e`.

Le manifeste utilise la liste canonique chemin/taille/SHA-256 des fichiers,
comme les preuves locales P101-UI-02. Le build servi est inchangé après compilation :
manifeste `f9dfa41dd424b0297c7ef99fb0497bc7ca918d7d75f8750338c12aef96d72389`,
index `538b82331806732d17fde3e64dda538c2463e676c99b3cfff9bc31406208404e`.

## Activation proposée — uniquement après confirmation explicite

1. Revérifier PID/commande/port, empreintes des sources, du candidat et du publié.
   Arrêter en cas de dérive.
2. Copier intégralement le build courant dans
   `frontend/dist/industrial-predict-ui-local-auth-before-rbac-04-1-20261128`
   (chemin actuellement absent), puis vérifier la copie avant toute modification.
3. Vérifier les snapshots backend préparés et leur utilisabilité pour le retour
   arrière. Coordonner une courte interruption du seul AUTH-MVP 4443 pour éviter
   de servir un mélange d'index et de chunks.
4. Préserver le répertoire retiré, publier exactement le candidat à
   `frontend/dist/industrial-predict-ui-local-auth/browser`, puis comparer les
   69 fichiers au manifeste candidat.
5. Relancer uniquement AUTH-MVP avec la commande d'origine. Aucun lancement
   concurrent sur 4443. Le rechargement est nécessaire pour monter le nouveau GET.
6. Vérifier TLS, health, readiness, index et tous les assets, pages Connexion,
   Utilisateurs, Invitation et Prédictions. Vérifier le nouveau GET protégé et
   le maintien du refus des autres méthodes/chemins.

Fichiers backend chargés en plus du montage P101 actuel :
`backend/app/api/routes/company_user_access.py` et
`backend/app/services/professional_capabilities.py`. Le montage est ajouté dans
`backend/app/local_auth_runtime.py`. Aucun endpoint d'écriture RBAC n'est ajouté.

## Retour arrière préservant P101

La copie `rollback-p101/backend/app/local_auth_runtime.py` est l'assemblage
P101-UI-02 précédant RBAC-04.1, comparé à deux sauvegardes concordantes.
SHA-256 : `1b1d99f58a81f1477ffdfc91e983f4e4c1b6b66d7f39dac823622b9ced5dd9ab`.
Les trois sources candidates sont également copiées et empreintées dans le
répertoire d'evidence. Aucun fichier source en place n'a été remplacé.

En cas de contrôle critique en échec après activation : arrêter uniquement le
nouveau processus, préserver le build candidat, remettre le build P101 sauvegardé
à l'emplacement servi, restaurer cet unique fichier d'assemblage P101 et relancer
la commande d'origine avec toutes ses options. Les nouveaux modules RBAC peuvent
rester sur disque : ils ne sont pas importés par l'ancien assemblage.

**Ne pas restaurer l'assemblage depuis HEAD**, qui précède les ajouts P101.
Aucun reset, suppression globale, restauration de base ou retrait de permission.
Vérifier de nouveau health, readiness, assets, invitations et routes P101 avant
de déclarer le retour arrière réussi.

Risques : interruption temporaire de 4443, requête en cours interrompue et
reconnexion éventuellement nécessaire après chargement du nouveau frontend.
Les gardes SQL/TLS/SMTP restent strictes ; aucun assouplissement n'est prévu
si elles refusent la relance.

## Recette prévue après activation

Avec un administrateur DEV existant disposant de `memberships:manage` :

1. Utilisateurs → collaborateur → Détail des accès ; contrôler identité interne,
   rôle, états, grants attribués/effectifs et périmètre entreprise entière.
2. Vérifier les 50 actions dans les 16 groupes, sans confondre accès général et
   ressource précise. Aucun formulaire de changement de droits ne doit exister.
3. Comparer les quatre états aux permissions réelles : P101 doit rester FORBIDDEN
   si ses grants manquent ; rapports/notifications UNAVAILABLE ; les invitations
   activées peuvent présenter PRECONDITION_REQUIRED sans effectuer d'envoi.
   Ne pas ajouter de grant pour obtenir un état particulier.
4. Vérifier changements de collaborateur/entreprise, fermeture du panneau,
   pagination et déconnexion. Si les comptes disponibles ne permettent pas un
   cas, consigner la limite sans créer de compte ou modifier les accès.
5. Vérifier affichage desktop/mobile, défilement clavier, captions, états de
   chargement, motifs et absence de données résiduelles.
6. Vérifier la non-régression P101 et des invitations en consultation uniquement.

Publication, nouveau GET en DEV et recette visuelle : **non exécutés à ce stade**.
Les tests précédents restent documentés dans RBAC-04.1 ; aucune campagne
supplémentaire inutile n'a été lancée. La prochaine étape requiert la confirmation
explicite de phase C avant toute publication ou recharge.
