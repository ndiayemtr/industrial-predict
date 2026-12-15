# AN-01-FIX-02 — Finitions UI/UX finales

## Clôture finale AN-01, FIX-01 et FIX-02 — 15/12/2026

Validation humaine finale déclarée par l’utilisateur le **15 décembre 2026**
pour AN-01, AN-01-FIX-01 et AN-01-FIX-02. Statut final du lot : **clôturé**,
effectif après réussite des quatre commits, de l’intégration `--ff-only` dans
`main` et de sa publication GitHub. Cette validation humaine ne remplace pas les
preuves techniques et ne constitue pas une qualification commerciale, industrielle
ou WCAG exhaustive.

Les six dimensions, périodes rapides/personnalisées, filtres, indicateurs,
distributions/histogrammes et navigations contextuelles sont acceptés. Les deux
anomalies et **AN-UX-01 à AN-UX-18** sont validés humainement sur le périmètre
livré. La cause initiale du scénario AN-BUG-02 n’a pas été reproduite avant
correction ; cette réserve diagnostique demeure malgré le parcours final correct.
Les scripts autonomes DEV sont inclus dans le lot. Aucune nouvelle correction.

Campagnes déjà réalisées, non cumulées : AN-01 24 backend, 3 PostgreSQL,
131 Angular ; FIX-01 153 Angular ; FIX-02 63 Angular et 10 tests de distribution
revérifiés. Build final et 91 ressources HTTPS conformes à la dernière publication.
Consolidation sans nouveau test/build/SQL/redémarrage/publication Angular.
Contrôle léger le 15/12 : PID 27660, health/readiness locale/plateforme HTTP 200,
bundle servi `main-SSPIJNYK.js`, SHA-256
`f30aaec2d4cb2422a5ac23551b3ee6f3dc5cdc2b7b1b56533f4e7b845bf4f787`.

Toutes les réserves restent maintenues, notamment 24 Dashboard bloqués en
préparation SQLite, catégories absentes du DEV testées uniquement en isolation,
provenance synthétique, limites des indicateurs/devise, WCAG non exhaustif et
qualification du démarrage Docker Desktop entièrement arrêté/redémarrage Windows
complet non démontrée. [Statut et réserves consolidés](project-status.md).
Prochaine fonctionnalité métier prioritaire : **Predictive insights**, non commencée.

## Historique avant consolidation

Les sections suivantes relatent les états et réserves au moment des livraisons.
Les mentions « recette attendue », « ouvert », anciens bundles/PID et absence de
commit concernent ces étapes historiques ; le statut ci-dessus fait référence.


## Autorisation et portée

Livraison frontend du 14 décembre 2026 sur `feature/an-01-analytics`, depuis
HEAD/main `a798e0b029c77108df70e477757e91f1cdb7af0a`, sans nouvelle branche.
Référence DEV initiale : `main-LC3UGE54.js`, SHA-256
`4fe65cfe683ce29987b2f0ab9ff646e9ba9958f133ed22135d103c410ad5d0ea`.

L’utilisateur confirme dans l’autorisation FIX-02 la résolution des deux anomalies
fonctionnelles sur ses parcours : navigation interne et transfert du contexte
Maintenance. Les indicateurs sont validés sur le jeu DEV observé. Cela constitue
une validation humaine distincte des contrôles automatisés décrits ici ; la
présentation FIX-02 reste à valider humainement. AN-01 n’est pas clôturé.

Aucun changement backend, calcul, contrat API, migration, modèle ML, donnée,
permission, script de gestion DEV ou style global. Aucun Computer Use, navigateur
automatisé, aperçu Angular indépendant, commit, merge ou push.

## Sept points et statut d’implémentation

| Point | Implémentation et contrôles techniques | Validation visuelle |
|---|---|---|
| AN-UX-08 | Période sélectionnée contrastée, coche décorative, bordure, `aria-pressed`, groupe nommé et `aria-busy` ; états focus/hover/disabled, périodes rapides toujours automatiques. | À effectuer |
| AN-UX-12 | Palette sémantique Nebular résolue en SCSS : succès, avertissement, danger, neutre, info ; tests des catégories absentes du DEV, libellés/effectifs conservés. | À effectuer |
| AN-UX-14 | Largeur observée avec `ResizeObserver`, barres adaptées, graduations espacées selon les pixels disponibles ; toutes les journées sont conservées et le défilement reste local aux séries denses. | À effectuer |
| AN-UX-15 | Boutons et liens métier en taille Nebular `medium`, géométrie partagée de 2,75 rem minimum, texte/espacement harmonisés. | À effectuer |
| AN-UX-16 | Cartes et distributions à hauteur naturelle, alignement en début de grille, marges et padding des graphiques harmonisés, avertissements inchangés. | À effectuer |
| AN-UX-17 | Grilles existantes adaptées aux largeurs réduites ; périodes/navigation sur deux colonnes étroites, enfants de grille réductibles ; débordements contenus dans graphiques/tableaux. | 360/768/1024/1440 px à confirmer |
| AN-UX-18 | Boutons natifs, sélection exposée, focus visible et sections focalisables sans navigation ; marge de défilement tenant compte du header ; tableau exact des courbes conservé. | Clavier/lecteur d’écran/rendu à confirmer |

## Causes et corrections ciblées

La configuration `_nebular-theme.scss` désactive les variables CSS et émet une
sélection limitée de styles Nebular. Les déclarations `var(--color-success-700,
...)` et équivalentes de FIX-01 retombaient donc sur une même couleur de repli.
Le thème des boutons n’était pas non plus émis globalement : `status="primary"`
ne suffisait pas à garantir une sélection apparente.

La palette sémantique héritée du thème clair Nebular existant est maintenant
résolue à la compilation dans le SCSS de la distribution, sans activer globalement
des variables ou styles supplémentaires. Le succès utilise le token 800 pour le
contraste ; avertissement/danger/info utilisent 700, le neutre le token texte
secondaire du projet. Le mode historique du graphique est inchangé.

Les boutons réutilisent les composants Nebular, le mixin `navigation-action`, les
tokens du projet et des règles locales suffisamment spécifiques aux périodes
sélectionnées, y compris au survol. Aucune surcharge `!important` ajoutée.

L’histogramme FIX-01 imposait au moins 800 px indépendamment de son conteneur.
Il mesure désormais son conteneur, utilise sa largeur entière et conserve un
minimum de 3 px par journée (barre et intervalle), avec marges d’axes. Sa largeur
minimale est `max(240, 80 + 3 × nombre de jours)` : 7/30 jours tiennent dans un
conteneur de 248 px ; les séries denses ne défilent localement que si ce minimum
dépasse la largeur réellement disponible. Les libellés `jj/mm/aa` sont espacés
d’au moins 88 unités SVG, sans retrait de journées. Dates UTC complètes,
infobulles et valeurs tabulaires restent accessibles. L’observateur est déconnecté
à la destruction du composant. Le tracé historique hors Analytics reste inchangé.

## Fichiers concernés

- `frontend/src/app/features/analytics/analytics.component.html`, `analytics.scss`,
  `analytics.spec.ts` : présentation et tests, sans changement du composant TS métier.
- `frontend/src/app/features/dashboard/components/daily-volume-chart/` : TS,
  HTML, SCSS et tests du mode histogramme.
- `frontend/src/app/features/dashboard/components/distribution-chart/` : SCSS
  et tests du mode métier.
- Documentation : présent rapport, `an-01-analytics.md`, `project-status.md`,
  `roadmap.md`. FIX-01 reste un historique distinct.

## Tests automatisés ciblés

**63 tests réussis dans trois fichiers** : Analytics, histogramme quotidien,
distribution. Après ajustement du seul token de succès pour le contraste,
**10 tests de distribution réussis** à nouveau. Ces campagnes sont distinctes,
non additionnées et distinctes des 153 tests de FIX-01.

Couverture : périodes rapides/personnalisées, sélection et chargement, catégories
de résultats absentes du DEV, palette réellement calculée dans le DOM isolé,
non-régression des six boutons, focus, liens/contextes partiels et URL Maintenance
exacte `/maintenance?company_id=2&site_id=3&equipment_id=4`, sans dates Analytics.

Les tests de redimensionnement simulent l’observation de conteneurs de 360, 768,
1024 et 1440 px sur 7/30/90/365 jours, ainsi qu’un conteneur étroit de 248 px.
Ils vérifient géométrie, présence de toutes les barres/lignes, espacement des
graduations, besoin de défilement, focus conditionnel du défilement et nettoyage
de l’observateur. Ce ne sont pas des captures ni des mesures d’un navigateur réel,
et ces largeurs de conteneur ne sont pas assimilées à des captures de viewport.

Commande principale depuis `frontend` :

```powershell
npm.cmd test -- --watch=false --include=src/app/features/analytics/analytics.spec.ts --include=src/app/features/dashboard/components/daily-volume-chart/daily-volume-chart.component.spec.ts --include=src/app/features/dashboard/components/distribution-chart/distribution-chart.component.spec.ts
```

Aucun test backend ou global relancé. Les catégories sont injectées exclusivement
dans les fixtures isolées, jamais dans PostgreSQL DEV.

## Contrôles techniques et publication

Contraste calculé à partir des tokens et de la palette installée : texte sélectionné
5,17:1, texte principal 15,39:1, texte secondaire sur fond de contenu 5,48:1 ; barres
sur leur piste : succès 4,07:1, avertissement 3,20:1, danger 5,02:1, info 5,37:1.
Ces vérifications de couleurs déterminées ne constituent pas une qualification
WCAG exhaustive et n’incluent pas tous les états/transparences ou rendus possibles.

Un seul build final `local-auth` réussi, vers
`frontend/dist/an-01-fix-02-candidate` ; aucun avertissement ou erreur relevé
au build. Publication dans le répertoire Angular DEV existant par copie des
assets puis remplacement atomique de l’index, sans redémarrage.
Bundle publié : `main-SSPIJNYK.js`, SHA-256
`f30aaec2d4cb2422a5ac23551b3ee6f3dc5cdc2b7b1b56533f4e7b845bf4f787`.
Les assets antérieurs et l’ancien index sont conservés localement pour permettre
un retour arrière applicatif, sans toucher PostgreSQL.

Vérification après publication : **91/91 ressources Angular récupérées en HTTPS**,
empreintes identiques au candidat et index réellement servi conforme. `/health`,
readiness locale et plateforme, Analytics, Maintenance, Alertes, Equipment Monitoring
et Prédictions répondent HTTP 200. **PID FastAPI 27660 inchangé**, aucun redémarrage
FastAPI ou PostgreSQL. Aucun nouvel événement ASGI bloquant ni Windows 10054 dans
la portion de journal de ce contrôle ; l’incident historique n’est pas déclaré résolu.

Empreintes métier et révisions PostgreSQL, acquittements et événements R102,
ADMIN, TLS/configuration, anciens assets, HEAD/main/index : inchangés. Backend,
styles globaux, scripts `start-dev.ps1`/`stop-dev.ps1`/`status-dev.ps1`, leur helper
et documentation, autres modifications AN-01/FIX-01 hors périmètre préservés.
Aucun commit, merge, push, nouvelle migration ou campagne backend. Ces contrôles
techniques n’ajoutent aucune validation humaine visuelle.

## Réserves et parcours humain final

La validation visuelle réelle des quatre largeurs, des contrastes rendus et de la
navigation clavier/technologies d’assistance demeure exclusivement humaine.
Conserver les réserves AN-01/FIX-01 et historiques : données synthétiques,
qualification industrielle/causalité/comparabilité non établies, pas de devise
commune ni disponibilité industrielle réelle, pagination multipage et qualification
multi-comptes/multi-entreprises non exhaustives, responsive/accessibilité non
exhaustifs, readiness Google désactivée/503, Windows 10054 et SQLite Dashboard.

1. Ouvrir `https://127.0.0.1:4443/analytics?company_id=2` avec le candidat à jour.
2. Vérifier 7/30/90 jours et Personnalisée : sélection, focus, survol, chargement,
   affichage conditionnel des dates et période effectivement appliquée.
3. Vérifier l’histogramme de 30 jours sur ordinateur sans défilement inutile ;
   consulter infobulles/tableaux et séries 90 jours/période longue personnalisée.
4. Examiner la page à 360/768/1024/1440 px : boutons, filtres, KPI, distributions,
   tableaux et liens ; aucun défilement global, seulement local si nécessaire.
5. Utiliser les six boutons au clavier et à la souris : route/filtres inchangés,
   section visible et focus cohérent. Choisir site 3/G301 #4 puis consulter les
   interventions : entreprise 2/site 3/équipement 4 présélectionnés, sans dates.
6. Vérifier les liens Equipment Monitoring, Alertes et Recommandations et les
   avertissements métier. Ne rien acquitter, modifier ni recalculer dans DEV.

Les références métier sur mêmes données/bornes restent 0/2/2 alertes, 5/5/5
interventions terminées et 0/11/28 mesures à 7/30/90 jours ; à 30 jours : 50 %
d’acquittement, 20 % correctif, 40 % de couverture d’évaluation, 2 insuffisantes,
3 sans évaluation, 3 h d’arrêts déclarés, 9,09 % de couverture des analyses et
aucun total monétaire. Les périodes glissantes évoluent avec le temps ; aucune
donnée ne doit être modifiée pour retrouver une valeur attendue.

**AN-01 reste ouvert, en attente de la validation humaine finale.**
