# AN-01-FIX-01 — Livraison corrective intégrée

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


## Périmètre et niveau de preuve

Correctif autorisé le 14 décembre 2026 sur `feature/an-01-analytics`, HEAD/main
`a798e0b029c77108df70e477757e91f1cdb7af0a`. Travail AN-01 et outillage DEV
conservés. Aucun changement backend, DTO, agrégat, permission ou migration.
La recette humaine initiale valide les indicateurs, périodes et liens vers
Equipment Monitoring, Alertes et R102 sur le jeu observé. Elle ne valide pas
encore cette nouvelle présentation. AN-01 reste ouvert.

## Anomalies : diagnostic exact et réserve

**AN-BUG-01 : cause identifiée.** Les ancres HTML `href="#analytics-c"` et les
cinq équivalentes étaient résolues avec le `<base href="/">` Angular ; elles
visaient donc `/#analytics-c` au lieu de rester sur `/analytics`. Elles sont
remplacées par des boutons Nebular natifs, activables au clavier, sans navigation
du Router. La section reçoit le focus sans défilement initial, puis
`scrollIntoView` utilise les ancêtres de défilement réels, notamment le conteneur
Nebular `.scrollable`. URL, paramètres et nombre de lectures API restent inchangés.

**AN-BUG-02 : transfert renforcé, cause du cas humain non reproduite.** Le test
initial du parcours complet, avant changement du lien, conservait déjà entreprise,
site et équipement et présélectionnait les trois champs de Maintenance. Le bundle
initial correspondait bien aux empreintes des sources AN-01 publiées. Il serait
incorrect d’attribuer avec certitude la perte observée à un guard ou à Maintenance.

Une incompatibilité distincte est démontrée dans le code : Analytics autorise un
équipement avec « Tous les sites », tandis que `MaintenanceListFacade` refuse un
équipement sans site explicite. Le lien Maintenance utilise maintenant le
`scope` appliqué/validé de la réponse Analytics ; si seul l’équipement est choisi,
son site est repris du catalogue d’équipements de cette réponse. Aucun brouillon
non appliqué ni date Analytics n’est transmis. La vérification des références et
appartenances dans Maintenance et le RBAC restent intacts. Entreprise seule et
entreprise/site restent des sélections partielles sans choix automatique d’enfant.
Le cas humain avec site explicitement sélectionné doit être reconfirmé en DEV.

## Quinze points livrés

Les statuts ci-dessous décrivent l’implémentation et les contrôles automatisés,
jamais une nouvelle validation visuelle humaine.

| Identifiant | Résultat |
|---|---|
| AN-BUG-01 | Corrigé : six boutons locaux, focus et défilement sans changement d’URL ou lecture API. |
| AN-BUG-02 | Transfert sécurisé et testé ; parent site complété pour équipement seul. Cause du scénario humain complet non reproduite ; réserve conservée. |
| AN-UX-01 | Filtres entreprise/site/équipement compacts ; bornes détaillées seulement en mode personnalisé. |
| AN-UX-02 | Histogrammes quotidiens avec graduations entières, dates UTC, infobulles exactes, unité, tableau accessible et défilement pour longues séries. |
| AN-UX-03 | Libellés français métier ; définitions techniques conservées dans les limites. |
| AN-UX-04 | Valeurs principales renforcées, hiérarchie valeur/détail ; préfixes A–F retirés, état actuel/période explicites. |
| AN-UX-05 | Six boutons Nebular cohérents, focus visible et adaptation par retour à la ligne. |
| AN-UX-06 | Méthodologie détaillée repliable ; avertissements essentiels maintenus près des indicateurs. |
| AN-UX-07 | Cartes/distributions non étirées artificiellement ; espacements et grille resserrés. |
| AN-UX-08 | Période active indiquée par état Nebular et `aria-pressed`, mode personnalisé distinct, chargement désactivant les raccourcis. |
| AN-UX-09 | Helper partagé prenant les secondes brutes : secondes, minutes, heures, jours ; approximation indiquée, zéro distinct d’indisponible. |
| AN-UX-10 | Ordinaux retirés dans Analytics ; effectifs/parts avec dénominateur propre à chaque répartition, jamais des catégories chevauchantes cumulées. |
| AN-UX-11 | Liens métier avec icônes existantes et libellés naturels ; destinations validées conservées. |
| AN-UX-12 | Tokens Nebular succès/avertissement/danger/info/neutre ; libellés conservés, information non portée par la seule couleur. |
| AN-UX-13 | Titres métier sans R102.5/enums inutiles et singulier/pluriel du classement. |

## Fichiers et réutilisation

- `frontend/src/app/features/analytics/analytics.component.ts`, `.html`,
  `analytics.scss`, `analytics.spec.ts` : présentation, navigation et tests.
- `frontend/src/app/features/dashboard/components/daily-volume-chart/` : quatre
  fichiers ; option `histogram`, activée uniquement dans Analytics.
- `frontend/src/app/features/dashboard/components/distribution-chart/` : quatre
  fichiers ; option `businessView`, activée uniquement dans Analytics.
- `frontend/src/app/shared/utils/duration-display.ts` et son test : présentation
  centralisée sans modification des moyennes ou sommes backend.
- Documentation : présent rapport, `an-01-analytics.md`, `project-status.md`,
  `roadmap.md`.

Réemploi des cartes KPI Dashboard, cartes/boutons Nebular, icônes locales,
tokens SCSS/actions partagées, RouterLink et helpers de bornes UTC existants.
Aucune dépendance graphique ajoutée. Les options par défaut des deux graphiques
conservent la présentation Dashboard ; aucun style global modifié.

Le paramètre Angular facultatif `period_mode=custom` conserve le choix de
présentation lors d’une application personnalisée. Il n’est ni envoyé à l’API
Analytics ni transmis à Maintenance. Les bornes UTC/offsets/microsecondes et la
limite de 365 jours ne changent pas.

## Qualification et publication

Campagne finale ciblée : **153 tests réussis sur six fichiers**, le 14/12/2026.
Elle couvre Analytics (route réelle, six boutons, liens et périodes), le helper
de durées, les deux graphiques partagés et les suites existantes de la liste et
de la facade Maintenance (références, périmètres incohérents et erreurs inclus).
Une campagne intermédiaire avait révélé sept assertions de texte affectées par
un espace ajouté au template des distributions lors du formatage. L’espace a
été retiré ; les attentes de non-régression ont été conservées. Le succès final
153/153 est celui de la version livrée, sans addition des exécutions successives.

Un seul build final `local-auth`, réussi, vers
`frontend/dist/an-01-fix-01-candidate`. Publication par copie des assets dans le
répertoire DEV existant puis remplacement atomique d’`index.html`. Les anciens
assets et l’index précédent sont conservés localement pour retour arrière ;
aucun redémarrage FastAPI ou PostgreSQL n’est nécessaire.

Bundle candidat : `main-LC3UGE54.js`, SHA-256
`4fe65cfe683ce29987b2f0ab9ff646e9ba9958f133ed22135d103c410ad5d0ea`.

Vérification après publication : **91/91 ressources** récupérées en HTTPS avec
empreintes identiques au candidat ; index réellement servi identique au nouvel
index. `/health`, readiness locale/plateforme, `/analytics?company_id=2`,
Maintenance, Alertes, Equipment Monitoring et Prédictions : HTTP 200.
PID FastAPI **27660**, identique avant/après ; aucune erreur ASGI ni nouveau
Windows 10054 dans la portion de journal de ce contrôle. L’historique Windows
10054 reste présent et n’est pas déclaré résolu. Readiness Google désactivée
reste une réserve historique distincte des deux readiness contrôlées ici.

Empreintes des données et révisions PostgreSQL, acquittements et événements R102,
ADMIN, TLS/configuration, anciens assets, HEAD/main/index inchangés. Les autres
modifications AN-01 non consolidées, les trois scripts DEV, leur helper et leur
documentation sont préservés. Aucun commit, merge, push, nouvelle migration,
rebuild supplémentaire ou nouvelle recette visuelle. Les assets/index précédents
restent disponibles localement pour retour arrière applicatif.

Contrôle technique métier en transaction READ ONLY : les trois projections
7/30/90 ont été recalculées avec exactement les bornes et l’instant de calcul des
références initiales et sont identiques intégralement. Il s’agit d’une lecture
technique de non-régression, pas d’une nouvelle campagne backend ou validation
humaine. Aucune donnée n’a été ajustée.

Commande de la campagne finale, depuis `frontend` :

```powershell
npm.cmd test -- --watch=false --include=src/app/features/analytics/analytics.spec.ts --include=src/app/shared/utils/duration-display.spec.ts --include=src/app/features/dashboard/components/daily-volume-chart/daily-volume-chart.component.spec.ts --include=src/app/features/dashboard/components/distribution-chart/distribution-chart.component.spec.ts --include=src/app/features/maintenance/pages/maintenance-list/maintenance-list.component.spec.ts --include=src/app/features/maintenance/maintenance-list.facade.spec.ts
```

Les campagnes antérieures AN-01 (24 backend isolés, 3 PostgreSQL et 131 Angular)
restent distinctes et ne sont pas additionnées à celles de ce correctif.
Les tests sont des tests de composants/Router/HTTP simulé, pas une recette
automatisée dans un navigateur. Aucun test backend n’est relancé.

## Réserves et recette humaine finale

Conserver les réserves [AN-01](an-01-analytics.md) : données synthétiques,
qualification industrielle et causalité non démontrées, pas de devise commune,
pas de disponibilité réelle, pas de taux global d’efficacité ; pagination,
multi-comptes/multi-entreprises, responsive/accessibilité non exhaustivement
qualifiés. Readiness Google désactivée/503, incidents Windows 10054 et réserve
SQLite Dashboard antérieurs non résolus. Les contrôles DOM ne prouvent ni les
contrastes rendus ni le défilement visuel réel : ceux-ci restent humains.

Parcours humain en lecture seule :

1. Ouvrir `https://127.0.0.1:4443/analytics?company_id=2`, se reconnecter si besoin.
2. Choisir le site de G301 puis G301, appliquer. Activer les six boutons internes
   au clic et au clavier ; vérifier défilement, focus, maintien d’Analytics et des filtres.
3. Consulter les interventions : entreprise, site et G301 doivent être
   présélectionnés. Répéter entreprise seule, site seul et G301 avec tous les sites.
4. Vérifier 7/30/90 jours, mode personnalisé, bornes UTC et précision avancée,
   réinitialisation et période effectivement appliquée.
5. Contrôler histogrammes/infobulles/tableaux, durées, répartitions, absence de
   faux zéro et définitions repliables ; vérifier largeurs réduites et clavier.
6. Reprendre les liens Surveillance, Alertes et Recommandations ; ne rien
   acquitter, modifier ou recalculer dans DEV.

Les références 7/30/90 jours (0/2/2 alertes, 5/5/5 interventions terminées,
0/11/28 mesures) restent conditionnées à des données et bornes identiques.
À 30 jours : 50 % d’acquittement, 2/5 évaluées dont 2 insuffisantes, 3 sans
évaluation, 180 min d’arrêts, part corrective 20 %, couverture des analyses
9,09 %, aucun total monétaire. Aucun ajustement des données n’est autorisé
pour retrouver ces chiffres lorsque le temps avance.
