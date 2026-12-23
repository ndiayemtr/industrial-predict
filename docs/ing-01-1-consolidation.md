# ING-01.1, FIX-01 et FIX-02 — clôture et consolidation

## Décision humaine du 23 décembre 2026

ING-01.1, FIX-01 et FIX-02 sont **officiellement validés humainement dans DEV
sur leur périmètre testé**. La validation de la fonctionnalité ne constitue
pas une qualification industrielle exhaustive ou une nouvelle validation ML.
Le blocage initial concernait une source pas encore créée par l’utilisateur :
aucun bug de création de source n’est confirmé.

La branche codex/ing-01-1-csv et tous ses développements validés sont conservés.
Consolidation autorisée en trois commits, puis main exclusivement par --ff-only
et publication GitHub sans force-push. Aucun test, build, redémarrage, accès
SQL ou Computer Use supplémentaire n’est effectué pour cette consolidation.
Aucune nouvelle fonctionnalité n’est commencée.

## Sept scénarios CSV validés

| Fichier | Résultat humain acquis |
| --- | --- |
| 01-valide.csv | Deux mesures admises ; reçus et mesures consultables avec provenance CSV. |
| 02-rejeu-identique.csv | Le reçu initial est restitué, sans nouvelle mesure ni nouvelle admission. |
| 03-conflit.csv | Événements conflictuels refusés ; aucun écrasement. |
| 04-erreurs-metier.csv | Erreurs métier refusées ; pas d’admission du lot. |
| 05-perimetre-refuse.csv | Capteurs non autorisés refusés, sans information étrangère divulguée. |
| 06-doublons-identiques.csv | Répétitions gérées ; nouvelle admission distincte du rejeu intégral. |
| 07-point-virgule.csv | Deux profils versionnés fonctionnels : virgule/point et point-virgule/virgule. |

Les identifiants de nouvelles mesures ne sont pas inventés. Les fichiers restent
synthétiques ; aucune réimportation ni modification d’historique pendant la consolidation.

## Onze corrections FIX-01 validées dans la portée testée

1. Création de source directement depuis Import CSV, sans changement d’onglet.
2. Sources d’ingestion : libellés, descriptions et filtres communs API/CSV.
3. Source CSV_ONLY sans identité technique utilisable, permission API ou jeton.
4. Action Créer une source près du sélecteur, état sans source, actualisation
   et sélection de la nouvelle source après succès.
5. Nom et taille du fichier cohérents, remplacement/effacement et invalidation
   de l’aperçu conservés ; annuler le sélecteur ne perd pas le fichier chargé.
6. Cinq KPI ; distinction entre rejeu intégral et nouvelle admission de répétitions.
7. Qualités françaises et badges, dont Suspecte et Estimée, sans changement contractuel.
8. Explications françaises, codes et corrélation filtrés ; confidentialité conservée.
9. Blocages, conflits et erreurs métier identifiables par texte, couleurs et icônes.
10. Champs des diagnostics traduits à l’affichage, noms API inchangés.
11. État vide explicite lorsqu’aucune ligne canonique n’est disponible.

[Rapport FIX-01, contrat et preuves](ing-01-1-fix-01-csv-journey.md).
Le formulaire, les services et le moteur commun sont réutilisés. La migration
ing_0003_csv_sources, déjà appliquée et qualifiée avant consolidation, ne
remplace que le writer SQL borné ; aucune migration n’est relancée ici.

## FIX-02 — validation visuelle acquise

Dans Import CSV, marge verticale de **8 px**, token $space-sm (0,5 rem),
entre le sélecteur de source et + Créer une source. Correction SCSS strictement
locale dans csv-import.scss, sans changement backend, contrat ou comportement.
La validation visuelle humaine est officiellement acquise le 23 décembre 2026.
Aucune recette visuelle par Codex et aucune extension à une qualification
exhaustive des écrans, du responsive ou de l’accessibilité.

## Preuves techniques antérieures, sans réexécution

- 67 tests backend ciblés réussis.
- 25 tests PostgreSQL de socle et 3 nouveaux tests PostgreSQL réussis en schémas isolés.
- 118 tests Angular réussis ; revérification finale de 23 tests Acquisition non cumulée.
- Build local-auth et publication FIX-01, puis build/publication SCSS FIX-02 réussis.
- Health/readiness locale/plateforme 200 et contrôles d’accès HTTP conformes
  lors des publications antérieures ; readiness Google 503 attendue, réserve conservée.
- Comparaisons de données et d’ADMIN réalisées avant/après les publications antérieures.

La consolidation reprend ces preuves, elle ne lance aucun test/build ou contrôle
SQL/HTTP supplémentaire. La conservation du bundle est vérifiée uniquement
par lecture et empreintes de ses fichiers locaux.

## DEV conservé

| Ressource | Fichier | SHA-256 |
| --- | --- | --- |
| Entrée Angular | main-4NV7QXJT.js | 8f3f74fa41b3215635e271d2213ec00cae12f8a051ca2399c0f4f89744f2acc4 |
| Acquisition / CSV | chunk-GOYXKJ5L.js | fef32a3c7616db4576fdea72084b9fee59ef2da995d0276ba40049a8451e7762 |
| Provenance | chunk-33JILIY4.js | 57319834c95d6652009a98ff337553e852d8053298f14023c1af614ede36f8ff |
| Index | index.html | 47d027c3621255bd5e254e76131afec37fc1beb32e478a2a79de8161fecf01b0 |

Aucun déploiement ou redémarrage n’est réalisé. Les données DEV, le lanceur,
les certificats et la configuration ne sont pas modifiés ; aucun accès SQL.
Les preuves locales ignorées sous frontend/dist restent locales et non publiées.
Le worktree ADMIN reste propre sur codex/admin-01 au commit
d87acb28b7f3df7e790213236fdd9033e3584f2a.

## Consolidation Git

Base : 008055e2c8a72e561bb96e07c767cf9e0387dd6e, identique avant consolidation à
main local, origin/main et main distant. Répartition des seuls fichiers validés :

| Lot | Commit |
| --- | --- |
| Backend, migration et tests ciblés | [eeb9cee1ee8025664c68c17df753d73180f49cb9](https://github.com/ndiayemtr/industrial-predict/commit/eeb9cee1ee8025664c68c17df753d73180f49cb9) |
| Frontend, FIX-01/FIX-02 et tests ciblés | [d841d0462738c52a3b49a1192047e6ee98bb5c92](https://github.com/ndiayemtr/industrial-predict/commit/d841d0462738c52a3b49a1192047e6ee98bb5c92) |
| Documentation, fixtures et clôture | Le présent commit documentaire |

Le hash final du commit documentaire et l’égalité main local / origin/main /
main distant sont communiqués dans le bilan de livraison, après succès réel
de l’avance rapide et de la publication. Aucun force-push ou merge commit.
La branche codex/ing-01-1-csv n’est pas supprimée.

## Réserves maintenues

Q-MVP-03, Phase 14 et les états X01–X09 sont conservés sans clôture globale.
ING-01.2-A/B et leurs FIX-01/FIX-02 restent clos dans leur périmètre antérieur ;
Q-MVP-04 reste clos documentairement uniquement.

Failure Risk : GO méthodologique / NO-GO opérationnel. Health Score : GO
descriptif uniquement. RUL : GO méthodologique / NO-GO prédictif et industriel.
Fraîcheur NOT_QUALIFIED. Aucun entraînement ou calcul ML activé par l’admission,
aucun GO industriel, client ou pilote persistant déduit de cette clôture.

Réserves de sécurité opérationnelle, journal durable des refus, performance
(cible trois secondes non acquise), concurrence/PostgreSQL globale, multi-comptes,
accessibilité/responsive, restauration effective/M12, restauration Google et
cycle Docker/Desktop/Windows non intégralement qualifié conservées.
Pas d’import massif/asynchrone ni connecteur ING-01.3 commencé.
