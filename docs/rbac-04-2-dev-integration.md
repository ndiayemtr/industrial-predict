# RBAC-04.2 / DEV-INTEGRATION — 1 decembre 2026

## Etat actuel DEV — cloture du 2 decembre 2026

Le profil Angular professionnel `local-auth` est publie dans l'application DEV
existante sur `https://127.0.0.1:4443`. RBAC-04.2 est active dans AUTH-MVP avec
`--permissions-storage --permissions-management`, en conservant les options
RBAC-03 `--companies-update --invitations-storage --invitations-enabled`.
La revision PostgreSQL DEV est `rbac_042_permissions` ; le writer transactionnel
et ses ACL ont ete installes lors de l'activation explicitement autorisee.
Ce constat documente l'activation passee et n'autorise aucune nouvelle operation.

La recette visuelle Angular a ete validee humainement dans le parcours existant
Utilisateurs → Collaborateur → Detail des acces → Modifier les permissions.
L'administrateur utilisateur 1, entreprise 2, conserve ses cinq droits precedents
et le seul ajout administratif autorise `permissions:manage`.

La cloture a relu PostgreSQL dans une transaction REPEATABLE READ READ ONLY :
le collaborateur 2, entreprise 2, role reader, est revenu a zero permission apres
le cycle `assets:read` attribuee puis retiree. Les deux audits portent les versions
0 → 1 puis 1 → 2. L'attribution a revoque deux sessions, avec les memes horodatages
que l'audit ; le retrait en a revoque zero. Aucune session de ce collaborateur
n'est restee non revoquee au controle. L'ensemble des permissions attribuees est
identique au releve anterieur a la recette.

Le motif d'attribution parle de consultation des entreprises alors que le delta
est `assets:read` ; cette incoherence de libelle est conservee dans l'audit
historique. Le motif de retrait designe correctement `assets:read`. Les extraits
SQL, justifications completes, sauvegardes et manifestes operationnels prives
restent hors Git ; aucune preuve historique n'a ete reecrite.

Le GET `/api/v1/professional/users/1/permissions` avec l'administrateur 1 est
legitimement refuse pour auto-modification (`PERMISSION_ADMINISTRATION_FORBIDDEN`).
Il ne doit pas etre confondu avec le GET visant le collaborateur 2.
Les 26 tests backend cibles du diagnostic ont reussi, notamment 1 → 2,
l'auto-modification et les refus inter-entreprises. Les validations Angular
anterieures sont conservees ; aucune suite globale ni qualification exhaustive
de concurrence PostgreSQL n'est revendiquee par cette cloture.

Les rapports PG-QUALIFICATION et leur runner restent des outils d'admission
explicite pour une campagne synthetique isolee. Ils ne sont pas un outil de
maintenance DEV et ne doivent pas etre rediriges vers DEV. Leur preparation
historique ne prouve pas l'execution de tous leurs scenarios SQL. Aucun nouveau
environnement ni nettoyage d'anciennes ressources n'est necessaire a la cloture.

## Rapport historique de preparation — 1 decembre 2026

Les sections suivantes conservent les constats et commandes de preparation,
avant publication et activation. Leurs mentions « routes desactivees », « reste a
faire », HEAD et PID designent cette etape passee, pas l'etat DEV actuel.

## Integration Angular

Preparation terminee, avant publication. Branche `feature/rbac-04-2-permissions`,
HEAD `0da85b43c50c7922ed71ad37d39f9878b0b891c9` inchange.

Le parcours professionnel existant reste Utilisateurs → Collaborateur → Detail
des acces. La consultation charge les donnees backend reelles, sans fixture dans
l'application. L'editeur harmonise RBAC-04.2 reste monte uniquement apres une
reponse de gestion valide et explicitement autorisee par le serveur.

Pendant sa lecture, le panneau annonce la verification de disponibilite. Sur
refus, endpoint desactive ou service indisponible, il affiche exactement
« Modification des permissions non disponible », avec une explication et maintien
de la consultation. Aucun formulaire d'edition, bouton d'enregistrement ou faux
succes n'est monte dans cet etat. Aucun PATCH ne part de ce parcours indisponible.
Un echec de gestion ne masque pas les permissions ni les capacites de consultation.

Quatre fichiers Angular modifies dans cette intervention :

- `frontend/src/app/features/auth/components/company-user-access/company-user-access.component.ts`
- `frontend/src/app/features/auth/components/company-user-access/company-user-access.component.html`
- `frontend/src/app/features/auth/company-user-permissions.spec.ts`
- `frontend/src/app/features/auth/company-user-access.spec.ts`

L'editeur, son transport, les validateurs d'autorite, ETag, plafonds, delegation,
controle entreprise et rejet des reponses obsoletes sont conserves. Aucune entree
ni configuration de previsualisation independante n'est utilisee ou reconstruite.

## Compilation du profil professionnel

Commande executee depuis `frontend` :

```powershell
npx ng build --configuration=local-auth --output-path=dist/industrial-predict-ui-local-auth-rbac-04-2-candidate-20261201
```

Succes, code 0. Taille initiale 676,75 kB ; transfert estime 172,71 kB.
Le candidat utilise `main.ts` et le remplacement `auth-deployment.local.ts` du
profil existant. Marqueur `local-auth`, origine `https://127.0.0.1:4443`, assets
locaux verifies, aucune source map, aucun composant `app-rbac042-preview` dans les
bundles. Presence du panneau, de l'editeur, du catalogue et de P101 verifiee.

## Consultation d'un collaborateur

Les tests utilisent le transport professionnel reel avec reponses HTTP simulees,
y compris le parcours Utilisateurs → Collaborateur → Detail des acces, les
identites, permissions, changements d'entreprise, fermeture et erreurs.

Sur DEV existant, GET `/api/v1/professional/users/1/access` retourne **401** sans
session. Cela prouve la protection de la route, pas la consultation reussie d'un
collaborateur reel. Aucune session DEV authentifiee exploitable n'a ete trouvee
par les surfaces navigateur connectees ; aucun secret de session n'a ete extrait,
aucun compte ou permission n'a ete cree. Ce controle authentifie reste a faire
avec un compte existant. Le candidat non publie ne peut pas encore etre valide
visuellement dans l'application DEV servie.

## Maintien des 50 actions et 16 groupes

Le test existant `company-user-access.spec.ts` ouvre les 16 groupes et verifie
50 fiches d'action, les compteurs et les quatre etats, avec la fixture de contrat
existante. Les groupes restent derives des capacites retournees par le serveur.
Aucun catalogue local de substitution n'est ajoute. Le nombre reel dans une
session DEV n'a pas ete relu faute de session authentifiee.

## Edition indisponible et absence de PATCH

Tests renforces pour GET de gestion **403 / 404 / 503** : statut de chargement,
message explicite, absence de composant editeur, de formulaire et d'appel au
service de PATCH. Les assertions du parcours consultation interdisent aussi PATCH.
Les tests RBAC-04.2 d'edition autorisee, ETag, conflits et doubles soumissions
restent reussis avec backend simule ; aucune ecriture reelle.

Sur le runtime existant : GET `/api/v1/professional/users/1/permissions` = **404**.
Les commandes des processus venv **24516** et Python **22052** n'ont ni
`--permissions-storage` ni `--permissions-management`. Elles conservent les trois
options RBAC-03 `--companies-update --invitations-storage --invitations-enabled`.
Pas de redemarrage, signal ou changement d'options. Aucun PATCH de verification
n'a ete envoye au runtime.

## Invitations

Suite `company-invitations.spec.ts` reussie ; tests de liste utilisateurs reussis.
Runtime : GET `/api/v1/auth/invitations/readiness` = **200**, identityAvailable et
registrationAvailable = true ; page `/invitation` = **200**, index publie inchange.
Aucun envoi, acceptation, creation ou revocation d'invitation reelle effectue.

## P101

Suites ciblees analyse, transport API, routes predictions et navigation depuis
un equipement reussies. Runtime : page `/predictions` = **200**, historique
`/api/v1/equipments/1/predictions` = **401** sans session. Aucun calcul, POST
metier, resultat fictif ou octroi de droit P101 effectue. Le parcours P101
responsif/authentifie n'est pas presente comme revalide visuellement.

## Resultats des tests cibles

**322 tests reussis, 8 fichiers, zero echec**. Aucune campagne Angular globale.

```powershell
npx ng test --watch=false --include=src/app/features/auth/company-user-access.spec.ts --include=src/app/features/auth/company-user-permissions.spec.ts --include=src/app/features/auth/company-users.spec.ts --include=src/app/features/auth/company-invitations.spec.ts --include=src/app/features/predictions/components/p101-analysis/p101-analysis.component.spec.ts --include=src/app/features/predictions/data-access/predictions-api.service.spec.ts --include=src/app/features/predictions/predictions.routes.spec.ts --include=src/app/features/equipments/pages/equipment-detail/equipment-predictions-navigation.spec.ts
```

Tous les GET runtime ont utilise HTTPS avec la CA DEV existante, verification TLS
active. Health = **200 healthy / professional-local**, local readiness = **200
ready / local-auth**. Les pages Utilisateurs, Invitation et Predictions servent
l'index existant d'empreinte
`1f854b524eb647ebcdaf3cb02168a3ed18839f3ca245dd2aaf969db3c4cbb9d3`.

## Candidat et empreintes

Repertoire a publier, **70 fichiers** :
`D:/projets/industrial-predict/frontend/dist/industrial-predict-ui-local-auth-rbac-04-2-candidate-20261201/browser`.

- SHA-256 du manifeste canonique chemin/taille/SHA-256 :
  `04bba89326321a64261ee15a7b81b8e90f13b0b497c5a1f1c01e411941490d99`.
- SHA-256 index candidat :
  `0a1fd270006718c0511463650a99d72e7ba575f32504af816f88c79e512f96ac`.
- Archive `frontend/dist/rbac-04-2-dev-integration-20261201/candidate-local-auth.zip`,
  428490 octets, SHA-256 :
  `3df90f14dbcbd4dc515293b424164df2ac1b63a8f75c36f100647b533879f861`.

Le manifeste canonique est le SHA-256 du JSON compact des entrees triees par
chemin, cles triees, separateurs virgule/deux-points, UTF-8. Il est distinct de
l'empreinte des octets du ZIP. Manifeste complet et preuves conserves dans
`frontend/dist/rbac-04-2-dev-integration-20261201/`, ignore par Git.

## Sauvegarde du build publie

Copie effectuee et verifiee des **70 fichiers** du build actif vers
`frontend/dist/rbac-04-2-dev-integration-20261201/published-backup/browser`.
Le manifeste de la copie est identique a celui du publie avant/apres preparation :
`563450bc52682731cb80f36e1f54e026c1dbf74158e4b26cbbc526c6871a33ec`.
La source `frontend/dist/industrial-predict-ui-local-auth/browser` n'a pas ete
modifiee. Les sauvegardes anterieures restent conservees.

## Procedure de publication — non executee

Publication uniquement apres autorisation explicite du candidat et de son empreinte.
Cette livraison frontend ne necessite pas de recharger les sources backend : le
runtime existant sert l'index par FileResponse et les assets par StaticFiles.
Aucun redemarrage AUTH-MVP n'est inclus dans cette procedure.

1. Depuis la racine, executer le controle en lecture seule :
   `python frontend/dist/rbac-04-2-dev-integration-20261201/verify_prepared.py`.
   Il exige le candidat, ses sources, le ZIP, la sauvegarde et le publie sans
   derive. Revérifier aussi la commande des processus, les readiness HTTPS et
   l'absence des deux options RBAC-04.2. En cas de derive, arreter et re-preparer.
2. Confirmer que les seuls chemins communs avec contenu different sont
   `index.html`. Le candidat ajoute actuellement 42 assets a noms distincts ;
   les 42 anciens assets propres au build precedent restent necessaires pour
   les onglets deja ouverts. Aucun fichier existant ne doit etre ecrase avec
   un contenu different pendant le transfert des assets.
3. Apres autorisation, copier les nouveaux assets dans le repertoire publie,
   sans supprimer les anciens et sans toucher a l'index. Verifier chaque fichier
   candidat hors index contre `candidate-manifest.json`.
4. Preparer une copie temporaire de l'index candidat sur le meme volume, verifier
   son empreinte, puis remplacer `index.html` par renommage atomique. Si Windows
   refuse l'operation (fichier ouvert), arreter ; aucun ecrasement partiel ni
   redemarrage automatique. La copie de fichiers preparatoire seule ne suffit
   pas a declarer la publication terminee.
5. Verifier par HTTPS l'index candidat et les 70 fichiers du manifeste, les
   pages Connexion, Utilisateurs, Invitation et Predictions, health/readiness,
   GET de gestion toujours 404. Les anciens assets conserves sont attendus :
   le repertoire servi contient alors un sur-ensemble des fichiers candidats.
6. Dans une session administrateur existante, verifier un collaborateur reel,
   ses 50 actions/16 groupes selon le catalogue, le message indisponible,
   l'absence de formulaire et de PATCH dans Reseau, puis invitations et P101
   en consultation. Ne creer ni invitation, analyse ou permission pour la recette.

## Procedure de retour arriere — non executee

Si un controle critique echoue apres une publication autorisee :

1. Preserver les preuves et le candidat. Verifier les 70 fichiers de sauvegarde
   contre `published-before.json` et la presence des anciens assets toujours
   conserves dans le repertoire servi. Ne pas restaurer de source depuis HEAD.
2. Remettre une copie de l'ancien index (empreinte `1f854b52...cbb9d3` ci-dessus)
   par fichier temporaire et renommage atomique sur le meme volume. Aucun
   changement de profil, backend, ACL ou base de donnees. Pas de redemarrage.
3. Verifier par HTTPS l'ancien index, les 70 fichiers d'origine et les
   health/readiness, pages et consultations protegees. Faire recharger les onglets.
   Les assets candidats peuvent rester sans etre references ; leur nettoyage
   est hors de cette operation. L'integralite du build precedent est aussi
   disponible dans la sauvegarde si une restauration ulterieure est necessaire.

## Autorisations et controles restants

- La publication DEV et toute bascule de retour arriere necessitent une
  autorisation explicite. Aucune n'a ete executee pendant cette preparation.
- Une session authentifiee existante est necessaire pour terminer le controle
  d'un collaborateur reel et la recette visuelle DEV apres publication.
- Activation reelle de RBAC-04.2 : qualification backend/PostgreSQL distincte et
  autorisation separee. Aucun changement d'options de runtime n'est prepare ici.
- Aucune migration PostgreSQL, modification d'ACL, octroi/retrait, connexion SQL
  directe, redemarrage AUTH-MVP, nouveau runtime, commit ou push.

## Etat Git et preservation

47 fichiers non commites presents au demarrage ont ete empreintes. Seuls les
quatre fichiers Angular listes dans ce rapport ont change pendant cette
intervention ; les **43 autres sont identiques**, y compris les preparations
backend/infra RBAC-04.2 et l'editeur harmonise. Ce rapport est un nouveau fichier.
Index Git non modifie, HEAD inchange, aucun commit/push. `git diff --check` reussi.
Les builds, sauvegardes, manifestes et preuves restent ignores sous `frontend/dist`.
