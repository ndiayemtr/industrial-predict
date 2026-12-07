# USER-IDENTITY-01 — Harmonisation des identités utilisateurs

Livraison DEV du 7 décembre 2026, branche `codex/r102-3-b`, sans commit, merge ou
push. L'utilisateur confirme préalablement que le libellé du responsable et de
l'historique de #4 est correct dans R102.3-B-IDENTITY. Cette mission généralise
la présentation aux occurrences métier réellement trouvées, sans nouveau modèle
utilisateur, migration, permission ou annuaire global.

## Inventaire et corrections par contexte

| Module/écran | Occurrences trouvées et traitement |
| --- | --- |
| Utilisateurs/collaborateurs | Cellule « Utilisateur nºX » et libellé accessible du bouton de détail remplacés par le libellé autorisé de la ligne. |
| Détail des accès | En-tête technique remplacé par le libellé de la réponse bornée à la cible et à l'entreprise. |
| Éditeur RBAC-04.2 | Contexte du collaborateur affiche ce même libellé, transmis par son parent autorisé ; aucun changement de contrat ou de writer des permissions. |
| Mes accès | Présentation du profil personnel avec le mécanisme partagé ; e-mail via le champ displayName existant. |
| Connexion professionnelle | Identité connectée avec le même mécanisme, sans modifier le parcours de connexion. |
| Administration plateforme | Liste des administrateurs, libellés accessibles, titre des permissions et confirmation utilisent le libellé de l'administrateur sélectionné. |
| R102.2 | « Auteur #X » remplacé par le libellé courant de l'auteur dans le détail. |
| Suivi R102.3-B | Responsable et acteurs réutilisent la présentation partagée ; résolution, IDs et règles de confidentialité conservés. |
| Invitations | Destinataires déjà affichés par leur e-mail et déjà limités au contexte entreprise ; aucune occurrence d'acteur technique à remplacer. Aucun changement. |
| Audit | Pas d'écran trouvé exposant un acteur sous forme technique ; les IDs d'événements d'audit restent des références de traçabilité, pas des identités utilisateur. Aucun changement des événements. |
| Maintenance, autres prédictions, notifications, Shell/composants partagés | Pas d'autre affichage d'ID d'utilisateur métier identifié par la recherche ciblée. Le header affiche une entreprise, pas un ID d'utilisateur. |

La recherche porte sur les templates et présentations Angular : Utilisateur nº/n°,
User #, Auteur #, Responsable/Acteur, userId/user_id et variantes d'affectation.
Les occurrences de routage, track, ARIA d'état, formulaires, contrats et fixtures
ne sont pas assimilées à des libellés métier.

## Mécanisme backend partagé et confidentialité

`backend/app/services/user_identity.py` factorise le helper validé dans R102 :
normalisation, prénom+nom si tous deux disponibles, puis nom complet, puis e-mail.
Le modèle actuel ne stocke aucun nom : seul l'e-mail local existant est réellement
résolu. Aucun nom ni e-mail n'est déduit d'un sujet externe ou d'une invitation.
Les valeurs vides ou invalides ne produisent pas d'identité inventée.

Le module ne crée aucun endpoint et ne décide pas des permissions. Chaque appel
intervient après l'autorisation propre au contexte :

- **Suivi et auteur R102** : IDs des participants/auteurs des lignes autorisées,
  appartenances et comptes actifs dans l'entreprise de l'équipement. Une personne
  extérieure ou ayant quitté ce périmètre garde son fallback technique.
- **Collaborateurs et détail des accès** : permission existante memberships:manage,
  cible/page de l'entreprise déjà vérifiée. Comme ces écrans permettent légitimement
  d'inspecter les comptes et appartenances inactifs, leurs libellés restent consultables
  dans ce contexte administratif. Cette règle ne s'applique pas aux lectures R102.
- **Plateforme** : après validation des capacités, de la session plateforme et des
  entreprises déléguées, uniquement les administrateurs de la page de l'entreprise
  autorisée (`role=company_admin`). Le libellé du détail et de sa confirmation provient
  de cette page ; aucune consultation de données industrielles n'est ajoutée.
- **Profil personnel** : uniquement l'ID issu du caller vérifié. La lecture d'e-mail
  est activée lors de l'installation du runtime local dont le stockage de credentials
  a déjà été qualifié. Le runtime Google/B2B générique conserve son comportement
  sans dépendre d'une table locale absente de son contrat.

Les requêtes ne sélectionnent que l'ID et l'e-mail nécessaires, jamais password_hash,
credential_id ou subject. Elles sont groupées par page/jeu d'auteurs/participants :
aucune requête par ligne ou événement. Le détail d'accès ajoute une résolution
bornée à une cible ; le profil ajoute une lecture de sa propre adresse.
Pas de cache global d'identités, nouveau droit ou modification des règles de délégation.

Les noms/e-mails sont des **informations d'affichage actuelles**. Les IDs historiques
d'auteur/acteur restent inchangés, et les instantanés R102.2 ne reçoivent aucun
nouveau champ persistant. Les événements d'audit ne sont pas modifiés.

## Évolution des contrats

| Réponse | Évolution |
| --- | --- |
| Profil professionnel /auth/me | Champ displayName existant renseigné par l'e-mail personnel autorisé dans le runtime local ; aucune nouvelle clé. |
| Page des collaborateurs | Champ facultatif displayName dans chaque ligne résolue. |
| Détail des accès d'un collaborateur | Champ facultatif displayName pour la cible résolue. |
| Page des administrateurs plateforme | Champ facultatif displayName dans chaque ligne autorisée. |
| Enregistrement, détail et historique R102.2 | Champ facultatif author_label hors de snapshot, résolu pour les auteurs autorisés ; groupé pour une page. |
| Suivi R102.3-B | Contrat identities conservé, sans nouvelle clé ni modification des événements. |
| Permission PATCH, audit, invitations, profil plateforme | Aucun changement de contrat. |

Les champs facultatifs sont omis si le libellé manque ; le client accepte les
anciennes formes et les formes enrichies, sans accepter d'autres propriétés.
Les nouveaux validateurs restent bornés à 254 points de code, refusent caractères
de contrôle, espaces aux extrémités et chaînes vides. Les IDs, entreprise, scope,
versions et permissions continuent d'être vérifiés comme auparavant.

## Présentation Angular et styles

`shared/identity/user-identity.ts` et `UserIdentityPipe` centralisent la présentation :
libellé autorisé disponible, sinon `Utilisateur nºX`. Le helper de validation
`identityKeys` accepte exactement les clés historiques ou ces mêmes clés plus le
seul libellé facultatif ; il **ne modifie pas** la liste reçue de clés attendues.
Le profil connecté n'est pas utilisé pour résoudre un autre utilisateur.

Le rendu utilise les composants existants, les icônes déjà présentes et des spans
locaux `identity-label` avec largeur bornée et `overflow-wrap:anywhere`. Aucun
changement CSS global, nouvelle bibliothèque, refonte de tableau, formulaire,
Shell ou mécanisme d'autorisation. Les noms/e-mails sont interpolés comme texte.

Restent volontairement techniques : IDs internes des utilisateurs (relations,
URLs, sélection, versions et audit), IDs d'équipements/capteurs/mesures/recommandations,
entreprises, identifiants d'événements et fallbacks lorsque l'identité n'est pas
accessible. Les fixtures et contrats ne sont pas réécrits comme des données métier.

## Fichiers de cette mission

Backend :

- `backend/app/services/user_identity.py` (créé)
- `backend/app/services/r102_tracking.py`
- `backend/app/services/r102_history.py`
- `backend/app/schemas/r102_record.py`
- `backend/app/api/routes/company_users.py`
- `backend/app/services/professional_capabilities.py`
- `backend/app/services/platform_admin.py`
- `backend/app/b2b_runtime.py`
- `backend/app/api/routes/local_auth.py`

Angular partagé et contrats :

- `frontend/src/app/shared/identity/user-identity.ts` (créé)
- `frontend/src/app/shared/identity/user-identity.pipe.ts` (créé)
- `frontend/src/app/shared/identity/user-identity.spec.ts` (créé)
- `frontend/src/app/features/auth/company-users.model.ts`
- `frontend/src/app/features/auth/company-user-access.model.ts`
- `frontend/src/app/features/auth/professional-auth.model.ts`
- `frontend/src/app/features/platform/platform.model.ts`
- `frontend/src/app/features/predictions/models/r102-history.model.ts`

Écrans, fichiers .ts/.html/.scss de chaque composant :

- `features/auth/pages/company-users/company-users.component`
- `features/auth/components/company-user-access/company-user-access.component`
- `features/auth/components/company-user-permissions-editor/company-user-permissions-editor.component`
- `features/auth/pages/professional-login/professional-login.component`
- `features/auth/pages/my-access/my-access.component`
- `features/platform/platform-admin.component.ts` et `.html`, style local `platform.component.scss`
- `features/predictions/components/p101-analysis/r102-history.component.ts` et `.html`,
  style local existant `p101-analysis.component.scss`
- `features/predictions/components/p101-analysis/r102-tracking.component.ts` : helper partagé uniquement.

Ces chemins d'écrans sont relatifs à `frontend/src/app/`. Les tests de fixtures et
attentes sont adaptés dans `tests/core/test_company_users.py`,
`tests/core/test_company_user_access.py`, `tests/p101_integration/test_r102_history.py`,
`frontend/src/app/features/auth/company-users.spec.ts`, `company-user-access.spec.ts`,
`professional-access.spec.ts` et `features/predictions/components/p101-analysis/r102-history.component.spec.ts`.
Nouveaux tests backend : `tests/core/test_user_identity.py`. Documentation : le
présent rapport et la note de suivi dans `docs/r102-3-b-decisions.md`.

## Tests ciblés exécutés

**Backend : 205 cas distincts réussis.** Les suites des utilisateurs, accès,
plateforme, profil, historique R102, suivi/identités et décisions sont exécutées.
Premier passage : 196 réussites et six échecs de fixtures d'accès non encore
adaptées à la nouvelle lecture bornée. Après adaptation de la table locale de
fixture et du double SQL, les 15 tests de ce fichier plus deux nouveaux tests de
politiques contextuelles passent (17/17). Un nouveau test d'auteur R102 passe
également après correction de son import de test manquant. Les suites déjà
réussies ne sont pas relancées globalement.

Les contrôles portent sur l'e-mail, la priorité du nom quand fourni, la normalisation,
le fallback, les acteurs distincts, la conservation des instantanés, les refus de
périmètre et permissions, la distinction membre actif/administration d'un membre
inactif, le filtre administrateur plateforme, les projections groupées et l'absence
de champs sensibles. Les SQL unitaires en SQLite mémoire sont distincts des treize
anciens tests d'intégration SQLite hors périmètre, non relancés.

**Angular : 234 tests dans la validation finale** : 233 tests sur les onze suites
des modèles/présentation partagés, utilisateurs, accès, éditeur RBAC, local-auth,
Mes accès, plateforme, sessions plateforme et historique/suivi R102 ; plus le cas
de rendu de l'identité dans la connexion professionnelle (1/1, 18 autres cas de
ce fichier non sélectionnés lors de ce passage ciblé).

Le premier passage plus large avait aussi révélé **12 attentes anciennes de
routage/liens de `professional-connection.spec.ts`** (page de préparation,
redirections, absence de lien, liste de routes ne tenant pas compte d'ADMIN).
Les routes et liens concernés ne sont pas modifiés par cette mission et sont déjà
présents dans HEAD. Ils ne sont ni corrigés ni comptés comme réussis ; seul son
cas pertinent de rendu d'identité est requalifié. Les six attentes de libellés
techniques affectées par l'harmonisation sont adaptées dans les suites concernées.
Cette limitation de la suite ancienne reste explicitement ouverte.

Qualification PostgreSQL DEV **strictement READ ONLY** : page des trois membres
de l'entreprise 2, détail d'accès de l'utilisateur 1, projection des administrateurs
de cette entreprise et auteurs de #1/#4. Les vrais JSON de ces projections sont
soumis aux vrais parseurs TypeScript, sans identité réelle dans le rapport : tous
sont acceptés avec leurs libellés. Le compte plateforme 4 sans appartenance n'est
pas résolu dans le contexte industriel ; le filtre plateforme ne retourne que
l'administrateur 1. Aucun token ni session n'est créé pour ces contrôles, qui ne
constituent pas une recette HTTP authentifiée.

## Build, activation et préservation

Un seul build réussi :
`npm run build -- --configuration=local-auth --output-path=dist/user-identity-candidate`.
Publication dans le répertoire Angular DEV existant, assets avant remplacement
atomique de l'index. Les **75 fichiers** du candidat sont relus en HTTPS avec
comparaison SHA-256 et contrôle des types CSS/JavaScript.

**Bundle publié : `main-LHQFLWZG.js`.** Le CSS global reste `styles-SV2OJJ45.css`.
Le backend unique précédent 29560 est remplacé par **PID 22492** (lanceur 2948),
en réutilisant le même lanceur du second cas P101 et les mêmes paramètres.
`/health`, `/api/v1/auth/local/readiness`, `/api/v1/platform/readiness`, `/connexion`,
`/administration/connexion` et `/predictions` répondent **200** ; les GET de suivi
#1/#4 sans session restent à **401**. Journal stderr vide au contrôle final.

Les empreintes de toutes les données protégées avant/après sont identiques :
mesures, instantanés, suivis, événements, entreprises, appartenances, permissions,
versions et audit plateforme. **#1 reste REJECTED, version 2, responsable 1, deux
événements ; #4 ACTION_REQUIRED, version 1, responsable 1, un événement.**
Les fichiers de configuration, le manifeste P101, son lanceur et TLS ont également
les mêmes empreintes. Aucune écriture PostgreSQL, migration ou nouvelle infrastructure.

## Retour arrière et preuves

Copie du build précédent sous
`D:/integration/industrial-predict/development/user-identity-20261207T153102Z/previous-browser`.
Sources du backend R102.3-B-IDENTITY précédant l'harmonisation globale et lanceur
`serve-rollback.py` conservés dans le même répertoire privé protégé. Les factories
de retour arrière et courante sont préparées sans listener avant la bascule.
La copie restaure le comportement précédent des deux fichiers d'identité R102 et
conserve les gardes de contrat, sans affaiblissement ni écriture SQL.

Retour applicatif possible : vérifier/arrêter uniquement le backend courant,
lancer `serve-rollback.py` avec le Python existant, republier le build précédent
et vérifier health/readiness/HTTPS. Aucun retour SQL ni changement du manifeste
nécessaire ; procédure non exécutée. Les preuves et harnais assainis restent sous
`frontend/dist/user-identity-activation/`, ignorés par Git. Aucun build, sauvegarde,
secret, clé privée ou donnée personnelle résolue n'est ajouté aux fichiers de livraison.

## Recette humaine et limites

Recharger complètement la page (Ctrl+F5) et vérifier dans Réseau le chargement de
**main-LHQFLWZG.js** ; un onglet conservant un ancien validateur strict peut refuser
les nouveaux champs facultatifs.

Écrans à vérifier : connexion professionnelle déjà authentifiée, Mes accès,
Utilisateurs, détail des accès d'au moins deux collaborateurs, contexte de l'éditeur
RBAC (sans mutation), liste/détail/confirmation de plateforme (sans appliquer de
changement), auteurs et suivis #1/#4 dans Prédictions. Vérifier e-mails distincts,
fallback si indisponible, textes longs, petits écrans et focus clavier. Ne pas
effectuer de nouvelle décision ou modifier des permissions pour cette recette.

Le modèle n'offrant toujours aucun nom, les e-mails sont les libellés réels actuels.
Les identités locales absentes et les comptes hors périmètre conservent leur ID
de secours. La plateforme réutilise le libellé de la page d'administrateurs autorisée ;
un détail sans cette information conserve aussi le fallback. Pas de prétention
de validation visuelle ou HTTP authentifiée ; aucun Computer Use. Les limitations
historiques Schannel et de restauration effective ne sont pas requalifiées ici.
Mission arrêtée après publication ; attente de la recette humaine.

## Recette humaine complète et règle transversale

L'utilisateur valide **9 contrôles sur 9** : Utilisateurs, détail des accès,
éditeur RBAC, Mes accès, connexion professionnelle, administration plateforme,
recommandations #1 et #4, console Chrome sans nouvelle erreur. Ces validations
humaines succèdent aux contrôles techniques décrits ci-dessus ; aucun nouveau
parcours authentifié ou visuel n'est effectué par l'agent pour la consolidation.

R102.3-B-IDENTITY est également confirmé : l'ancien incident de chargement a été
résolu par actualisation du navigateur, sans correctif de code supplémentaire.
Le bundle validé reste main-LHQFLWZG.js, backend 22492. Les données et paramètres
DEV sont préservés, sans nouveau build, publication ou redémarrage.

Pour les futurs développements, la règle est transversale : nom complet disponible,
sinon e-mail autorisé, puis fallback technique uniquement en dernier recours.
Réutiliser les mécanismes partagés backend/Angular en respectant l'autorisation
et les politiques propres au contexte ; ne pas créer de mécanisme spécifique
inutile. Cette règle est également consignée dans [project-status.md](project-status.md).

## Qualification finale des 12 attentes de routage

Avant tout commit, comparaison ciblée effectivement exécutée avec la référence
**97de87be30b4079c98b582ed95c60cb5ff036290**, antérieure à R102.3-B et aux identités.
Le même fichier `professional-connection.spec.ts`, les mêmes versions installées,
package-lock, configuration Angular et tsconfig sont utilisés. Seuls les douze
cas signalés sont sélectionnés, sans suite globale ni build candidat. La copie
de référence hors ligne dans dist réutilise les node_modules existants (jonction
nécessaire aux imports SCSS relatifs) ; aucun environnement DEV ou service créé.

**Résultat : douze échecs identiques sur la référence et douze sur l'état actuel.**
Les messages d'assertion/erreur et les emplacements dans le test sont les mêmes
après normalisation du seul attribut de style Angular généré `_ngcontent-*`.
Ni résultat attendu, URL, assertion, fixture ou code fonctionnel n'est corrigé.

| Famille | Cas | Constat commun aux deux versions |
| --- | ---: | --- |
| Absence attendue de lien | 2 | Un lien existe déjà dans la page validée ; attentes à zéro lien lors de la préparation et après annulation. Assertions lignes 42 et 154. |
| Ancien montage de préparation | 9 | Ouverture explicite et redirections de `/`, `/dashboard`, `/companies`, `/equipments/new`, `/equipments/12/edit`, `/predictions?company_id=1`, `/connexion/extra`, `/unknown` : mêmes refus de correspondance de routes ou redirection attendue non obtenue. |
| Ancienne liste/configuration de routes | 1 | Identité de référence attendue pour les enfants de route non satisfaite dès HEAD ; assertion ligne 95. |

Conclusion : ces attentes et/ou leur montage de test sont **antérieurs** et ne
représentent plus le parcours AUTH/ADMIN actuellement validé. Leur remise à jour
reste ouverte ; les tests ne sont pas déclarés réussis. Aucun nouvel échec ou
nouvelle cause de régression n'apparaît dans cette comparaison ciblée, ce qui
permet la consolidation selon l'autorisation utilisateur. Ce résultat ne prétend
pas qualifier d'autres tests non sélectionnés.

Preuves ignorées par Git sous `frontend/dist/consolidation-r102-b/` : logs de la
référence et de l'état courant, sélection des cas et `routing-qualification.json`.
La compilation du harnais de test n'est ni un rebuild/publish du candidat DEV ni
un changement du bundle servi. Les réserves historiques (restauration, admission
simulée, concurrence HTTP authentifiée, Schannel, SQLite, manifeste unique et
chantiers reportés) restent conservées dans les rapports de projet.
