# Q-MVP — bilan consolidé de qualification transversale

## Qualification acquisition X01–X09 — campagne Phase 16 clôturée, qualification PARTIELLE

Référence `3d7d9f98e24d4c96372f0572d51036045068dc53` ; les preuves API et CSV,
y compris leurs clôtures humaines, sont distinguées dans le
[rapport de qualification globale](qualification-acquisition-x01-x09.md).
35 compléments ciblés réussis, dont 20 PostgreSQL isolés ; aucune suite antérieure,
build, déploiement ou donnée DEV métier modifié. Deux fichiers de tests et cinq
documents changent ; backend/frontend, ADMIN et bundle DEV conservés.

**SATISFAIT : X03, X05, X08. PARTIEL : X01, X02, X04, X06, X07, X09.**
Le contrat actuel, les refus numériques et la lecture d'une mesure admise sont
démontrés dans leur exigence logicielle ; six critères gardent des lacunes
opérationnelles/humaines officielles. Aucune preuve physique ou capacité industrielle
n'est déduite de ces tests. Bilan technique et documentaire validé par Matar
NDIAYE : campagne Phase 16 clôturée, qualification globale PARTIELLE maintenue,
sans clôture favorable ni GO global d'acquisition/MVP/client/prédictif.

Retour humain du **27 décembre 2026** : consultation réussie des **cinq sources
d'INDUSTRIE DEMO B**. Recette complémentaire interrompue, preuves humaines
ING-01.1/01.2 réutilisées sans répétition. Une seule entreprise disponible :
lectures A/B, bascule et refus interentreprises non exécutables actuellement.
Les profils consultation sans gestion et sans lecture industrielle restent sans
preuve humaine complémentaire ; disponibilité de comptes appropriés non établie.
Aucun compte ni permission ajouté. X02 et X09 restent PARTIELS, comme la
qualification globale ; cette lecture ne prouve pas l'isolation ou les refus.

Q-MVP-03, Phase 14 et M01–M12 restent inchangés ; M12/restauration, sécurité,
performance, profils/accessibilité/responsive, PostgreSQL/concurrence globale,
Google et cycle Docker/Desktop/Windows restent réservés. Failure Risk NO-GO
opérationnel, Health Score descriptif, RUL NO-GO prédictif/industriel et fraîcheur
NOT_QUALIFIED maintenus. ING-01.3 non commencé. Prochaine étape proposée à
autoriser : cadrage documentaire du pilote borné et plan de levée des réserves
MVP, avec preuves/responsables/prérequis pour les six critères partiels, A/B,
profils et restauration M12. Aucun nouveau test, build ou déploiement ; aucune
recette visuelle par Codex ni Computer Use. Consolidation Git et publication
autorisées en deux commits distincts, main exclusivement par `--ff-only`, sans
force-push ; branche conservée. Cadrage du pilote et ING-01.3 non commencés.

## ING-01.1, FIX-01 et FIX-02 — clôture sur le périmètre testé, 23 décembre 2026

**ING-01.1, FIX-01 et FIX-02 sont officiellement validés humainement le
23 décembre 2026 dans DEV, sur leur périmètre testé.**
[Bilan officiel et consolidation](ing-01-1-consolidation.md).

Les sept scénarios couvrent deux mesures, reçus/provenance, rejeu identique,
conflits, erreurs métier, capteurs non autorisés, doublons et deux profils CSV.
Les onze corrections FIX-01 sont validées dans cette portée. FIX-02 valide
visuellement l’espacement local de 8 px entre le sélecteur et Créer une source,
avec le token du design system, sans changement backend ou fonctionnel.
La source initialement absente n’était pas encore créée par l’utilisateur ;
aucun bug de création de source n’est confirmé.

Preuves techniques antérieures conservées : 67 backend, 25 PostgreSQL de socle
et 3 nouveaux tests PostgreSQL, 118 Angular ; 23 tests Acquisition revérifiés
sans cumul. Ces résultats ne sont pas de nouveaux tests de consolidation.
Bundle DEV conservé : main-4NV7QXJT.js, module chunk-GOYXKJ5L.js.
Aucun test, build, redémarrage, accès SQL ou Computer Use supplémentaire pour
consolider. ADMIN et les données DEV ne sont pas modifiés.

Trois commits cohérents : backend/migration/tests, frontend/correctifs/tests,
documentation/clôture ; intégration main exclusivement --ff-only, publication
GitHub sans force-push, branche codex/ing-01-1-csv conservée.
ING-01.2-A/B et ses correctifs restent clos dans leur périmètre antérieur ;
Q-MVP-04 reste clos documentairement uniquement. Aucune nouvelle fonctionnalité.

Q-MVP-03, Phase 14 et les états X01–X09 restent inchangés et ouverts dans
leur qualification globale. Réserves ML, industrielles, performance, sécurité
opérationnelle, accessibilité, responsive, concurrence et restauration/M12
maintenues. Les sections de livraison ci-dessous constituent l’historique.

## Historique — preuves techniques CSV avant clôture

ING-01.1 est développé pour recette humaine sur le socle ING-01.2 :
[rapport et procédure](ing-01-1-secure-csv-import.md). 64 tests backend, 25
PostgreSQL isolés et 93 Angular réussis, campagnes non additionnées aux campagnes
historiques ; aucune mesure DEV créée automatiquement. Aperçu sans DML, liaison
de confirmation, isolation, concurrence/rollback et reçus/provenance CSV couverts.
Le parcours visuel/fonctionnel authentifié CSV attend Matar NDIAYE et son mentor
ChatGPT. Aucun Computer Use, aucune qualification physique ou globale X01–X09.
Q-MVP-03, Phase 14, M12 et toutes les réserves ML, industrielles, opérationnelles,
performance et restauration restent ouverts. ING-01.2 et ses correctifs clos,
clôture documentaire Q-MVP-04 conservée ; ING-01.1 non clos et sans consolidation Git.

## Clôture ING-01.2 sur recette validée — 23 décembre 2026

Matar NDIAYE avec son mentor ChatGPT valide ING-01.2-A/B et FIX-01/FIX-02 sur
leurs scénarios réalisés les 22 et 23 décembre 2026. [Preuves humaines détaillées](ing-01-2-consolidation.md) :
admissions/rejeux/reçus/conflits 201/200/200/409, mesures 42/43 entreprise 2 et
capteur 5, révocation puis 401, conservation ; gestion Angular, provenance et
navigation bidirectionnelle, masquage/copie du jeton, confirmations et coches.
Source ING012 FIX FINAL créée/révoquée sans nouvelle mesure ; état humain final
3 sources, 0 active, 3 révoquées. Ces volets sont clos dans cette portée.

Preuves techniques historiques distinctes et non cumulées : A (74 backend,
11 PostgreSQL isolés), B (74/17/93 Angular), FIX-01 (74/19/174 Angular), FIX-02
(21 Angular), builds/publications alors obtenus. Aucun nouveau test, build,
SQL, migration ou redémarrage pendant la consolidation. Aucun contrôle navigateur
par Codex. Le détail X01–X09 est actualisé dans la [matrice](q-mvp-acceptance-matrix.md)
avec preuves ciblées et compléments restant à qualifier, sans clôture globale.

Q-MVP-03, Phase 14, M12/restauration et toutes les réserves ML, industrielles,
sécurité opérationnelle et performance restent ouverts. Aucun GO client/pilote,
certificat d'accessibilité/responsive ou validation des profils non vérifiés.
Q-MVP-04 conserve sa clôture documentaire ; ING-01.1 est la priorité suivante,
sans démarrage. Les états d'attente ci-dessous décrivent les campagnes antérieures.

## Actualisation ING-01.2-A/B et FIX-01 — 22 décembre 2026

Validation humaine ING-01.2-A/B déclarée par Matar NDIAYE pour les parcours
effectués, dont la source ING012 TEST ANGULAR, mesure 43 et reçu d'origine,
rotation, ingestion 201/200/200/409 et révocation Angular puis refus 401 avec
admitted=0 et conservation des preuves. [Rapport FIX-01](ing-01-2-fix-01-ui-traceability.md).
Les 27 améliorations UI/traçabilité sont implémentées avec 74 tests backend,
19 PostgreSQL isolés et 174 Angular réussis et build local-auth réussi.
Ces campagnes ne s'ajoutent pas aux précédentes et ne remplacent pas la
recette humaine du correctif. Aucun nouveau jeu de données DEV créé.
Consolidation Git différée ; Q-MVP-03, Phase 14, qualification globale X01–X09,
M12/restauration et toutes les réserves ML, industrielles et performance restent
ouverts. Les bilans suivants conservent leur portée historique.

## Complément antérieur ING-01.2-B — interface en attente de recette

Matar NDIAYE déclare le backend ING-01.2 validé humainement ; cet acquis est
préservé. [ING-01.2-B](ing-01-2-b-source-management.md) ajoute les sources API
et l’historique Angular, avec preuves ciblées 74 backend, 17 PostgreSQL isolés,
93 Angular et build réussi, sans recette visuelle/fonctionnelle acquise pour
cette interface. Campagnes non cumulées aux résultats historiques ci-dessous.
Consolidation différée, aucun commit/merge/push ; Q-MVP-03, Phase 14, X01–X09
et M12/restauration restent ouverts avec toutes les réserves ML et industrielles.

## Complément ING-01.2 — développement autorisé après Q-MVP-04

Le [rapport ING-01.2](ing-01-2-automated-ingestion.md) décrit la verticale
d’admission JSON, les 74 tests ciblés et 11 tests PostgreSQL isolés réussis,
la migration additive, l’état DEV et la recette humaine attendue. Ces campagnes
ne s’additionnent pas aux résultats transversaux historiques ci-dessous.
Le cadrage Q-MVP-04 demeure clôturé uniquement sur son périmètre documentaire.
ING-01.2 reste ouvert avant validation humaine ; X01–X09 restent ouverts pour
la qualification d’acquisition. Aucun GO industriel, clôture Q-MVP-03/Phase 14,
levée de réserve ML/restauration ou consolidation Git n’est déduit des tests.
Le bilan daté et ses réserves sont conservés intégralement ci-dessous.

## Décision humaine reçue le 22 décembre 2026

Les recettes humaines Q-MVP-03, FIX-01 T01 à T07 et FIX-02 P01 à P04 sont
acceptées sur les scénarios vérifiés, avec réserve de performance. Parcours
transversal en lecture sur G301, administrateur à neuf permissions et Lecteur
à zéro permission, période sans données, restauration après F5, accès direct,
noms réels, refus interentreprises avec session conservée et protection après
déconnexion sont validés. Cette consultation d’états historiques ne constitue
pas une exécution complète des commandes métier de bout en bout.

Avant FIX-02, délai estimé humainement à environ 40–45 secondes. Après FIX-02,
environ 5–6 secondes jusqu’aux données principales selon les vidéos humaines.
Ces estimations ne sont pas instrumentées. L’objectif de trois secondes est
NON SATISFAIT. Le chargement intégral du sélecteur PI n’est pas chronométré.
Aucune nouvelle optimisation n’est engagée par cette consolidation.

GO technique limité au socle existant et aux scénarios testés, complété par les
validations humaines précitées. GO fonctionnel des correctifs sur les scénarios
acceptés, avec réserve de performance. Aucun GO global du MVP cible, ouverture
client ou pilote persistant déduit de cette décision. Q-MVP-03 n’est pas déclaré
entièrement clôturé et la Phase 14 reste ouverte.

## Périmètre et preuves

Q-MVP-00 et Q-MVP-01 ont figé le cadrage et la matrice d’acceptation, validés
humainement avant Q-MVP-02. Les preuves des clôtures EM-01, AL-01, AN-01,
PI-01, RBAC/ADMIN, exécution Maintenance et R102.5 sont réutilisées dans leur
portée. Références depuis le [statut du projet](project-status.md),
[PI-01](pi-01-predictive-insights.md), [RBAC](rbac-04-2-dev-integration.md),
[ADMIN/R102](admin-r102-integration.md), [R102.5](r102-5-effectiveness.md).
La [matrice consolidée](q-mvp-acceptance-matrix.md) conserve M01–M12 et X01–X09.

| Campagne déjà réalisée | Backend | Angular | Portée |
| --- | ---: | ---: | --- |
| Q-MVP-02 | 70 réussis | 16 réussis | Sélections transversales, doubles ASGI et SQLite isolé |
| FIX-01 | 73 réussis | 212 réussis | Restauration locale, profils, noms et non-régressions |
| FIX-02 | 77 réussis | 155 réussis | Qualification par requête, concurrence des contextes, profil embarqué, attentes bornées |

Ces campagnes se recouvrent et ne sont pas additionnées. Aucun test relancé
pendant cette consolidation. Les premières erreurs de harnais et attentes
adaptées sont décrites dans les rapports, sans réécrire leurs résultats.
Les qualifications PostgreSQL isolées AL/AN/PI antérieures sont réutilisées,
sans nouvelle campagne et sans extension aux scénarios de concurrence réservés.

Le nouveau tests/core/test_mvp_transverse.py relie explicitement des états
préparés de deux entreprises SQLite. Il vérifie la concordance EM/AL/AN/PI,
le maintien des preuves après acquittement et clôture, les abstentions et les
lectures sans DML. Il ne déclenche pas une chaîne automatique de commandes.
Son SHA-256 reste
4f7d9aa63f534655ae5f9f068251387ad6a18102d8914fa3266f4addaca33383.

## Correctifs et mesures

[FIX-01](q-mvp-fix-01.md) restaure la session local-auth avant navigation, via
cookie Secure/HttpOnly/SameSite=Strict et vérifications serveur existantes.
Les noms proviennent des seules appartenances actives. Le Lecteur ne reçoit
aucun droit industriel supplémentaire.

[FIX-02](q-mvp-fix-02.md) retire les qualifications SQL des seules ressources
publiques du SPA local et réutilise leur preuve dans une même requête API,
sans cache interrequêtes. Les contrôles de session et RBAC restent en place.
Le profil de restauration évite le second appel /me. L’attente reprend le
design system et possède un délai global et une reprise maîtrisée.

La mesure HTTP du graphe statique initial passe de 3413,57 à 96,97 ms,
sans exécution Angular. La readiness locale passe d’environ 1985 à 652 ms et
le refus de restauration sans cookie d’environ 2439 à 623 ms. Ces mesures ne
remplacent pas les estimations humaines d’affichage global données plus haut.

## DEV et consolidation

Référence initiale main/HEAD 51e7647dd9da69a4c5fdc277c3ac78bb25822d9e,
branche codex/q-mvp-02-transverse conservée. Consolidation autorisée par commits
séparant tests, correctifs et documentation, puis ff-only et publication sans force.
Les hashes finaux sont fournis dans le bilan Git après vérification distante.

Au contrôle préalable, FastAPI PID 28516 est actif. Bundle conservé
main-VU45WG75.js, SHA-256
b4fc3687a2ed41844194d79d11fc58cd23462ec3fd5b6f36f273f5daff1f26c8.
Module PI chunk-PZZ7BYJM.js, SHA-256
087a032d077f43ad6a0028f4817a6ae915ed9530696c953ccb3fdd43bce19c92.
ADMIN propre à d87acb28b7f3df7e790213236fdd9033e3584f2a.
Aucun redémarrage, build, publication DEV, test, accès SQL ou migration pendant
la consolidation. Builds, journaux, mesures locales et scripts opérateurs de
dist restent hors Git. Aucun secret ou artefact binaire destiné au dépôt.

## Réserves et suite

Failure Risk — GO méthodologique / NO-GO opérationnel. Health Score — GO
descriptif uniquement. RUL — GO méthodologique / NO-GO prédictif et industriel.
Fraîcheur opérationnelle — NOT_QUALIFIED. Qualification industrielle différée.

Admission sécurisée des données industrielles externes ouverte, restauration
effective obligatoire avant pilote persistant, limites historiques PostgreSQL
et concurrence, couverture humaine multi-comptes et accessibilité non exhaustive,
et restauration Google non qualifiée restent conservées.

Suite actualisée le 22 décembre 2026 : [Q-MVP-04](q-mvp-04-ingestion-framing.md)
validé humainement par Matar NDIAYE, avec son mentor ChatGPT, et clôturé sur son
seul périmètre documentaire. Aucun développement ou canal d’acquisition livré ;
X01–X09 restent NON EXÉCUTÉ. Prochaine priorité : ING-01.2, socle commun et API
d’ingestion automatisée, mission à valider ; puis ING-01.1 CSV, qualification
X01–X09 et ING-01.3 selon les besoins du pilote. La restauration effective relève
d’une autorisation spécifique. Q-MVP-03 et Phase 14 restent ouverts ; toutes les
réserves ML, industrielles et de restauration sont conservées.
