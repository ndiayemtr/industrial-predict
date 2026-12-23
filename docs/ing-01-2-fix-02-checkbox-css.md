# ING-01.2-FIX-02 — Cases à cocher des permissions

## Clôture officielle — 23 décembre 2026

**FIX-02 est clos sur son périmètre de recette validé** par Matar NDIAYE avec
son mentor ChatGPT, avec ING-01.2-A/B et FIX-01. Dimensionnement des cases à
cocher validé ; source **ING012 FIX FINAL** créée puis révoquée sans nouvelle
mesure. État final déclaré : **3 sources, 0 active, 3 révoquées**.
[Bilan officiel et réserves](ing-01-2-consolidation.md).
La recette finale de ce périmètre est acquise ; les attentes ci-dessous sont
historiques. Aucune qualification exhaustive du responsive, de l'accessibilité
ou des profils non vérifiés. Bundle main-YYGNFJ3Z.js conservé sans nouveau build.

23 décembre 2026. Branche `codex/ing-01-2`, HEAD
`a28566a6c5a6e5918d9fab724737b288ce6cb54a`, développements antérieurs préservés.
Correction limitée aux styles des deux cases de création et à leur test ciblé.
Publication DEV statique effectuée ; recette humaine finale attendue.

## Cause établie dans les sources et le CSS compilé

Le thème personnalisé `industrial-predict` émet volontairement seulement les
mixins Nebular utilisés. L'introduction de `NbCheckboxModule` dans FIX-01 n'avait
pas été accompagnée des mixins `nb-checkbox-theme` et `nb-icon-theme` dans
`frontend/src/styles/_nebular-theme.scss`.

Dans le CSS FIX-01 effectivement référencé par l'index (`styles-TJ42V2EV.css`),
aucune règle `nb-checkbox` ne dimensionnait le carré ou ne positionnait l'icône.
L'icône interne Nebular utilise un SVG avec `width="100%" height="100%"` : sans
dimensions thématiques du conteneur, elle pouvait prendre une taille démesurée.
Le style utilitaire Nebular `.visually-hidden` était également absent : le champ
natif n'était pas correctement masqué derrière le carré personnalisé.
Il s'agit de styles thématiques manquants, pas d'une modification du SVG métier
partagé ni d'une règle globale de graphique à réduire.

Les références applicatives consultées (éditeur des permissions utilisateurs,
options du Dashboard) emploient des cases natives, dimensionnées à 1,25 ou
1,125 rem. Les deux cases d'acquisition restent des composants Nebular ; leurs
styles officiels et le thème personnalisé existant sont réutilisés.

## Correction ciblée

- Émission des mixins officiels Checkbox/Icon sous le préfixe
  `app-ingestion .form-section` uniquement, dans le thème existant.
- Carré Nebular : **1,25 rem × 1,25 rem** ; icône centrée, largeur et hauteur
  **50 %** ; SVG limité à **100 % × 100 %** de cette icône, affiché en bloc.
- Utilitaire `.visually-hidden` repris du fichier officiel Nebular, sous
  `nb-checkbox` dans ce même périmètre ; champ natif toujours accessible au clavier.
- Couleurs, bordures, texte, espacement, états coché/décoché, hover, disabled et
  focus issus du thème Nebular. Zone de contrôle d'au moins **2,75 rem** de hauteur,
  cohérente avec les actions et références applicatives existantes.

Aucun `::ng-deep`, aucune règle SVG universelle, aucun changement HTML/TypeScript
de production ni de contrat backend. Le fichier de thème global contient les
mixins, mais tous leurs nouveaux sélecteurs sont limités au formulaire concerné.

Fichiers de correction :

- `frontend/src/styles/_nebular-theme.scss` ;
- `frontend/src/app/features/ingestion/ingestion.scss` ;
- `frontend/src/app/features/ingestion/ingestion.spec.ts` : un test supplémentaire
  couvrant les deux cases et leurs interactions, sans soumission de source.

## Preuves techniques obtenues

- **21 tests Angular réussis** dans le seul fichier `ingestion.spec.ts` : nouveau
  contrôle coché/décoché, apparition/retrait de l'icône, focus du champ natif,
  désactivation/réactivation et maintien des valeurs de permission ; parcours
  existants du composant revérifiés. Aucun test backend ou PostgreSQL lancé.
- Build `local-auth` réussi : entrée initiale 803,17 kB, module Acquisition
  61,79 kB ; aucune conclusion de performance humaine déduite de ces tailles.
- Comparaison structurée du CSS réellement référencé par l'ancien et le nouvel
  index : **règles et déclarations hors du préfixe ciblé inchangées**. Les 133
  règles thématiques ajoutées sont préfixées ; carré, icône, SVG, masquage natif,
  couleurs d'état et focus sont présents dans le CSS final.
- Empreintes de contrôle des sources HTML/TypeScript d'acquisition, provenance,
  détail de mesure et points backend consultés inchangées. Le module compilé du
  détail de mesure/provenance reste `chunk-QO4B5MEV.js`, identique à FIX-01.
- `git diff --check` réussi ; ADMIN propre au même HEAD `d87acb28`.

```powershell
Set-Location -LiteralPath 'D:\projets\industrial-predict\frontend'
npm test -- --watch=false --include=src/app/features/ingestion/ingestion.spec.ts
npm run build -- --configuration local-auth --output-path dist/ing-01-2-fix-02-candidate
```

Ces tests et contrôles statiques ne constituent pas une observation visuelle du
navigateur. Aucun Computer Use n'a été utilisé.

## Publication DEV et empreintes HTTPS

Publication **des seuls fichiers statiques**, sans changement de configuration,
redémarrage backend, accès SQL, migration, action Docker ou nouvelle donnée.
Sauvegarde de l'index antérieur et retour préparé ; retour non utilisé.
96 ressources du candidat contrôlées sur disque ; entrée, CSS, Acquisition et
module Provenance vérifiés par HTTPS, octets identiques au build.
Route `/data-acquisition?company_id=2` : **200**, index conforme.
Health, readiness locale et plateforme : **200** avant et après publication.

| Ressource | Fichier | SHA-256 |
| --- | --- | --- |
| Entrée Angular | `main-YYGNFJ3Z.js` | `430388e3c5f1dfce07fc2c42a7452f82922d801ca0f92873307113ac1000c05b` |
| CSS | `styles-VW5DPP54.css` | `7246b12f673adb0039f0ecb9004ed67650fa71e01e2e1038a1b333967b02dbcf` |
| Acquisition | `chunk-F3WHSF3G.js` | `7efccb1e00e2fb93ed5abe687b6265391637a4b48ad1aa1031fff316667bf865` |

Artefacts locaux ignorés : `frontend/dist/ing-01-2-fix-02-activation` contient
le contrôle CSS, les empreintes de préservation, la sauvegarde d'index, le script
de publication statique et son bilan. Aucune nouvelle infrastructure créée.

## Validations humaines conservées et recette finale

Selon le retour humain du 23 décembre 2026, sont acquis dans leur portée : page
principale/KPI, détail des sources révoquées, historique, reçu, provenance et
navigation bidirectionnelle reçu ↔ mesure **43**. Ces éléments ne sont pas
modifiés par FIX-02. Les preuves ING-01.2-A/B et toutes les réserves de FIX-01
sont conservées ; aucune nouvelle qualification globale n'est déclarée.

Recette exclusivement par Matar NDIAYE avec son mentor ChatGPT :

1. Recharger [DEV](https://127.0.0.1:4443/data-acquisition?company_id=2), se
   connecter si nécessaire, sélectionner l'entreprise 2 par son nom.
2. **Sources API** → **Créer une source** → **Permissions de l'identité technique**.
   Vérifier les deux carrés et leurs coches : taille normale, couleur du thème,
   alignement du texte, espacement et absence de déformation du formulaire.
3. Décocher/recocher **Admettre des mesures par API** et **Consulter ses reçus par API**.
   Au clavier, utiliser Tab puis Espace ; vérifier le focus visible et la bascule.
   Contrôler aussi le rendu sur écran étroit et avec zoom.
4. **Annuler**, sans créer de source ni mesure. Vérifier rapidement que les
   icônes/KPI et les parcours déjà validés n'ont pas changé. Aucun besoin de
   renouveler un jeton ou de rejouer l'ingestion.

L'état désactivé est couvert par le test ciblé et les règles Nebular compilées ;
aucun contrôle artificiel de désactivation n'est ajouté à la page de recette.
La validation finale du rendu reste attendue. Aucun commit, merge ou push.
ADMIN et PostgreSQL préservés ; Q-MVP-03, Phase 14, X01–X09 et toutes les
réserves ML, industrielles, performance et de restauration/M12 restent ouverts.
ING-01.1 et ING-01.3 non commencés.
