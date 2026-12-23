# ING-01.2-B — Gestion Angular des sources API

## Clôture officielle — 23 décembre 2026

**ING-01.2-B est clos sur son périmètre validé**, avec A, FIX-01 et FIX-02,
par Matar NDIAYE et son mentor ChatGPT les 22 et 23 décembre 2026.
[Décision et preuves complètes](ing-01-2-consolidation.md).
Source ING012 TEST ANGULAR créée/consultée, jeton renouvelé, 201/200/200/409,
mesure 43 entreprise 2/capteur 5, lot `9c88cbe5-5cf5-4501-bf68-9d077254acbf`,
42.125 °C suspect ; historique/reçu/mesure, révocation Angular puis 401 et
conservation validés. État humain final après ING012 FIX FINAL : 3 sources,
0 active, 3 révoquées. Aucune relecture SQL pendant la consolidation.
Les bilans et recettes d'attente ci-dessous sont historiques, sans nouvelle
recette à exécuter automatiquement. Pas de qualification exhaustive de profils,
responsive ou accessibilité ; toutes les réserves sont maintenues.

## État courant — validation humaine A/B et FIX-01

ING-01.2-A et ING-01.2-B ont été validés humainement sur les parcours réalisés
le 22 décembre 2026, selon la déclaration de Matar NDIAYE accompagnant FIX-01.
Source ING012 TEST ANGULAR, lot `9c88cbe5-5cf5-4501-bf68-9d077254acbf`, mesure
43 (entreprise 2/capteur 5, 42.125 °C suspect, synthetic_test/NOT_QUALIFIED),
201/200/200/409, renouvellement, navigation, révocation puis 401/admitted=0,
conservation du reçu et de la mesure : acquis déclarés, aucun jeton consigné.

La [livraison intégrée FIX-01](ing-01-2-fix-01-ui-traceability.md) remplace la
procédure initiale ci-dessous pour la prochaine recette. Elle ajoute notamment
le jeton masqué par défaut, une révélation de 10 secondes et une fermeture
définitive distincte, ainsi que la provenance des mesures en lecture seule.
Ne pas recréer automatiquement de source ou de mesure à partir de l'ancienne
procédure. Recette FIX-01 et consolidation finale toujours attendues.
Les sections suivantes conservent le bilan B avant sa validation humaine.

## Portée et validation

ING-01.2 backend a été déclaré validé humainement par Matar NDIAYE dans
l’instruction de cette mission. Cet acquis et le diff documentaire Q-MVP-04 sont
préservés. La consolidation est différée jusqu’à livraison et recette de cette
extension Angular, sur la même branche `codex/ing-01-2`, base `a28566a6`.
Aucun commit, merge ou push ; aucune recette navigateur par Codex.

La gestion des sources et l’historique des lots API sont fonctionnels. Import CSV
reste indisponible, annoncé dans ING-01.1 ; aucun connecteur industriel ajouté.
La présente livraison attend la recette visuelle/fonctionnelle de Matar NDIAYE.

## Menus et parcours livrés

Menu professionnel **Acquisition de données**, immédiatement après **Mesures**.
Route Angular différée `/data-acquisition?company_id=2`, admise aussi en accès
direct par FastAPI pour restauration après F5. Trois onglets :

- **Sources API** : liste paginée, recherche, compteurs, création et détail.
- **Historique des ingestions** : lots API, filtres, compteurs, reçus et lignes.
- **Import CSV — À venir** : désactivé, lié explicitement à ING-01.1.

Le sélecteur d’entreprise utilise les noms des appartenances autorisées ; le
contexte choisi est porté dans l’URL et conservé après rechargement. Sites,
équipements et capteurs sont sélectionnés par leurs noms avec chargement paginé
supplémentaire. Les capteurs inactifs sont identifiés et non sélectionnables.
Le serveur revalide chaque rattachement, statut et unité.

Création : nom, origine déclarée, mapping de références externes vers capteurs,
permissions techniques et limites bornées. L’unité provient du capteur. Mapping
et permissions sont immuables après création, sans parcours d’édition trompeur.
Le détail expose les noms des actifs, dates, état, version, limites et instructions
REST JSON, avec des exemples sans jeton réel.

Le jeton est généré à la création ou au renouvellement, affiché une seule fois
dans une zone dédiée, copiable et masquable. Aucun jeton historique n’est relu.
Il est effacé de l’état du composant après une minute, au changement d’onglet,
d’entreprise, à la déconnexion ou destruction du composant. Aucun localStorage,
sessionStorage, journal applicatif ou cache de réponse ne le conserve.
Le presse-papiers est utilisé uniquement à la demande explicite de l’utilisateur.

**Renouveler le jeton** et **Révoquer la source** ouvrent une confirmation
explicite avec nom de source, conséquence et bouton **Annuler**. La révocation
est définitive et conserve les mesures/reçus. Une version attendue empêche les
opérations sur une identité devenue obsolète ou deux rotations concurrentes.

L’historique filtre par source nommée, début UTC inclus, fin UTC exclue et statut
enregistré. Compteurs : lots, mesures admises et événements répétés, calculés sur
le périmètre filtré avant pagination. Seul COMPLETED existe en persistance ;
l’interface affiche **Terminé** et indique expressément l’absence de journal
durable des refus/échecs. Aucun faux lot rejeté n’est créé ou simulé.
Les reçus montrent origine déclarée, non-qualification industrielle, qualités,
mesures, répétitions et conservation minimale. Lignes affichées par pages de 20,
avec lien **Consulter la mesure** et contexte réel de l’entreprise et du capteur.

## Sécurité et architecture

Les endpoints techniques `/api/v1/ingestion/*` et leurs contrats ne changent pas.
Angular utilise sa session professionnelle via le transport Fetch dédié existant,
avec bearer local à la requête, X-Company-ID, cache no-store, credentials omit,
redirect error et transferCache false. Les erreurs sont dépouillées de leur corps
et de leurs diagnostics ; aucune réponse contenant un secret n’est mise en cache.
Les réponses tardives d’un ancien contexte sont écartées.

Politique humaine explicite, sans nouveau grant de compte :

| Opération | Autorité serveur obligatoire |
| --- | --- |
| Consultation, catalogue, reçus | companies:read + assets:read + measurements:read dans la même entreprise |
| Création, rotation, révocation | Les trois lectures + memberships:manage + permissions:manage, appartenance active company_admin |

Les droits de prédiction ne sont pas requis pour l’acquisition. Les gardes des
modules de consultation existants continuent à protéger leurs propres routes.
ADMIN plateforme ne reçoit aucune appartenance ou autorité industrielle implicite.
Le refus serveur ne dépend jamais de la visibilité d’un bouton.

Routes de gestion nouvelles :

| Méthode | Route sous /api/v1/ingestion-management |
| --- | --- |
| GET | /sources, /sources/{id} |
| POST | /sources |
| POST | /sources/{id}/rotate, /sources/{id}/revoke |
| GET | /batches, /batches/{id} |
| GET | /catalogue?kind=sites ou equipments ou sensors |

Origine HTTPS exacte, contexte entreprise unique et session actuelle obligatoires.
POST exige l’Origin exact et aucune query ; les doublons de paramètres sont refusés.
Les actions sensibles exigent `{ "expected_version": 1, "confirmed": true }`.
Création réutilise SourceCommand ; aucun auteur, condensat, rôle ou secret fourni
par Angular n’est accepté. Listes/détails ne sérialisent ni digest ni jeton.

Le service de gestion réutilise provision/change_credential avec un writer injecté,
sans dupliquer mapping, génération du secret ou règles de révocation. Les commandes
opérateur historiques conservent leur comportement. La session et les permissions
sont recontrôlées avant commit ; aucun secret n’est remis avant commit confirmé.

Migration additive **ing_0002_management**, après ing_0001_admission, dans le même
registre indépendant. Elle ajoute uniquement la fonction bornée
`ing012_manage_source_v1`, SECURITY DEFINER, search_path fixé, PUBLIC révoqué et
EXECUTE limité au rôle app existant. Cette fonction revalide session persistée,
expiration/révocation, compte/lien local, appartenance, grants, entreprise,
capteurs et version sous verrous. Le rôle applicatif n’obtient aucun droit direct
INSERT/UPDATE sur les sources et aucun accès aux commandes ou connexions opérateur.
Pas de migration AUTH/RBAC, nouveau rôle SQL, service ou infrastructure.

Activation séparée `ingestion_management=True` (ou serve --ingestion-management
avec --ingestion). Le backend ING-01.2 peut rester actif sans cette extension.
Sans opt-in les routes de gestion sont fermées ; avec opt-in le stockage et le
corps exact de la fonction doivent être qualifiés. READ_ONLY_WORKSPACE reste
effectif pour les écritures génériques de mesures.

## Styles, responsive et accessibilité

Nebular Button/Card, PageHeader, cartes KPI Dashboard, composants Loading/Error/
EmptyState, icônes locales et helpers UTC existants réutilisés. SCSS de composant
uniquement ; ajout d’une icône et d’une entrée de navigation, sans style global.
Espacements, actions primaires/secondaires, tableaux, badges, formulaires,
pagination, hover/focus/disabled suivent les tokens et la mixin existants.

Grilles adaptées aux petites largeurs, tables dans un conteneur défilant, libellés
associés, titres, états annoncés, onglets avec flèches/Début/Fin, confirmation
avec focus piégé, Échap/Annuler et retour de focus. Ces dispositions et tests
automatisés ne constituent ni recette visuelle ni qualification WCAG exhaustive.

## Fichiers principaux

| Zone | Fichiers concernés |
| --- | --- |
| Règles partagées | backend/app/services/ingestion.py : writer injecté optionnel, chemin opérateur initial conservé |
| Gestion serveur | backend/app/services/ingestion_management.py ; api/routes/ingestion_management.py |
| Activation | backend/app/ingestion_activation.py ; local_auth_runtime.py ; infra/development/auth_mvp.py |
| Migration | backend/ingestion_migrations/versions/ing_0002_management.py ; management_writer.sql ; infra/development/ingestion_migrate.py |
| Angular | frontend/src/app/features/ingestion/ : composant, template, SCSS, contrats/transport et routes différées |
| Intégration Angular | app.routes.ts, navigation.config.ts, navigation-item.model.ts, Sidebar, icône, garde et adaptateurs de session professionnels |
| Tests | tests/ingestion/test_management_postgres.py ; test_ingestion_assembly.py ; specs acquisition/transport, Sidebar/routes |
| Documentation | Présent rapport, bilan backend initial, roadmap, statut, matrice et bilan Q-MVP ; cadrage Q-MVP-04 inchangé |

## Preuves techniques

- **74 tests backend ciblés réussis**, puis **2 tests d’assemblage revérifiés**
  après le dernier ajustement d’activation/route SPA, sans cumul.
- **17 tests PostgreSQL isolés réussis** : 11 d’admission acquis revérifiés et
  six de gestion, dans le harnais de schéma jetable et séquences locales existant.
  Vraies sessions professionnelles persistées, fonction bornée et rôle applicatif.
- Création/rotation/révocation, ancien secret refusé, secret absent des lectures,
  confirmation/version, isolation, droits manquants, refus direct du writer sans
  grant, rollback avant commit, historique après révocation et deux gestionnaires
  concurrents ne pouvant renouveler la même version deux fois.
- **93 tests Angular ciblés réussis** : parcours, transport privé, confidentialité,
  contexte, gardes, navigation/routes et régressions de l’adaptateur professionnel.
- Migration et fonction qualifiées dans une transaction DEV intégralement annulée
  avant application ; aucune donnée de recette créée par ces contrôles.

Campagnes intermédiaires non cumulées : erreur de template puis types inconnus
dans les nouveaux tests corrigés ; jeton synthétique non canonique et attente de
compteur du menu corrigés ; harnais psycopg corrigé pour charger %ROWTYPE via SQL
compilé. Les premiers échecs ne sont pas masqués par les résultats finaux.
Avertissements TestClient/httpx et utcnow historiques conservés.

Le contrôle de publication initial a révélé une absence de session convertie
en 503 dans le nouveau contrôleur au lieu de 401. Le retour applicatif prévu
a restauré l’index et l’opt-in précédents, sans retrait de migration ni perte
de données. Conversion HTTP corrigée et cas sans session ajouté au test
d’assemblage, qui passe. Le retour de focus après retrait de l’attribut inert
a ensuite été précisé et couvert par le 93e test Angular. Deux builds locaux
ont été réalisés ; seul le candidat final est destiné à la livraison retenue.
Ces opérations ne constituent pas une répétition de restauration M12.

## État DEV observé après publication finale

Migration ing_0002_management appliquée et qualifiée ; activation de gestion
sur le lanceur HTTPS existant, sans nouveau service. FastAPI **PID 21608** ;
health, readiness locale et plateforme **200**. PostgreSQL : même conteneur,
même date de démarrage et mêmes montages, aucun redémarrage. ADMIN propre,
inchangé à `d87acb28b7f3df7e790213236fdd9033e3584f2a`.

- Entrée **main-CPEG5JAQ.js**, SHA-256
  `5c4ec0eb0f678b4ea126f3192b5494d6542af0141e7a8df2c90ec46c0f67f9bc`.
- Module différé **chunk-XIYGDHXO.js**, SHA-256
  `3eb37e40ec7cd7a94dbf895768a6222068167a8e03eb30727d821b0517ae733a`.
- Initial final 775,34 kB ; module Acquisition 50,50 kB, sans promesse de rendu
  ou levée de la réserve historique de performance.
- 95 ressources candidates copiées/vérifiées sur disque ; route Angular,
  entrée et module Acquisition vérifiés par HTTPS avec comparaison d’empreinte.
- /data-acquisition?company_id=2 **200** ; listes sources/lots/catalogue et
  rotation sans session **401** ; écriture générique **403** ; admission technique
  sans identité **401** ; readiness Google **503** attendu.

Le seul changement au lanceur hors dépôt existant
`D:/integration/industrial-predict/development/p101-second-case-20261207T132717Z/serve-second-case.py`
est l’opt-in `ingestion_management=True`, en conservant ingestion=True, TLS,
SMTP, profil et ADMIN. Index/lanceur précédents et preuves opérateur sont dans
frontend/dist/ing-01-2-b-activation, hors Git. Retour applicatif : restaurer cet
index et l’opt-in précédent, sans downgrade de migration ni suppression de preuves.

Aucune source, mesure ou nouveau jeton de recette n’a été créé automatiquement
dans DEV pendant cette publication. Les succès authentifiés de gestion sont
prouvés techniquement en PostgreSQL isolé ; leur observation dans Angular
appartient exclusivement à la recette humaine ci-dessous. Aucun Computer Use.

## Procédure de recette humaine — menus réels

1. Se connecter à https://127.0.0.1:4443/connexion avec le compte professionnel
   administrateur autorisé. Ouvrir **Acquisition de données**, près de **Mesures**,
   et sélectionner l’entreprise 2 par son nom. Vérifier les trois onglets et
   **Import CSV — À venir** désactivé ; F5 conserve le contexte entreprise.
2. Dans **Sources API**, rechercher une source existante, par exemple la source
   synthétique de la recette backend. Cliquer **Consulter** : noms réels des actifs,
   statut réel, mapping immuable, limites et instructions ; aucun jeton historique
   visible. Ne pas changer les données des recettes backend déjà validées.
3. Cliquer **Créer une source**, nommer par exemple « RECETTE UI ING-01.2-B » et
   garder **Synthétique (test)**. Reprendre les noms du site, de l’équipement et
   du capteur 5 indiqués dans le détail de la source préparée, unité °C ; renseigner
   la référence `temperature`, puis **Ajouter le capteur au mapping**. Vérifier
   les noms et l’unité. Cocher explicitement admission et lecture des reçus,
   contrôler les limites, puis **Créer la source et générer le jeton**.
4. Vérifier le succès, le détail et la zone **Jeton disponible une seule fois**.
   Utiliser **Copier le jeton** et le conserver dans un gestionnaire de secrets
   pour le client API. **Masquer le jeton**, changement d’onglet, F5, déconnexion
   ou expiration d’une minute le retirent de l’interface. Aucun jeton ne doit être
   transmis dans le rapport ou les captures.
5. Pour alimenter réellement l’historique avec cette nouvelle source synthétique,
   exécuter le client API existant ci-dessous dans un terminal privé et saisir son
   jeton à l’invite masquée. Ce client n’utilise aucun privilège opérateur :

   ```powershell
   Set-Location -LiteralPath 'D:\projets\industrial-predict'
   .\backend\.venv\Scripts\python.exe -B infra\development\ingestion_recipe.py --config D:\integration\industrial-predict\development\config.json --admit-synthetic-test
   ```

   Attendus : 201/200/200/409, même mesure pour le rejeu, aucune valeur écrasée.
   Relever batch_id et measurement_id, sans jeton. Cette commande admet une mesure
   synthétique suspect, et ne déclenche aucun calcul ML.
6. Dans **Historique des ingestions**, **Actualiser**, sélectionner la source
   par son nom, puis **Appliquer les filtres**. Vérifier période UTC, statut
   **Terminé**, compteurs, absence de faux refus, pagination et **Consulter le reçu**.
   Contrôler qualité **Suspecte**, provenance synthétique/non qualifiée, valeur
   42.125 et lien **Consulter la mesure**, avec le contexte de l’entreprise 2.
7. Revenir aux **Sources API**, **Consulter** la nouvelle source et cliquer
   **Renouveler le jeton**. Tester **Annuler**, puis **Confirmer le renouvellement**.
   Le nouveau jeton n’apparaît qu’une fois. Relire le reçu avec le client ci-dessous :
   ancien jeton → 401, nouveau jeton → 200.

   ```powershell
   $lotRecetteIng012B = Read-Host 'Identifiant du lot de la nouvelle source'
   .\backend\.venv\Scripts\python.exe -B infra\development\ingestion_recipe.py --config D:\integration\industrial-predict\development\config.json --receipt-id $lotRecetteIng012B
   ```

8. En dernier, **Révoquer la source**, tester **Annuler**, puis
   **Confirmer la révocation**. Statut **Révoquée**, actions sensibles retirées,
   dernier jeton → 401. L’historique Angular et la mesure restent consultables
   pour le compte professionnel autorisé, y compris après F5.
9. Avec les profils existants disponibles, vérifier la consultation sans gestion,
   le Lecteur sans permission (accès refusé), le refus d’une entreprise étrangère
   et la conservation de session. Ne créer aucun grant pour faire passer la recette.
   Vérifier clavier, focus, Échap, petites/grandes largeurs et états vides/erreur.

Rapporter les scénarios réellement observés, comptes/profils et largeurs, résultats
et réserves ; aucune recette humaine ne découle automatiquement des tests.

## Réserves conservées

Pas d’import CSV, connecteur ou nouvelle infrastructure ; pas de journal durable
des refus, édition de mapping, purge automatique ou correction d’historique.
Les noms des actifs sont ceux du référentiel actuel ; une référence devenue
indisponible est indiquée comme telle, sans inventer son identité historique.
Les validations de la verticale backend restent acquises dans leur portée.
Q-MVP-03, Phase 14, qualification globale X01–X09 et M12/restauration restent ouverts.
Failure Risk NO-GO opérationnel, Health Score descriptif uniquement, RUL NO-GO
prédictif/industriel, fraîcheur NOT_QUALIFIED et gardes/abstentions maintenus.
Toutes les réserves industrielles, PostgreSQL/concurrence historiques,
performance (cible trois secondes non satisfaite), multi-comptes, accessibilité
et restauration Google restent conservées. La validation visuelle de cette UI
est exclusivement humaine. Aucune consolidation Git avant accord humain.
