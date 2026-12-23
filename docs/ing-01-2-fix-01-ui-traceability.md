# ING-01.2-FIX-01 — Harmonisation UI/UX et traçabilité

## Clôture officielle — 23 décembre 2026

**FIX-01 est clos sur le périmètre de recette validé**, avec ING-01.2-A/B et
FIX-02, par Matar NDIAYE et son mentor ChatGPT les 22 et 23 décembre 2026.
[Décision et preuves complètes](ing-01-2-consolidation.md).
Harmonisation KPI/formulaires/sources/historique/reçus, permissions historiques
et accès bloqués, provenance et navigation mesure/reçu, confirmations validés.
Jeton initialement masqué, copie sans révélation et masquage automatique après
10 secondes validés. Aucune qualification exhaustive d'accessibilité, responsive
ou profils non vérifiés n'en découle. Les mentions d'attente ci-dessous sont
historiques ; la clôture ne lève aucune réserve ML, industrielle ou de restauration.

**Actualisation du 23 décembre 2026** : Matar NDIAYE valide la page principale/KPI,
les sources révoquées, l'historique, le reçu, la provenance et la navigation
bidirectionnelle reçu/mesure 43. Le défaut des coches du formulaire de création
est traité dans [FIX-02](ing-01-2-fix-02-checkbox-css.md), sans modifier ces acquis.
La recette humaine finale reste attendue ; le bilan FIX-01 ci-dessous est conservé.

Livraison du 22 décembre 2026, sur `codex/ing-01-2`, base
`a28566a6c5a6e5918d9fab724737b288ce6cb54a`. Les développements et le diff
documentaire antérieurs sont conservés. Aucun commit, merge ou push.

ING-01.2-A et ING-01.2-B sont **validés humainement sur les parcours réalisés**,
selon la déclaration de Matar NDIAYE dans la demande FIX-01. Cette validation
ne vaut pas recette visuelle des changements FIX-01 ni qualification industrielle.
Les anciens bilans « recette attendue » conservent leur valeur historique ;
le présent rapport donne l'état courant. Recette FIX-01 attendue de Matar NDIAYE
avec son mentor ChatGPT, conformément à AGENTS.md ; aucun Computer Use.

## Bilan des 27 améliorations

| Nº | Changement livré | Vérification / limite |
| --- | --- | --- |
| 1 | Nom de l'entreprise retiré à droite du sélecteur | Le nom reste dans l'option sélectionnée et le titre des sources |
| 2 | KPI sources avec icônes, bordures et tons bleu/vert/ambre | Extension optionnelle du composant KPI partagé, valeurs par défaut conservées |
| 3 | Suppression de « ÉTAT ACTUEL » dans les KPI d'acquisition | Le contexte temporel reste visible dans les autres modules |
| 4 | Création structurée en identité, mapping, permissions, limites | Fieldsets, légendes et icônes ; mapping inchangé |
| 5 | Cases à cocher Nebular | Permissions toujours explicitement envoyées et contrôlées |
| 6 | Icônes et styles d'actions cohérents | SVG locaux décoratifs, textes français conservés |
| 7 | Équivalents exacts des limites | 2 592 000 s → 30 jours ; 65 536 octets → 64 Kio ; restes affichés, aucune approximation du contrat |
| 8 | Mapping immuable présenté en lecture seule | Noms des sites, équipements et capteurs ; aucune édition ajoutée |
| 9 | Permissions et limites en blocs distincts | Valeurs brutes du contrat conservées sous les équivalents |
| 10 | Permissions historiques distinguées des accès bloqués après révocation | Statut explicite de l'identité technique, consultation professionnelle distincte |
| 11 | Méthodes POST/GET, endpoints et JSON copiables sans secret | Copies de connexion désactivées pour une source révoquée, indisponibilité explicitée |
| 12 | Jeton masqué par défaut, révélation explicite pendant 10 secondes | Le champ contenant le secret n'est pas rendu tant qu'il est masqué |
| 13 | Copie à la demande, expiration et effacement de contexte préservés | « Masquer temporairement » conserve la mémoire ; « Fermer et effacer le jeton » l'efface ; aucune relecture historique |
| 14 | KPI historique avec icônes et couleurs sémantiques | Compteurs issus du serveur, aucune donnée de démonstration injectée |
| 15 | Début/fin UTC alignés sur une ligne sur écran suffisant | Une colonne sous 600 px ; rendu réel à recetter humainement |
| 16 | Bouton des filtres aligné à droite et taille harmonisée | Pleine largeur sur petit écran |
| 17 | Encadré historique informatif avec icône | Absence de journal durable des refus maintenue explicitement |
| 18 | Valeurs de mesure en français, sans arrondi ajouté | Réutilisation de formatMeasurementValue : 42.125 → 42,125 ; précision limitée à celle du nombre JSON reçu |
| 19 | Admission en badge « Admise » / « Répétée » | Couleur et icône, statut également écrit |
| 20 | Reçu structuré : statut, provenance, qualification, compteurs, dates et conservation | Conservation minimale indiquée ; aucune purge ajoutée |
| 21 | Référence de mesure et lien avec icône | Contexte entreprise/site/équipement/capteur conservé |
| 22 | Confirmations avec icônes et actions à droite | Annulation, Échap, piège de focus et retour au déclencheur conservés |
| 23 | Confirmation de renouvellement primaire bleue | Action serveur et précondition de version inchangées |
| 24 | Confirmation de révocation rouge | Avertissement définitif et conservation des preuves maintenus |
| 25 | Section « Provenance et ingestion » dans le détail d'une mesure | Canal REST JSON, source, origine déclarée, NOT_QUALIFIED, réception UTC ; source révoquée identifiable |
| 26 | Lien « Consulter le reçu d’ingestion » contextualisé | Reçu original ; permissions et entreprise recontrôlées par le serveur à chaque lecture |
| 27 | Absence documentaire historique honnête | Après réponse autorisée seulement ; erreur/refus distincts ; aucune modification rétroactive |

SCSS local aux composants Acquisition et Provenance ; les KPI partagés reçoivent
des options facultatives. Pas de changement de styles globaux. Grilles adaptatives,
tableaux défilants, focus visible, libellés associés, dialogues nommés et actions
sensibles non dépendantes de la couleur sont implémentés. Ces dispositions et les
tests DOM ne constituent pas une certification d'accessibilité, de contraste sur
tous thèmes, ni une recette visuelle sur toutes les largeurs.

## Extension de contrat strictement en lecture

`GET /api/v1/ingestion-management/measurements/{measurement_id}/provenance`

Même transport professionnel que les sources et reçus : Bearer de session humaine,
en-tête `X-Company-ID`, origine contrôlée et réponse privée `no-store`.
Permissions cumulées inchangées : `companies:read`, `assets:read`,
`measurements:read`. Aucun grant, privilège opérateur ou droit d'écriture ajouté.

Le serveur vérifie le rattachement Measurement → Sensor → Equipment → Site →
entreprise avant de rechercher la ligne d'origine `is_original=true`. Les entreprises
de la ligne, du lot et de la source doivent également correspondre. Un objet absent
ou étranger donne 404 ; session absente/invalide 401 ; droits insuffisants 403.
La lecture ne dépend pas de la validité actuelle du jeton technique de la source.

Réponse documentée : `measurement_id`, `company_id`, `documented=true`, puis
`provenance` contenant `channel=REST_JSON`, `source_id`, `source_name` du snapshot
du lot, `source_state` actuel, `batch_id` d'origine, `declared_origin`,
`qualification=NOT_QUALIFIED`, `received_at`. Une absence autorisée renvoie
`documented=false, provenance=null`. Une panne ou un refus ne se transforme jamais
en affirmation d'absence historique. Angular valide entreprise, identifiants,
contrat, mesure demandée et annule les réponses d'un contexte devenu obsolète.

Le lien inclut `company_id`, `tab=history`, `source_id` et `batch_id` ; il ouvre
le reçu avec le service existant, toujours protégé côté serveur. Aucune nouvelle
table ni migration. Aucune règle d'admission, transaction, idempotence, collision,
mapping immuable ou révocation modifiée ; écritures génériques toujours bloquées.

Secret : état mémoire du composant uniquement, jamais localStorage/sessionStorage,
journal ou exemple JSON. Effacement après 60 secondes, changement de contexte,
déconnexion et destruction. Révélation temporaire de 10 secondes indépendante de
cette échéance ; fermeture définitive distincte. La copie explicite écrit dans
le presse-papiers du système ; l'effacement de l'état Angular ne vide pas ce
presse-papiers et ne révoque pas l'identité technique.

## Preuves humaines antérieures déclarées par Matar NDIAYE

Ces observations ont été fournies dans la demande FIX-01 ; elles n'ont pas été
rejouées par Codex en DEV et aucun secret n'est consigné :

- Source **ING012 TEST ANGULAR** créée, jeton renouvelé.
- Ingestion : HTTP **201/200/200/409**, lot
  `9c88cbe5-5cf5-4501-bf68-9d077254acbf`.
- Mesure **43**, capteur **5**, entreprise **2**, **42.125 °C**, qualité `suspect`.
- Origine `synthetic_test`, qualification `NOT_QUALIFIED`.
- Historique, reçu et navigation vers la mesure validés.
- Révocation depuis Angular validée ; refus **401**, `admitted=0`, ensuite.
- Reçu et mesure conservés après révocation.

## Vérifications techniques de cette livraison

- **74 tests backend ciblés réussis** : contrats, routes, assemblage et régressions
  alertes/prédictions professionnelles. Les deux cas d'assemblage ont ensuite été
  revérifiés avec la nouvelle route de provenance : 2 réussis, sans cumul.
- **19 tests PostgreSQL isolés réussis** : les 11 tests d'admission acquis et les
  8 de gestion/provenance. Rotation, révocation, permissions, concurrence,
  rollback, provenance originale conservée, absence historique et refus
  interentreprises. Les nouvelles lectures sont instrumentées sans DML/DDL.
  Schéma jetable et séquences locales existants ; aucune donnée métier DEV créée.
- **174 tests Angular réussis**, 8 fichiers : acquisition, transport privé,
  provenance, détail de mesure, KPI partagé, routes, sidebar et adaptateur auth.
  Couverture du jeton masqué/révélation/expiration/copie/effacement, réponse
  tardive, mapping, confirmations et focus, limites exactes, nombres français,
  source révoquée, lien vers le reçu et ouverture contextuelle.
- Les échecs intermédiaires (espacement KPI, assertion de libellé et typage d'un
  test) ont été corrigés avant la campagne réussie ; campagnes non additionnées.
- Avertissements de dépendances Python existants : Starlette/httpx et utcnow
  SQLAlchemy ; aucune qualification industrielle déduite de leur absence d'échec.
- Contrastes calculés des nouvelles paires de couleurs fixes : blanc/bleu 5,17:1,
  blanc/rouge 6,57:1, bleu/fond clair 6,59:1, vert/fond clair 7,18:1,
  ambre/fond clair 6,95:1 et rouge/fond clair 6,42:1. Ces six vérifications
  dépassent 4,5:1 ; elles ne couvrent pas le rendu de tous les états/thèmes.

Commandes ciblées reproductibles (racine du dépôt pour Python, `frontend` pour npm) :

```powershell
.\backend\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider -o 'pythonpath=backend tests infra/development' tests/ingestion/test_contracts.py tests/ingestion/test_routes.py tests/b2b_runtime/test_ingestion_assembly.py tests/b2b_runtime/test_alerts_routes.py tests/b2b_runtime/test_professional_predictions.py
$env:ING012_POSTGRES_QUALIFY='1'
$env:ING012_DEV_CONFIG='D:/integration/industrial-predict/development/config.json'
.\backend\.venv\Scripts\python.exe -B -m pytest -q -x --tb=short -p no:cacheprovider -o 'pythonpath=backend tests infra/development' tests/ingestion/test_postgres.py tests/ingestion/test_management_postgres.py
```

```powershell
npm test -- --watch=false --include=src/app/features/ingestion/ingestion.spec.ts --include=src/app/features/ingestion/ingestion-transport.spec.ts --include=src/app/features/measurements/components/measurement-provenance.spec.ts --include=src/app/features/measurements/pages/measurement-detail/measurement-detail.component.spec.ts --include=src/app/features/dashboard/components/dashboard-kpi-card/dashboard-kpi-card.component.spec.ts --include=src/app/layout/sidebar/sidebar.component.spec.ts --include=src/app/app.routes.spec.ts --include=src/app/features/auth/fastapi-professional-auth.service.spec.ts
npm run build -- --configuration local-auth --output-path dist/ing-01-2-fix-01-candidate
```

## État DEV

**Publication réussie**, FastAPI PID **26776** (avant : 21608). Build local-auth
réussi : initial **779,09 kB**, Acquisition différée **61,77 kB**. Aucune performance
humaine n'est déduite de ces tailles. **96 ressources** du candidat contrôlées sur
disque ; entrée, Acquisition et Provenance contrôlées aussi par HTTPS, octets
servis identiques au candidat :

| Ressource | Fichier servi | SHA-256 |
| --- | --- | --- |
| Entrée Angular | `main-LZPIZCZU.js` | `5bb971bf8c4e0db536343df6dbace16b2cc65073fa624a7a72964e78c03a8f84` |
| Acquisition | `chunk-BOIXZAMT.js` | `0ef9f8d49f1f3860c07ffa8b0013eaab95a97608d12f246c5dc36d5158930388` |
| Détail mesure / Provenance | `chunk-QO4B5MEV.js` | `9edbc60e99e954451f153843b0d20f1d93fd6be6f31b58ab5ce869933b12b644` |

Health, readiness local et plateforme : **200**. Routes Angular acquisition,
mesure 43 et reçu contextualisé : **200**, index conforme ; cela ne prétend pas
observer leur contenu authentifié dans un navigateur. Sources, lots, catalogue,
provenance et rotation sans session : **401**. Admission technique sans jeton :
**401** ; écriture générique : **403** ; readiness Google **503** attendue.
Les lectures positives et refus autorisés sont prouvés en PostgreSQL isolé ;
leur nouveau rendu DEV attend la recette humaine.

Launcher/configuration conservés octet pour octet. **Aucune migration FIX-01**,
aucun redémarrage PostgreSQL ; identité du conteneur, date de démarrage et montages
inchangés. ADMIN propre au même HEAD
`d87acb28b7f3df7e790213236fdd9033e3584f2a`. Sauvegarde de l'index antérieur et
retour préparé, non utilisé dans cette publication réussie. Aucune source,
aucun lot ou mesure de recette créé par les contrôles DEV.

## Fichiers de cette correction

- Backend : `services/ingestion_management.py`,
  `api/routes/ingestion_management.py`, `local_auth_runtime.py` ; extension GET.
- Angular : `features/ingestion/ingestion.component.ts`, `.html`, `ingestion.scss`,
  `ingestion-api.service.ts` ; `auth/fastapi-professional-auth.service.ts` ;
  `measurements/components/measurement-provenance.component.ts`, `.scss`, `.spec.ts` ;
  intégration dans `measurement-detail.component.ts` et `.html` ;
  `dashboard-kpi-card.component.ts`, `.html`, `.scss`, `.spec.ts` et icônes partagées.
- Tests : `ingestion.spec.ts`, `ingestion-transport.spec.ts`,
  `tests/ingestion/test_management_postgres.py`,
  `tests/b2b_runtime/test_ingestion_assembly.py`.
- Documentation : ce rapport, statut, roadmap, rapports A/B, matrice et bilan
  transversal. Rapport Q-MVP-04 validé conservé intact.
- Artefacts de publication locaux ignorés : candidat et dossier
  `frontend/dist/ing-01-2-fix-01-activation` (script, sauvegardes et bilan technique).

## Recette humaine FIX-01 — menus et libellés réels

1. Ouvrir [DEV](https://127.0.0.1:4443/connexion), se connecter au compte existant
   autorisé, puis **Acquisition de données** et entreprise **2** par son nom.
   Vérifier absence du nom répété près du sélecteur, KPI/icônes/couleurs, absence
   de « ÉTAT ACTUEL », onglet **Import CSV — À venir** désactivé. Tester F5.
2. **Sources API** → rechercher **ING012 TEST ANGULAR** → **Consulter**.
   Vérifier statut **Révoquée**, mapping immuable par noms, permissions
   **historiquement configurées** et accès **bloqués**, limites exactes et leur
   valeur du contrat, connexion explicitement indisponible, copies désactivées.
   Aucun jeton historique, bouton de renouvellement ou révocation utilisable.
3. **Créer une source** : examiner uniquement les quatre sections, sélecteurs,
   cases Nebular, aides exactes des limites, focus et boutons ; **Annuler** sans
   créer de source. Aucune nouvelle mesure nécessaire à cette recette.
4. **Historique des ingestions** → sélectionner **ING012 TEST ANGULAR** ; régler
   la période UTC autour de la recette du 22 décembre et **Appliquer les filtres**.
   Vérifier dates alignées sur écran large, adaptation étroite, compteurs réels,
   statut **Terminé**, encadré précisant l'absence de journal durable des refus.
5. **Consulter le reçu** du lot `9c88cbe5-5cf5-4501-bf68-9d077254acbf`.
   Vérifier réception/conservation, synthétique/non qualifié, compteurs, valeur
   **42,125 °C**, qualité **Suspecte**, badge d'admission et référence **Mesure nº43**.
6. **Consulter la mesure** → **Provenance et ingestion** : canal **API REST JSON**,
   source **ING012 TEST ANGULAR**, révocation et preuves conservées, origine
   **Synthétique (test)**, **NOT_QUALIFIED**, réception UTC. Puis **Consulter le reçu
   d’ingestion** : le même reçu s'ouvre dans l'historique, entreprise 2 conservée,
   y compris après F5. La mesure et le reçu doivent rester inchangés.
7. Dans **Mesures**, consulter une mesure historique existante de l'entreprise 2,
   connue sans provenance : **Provenance non documentée** après lecture autorisée,
   sans source inventée ni lien. En cas de refus/panne, l'écran doit annoncer
   l'indisponibilité, pas une absence historique.
8. Avec les profils existants, vérifier les refus et l'isolation sans ajouter de
   permissions. Parcourir au clavier les onglets et actions ; tester largeur
   étroite/large, zoom, défilement des tableaux et focus visible. Noter profils,
   largeurs, résultats et réserves réellement observés.
9. Le parcours jeton/confirmations exige une source **active** existante et
   l'accord humain sur sa rotation/révocation : ne pas tenter de réactiver
   ING012 TEST ANGULAR. Sur une source de test explicitement choisie et autorisée,
   **Renouveler le jeton** → **Annuler** / Échap puis vérifier le retour du focus.
   Après **Confirmer le renouvellement** (bleu), vérifier **Jeton masqué**, copie
   sans révélation, **Révéler pendant 10 secondes**, **Masquer temporairement**,
   expiration 60 secondes, puis **Fermer et effacer le jeton** sur un cycle
   autorisé. Pour **Révoquer la source**, vérifier confirmation rouge, caractère
   définitif, annulation/focus ; confirmer uniquement si la révocation est voulue.
   Sans source active autorisée, laisser ce sous-parcours humain non exécuté ;
   ses preuves automatisées ne le remplacent pas. Ne transmettre aucun secret,
   capture de jeton ou valeur de presse-papiers dans le retour de recette.

## Réserves et décision attendue

Pas de journal durable des refus, purge, édition de mapping, qualification physique,
import CSV ou connecteur industriel. ING-01.1 et ING-01.3 non commencés.
Conservation de toutes les réserves : Failure Risk NO-GO opérationnel, Health Score
descriptif uniquement, RUL NO-GO prédictif/industriel, fraîcheur NOT_QUALIFIED,
gardes/abstentions, performance (cible trois secondes non satisfaite), concurrence
PostgreSQL historique, multi-comptes/accessibilité et restauration Google/M12.
**Q-MVP-03, Phase 14 et qualification globale X01–X09 restent ouverts**.
Q-MVP-04 reste clôturé uniquement sur son périmètre documentaire.

Attendre la recette et la validation finale de Matar NDIAYE. Aucune consolidation
Git avant autorisation humaine.
