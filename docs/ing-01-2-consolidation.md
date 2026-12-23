# ING-01.2 — Clôture officielle et consolidation

## Décision humaine et portée

**ING-01.2-A, ING-01.2-B, FIX-01 et FIX-02 sont validés et clos sur leur
périmètre de recette** par **Matar NDIAYE accompagné de son mentor ChatGPT**,
les **22 et 23 décembre 2026**. Cette déclaration constitue la preuve humaine
consignée ; aucune nouvelle recette ni lecture SQL n'est exécutée pour la
consolidation. Elle ne vaut ni qualification industrielle, ni certification
exhaustive de l'accessibilité, du responsive ou des profils non vérifiés.

Q-MVP-04 conserve sa clôture **uniquement documentaire**. Q-MVP-03 et Phase 14
restent ouverts. **ING-01.1 — Importation CSV sécurisée est la priorité suivante**,
non commencée et à autoriser séparément. Aucun connecteur ING-01.3 commencé.

## Preuves humaines ING-01.2-A — Backend

- Rotation du secret validée ; aucun secret consigné dans Git ou les rapports.
- Admission **HTTP 201**, rejeu identique **200**, consultation du reçu **200**,
  conflit **409 sans nouvelle admission**.
- **Mesure nº42**, **capteur 5**, **entreprise 2** ; lot
  `a463ee45-5364-4f85-b5f6-e64505f17ae6`.
- Valeur **42.125 °C**, qualité **suspect** ; recette synthétique, aucune
  qualification physique ou ML déduite.
- Consultation Angular et persistance après **F5** validées.
- Révocation puis refus **HTTP 401** ; données et preuves conservées.

## Preuves humaines ING-01.2-B — Angular

- Création et consultation d'une source dans Angular ; renouvellement du jeton.
- Source **ING012 TEST ANGULAR**, ingestion **HTTP 201/200/200/409**.
- **Mesure nº43**, **capteur 5**, **entreprise 2** ; lot
  `9c88cbe5-5cf5-4501-bf68-9d077254acbf`.
- Valeur **42.125 °C**, qualité **suspect**, origine `synthetic_test`,
  qualification **NOT_QUALIFIED**.
- Historique, reçu et navigation vers la mesure validés.
- Révocation depuis Angular, puis refus **HTTP 401** ; reçu et mesure conservés.

## Preuves humaines FIX-01 et FIX-02

- Harmonisation UI/UX des KPI, formulaires, sources, historiques et reçus.
- Distinction des permissions historiquement configurées et des accès bloqués.
- Provenance et navigation bidirectionnelle mesure ↔ reçu, notamment mesure 43.
- Jeton masqué initialement, copie sans révélation et masquage automatique après
  **10 secondes** ; aucun jeton historique affiché ou publié.
- Fenêtres de confirmation harmonisées ; dimensionnement des cases corrigé.
- Source **ING012 FIX FINAL** créée puis révoquée, **sans nouvelle mesure**.
- État final **confirmé humainement : 3 sources, 0 active, 3 révoquées**.
  Il n'est pas présenté comme une nouvelle vérification SQL effectuée par Codex.

## Preuves techniques historiques et qualification restant ouverte

| Livraison | Preuves automatisées alors obtenues | Portée |
| --- | --- | --- |
| A | 74 tests backend ciblés, 11 PostgreSQL isolés | Contrats, auth, isolation, idempotence/collisions, concurrence/rollback, provenance et lecture métier |
| B | 74 backend, 17 PostgreSQL isolés, 93 Angular ; build et publication DEV | Gestion professionnelle, autorisations/versions/rotation/révocation, sources et lots Angular |
| FIX-01 | 74 backend, 19 PostgreSQL isolés, 174 Angular ; build et publication DEV | Traçabilité GET isolée, nombres/limites, secret, confirmations et navigation contextuelle |
| FIX-02 | 21 Angular ; build et publication statique DEV | Cases Nebular et états ; CSS hors du périmètre ciblé inchangé |

Campagnes distinctes **non cumulées**, cas d'assemblage répétés non additionnés.
Aucun nouveau test, build, accès SQL, migration ou redémarrage DEV dans cette
consolidation. Les [rapports A](ing-01-2-automated-ingestion.md),
[B](ing-01-2-b-source-management.md), [FIX-01](ing-01-2-fix-01-ui-traceability.md)
et [FIX-02](ing-01-2-fix-02-checkbox-css.md) conservent leurs preuves, limites et
chronologie. Leurs anciennes mentions « recette attendue » sont historiques.

**X01–X09 restent ouverts pour leur qualification globale**, avec preuves ciblées
et compléments explicités dans la [matrice Q-MVP](q-mvp-acceptance-matrix.md).
Les scénarios synthétiques 42/43 ne prouvent pas une acquisition physique.
Pas de journal durable des refus, purge automatique, mapping éditable, import CSV,
connecteur ou nouvelle infrastructure ajoutés. Admission atomique, idempotence,
absence d'écrasement historique, droits explicites et refus génériques préservés.

## Périmètre Git et publication

Base : `a28566a6c5a6e5918d9fab724737b288ce6cb54a` ; branche conservée
`codex/ing-01-2`. Le diff consolidé comporte **60 fichiers** : 13 backend
(dont 4 de migrations), 5 de tests Python, 28 frontend, 4 scripts/assemblage
opérateur et 10 documents. Cinq commits organisent la livraison :

| Groupe | Commit |
| --- | --- |
| Backend FastAPI, contrats, persistance et sécurité | [93cf6ba](https://github.com/ndiayemtr/industrial-predict/commit/93cf6bac23a37e83705652c5c1a8a0423ce63013) |
| Migrations additives et tests Python ciblés | [4169cd4](https://github.com/ndiayemtr/industrial-predict/commit/4169cd42a337a70e424afc5a2f0aaf0eab204222) |
| Frontend Angular et correctifs FIX-01/FIX-02 | [90ee09c](https://github.com/ndiayemtr/industrial-predict/commit/90ee09cb2d0ec5433eb930b1a1c03153abae67d1) |
| Scripts opérateur, migration explicite et recette humaine | [dd89221](https://github.com/ndiayemtr/industrial-predict/commit/dd892219b1d2e70bc6ee8d1cda2c605d19208beb) |
| Documentation, décisions humaines et clôture | Commit documentaire contenant le présent rapport |

Intégration de ces commits dans `main` **exclusivement par `git merge --ff-only`**,
publication GitHub sans force-push, branche de fonctionnalité conservée. Le hash
final et les liens immuables des cinq commits sont fournis dans le bilan de remise ;
concordance main local / origin/main / référence distante à contrôler après push.
Un worktree Git temporaire permet l'intégration sans faire basculer le worktree
DEV ; il est retiré après usage, sans modifier le worktree ADMIN.

Seuls les fichiers sources, tests et documents explicitement listés sont inclus.
Contrôle ciblé du contenu candidat : aucune clé privée, URL avec identifiant
d'accès, jeton GitHub ou jeton technique littéral détecté. Les jetons assemblés
dans les tests sont des fixtures synthétiques. Aucun fichier de configuration
sensible, certificat privé, vidéo ou artefact temporaire n'est ajouté. Les
artefacts locaux `frontend/dist`, sauvegardes et scripts de publication restent
ignorés ; aucune publication de leur contenu dans Git.

## Préservation DEV et worktrees

Le bundle DEV reste **main-YYGNFJ3Z.js** :

```text
SHA-256 : 430388e3c5f1dfce07fc2c42a7452f82922d801ca0f92873307113ac1000c05b
```

Index, CSS `styles-VW5DPP54.css`, Acquisition `chunk-F3WHSF3G.js` et Provenance
`chunk-QO4B5MEV.js` sont préservés. Vérification par empreintes des fichiers,
sans nouvelle publication ni requête de qualification DEV dans cette mission.
Les contrôles HTTPS/health réussis du 23 décembre sont ceux de FIX-02, pas une
campagne rejouée. PostgreSQL, conteneurs, services et données ne sont pas touchés.

- DEV : `D:/projets/industrial-predict`, branche `codex/ing-01-2` conservée.
- ADMIN : `D:/projets/industrial-predict-admin-01`, branche `codex/admin-01`,
  HEAD `d87acb28b7f3df7e790213236fdd9033e3584f2a`, propre et inchangé.
- Worktree de consolidation temporaire : uniquement pour Git, retiré après
  l'avance rapide ; état final détaillé dans le bilan de remise.

## Réserves maintenues

Failure Risk : **NO-GO opérationnel** ; Health Score : **descriptif uniquement** ;
RUL : **NO-GO prédictif/industriel** ; fraîcheur **NOT_QUALIFIED** ; gardes et
abstentions conservées. Aucune activation/réentraînement ML non qualifié.
Réserves industrielles et de sécurité opérationnelle maintenues, ouverture client
et pilote persistant non autorisés par cette clôture.

Performance : cible trois secondes non satisfaite ; concurrence PostgreSQL
historique et couverture humaine multi-comptes restent limitées. Accessibilité,
responsive et profils non vérifiés : aucune qualification exhaustive déclarée.
**Restauration effective/M12 obligatoire avant pilote persistant**, restauration
Google non qualifiée. Q-MVP-03, Phase 14 et qualification globale X01–X09 ouverts.
Clôture Q-MVP-04 documentaire conservée ; ING-01.1 prioritaire mais non commencé.
