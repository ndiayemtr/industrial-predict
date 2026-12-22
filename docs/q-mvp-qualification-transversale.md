# Q-MVP — bilan consolidé de qualification transversale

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

Prochaine mission à autoriser séparément — Q-MVP-04, admission externe sécurisée.
Elle n’est pas commencée. La restauration effective relève d’une autorisation
spécifique. Aucune qualification industrielle ou clôture globale de Phase 14.
