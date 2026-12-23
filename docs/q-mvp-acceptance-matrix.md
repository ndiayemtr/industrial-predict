# Q-MVP — matrice d’acceptation consolidée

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

## Historique — complément technique ING-01.1 avant validation

Le [CSV intégré](ing-01-1-secure-csv-import.md) apporte des preuves ciblées :
64 tests backend, 25 PostgreSQL isolés et 93 Angular réussis, sans cumul des
campagnes répétées. Parsing strict, mapping/limites (X03–X05), contexte/session/
source et confirmations (X01–X02/X09), doublons/conflits/concurrence/rollback
(X06–X07), reçu et lecture/provenance communes (X08) couverts dans les scénarios
testés. Aucune recette CSV humaine acquise à ce stade, aucun fichier admis
automatiquement dans DEV. **Tous les critères X01–X09 restent ouverts** pour
leur qualification globale ; la clôture ING-01.2 et ses preuves sont préservées.
Q-MVP-03, Phase 14 et les réserves ML/industrie/sécurité/restauration sont maintenus.

## Clôture fonctionnelle ING-01.2 — 23 décembre 2026

ING-01.2-A/B, FIX-01 et FIX-02 : **CLOS sur les scénarios humains validés** par
Matar NDIAYE avec son mentor ChatGPT les 22 et 23 décembre 2026.
[Preuves, mesures 42/43, lots et état final des sources](ing-01-2-consolidation.md).
La clôture de fonctionnalité ne clôture aucun critère global X01–X09, Q-MVP-03,
Phase 14 ou M12. La table d'acquisition ci-dessous distingue désormais les
preuves ciblées et la qualification encore ouverte. Aucun test supplémentaire
pendant la consolidation ; aucune qualification exhaustive des profils,
de l'accessibilité ou du responsive.

## Actualisation ING-01.2-A/B et FIX-01 — 22 décembre 2026

Matar NDIAYE déclare les parcours ING-01.2-A/B validés humainement : source
ING012 TEST ANGULAR, lot `9c88cbe5-5cf5-4501-bf68-9d077254acbf`, mesure 43
entreprise 2/capteur 5, 201/200/200/409, révocation puis 401/admitted=0 et
preuves conservées. [Détail et recette FIX-01](ing-01-2-fix-01-ui-traceability.md).
FIX-01 implémente les 27 améliorations, dont une provenance GET isolée par
entreprise. 74 backend, 19 PostgreSQL isolés et 174 Angular réussis, build réussi,
sans cumul avec les campagnes antérieures. Sa recette humaine reste à faire.
Aucun statut global X01–X09, Q-MVP-03, Phase 14 ou M12 n'est clôturé ; réserves
ML, industrielles, performance et restauration maintenues. Les compléments
antérieurs ci-dessous décrivent leur état avant ces preuves humaines.

## Complément antérieur ING-01.2-B

Le backend ING-01.2 est validé humainement selon l’instruction de cette mission.
La [gestion Angular ING-01.2-B](ing-01-2-b-source-management.md) dispose de preuves
techniques ciblées (74 backend, 17 PostgreSQL isolés, 93 Angular et build réussi),
sans recette humaine de l’interface acquise. Les campagnes historiques ne sont
pas cumulées. Aucun statut global X01–X09, Q-MVP-03, Phase 14 ou M12 n’est clôturé
par cette extension ; réserves ML, industrielles et de restauration conservées.

## Complément technique ING-01.2 — recette attendue

La [livraison ING-01.2](ing-01-2-automated-ingestion.md) apporte 74 tests ciblés
et 11 tests PostgreSQL isolés réussis, dont la chaîne d’admission/lecture,
isolation, autorisations, idempotence, collisions, concurrence et rollback.
Ces preuves sont limitées aux scénarios testés ; aucune recette humaine
d’acquisition ni qualification industrielle n’est déclarée acquise.
**X01–X09 restent ouverts** ; l'état NON EXÉCUTÉ du cadrage initial est conservé
dans Q-MVP-04, distinct des preuves verticales ultérieures détaillées dans la
table actualisée ci-dessous. Q-MVP-03, Phase 14, M12 et toutes les réserves sont conservés.
Le texte du cadrage validé ci-dessous est préservé.

## Portée

Matrice issue du cadrage Q-MVP-01 validé, actualisée avec Q-MVP-02 et les
recettes humaines Q-MVP-03/FIX-01/FIX-02 acceptées sur les scénarios vérifiés.
La preuve technique isolée, la recette humaine et la qualification industrielle
restent distinctes. SATISFAIT vaut uniquement dans le périmètre indiqué.
M = MVP logiciel cible, D = démonstration commerciale, C = ouverture client,
P = pilote industriel avec données persistantes.

| ID | Critère et préconditions | Statut consolidé | Preuves et résultat attendu acquis | Complément ou réserve | Blocage GO |
| --- | --- | --- | --- | --- | --- |
| M01 | Identifier entreprises, profils et objets | PARTIEL | Fixtures A/B isolées, G301 en lecture, administrateur à 9 droits et Lecteur à 0 droit vérifiés humainement | Inventaire DEV exhaustif et second tenant positivement exploitable non attestés | C/P, selon périmètre M/D |
| M02 | Parcours transversal avec références cohérentes | PARTIEL | SATISFAIT pour la lecture sur G301 observation/alertes/R102/Maintenance/efficacité/AN/PI ; test transverse sans DML | Exécution complète des commandes de bout en bout non effectuée dans cette recette | M/C/P pour cette portée complète |
| M03 | Isolation A/B avec profils distincts | PARTIEL | Refus isolés A/B et refus humain interentreprises avec écran 403 et session conservée | Couverture humaine positive sur deux tenants et multi-comptes non exhaustive | C/P |
| M04 | Permissions minimales et refus serveur | SATISFAIT | Cas techniques de droits manquants, administrateur à 9 droits et Lecteur à 0 droit observés ; aucun grant ajouté | Portée des scénarios testés, sans revendication d’exhaustivité | M/C/P en cas de défaut |
| M05 | Session valide/invalide et déconnexion | SATISFAIT | F5, accès direct et protection après logout validés ; expiration/révocation couvertes techniquement | Restauration Google non qualifiée | M/C/P sur local-auth ; autre profil à qualifier |
| M06 | Contrats, références, filtres et lecture seule | SATISFAIT | Cohérence des références et contexte conservé ; GET sans DML dans le test transverse ; contrats historiques conservés | Portée des campagnes isolées, sans réaudit global | M/C/P en cas de défaut |
| M07 | Intégrité des commandes métier | PARTIEL | Refus, conflits et faux succès couverts ; preuves PostgreSQL historiques réutilisées | Limites de concurrence PostgreSQL conservées ; pas de nouvelle chaîne complète de commandes | C/P pour les cas non qualifiés |
| M08 | États vides, dégradés et insuffisants | SATISFAIT | Période sans données validée humainement, erreur/vide/délai borné testés, résultat insuffisant préservé | Scénarios d’indisponibilité et accessibilité non exhaustifs humainement | M/D/C/P en cas de défaut sur périmètre retenu |
| M09 | Qualification ML et abstentions visibles | SATISFAIT | Écrans et limites descriptives acceptés ; aucune amélioration physique déduite d’une clôture | Qualification industrielle différée | M/D/C/P si présentation trompeuse |
| M10 | Séparation ADMIN et droits industriels | SATISFAIT | Tests et preuves ADMIN/RBAC antérieurs ; autorité plateforme sans appartenance industrielle implicite | Aucun nouveau parcours ADMIN humain dans Q-MVP-03 | C/P en cas de défaut |
| M11 | Démonstration reproductible et utilisable | PARTIEL | Parcours et écran d’attente acceptés ; réduction humaine de 40–45 à 5–6 s environ | Objectif 3 s NON SATISFAIT ; sélecteur PI intégral non chronométré ; accessibilité non exhaustive | D avec réserve explicite, pas de GO commercial exhaustif |
| M12 | Restauration effective sur cible isolée | DIFFÉRÉ | Procédures et sauvegardes historiques disponibles | Répétition effective à autoriser dans une mission spécifique | P obligatoire, C si données persistantes confiées |

La lecture d’une intervention terminée ou d’une évaluation existante ne prouve
pas que ses commandes ont été exécutées pendant Q-MVP-03.

## Acquisition externe — critères ouverts

Le canal REST JSON ING-01.2 est livré, activé en DEV et validé humainement sur
son périmètre synthétique. Écritures génériques et READ_ONLY_WORKSPACE restent
préservés. Les critères suivants restent ouverts pour leur qualification globale,
sans déduire celle-ci des preuves ciblées ou des recettes synthétiques.

| ID | Critère à vérifier et précondition | Statut | Preuve disponible / complément nécessaire | Blocage GO |
| --- | --- | --- | --- | --- |
| X01 | Identité de source et révocation | OUVERT — preuves ciblées | Rotation/révocation, 401 et état humain 3 sources révoquées ; cycle opérationnel réel et matrice complète à qualifier | M/C/P pour acquisition |
| X02 | Entreprise et capteurs explicitement autorisés | OUVERT — preuves ciblées | Tests isolés entreprise/capteurs et recette entreprise 2/capteur 5 ; couverture humaine multi-entreprises/profils non exhaustive | M/C/P |
| X03 | Contrat JSON strict et reçu de mesure | OUVERT — preuves ciblées | Contrats testés, reçus API/Angular humains 42/43 ; campagne globale des producteurs et limites à qualifier | M/C/P |
| X04 | Dates, retards, unités et incompatibilités | OUVERT — preuves ciblées | Tests de dates avec fuseau, UTC, retards et unités ; horloges/unités de sources industrielles non qualifiées | M/C/P |
| X05 | Valeurs invalides et non finies | OUVERT — preuves ciblées | Validation stricte et tests de valeurs invalides/non finies ; aucune validation physique du signal | M/C/P |
| X06 | Doublons, répétition et concurrence | OUVERT — preuves ciblées | Rejeux 200/conflit 409 humains, tests PostgreSQL de concurrence/collisions ; capacité et garanties globales à qualifier | M/C/P |
| X07 | Rejets, traçabilité et absence de faux succès | OUVERT — preuves ciblées | Atomicité/rollback testés, provenance/reçus conservés et refus humains ; pas de journal durable des refus ni de qualification opérationnelle exhaustive | M/C/P |
| X08 | Exploitation d’une mesure réellement admise | OUVERT — preuves ciblées | Mesures 42/43 admises puis lues dans Angular, F5 et lien bidirectionnel ; données synthétiques, aucun calcul ML qualifié ou acquisition physique prouvée | M/C/P, D si montrée |
| X09 | Middleware et permissions métier préservés | OUVERT — preuves ciblées | Tests d'assemblage/isolation et refus génériques 403 ; parcours humains autorisés validés, autres profils/sécurité opérationnelle non exhaustifs | M/C/P |

## Décisions GO et réserves

GO technique limité au socle testé et GO fonctionnel des parcours humains
vérifiés, avec réserve de performance. GO global du MVP cible non acquis,
X01–X09 restant ouverts. Ouverture client et pilote persistant non autorisés
par cette consolidation. M12 reste un prérequis de pilote.

Failure Risk — GO méthodologique / NO-GO opérationnel. Health Score — GO
descriptif uniquement. RUL — GO méthodologique / NO-GO prédictif et industriel.
Fraîcheur opérationnelle — NOT_QUALIFIED. Qualification industrielle différée.

Admission sécurisée des données industrielles externes ouverte, restauration
effective obligatoire avant pilote persistant, limites historiques PostgreSQL
et concurrence, couverture humaine multi-comptes et accessibilité non exhaustive,
et restauration Google non qualifiée restent conservées.

[Rapport consolidé et campagnes](q-mvp-qualification-transversale.md).
Q-MVP-04 : [cadrage validé humainement et clôturé sur son seul périmètre
documentaire](q-mvp-04-ingestion-framing.md) le 22 décembre 2026 par Matar NDIAYE,
avec son mentor ChatGPT. ING-01.2 est clos sur son périmètre humain validé les
22 et 23 décembre. Priorité suivante : ING-01.1, non commencé, puis qualification
X01–X09 et ING-01.3 selon le pilote. Les preuves ciblées d'ING-01.2 ne valent pas
qualification globale d'acquisition. Q-MVP-03 et Phase 14 restent ouverts ; M12
et toutes les réserves sont conservés.
